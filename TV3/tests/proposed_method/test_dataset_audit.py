"""Audit logic fixtures are unit tests, never detection accuracy experiments.

The development integration test requires TV3/Du_lieu_thu_nghiem, including
the frozen Development population, originals and Evaluation path inventory.
"""

from collections import Counter
import builtins
import importlib.util
from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np
import pytest


TV3 = Path(__file__).resolve().parents[2]
SCRIPT = TV3 / "scripts/proposed_method/audit_dataset.py"
TIERS = ("Tuong_phan_thap", "Tuong_phan_trung_binh", "Tuong_phan_cao")


# Nạp đúng script TV3 theo đường dẫn để test kiểm implementation thật, không dùng bản mô phỏng.
def load_tool():
    assert SCRIPT.is_file(), "Dataset audit implementation is not present yet"
    spec = importlib.util.spec_from_file_location("tv3_dataset_audit", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


# Tạo XML VOC nhỏ với nhãn/box/kích thước tùy biến để kiểm nhánh lỗi bằng fixture.
# XML này chỉ là dữ liệu kiểm thử, không dùng làm ground truth thí nghiệm.
def annotation(name="dev.jpg", labels=("D00",), box=(1, 1, 6, 5), width=13, height=9):
    objects = "".join(
        f"<object><name>{label}</name><bndbox>"
        f"<xmin>{box[0]}</xmin><ymin>{box[1]}</ymin>"
        f"<xmax>{box[2]}</xmax><ymax>{box[3]}</ymax>"
        "</bndbox></object>" for label in labels
    )
    return (f"<annotation><filename>{name}</filename><size><width>{width}</width>"
            f"<height>{height}</height></size>{objects}</annotation>").encode()


# Tạo dataset tạm có Development hợp lệ và Evaluation cố ý không decode/parse được.
# Nhờ đó test phát hiện việc đọc nhầm Evaluation mà không đụng dữ liệu gốc.
@pytest.fixture
def dataset(tmp_path):
    root = tmp_path / "data"
    for base in (root, root / "Chia_tap_du_lieu/Development",
                 root / "Chia_tap_du_lieu/Evaluation"):
        for tier in TIERS:
            (base / tier).mkdir(parents=True)
            (base / "XML_tuong_ung" / tier).mkdir(parents=True)
    tier = TIERS[0]
    dev = root / "Chia_tap_du_lieu/Development"
    image = np.full((9, 13, 3), 100, dtype=np.uint8)
    ok, encoded = cv2.imencode(".jpg", image)
    assert ok
    for base in (root, dev):
        (base / tier / "dev.jpg").write_bytes(encoded.tobytes())
        (base / "XML_tuong_ung" / tier / "dev.xml").write_bytes(annotation())
    # Deliberately unreadable: a metadata-only Evaluation audit must not decode/parse them.
    for base in (root, root / "Chia_tap_du_lieu/Evaluation"):
        (base / tier / "sealed.jpg").write_bytes(b"sealed Evaluation image")
        (base / "XML_tuong_ung" / tier / "sealed.xml").write_bytes(b"sealed XML")
    return root


# Lấy tập mã issue để assertion độc lập với thứ tự ghi lỗi/cảnh báo trong báo cáo.
def codes(result):
    return {issue["code"] for issue in result["issues"]}


# Xác nhận D00/D10/D20 và nhãn ngoài phạm vi được đếm riêng, không đổi nhãn thành nứt.
def test_xml_target_and_out_of_scope_labels_are_counted_separately():
    tool = load_tool()
    result = tool.inspect_annotation(annotation(labels=("D00", "D10", "D20", "D40", "D44")),
                                     "dev.jpg", 13, 9)
    assert result["target_count"] == 3
    assert result["out_of_scope_count"] == 2
    assert result["labels"] == {"D00": 1, "D10": 1, "D20": 1, "D40": 1, "D44": 1}
    assert result["issues"] == []


# Thay XML bằng toàn nhãn ngoài phạm vi và kiểm ảnh vẫn nằm trong manifest với target_count=0.
def test_zero_target_is_retained_as_a_negative_image(dataset):
    tool = load_tool()
    for base in (dataset, dataset / "Chia_tap_du_lieu/Development"):
        (base / "XML_tuong_ung" / TIERS[0] / "dev.xml").write_bytes(
            annotation(labels=("D40", "D43", "D44", "D50")))
    result = tool.audit_dataset(dataset)
    assert len(result["development_manifest"]) == 1
    assert result["development_manifest"][0]["target_count"] == 0
    assert result["development_summary"]["zero_target_images"] == 1


# Thử box âm, đảo chiều, vượt biên và NaN; mỗi trường hợp phải báo invalid_target_box.
@pytest.mark.parametrize("box", [(0, 1, 6, 5), (7, 1, 6, 5), (1, 1, 14, 5),
                                 (1, 1, "nan", 5), (1, -1, 6, 5)])
def test_xml_invalid_target_box_is_reported(box):
    tool = load_tool()
    result = tool.inspect_annotation(annotation(box=box), "dev.jpg", 13, 9)
    assert "invalid_target_box" in codes(result)


# Kiểm XML hỏng, filename/size sai và thiếu tọa độ đều có mã lỗi tương ứng.
@pytest.mark.parametrize("xml,code", [
    (b"<annotation>", "malformed_xml"),
    (annotation(name="wrong.jpg"), "xml_filename_mismatch"),
    (annotation(width=12), "xml_image_size_mismatch"),
    (annotation().replace(b"<xmax>6</xmax>", b""), "invalid_target_box"),
])
def test_xml_malformed_or_mismatched_metadata_is_reported(xml, code):
    tool = load_tool()
    assert code in codes(tool.inspect_annotation(xml, "dev.jpg", 13, 9))


# Kiểm box ngoài phạm vi sai tọa độ vẫn có cảnh báo nhưng không tăng số GT mục tiêu.
def test_invalid_non_target_box_is_visible_without_becoming_target_gt():
    tool = load_tool()
    result = tool.inspect_annotation(annotation(labels=("D40",), box=(0, 1, 6, 5)),
                                     "dev.jpg", 13, 9)
    assert result["target_count"] == 0
    assert "invalid_out_of_scope_box" in codes(result)


# Đặt XML cùng ID ở tầng khác và kiểm nó là XML dư, không bị ghép nhầm với ảnh Development.
def test_orphan_xml_is_found_without_pairing_it_to_another_tier(dataset):
    tool = load_tool()
    path = dataset / "XML_tuong_ung" / TIERS[1] / "dev.xml"
    path.write_bytes(b"orphan; must not be parsed")
    result = tool.audit_dataset(dataset)
    assert result["groups"]["Original"][TIERS[1]]["orphan_xml"] == [
        "XML_tuong_ung/Tuong_phan_trung_binh/dev.xml"]
    assert "orphan_xml" in codes(result)
    assert result["development_manifest"][0]["target_count"] == 1


# Tạo hai ảnh cùng ID khác tầng để kiểm audit báo trùng thay vì ghi đè trong dictionary.
def test_duplicate_image_ids_across_strata_are_not_silently_overwritten(dataset):
    tool = load_tool()
    dev = dataset / "Chia_tap_du_lieu/Development"
    (dev / TIERS[1] / "dev.jpg").write_bytes((dev / TIERS[0] / "dev.jpg").read_bytes())
    result = tool.audit_dataset(dataset)
    assert "duplicate_image_id" in codes(result)


# Tạo ID chung Development/Evaluation và kiểm chặn đọc ảnh xung đột trước khi tạo manifest.
def test_split_overlap_is_reported_before_reading_the_conflicting_image(dataset):
    tool = load_tool()
    ev = dataset / "Chia_tap_du_lieu/Evaluation"
    (ev / TIERS[0] / "dev.jpg").write_bytes(b"must not be decoded")
    result = tool.audit_dataset(dataset)
    assert result["split_checks"]["development_evaluation_overlap"] == ["dev"]
    assert "split_overlap" in codes(result)
    assert result["development_manifest"] == []


# Ghi bytes không phải ảnh vào fixture Development và kiểm lỗi decode được báo rõ.
def test_corrupt_development_image_is_reported(dataset):
    tool = load_tool()
    path = dataset / "Chia_tap_du_lieu/Development" / TIERS[0] / "dev.jpg"
    path.write_bytes(b"not an image")
    result = tool.audit_dataset(dataset)
    assert "image_decode_error" in codes(result)


# Chặn cả Path.open và builtins.open trên Evaluation/bản gốc cùng ID rồi chạy audit.
# Audit vẫn phải đọc được Development mà không mở các file đã khóa.
def test_evaluation_and_its_original_aliases_are_never_opened(dataset, monkeypatch):
    tool = load_tool()
    original_open = Path.open
    original_builtin_open = builtins.open

    # Bắt mọi builtins.open trên đường dẫn fixture và từ chối Evaluation hoặc ID đã khóa.
    def guarded_builtin_open(file, *args, **kwargs):
        if isinstance(file, (str, Path)):
            path = Path(file)
            if path.is_relative_to(dataset):
                assert "Evaluation" not in path.parts and path.stem != "sealed"
        return original_builtin_open(file, *args, **kwargs)

    # Chặn mở Evaluation/bản gốc cùng ID qua Path.open, chỉ cho đọc đường dẫn Development hợp lệ.
    def guarded_open(path, *args, **kwargs):
        if path.is_relative_to(dataset):
            assert "Evaluation" not in path.parts and path.stem != "sealed"
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded_open)
    monkeypatch.setattr(builtins, "open", guarded_builtin_open)
    result = tool.audit_dataset(dataset)
    assert result["scope"]["evaluation_content_read"] is False
    assert result["split_checks"]["evaluation_images"] == 1
    assert result["development_manifest"][0]["width"] == 13


