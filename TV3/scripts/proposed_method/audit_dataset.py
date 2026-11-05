"""Read-only dataset audit. Evaluation is inspected by paths/stat only, including aliases."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

import cv2
import numpy as np


TIERS = ("Tuong_phan_thap", "Tuong_phan_trung_binh", "Tuong_phan_cao")
TARGETS = ("D00", "D10", "D20")
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}
TV3 = Path(__file__).resolve().parents[2]
REPOSITORY = TV3.parent


# Đọc XML VOC, đối chiếu filename/kích thước rồi đếm riêng nhãn mục tiêu và ngoài phạm vi.
# Kiểm box theo giả định 1-based inclusive; trả lỗi/cảnh báo, không sửa hay clamp nhãn.
def inspect_annotation(data, filename, width, height):
    """Validate VOC metadata and all object boxes; do not alter or repair labels."""
    result = {"labels": {}, "target_count": 0, "out_of_scope_count": 0, "issues": []}
    try:
        root = ET.fromstring(data)
    except ET.ParseError as error:
        result["issues"].append({"code": "malformed_xml", "severity": "error", "detail": str(error)})
        return result
    if (root.findtext("filename") or "").strip() != filename:
        result["issues"].append({"code": "xml_filename_mismatch", "severity": "error"})
    try:
        xml_size = [int(root.findtext("size/" + key) or "") for key in ("width", "height")]
    except ValueError:
        xml_size = None
    if xml_size != [width, height]:
        result["issues"].append({"code": "xml_image_size_mismatch", "severity": "error",
                                 "xml_size": xml_size, "decoded_size": [width, height]})
    labels = Counter()
    for index, obj in enumerate(root.findall("object")):
        label = (obj.findtext("name") or "").strip()
        if not label:
            result["issues"].append({"code": "missing_label", "severity": "error", "object": index})
        labels[label] += 1
        target = label in TARGETS
        result["target_count" if target else "out_of_scope_count"] += 1
        raw_box = {key: obj.findtext("bndbox/" + key) for key in ("xmin", "ymin", "xmax", "ymax")}
        try:
            x1, y1, x2, y2 = [int(raw_box[key] or "") for key in ("xmin", "ymin", "xmax", "ymax")]
            valid = 1 <= x1 <= x2 <= width and 1 <= y1 <= y2 <= height
        except ValueError:
            valid = False
        if not valid:
            result["issues"].append({"code": "invalid_target_box" if target else "invalid_out_of_scope_box",
                                     "severity": "error" if target else "warning", "label": label,
                                     "object": index, "box": raw_box,
                                     "coordinate_assumption": "VOC 1-based inclusive"})
    result["labels"] = dict(sorted(labels.items()))
    return result


# Chụp size và mtime_ns của từng file để phát hiện thêm/xóa/thay đổi sau audit.
# Chỉ lấy metadata, không mở nội dung ảnh hoặc XML Evaluation.
def _file_stats(root):
    return {p.relative_to(root).as_posix(): [p.stat().st_size, p.stat().st_mtime_ns]
            for p in sorted(root.rglob("*")) if p.is_file()}


# Kiểm kê ảnh/XML theo tầng và ID, khóa Evaluation cùng alias trước khi đọc nội dung.
# Chỉ decode Development và đối chiếu bản gốc bằng SHA256/bytes; giữ ảnh zero-target.
# Trả manifest, thống kê và lỗi; so với loader/split TV2, không tạo lại GT loader hay metric.
def audit_dataset(data_root):
    """Return one report with a Development manifest; never write into the dataset."""
    root = Path(data_root).resolve(strict=True)
    if not root.is_dir() or any(part.casefold() == "evaluation" for part in root.parts):
        raise ValueError("Expected the dataset root, not an Evaluation directory")
    before = _file_stats(root)
    issues, groups = [], {}
    rows = {}

    # Gom mã lỗi, mức độ và chi tiết vào báo cáo để caller phân biệt lỗi chặn với cảnh báo.
    def issue(code, severity="error", **details):
        issues.append({"code": code, "severity": severity, **details})

    # Discovery deliberately never reads image bytes or XML content.
    for group, base, expected in (("Original", root, 30),
                                  ("Development", root / "Chia_tap_du_lieu/Development", 21),
                                  ("Evaluation", root / "Chia_tap_du_lieu/Evaluation", 9)):
        groups[group], rows[group] = {}, {"images": [], "annotations": []}
        for tier in TIERS:
            image_dir, xml_dir = base / tier, base / "XML_tuong_ung" / tier
            for directory in (image_dir, xml_dir):
                if not directory.is_dir():
                    raise FileNotFoundError(f"Missing required directory: {directory}")
            images = sorted(p for p in image_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES)
            annotations = sorted(p for p in xml_dir.iterdir() if p.is_file() and p.suffix.lower() == ".xml")
            image_ids, xml_ids = {p.stem for p in images}, {p.stem for p in annotations}
            missing = [p.relative_to(root).as_posix() for p in images if p.stem not in xml_ids]
            orphan = [p.relative_to(root).as_posix() for p in annotations if p.stem not in image_ids]
            groups[group][tier] = {"images": len(images), "xml": len(annotations),
                                   "missing_xml_for_images": missing, "orphan_xml": orphan}
            if len(images) != expected:
                issue("unexpected_image_count", group=group, stratum=tier,
                      actual=len(images), expected=expected)
            if group != "Original" and len(annotations) != expected:
                issue("unexpected_xml_count", group=group, stratum=tier,
                      actual=len(annotations), expected=expected)
            if missing:
                issue("missing_xml", group=group, stratum=tier, paths=missing)
            if orphan:
                issue("orphan_xml", "warning", group=group, stratum=tier, paths=orphan)
            rows[group]["images"].extend((p, tier) for p in images)
            rows[group]["annotations"].extend((p, tier) for p in annotations)
    duplicate_ids = {}
    annotation_duplicates = {}
    for group in rows:
        for kind, output in (("images", duplicate_ids), ("annotations", annotation_duplicates)):
            indexed = defaultdict(list)
            for path, _ in rows[group][kind]:
                indexed[path.stem.casefold()].append(path.relative_to(root).as_posix())
            output[group] = {key: paths for key, paths in sorted(indexed.items()) if len(paths) > 1}
        if duplicate_ids[group]:
            issue("duplicate_image_id", group=group, paths=duplicate_ids[group])
        if annotation_duplicates[group]:
            issue("duplicate_annotation_id", "warning" if group == "Original" else "error",
                  group=group, paths=annotation_duplicates[group])

    ids = {group: {p.stem for p, _ in rows[group]["images"]} for group in rows}
    evaluation_image_ids_folded = {image_id.casefold() for image_id in ids["Evaluation"]}
    overlap = sorted(image_id for image_id in ids["Development"]
                     if image_id.casefold() in evaluation_image_ids_folded)
    if overlap:
        issue("split_overlap", image_ids=overlap)
    missing_from_splits = sorted(ids["Original"] - (ids["Development"] | ids["Evaluation"]))
    unknown_in_splits = sorted((ids["Development"] | ids["Evaluation"]) - ids["Original"])
    if missing_from_splits or unknown_in_splits:
        issue("split_population_mismatch", missing=missing_from_splits, unknown=unknown_in_splits)
    original_tiers = defaultdict(set)
    for path, tier in rows["Original"]["images"]:
        original_tiers[path.stem].add(tier)
    for group in ("Development", "Evaluation"):
        for path, tier in rows[group]["images"]:
            if original_tiers[path.stem] != {tier}:
                issue("stratum_mismatch", group=group, image_id=path.stem,
                      split_stratum=tier, original_strata=sorted(original_tiers[path.stem]))

    evaluation_paths = [p for kind in rows["Evaluation"].values() for p, _ in kind]
    protected = {p.stem.casefold() for p in evaluation_paths}
    protected.update(p.resolve(strict=True).stem.casefold() for p in evaluation_paths)
    protected_identities = {(p.stat().st_dev, p.stat().st_ino) for p in evaluation_paths}
    hashes, blocked = {}, []

    # Chặn đường dẫn ngoài dataset, ID Evaluation và alias symlink/hardlink của dữ liệu khóa.
    # Kiểm resolved path cùng cặp device/inode trước mọi lần đọc để tránh lách bằng đổi tên.
    def ensure_content_allowed(path):
        resolved = path.resolve(strict=True)
        stat = resolved.stat()
        if (not resolved.is_relative_to(root)
                or any(part.casefold() == "evaluation" for part in resolved.parts)
                or path.stem.casefold() in protected or resolved.stem.casefold() in protected
                or (stat.st_dev, stat.st_ino) in protected_identities):
            raise ValueError(f"Content read forbidden by Evaluation policy: {path}")

    # Đọc bytes sau khi qua hàng rào Evaluation và ghi SHA256 để đối chiếu cuối audit.
    def content(path):
        ensure_content_allowed(path)
        data = path.read_bytes()
        hashes[path.relative_to(root).as_posix()] = sha256(data).hexdigest()
        return data

    manifest, pixel_hashes = [], defaultdict(list)
    for image_path, tier in rows["Development"]["images"]:
        image_id = image_path.stem
        if image_id.casefold() in protected:
            blocked.append(image_id)
            continue
        if len([p for p, _ in rows["Development"]["images"] if p.stem.casefold() == image_id.casefold()]) != 1:
            continue
        xml_candidates = [p for p, t in rows["Development"]["annotations"]
                          if t == tier and p.stem == image_id]
        if len(xml_candidates) != 1:
            if len(xml_candidates) > 1:
                issue("ambiguous_development_annotation", image_id=image_id,
                      paths=[p.relative_to(root).as_posix() for p in xml_candidates])
            continue
        xml_path = xml_candidates[0]
        original_image = root / tier / image_path.name
        original_xml = root / "XML_tuong_ung" / tier / xml_path.name
        try:
            for path in (image_path, xml_path, original_image, original_xml):
                ensure_content_allowed(path)
            image_bytes, xml_bytes = content(image_path), content(xml_path)
            image = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_UNCHANGED)
            if image is None:
                issue("image_decode_error", path=image_path.relative_to(root).as_posix())
                continue
            if image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] != 3:
                issue("unexpected_image_format", path=image_path.relative_to(root).as_posix(),
                      dtype=str(image.dtype), shape=list(image.shape))
            height, width = image.shape[:2]
            annotation = inspect_annotation(xml_bytes, image_path.name, width, height)
            for finding in annotation["issues"]:
                issues.append(finding | {"path": xml_path.relative_to(root).as_posix()})
            source_image_equal = content(original_image) == image_bytes
            source_xml_equal = content(original_xml) == xml_bytes
            for matches, code, path in ((source_image_equal, "source_image_mismatch", original_image),
                                        (source_xml_equal, "source_xml_mismatch", original_xml)):
                if not matches:
                    issue(code, image_id=image_id, path=path.relative_to(root).as_posix())
            pixels = sha256(str(image.shape).encode() + image.tobytes()).hexdigest()
            pixel_hashes[pixels].append(image_id)
            manifest.append({"image_id": image_id, "stratum": tier,
                             "image_path": image_path.relative_to(root).as_posix(),
                             "annotation_path": xml_path.relative_to(root).as_posix(),
                             "width": width, "height": height, "dtype": str(image.dtype),
                             "channels": image.shape[2] if image.ndim == 3 else 1,
                             "image_sha256": sha256(image_bytes).hexdigest(),
                             "annotation_sha256": sha256(xml_bytes).hexdigest(),
                             "target_count": annotation["target_count"], "labels": annotation["labels"],
                             "source_image_equal": source_image_equal, "source_xml_equal": source_xml_equal})
        except (OSError, ValueError, cv2.error) as error:
            issue("content_audit_error", image_id=image_id, detail=str(error))
    if len(manifest) != len(rows["Development"]["images"]):
        issue("incomplete_development_manifest", expected=len(rows["Development"]["images"]),
              actual=len(manifest))
    pixel_duplicates = [sorted(group) for group in pixel_hashes.values() if len(group) > 1]
    if pixel_duplicates:
        issue("duplicate_development_pixels", "warning", image_ids=pixel_duplicates)

    # Gộp manifest thành số ảnh dương/zero-target, số box, nhãn và kích thước.
    # Không loại ảnh âm; đây là thống kê dữ liệu, không phải metric của detector.
    def summarize(selected):
        labels = Counter()
        for row in selected:
            labels.update(row["labels"])
        return {"images": len(selected), "positive_images": sum(r["target_count"] > 0 for r in selected),
                "zero_target_images": sum(r["target_count"] == 0 for r in selected),
                "zero_target_ids": sorted(r["image_id"] for r in selected if r["target_count"] == 0),
                "target_boxes": sum(r["target_count"] for r in selected),
                "labels": dict(sorted(labels.items())),
                "sizes": dict(Counter(f"{r['width']}x{r['height']}" for r in selected))}

    loader_check = {"attempted": False, "matches_manifest": False}
    if manifest and not blocked and not duplicate_ids["Development"]:
        # Import the existing loader, never introduce a competing metric/runner/GT loader.
        if str(REPOSITORY) not in sys.path:
            sys.path.insert(0, str(REPOSITORY))
        from TV2.src.dataset import load_samples
        try:
            # Preflight every path before the shared loader opens any Development XML.
            for path, _ in rows["Development"]["images"] + rows["Development"]["annotations"]:
                ensure_content_allowed(path)
            samples = load_samples(root, "Development", TARGETS)
            loader_check = {"attempted": True, "samples": len(samples),
                            "target_boxes": sum(len(s.boxes) for s in samples),
                            "matches_manifest": {(s.image_id, len(s.boxes), s.width, s.height) for s in samples}
                            == {(r["image_id"], r["target_count"], r["width"], r["height"]) for r in manifest}}
            if not loader_check["matches_manifest"]:
                issue("baseline_loader_mismatch")
        except (OSError, ValueError) as error:
            loader_check = {"attempted": True, "matches_manifest": False, "detail": str(error)}
            issue("baseline_loader_error", detail=str(error))

    published_split_path = REPOSITORY / "TV2/reports/tv2_development/split.json"
    published_split = json.loads(published_split_path.read_text(encoding="utf-8"))
    train, val = published_split["train_ids"], published_split["val_ids"]
    published_matches = set(train).isdisjoint(val) and set(train) | set(val) == ids["Development"]
    if not published_matches:
        issue("published_development_split_mismatch")

    after = _file_stats(root)
    changed_stats = sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
    changed_content = []
    for relative, expected in list(hashes.items()):
        try:
            if sha256(content(root / relative)).hexdigest() != expected:
                changed_content.append(relative)
        except (OSError, ValueError):
            changed_content.append(relative)
    if changed_stats or changed_content:
        issue("input_changed_during_audit", stat_paths=changed_stats, content_paths=changed_content)
    return {
        "schema_version": 1, "created_at": datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(),
        "data_root": str(root), "scope": {"original_images": "path inventory only for all 90; content only Development IDs",
        "development": "image/XML content, checksums and original-copy equality",
        "evaluation": "paths, file counts, strata and ID overlap only; includes protecting original aliases",
        "evaluation_content_read": False, "protected_image_or_xml_ids": sorted(protected),
        "blocked_development_ids": sorted(blocked)}, "groups": groups,
        "split_checks": {"original_images": len(rows["Original"]["images"]),
                         "development_images": len(rows["Development"]["images"]),
                         "evaluation_images": len(rows["Evaluation"]["images"]),
                         "development_evaluation_overlap": overlap,
                         "original_missing_from_splits": missing_from_splits,
                         "split_ids_missing_from_originals": unknown_in_splits,
                         "published_inner_split_matches": published_matches,
                         "published_train_ids": train, "published_validation_ids": val},
        "duplicate_image_ids": duplicate_ids, "duplicate_annotation_ids": annotation_duplicates,
        "duplicate_development_pixels": pixel_duplicates,
        "development_summary": summarize(manifest),
        "development_by_stratum": {tier: summarize([r for r in manifest if r["stratum"] == tier]) for tier in TIERS},
        "development_manifest": manifest, "baseline_loader_check": loader_check,
        "integrity": {"stat_files_checked": len(before), "stat_unchanged": not changed_stats,
                      "stat_changed_paths": changed_stats, "content_files_checked": len(hashes),
                      "read_content_hashes_unchanged": not changed_content, "content_changed_paths": changed_content,
                      "read_content_sha256": hashes,
                      "limit": "Evaluation bytes not read; stat equality is not cryptographic verification of Evaluation"},
        "issues": issues, "error_count": sum(i["severity"] == "error" for i in issues),
        "warning_count": sum(i["severity"] == "warning" for i in issues),
    }


# Nhận tham số CLI, từ chối output trong dataset hoặc ghi đè báo cáo đã tồn tại.
# Chạy audit chỉ đọc, bổ sung phiên bản/hash tái lập và chỉ ghi JSON khi có --output.
# Trả exit 0 nếu không có lỗi chặn, 1 nếu audit có lỗi, 2 nếu tham số/I/O không hợp lệ.
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=TV3 / "Du_lieu_thu_nghiem")
    parser.add_argument("--output", type=Path, help="New JSON output outside the dataset; never overwritten")
    args = parser.parse_args()
    try:
        if args.output and args.output.resolve().is_relative_to(args.data_root.resolve()):
            raise ValueError("Output must be outside the source dataset")
        if args.output and args.output.exists():
            raise FileExistsError(f"Output already exists: {args.output}")
        result = audit_dataset(args.data_root)
        result["execution"] = {"argv": sys.argv, "python": sys.version.split()[0],
                               "script_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
                               "git_commit": subprocess.check_output(
                                   ["git", "rev-parse", "HEAD"], cwd=REPOSITORY, text=True).strip(),
                               "packages": {name: importlib.metadata.version(name)
                                            for name in ("numpy", "opencv-python")},
                               "baseline_loader_sha256": sha256(
                                   (REPOSITORY / "TV2/src/dataset.py").read_bytes()).hexdigest(),
                               "published_split_sha256": sha256(
                                   (REPOSITORY / "TV2/reports/tv2_development/split.json").read_bytes()).hexdigest()}
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8") as stream:
                json.dump(result, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
        print(json.dumps({"split_checks": result["split_checks"], "development_summary": result["development_summary"],
                          "error_count": result["error_count"], "warning_count": result["warning_count"]},
                         ensure_ascii=False, indent=2))
        return int(result["error_count"] > 0)
    except (OSError, ValueError) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