# Đổi bytes ảnh gốc nhưng giữ bản Development để kiểm so sánh phát hiện sai khác nguồn.
def test_modified_development_copy_is_detected(dataset):
    tool = load_tool()
    original = dataset / TIERS[0] / "dev.jpg"
    original.write_bytes(original.read_bytes() + b"changed original bytes")
    assert "source_image_mismatch" in codes(tool.audit_dataset(dataset))


# So toàn bộ bytes/mtime trước và sau trên fixture để xác nhận audit không ghi vào dữ liệu.
def test_audit_does_not_modify_any_input_or_make_outputs_in_data(dataset):
    tool = load_tool()
    paths = [p for p in dataset.rglob("*") if p.is_file()]
    before = {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in paths}
    result = tool.audit_dataset(dataset)
    after = {str(p): (p.read_bytes(), p.stat().st_mtime_ns)
             for p in dataset.rglob("*") if p.is_file()}
    assert before == after
    assert result["integrity"]["stat_unchanged"] is True
    assert result["integrity"]["read_content_hashes_unchanged"] is True


# Chạy audit trên Development thật và đối chiếu 63 ID, tầng, 76 box, 19 ảnh âm và kích thước.
# Evaluation chỉ được kiểm số lượng/ID; dùng loader TV2 để đối chiếu manifest thật.
@pytest.mark.integration
@pytest.mark.development
def test_real_development_manifest_matches_the_frozen_population():
    tool = load_tool()
    result = tool.audit_dataset(TV3 / "Du_lieu_thu_nghiem")
    manifest = result["development_manifest"]
    assert len(manifest) == 63
    assert len({r["image_id"] for r in manifest}) == 63
    assert Counter(r["stratum"] for r in manifest) == {tier: 21 for tier in TIERS}
    assert result["split_checks"]["evaluation_images"] == 27
    assert result["split_checks"]["development_evaluation_overlap"] == []
    assert result["development_summary"]["target_boxes"] == 76
    assert result["development_summary"]["zero_target_images"] == 19
    assert result["development_summary"]["sizes"] == {"600x600": 62, "1024x1024": 1}
    assert "XML_tuong_ung/Tuong_phan_trung_binh/Japan_000225.xml" in (
        result["groups"]["Original"][TIERS[1]]["orphan_xml"])
    assert result["baseline_loader_check"]["matches_manifest"] is True


# Cho Evaluation trỏ symlink/hardlink tới ảnh gốc dưới tên khác để kiểm chặn theo file identity.
@pytest.mark.parametrize("link_kind", ["symlink", "hardlink"])
def test_evaluation_alias_with_another_name_cannot_expose_original_content(
        dataset, monkeypatch, link_kind, symlink_or_skip):
    tool = load_tool()
    original = dataset / TIERS[0] / "dev.jpg"
    alias = dataset / "Chia_tap_du_lieu/Evaluation" / TIERS[0] / "sealed.jpg"
    alias.unlink()
    if link_kind == "symlink":
        symlink_or_skip(alias, original)
    else:
        alias.hardlink_to(original)
    original_open = Path.open

    # Chặn mở file có cùng device/inode với alias Evaluation, kể cả khi đường dẫn hoặc ID khác.
    def guarded_open(path, *args, **kwargs):
        assert not (path.exists() and path.samefile(alias)), "Opened protected Evaluation file identity"
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded_open)
    result = tool.audit_dataset(dataset)
    assert result["development_manifest"] == []
    assert result["error_count"] > 0


# Hai XML thật cùng stem ở hai thư mục tránh va chạm dev.xml/dev.XML trên Windows.
def test_ambiguous_xml_pairing_is_an_error_and_not_an_empty_success(dataset, monkeypatch):
    tool = load_tool()
    xml = dataset / "Chia_tap_du_lieu/Development/XML_tuong_ung" / TIERS[0] / "dev.xml"
    duplicate = xml.parent / "second_candidate" / "dev.xml"
    duplicate.parent.mkdir()
    duplicate.write_bytes(xml.read_bytes())
    assert not xml.samefile(duplicate)
    assert xml.stem == duplicate.stem == "dev"
    assert xml.read_bytes() == duplicate.read_bytes()

    # Discovery is shallow, so inject only the additional candidate at its boundary.
    # Parsing, candidate matching and both error branches remain real audit code.
    baseline = tool.audit_dataset(dataset)
    assert "ambiguous_development_annotation" not in codes(baseline)
    assert len(baseline["development_manifest"]) == 1
    original_iterdir = Path.iterdir

    def candidates(path):
        yield from original_iterdir(path)
        if path == xml.parent:
            yield duplicate

    monkeypatch.setattr(Path, "iterdir", candidates)
    result = tool.audit_dataset(dataset)
    assert "ambiguous_development_annotation" in codes(result)
    assert "incomplete_development_manifest" in codes(result)
    ambiguity, = [issue for issue in result["issues"]
                  if issue["code"] == "ambiguous_development_annotation"]
    assert ambiguity["image_id"] == "dev"
    assert set(ambiguity["paths"]) == {
        xml.relative_to(dataset).as_posix(), duplicate.relative_to(dataset).as_posix()}
    assert result["development_manifest"] == []


# Tạo ID DEV/dev giữa hai split để kiểm phát hiện giao nhau không phân biệt hoa/thường.
def test_split_id_collision_is_reported_even_when_letter_case_differs(dataset):
    tool = load_tool()
    ev = dataset / "Chia_tap_du_lieu/Evaluation" / TIERS[0] / "DEV.jpg"
    ev.write_bytes(b"case-colliding Evaluation path")
    result = tool.audit_dataset(dataset)
    assert result["split_checks"]["development_evaluation_overlap"] == ["dev"]
    assert "split_overlap" in codes(result)


# Chạy CLI thật để kiểm exit 2 khi output nằm trong dataset hoặc file báo cáo đã tồn tại.
# Đối chiếu bytes để bảo đảm báo cáo cũ không bị ghi đè.
@pytest.mark.parametrize("inside_data", [True, False])
def test_cli_refuses_dataset_output_or_overwriting_an_existing_report(dataset, tmp_path, inside_data):
    output = dataset / "audit.json" if inside_data else tmp_path / "audit.json"
    if not inside_data:
        output.write_bytes(b"existing result must remain unchanged")
    command = [sys.executable, "-B", str(SCRIPT), "--data-root", str(dataset), "--output", str(output)]
    result = subprocess.run(command, text=True, capture_output=True)
    assert result.returncode == 2
    if inside_data:
        assert not output.exists()
    else:
        assert output.read_bytes() == b"existing result must remain unchanged"
