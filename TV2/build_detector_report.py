"""Build a reproducible report from saved Development detector results; no inference."""

import argparse
import csv
from hashlib import sha256
import json
from math import isclose
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np

from src.image_io import write_csv
from src.dataset import load_samples
from src.detector_data import CLASSES
from src.box_utils import box_iou


PROJECT = Path(__file__).resolve().parents[1]
TIERS = ("Tuong_phan_thap", "Tuong_phan_trung_binh", "Tuong_phan_cao", "ALL")
CASES = ("Japan_000070", "Japan_000091", "Japan_001180")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def matching_gt(sample, prediction, threshold):
    used = set()
    order = sorted(range(len(prediction["scores"])), key=lambda i: (-prediction["scores"][i], i))
    for index in order:
        if prediction["scores"][index] < threshold:
            continue
        possible = [(box_iou(prediction["boxes"][index], box), gt)
                    for gt, (box, label) in enumerate(zip(sample.boxes, sample.labels))
                    if gt not in used and prediction["class_ids"][index] == CLASSES.index(label)]
        if possible:
            iou, gt = min(possible, key=lambda pair: (-pair[0], pair[1]))
            if iou >= 0.5:
                used.add(gt)
    return used


def build_report(output: Path, data_root: Path = PROJECT / "Du_lieu_thu_nghiem") -> list[dict]:
    output, data_root = Path(output).resolve(), Path(data_root).resolve()
    if not output.is_relative_to(PROJECT / "results") or output.is_relative_to(data_root):
        raise ValueError("Report output must be a new directory under project/results, outside source data")
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    tracked = {}

    def remember(path):
        tracked[path] = digest(path)
        return path

    def read_json(path):
        return json.loads(remember(path).read_text(encoding="utf-8"))

    def read_csv(path):
        with remember(path).open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    def link(path):
        return os.path.relpath(path, output).replace(os.sep, "/")

    inputs, summaries, comparison, class_rows, curves = {}, [], [], [], {}
    for model in ("A", "B", "C"):
        training_dir = PROJECT / "results" / "detector_training" / f"{model}_run01"
        training = read_json(training_dir / "training_config.json")
        fixed_dir = PROJECT / "results" / "detector_development" / f"{model}_run01"
        calibrated_dir = PROJECT / "results" / "detector_development" / f"{model}_calibrated01"
        fixed_config = read_json(fixed_dir / "run_config.json")
        calibrated_config = read_json(calibrated_dir / "run_config.json")
        assert fixed_config["status"] == calibrated_config["status"] == "complete", model
        assert fixed_config["split"] == calibrated_config["split"] == "Development", model
        assert fixed_config["source_inputs_unchanged"] and calibrated_config["source_inputs_unchanged"], model
        assert fixed_config["checkpoint_sha256"] == calibrated_config["checkpoint_sha256"] == training["best_checkpoint_sha256"], model
        fixed_predictions = read_json(fixed_dir / "predictions.json")
        predictions = read_json(calibrated_dir / "predictions.json")
        assert fixed_predictions == predictions and digest(fixed_dir / "predictions.json") == digest(calibrated_dir / "predictions.json"), model
        assert len(predictions) == 63 and len({p["image_id"] for p in predictions}) == 63, model
        split_ids = calibrated_config["inner_split"]
        assert len(split_ids["train_ids"]) == 45 and len(split_ids["val_ids"]) == 18, model
        assert not set(split_ids["train_ids"]) & set(split_ids["val_ids"]), model
        if inputs:
            assert split_ids == inputs["A"]["config"]["inner_split"], model
        selected_metrics = {}
        for partition, count in (("inner_train", 45), ("inner_validation", 18), ("all_development", 63)):
            fixed = read_json(fixed_dir / partition / "metrics.json")
            calibrated = read_json(calibrated_dir / partition / "metrics.json")
            assert fixed["overall"]["images"] == calibrated["overall"]["images"] == count, (model, partition)
            assert len(calibrated["per_image"]) == count, (model, partition)
            assert fixed["by_class"] == calibrated["by_class"], (model, partition)
            for left, right in zip(fixed["by_stratum"] + [fixed["overall"]], calibrated["by_stratum"] + [calibrated["overall"]]):
                assert left["stratum"] == right["stratum"], (model, partition)
                assert left["map50"] == right["map50"] and left["map50_95"] == right["map50_95"], (model, partition)
                if partition == "inner_validation":
                    comparison.append({"model": model, **right,
                                       "confidence_threshold": calibrated_config["config"]["metrics"]["confidence_threshold"],
                                       "fixed_confidence_threshold": fixed_config["config"]["metrics"]["confidence_threshold"],
                                       **{f"fixed_{key}": left[key] for key in ("tp", "fp", "fn", "precision", "recall", "f1", "fp_on_negative_images")}})
            selected_metrics[partition] = calibrated
        validation = selected_metrics["inner_validation"]
        assert (validation["overall"]["gt_count"], validation["overall"]["positive_images"],
                validation["overall"]["negative_images"]) == (16, 10, 8), model
        assert all(row["images"] == 6 for row in validation["by_stratum"]), model
        for row in validation["by_class"]:
            if not row["gt_count"]:
                assert row["map50"] is None and row["map50_95"] is None, (model, row)
            class_rows.append({"model": model, **row})
        history_name = "training_history.csv" if model == "C" else "common_validation.csv"
        history = read_csv(training_dir / history_name)
        best = min(history, key=lambda row: (-float(row["val_map50"]), int(row["epoch"])))
        assert int(best["epoch"]) == training["best_epoch"], model
        assert isclose(float(best["val_map50"]), training["best_map50"], abs_tol=1e-12), model
        assert isclose(validation["overall"]["map50"], training["best_map50"], abs_tol=1e-12), model
        configured_epochs = training["epochs"] if model == "C" else training["train_kwargs"]["epochs"]
        assert len(history) == configured_epochs, model
        curves[model] = history
        fixed_overall = next(r for r in comparison if r["model"] == model and r["stratum"] == "ALL")
        summaries.append({"model": model, "architecture": training["architecture"],
                          "preprocess": training.get("preprocess", "raw"),
                          "configured_epochs": configured_epochs, "best_epoch": training["best_epoch"],
                          "train_images": 45, "validation_images": 18,
                          "confidence_threshold": calibrated_config["config"]["metrics"]["confidence_threshold"],
                          **{key: validation["overall"][key] for key in ("map50", "map50_95", "tp", "fp", "fn", "precision", "recall", "f1", "fp_on_negative_images")},
                          **{f"fixed_{key}": fixed_overall[f"fixed_{key}"] for key in ("tp", "fp", "fn", "f1")},
                          "all_development_map50_includes_train": selected_metrics["all_development"]["overall"]["map50"],
                          "checkpoint_sha256": training["best_checkpoint_sha256"],
                          "predictions_sha256": digest(calibrated_dir / "predictions.json")})
        inputs[model] = {"config": calibrated_config, "predictions": predictions,
                         "metrics": validation, "directory": calibrated_dir}

    samples = {sample.image_id: sample for sample in load_samples(data_root, "Development")}
    assert len(samples) == 63 and sum(len(s.boxes) for s in samples.values()) == 76
    prepared = read_json(PROJECT / "derived" / "detection" / "development_v1" / "manifest.json")
    for record in prepared["samples"]:
        sample = samples[record["image_id"]]
        assert [list(box) for box in sample.boxes] == record["boxes"]
        assert [CLASSES.index(label) for label in sample.labels] == record["class_ids"]
        assert digest(remember(sample.image_path)) == record["image_sha256"]
        assert digest(remember(sample.annotation_path)) == record["annotation_sha256"]
    predictions = {p["image_id"]: p for p in inputs["A"]["predictions"]}
    a_threshold = inputs["A"]["config"]["config"]["metrics"]["confidence_threshold"]
    per_image = {row["image_id"]: row for row in inputs["A"]["metrics"]["per_image"]}
    case_rows = []
    for image_id in CASES:
        assert image_id in inputs["A"]["config"]["inner_split"]["val_ids"]
        sample, prediction = samples[image_id], predictions[image_id]
        remember(sample.image_path)
        remember(sample.annotation_path)
        calibrated_matches = matching_gt(sample, prediction, a_threshold)
        fixed_matches = matching_gt(sample, prediction, 0.25)
        assert len(calibrated_matches) == per_image[image_id]["tp"]
        for gt_index, (truth, label) in enumerate(zip(sample.boxes, sample.labels)):
            correct = [(box_iou(box, truth), score) for box, class_id, score in zip(prediction["boxes"], prediction["class_ids"], prediction["scores"])
                       if class_id == CLASSES.index(label)]
            best_iou, best_score = max(correct, default=(0.0, 0.0))
            eligible = [(iou, score) for iou, score in correct if score >= a_threshold]
            visible = [(box_iou(box, truth), score, CLASSES[class_id]) for box, class_id, score in zip(prediction["boxes"], prediction["class_ids"], prediction["scores"])
                       if score >= a_threshold]
            best_any = max(visible, default=(0.0, 0.0, ""))
            case_rows.append({"image_id": image_id, "stratum": sample.stratum,
                              "gt_index": gt_index, "gt_label": label, "gt_box": json.dumps(truth),
                              "best_correct_class_iou_all_scores": best_iou,
                              "score_of_best_correct_class_iou": best_score,
                              "max_correct_class_score": max((score for _, score in correct), default=0.0),
                              "best_correct_class_iou_above_confidence": max((iou for iou, _ in eligible), default=0.0),
                              "best_any_class_iou_above_confidence": best_any[0],
                              "best_any_class_label_above_confidence": best_any[2],
                              "best_any_class_score_above_confidence": best_any[1],
                              "matched_at_confidence_025": gt_index in fixed_matches,
                              "matched_at_selected_confidence": gt_index in calibrated_matches})

    output.mkdir(parents=True, exist_ok=False)
    write_csv(output / "validation_comparison.csv", comparison)
    write_csv(output / "model_summary.csv", summaries)
    write_csv(output / "validation_by_class.csv", class_rows)
    write_csv(output / "case_diagnostics.csv", case_rows)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    figure, axis = plt.subplots(figsize=(10, 5), layout="constrained")
    x = np.arange(len(TIERS))
    for index, model in enumerate(("A", "B", "C")):
        selected = {row["stratum"]: row for row in comparison if row["model"] == model}
        values = [selected[tier]["map50"] for tier in TIERS]
        axis.bar(x + (index - 1) * 0.24, values, 0.24, label=model)
    axis.set_xticks(x, ["Low (6)", "Medium (6)", "High (6)", "ALL (18)"])
    axis.set(ylabel="COCO AP50 (0-1)", ylim=(0, 1), title="Inner-validation tuning results; not official E1")
    axis.legend(title="Baseline")
    axis.grid(axis="y", alpha=0.2)
    figure.savefig(output / "validation_ap50.png", dpi=200)
    plt.close(figure)
    figure, axis = plt.subplots(figsize=(10, 5), layout="constrained")
    for model, history in curves.items():
        epochs, scores = [int(r["epoch"]) for r in history], [float(r["val_map50"]) for r in history]
        line, = axis.plot(epochs, scores, marker=".", label=f"{model}: {len(history)} epochs")
        best = next(row for row in summaries if row["model"] == model)
        axis.scatter([best["best_epoch"]], [best["map50"]], s=90, facecolors="none", edgecolors=line.get_color())
    axis.set(xlabel="Epoch", ylabel="Common held-out AP50 (0-1)", ylim=(0, 1),
             title="Checkpoint selection on the same 18 validation images")
    axis.legend()
    axis.xaxis.set_major_locator(MaxNLocator(integer=True))
    axis.grid(alpha=0.2)
    figure.savefig(output / "training_curves.png", dpi=200)
    plt.close(figure)

    lines = ["# Kết quả baseline detector — Development, chưa phải E1 chính thức", "",
             "Đây là số liệu thực từ A/B/C đã huấn luyện trên 45 ảnh và chọn checkpoint trên 18 ảnh validation nội bộ của Development. "
             "Cùng 18 ảnh còn được dùng chọn confidence P/R/F1, nên đây là kết quả phục vụ phát triển, không phải ước lượng kiểm thử độc lập. "
             "Không chạy Evaluation hoặc P trong bộ báo cáo này.", "",
             "## Protocol và nguồn", "",
             "A: YOLOv8-n ảnh gốc; B: YOLOv8-n với CLAHE LAB/L (clip=2, ô 8×8) ở cả train và inference; C: Faster R-CNN ResNet-50-FPN ảnh gốc. "
             "Ba lớp D00/D10/D20; cùng COCO bbox evaluator, IoU 0,50:0,95 bước 0,05, 101 mức recall; lớp không GT được ghi N/A. "
             "AP dùng mọi dự đoán đã xuất (score floor 0,001); P/R/F1 dùng IoU≥0,5 và confidence được ghi ở bảng. "
             "Các lần fixed/calibrated giữ nguyên hash checkpoint, hash dự đoán và AP; chỉ ngưỡng tính P/R/F1 thay đổi.", "",
             "| Mô hình | Epoch tốt nhất/ngân sách | AP50 | AP50–95 | Confidence | TP/FP/FN | P | R | F1 | F1 conf=0,25 | FP ảnh âm |",
             "|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|"]
    for row in summaries:
        lines.append(f"| {row['model']} | {row['best_epoch']}/{row['configured_epochs']} | {row['map50']:.6f} | {row['map50_95']:.6f} | "
                     f"{row['confidence_threshold']:.2f} | {row['tp']}/{row['fp']}/{row['fn']} | {row['precision']:.6f} | {row['recall']:.6f} | "
                     f"{row['f1']:.6f} | {row['fixed_f1']:.6f} | {row['fp_on_negative_images']} |")
    lines += ["", "Mẫu số validation: 18 ảnh, 10 ảnh có nhãn mục tiêu, 8 ảnh âm, 16 box; mỗi tầng 6 ảnh. "
              "Không lấy trung bình AP từng ảnh/tầng làm AP tổng. Các kết quả 63 ảnh nằm trong thư mục all_development bao gồm 45 ảnh train; không dùng làm độ tổng quát hóa.",
              "", "![AP50 theo tầng](validation_ap50.png)", "", "![Đường chọn checkpoint](training_curves.png)", "",
              "## Theo tầng và lớp", "",
              "| Tầng | N | GT | D00/D10/D20 | AP50 A | AP50 B | AP50 C |", "|---|---:|---:|---|---:|---:|---:|"]
    for tier in TIERS:
        rows = {row["model"]: row for row in comparison if row["stratum"] == tier}
        counts = [next(r["gt_count"] for r in class_rows if r["model"] == "A" and r["stratum"] == tier and r["label"] == label) for label in CLASSES]
        lines.append(f"| {tier} | {rows['A']['images']} | {rows['A']['gt_count']} | {'/'.join(map(str, counts))} | "
                     f"{rows['A']['map50']:.6f} | {rows['B']['map50']:.6f} | {rows['C']['map50']:.6f} |")
    lines += ["", "Tầng thấp chỉ có D10 trong validation, tầng cao không có D10; vì thế AP từng tầng có thành phần lớp khác nhau. "
              "Không diễn giải khác biệt AP là riêng tác động của tương phản. Xem validation_by_class.csv: ô trống nghĩa là N/A do không có GT, không phải AP=0.",
              "", "## Ba ca thất bại A trên validation nội bộ", "",
              "Chọn một ca mỗi tầng để chẩn đoán, không phải ca E1 Evaluation. GT được đọc từ XML gốc bằng loader Development. "
              "case_diagnostics.csv ghi best IoU đúng lớp trên mọi score, sau confidence, cùng trạng thái ghép ở 0,25 và ngưỡng A đã chọn."]
    descriptions = {"Japan_000070": "Hai D10 mảnh gần vạch sơn; cả hai bị bỏ sót ở ngưỡng A đã chọn. Cần phân biệt score thấp, hình học box và kết cấu/vạch sơn với C.",
                    "Japan_000091": "Một D00 ngắn/nhỏ theo góc nhìn, bị bỏ sót. Kích thước và khoảng cách là yếu tố nhiễu cần nêu, không quy mọi lỗi cho tương phản.",
                    "Japan_001180": "GT D20 rộng nhưng dự đoán hiển thị là D00 nhỏ hơn. Có vấn đề lớp/định vị; không giả định sửa nhãn lớp là đủ ghép đúng khi IoU vẫn thấp."}
    for image_id in CASES:
        sample = samples[image_id]
        row = per_image[image_id]
        overlay = inputs["A"]["directory"] / "overlays" / f"{image_id}.png"
        original = inputs["A"]["directory"] / "cases" / f"{image_id}_original.png"
        assert overlay.is_file() and original.is_file()
        lines += ["", f"### {image_id} — {sample.stratum}", "",
                  f"GT={row['gt_count']}, TP/FP/FN={row['tp']}/{row['fp']}/{row['fn']}. {descriptions[image_id]}", "",
                  f"[Ảnh gốc](<{link(original)}>), [box nhãn và dự đoán](<{link(overlay)}>), [XML gốc](<{link(sample.annotation_path)}>).", ""]
        for case in [r for r in case_rows if r["image_id"] == image_id]:
            lines.append(f"- GT {case['gt_index']} ({case['gt_label']}): best IoU đúng lớp mọi score={case['best_correct_class_iou_all_scores']:.6f} "
                         f"(score={case['score_of_best_correct_class_iou']:.6f}); sau confidence={case['best_correct_class_iou_above_confidence']:.6f}; "
                         f"ghép ở 0,25/{a_threshold:.2f}={case['matched_at_confidence_025']}/{case['matched_at_selected_confidence']}.")
    lines += ["", "## Nhận xét và giới hạn", "",
              "A là mốc E1 chính được dùng để phát triển pipeline. A có AP50 cao nhất trong ba cấu hình đã đo, nhưng C có AP50–95 cao hơn A; không gọi A thắng mọi tiêu chí. "
              "B thấp hơn A ở cấu hình CLAHE đã thử; đây không chứng minh CLAHE nói chung vô ích. Chưa khảo sát đầy đủ tham số CLAHE và chưa triển khai P/Coordinate Attention.", "",
              "A/B cùng 20 epoch, cùng khởi tạo và ngân sách tương ứng; C chạy 8 epoch, kiến trúc/optimizer khác và backbone được đóng băng. "
              "Đây là so sánh các cấu hình khả thi trên CPU, không phải thí nghiệm công bằng để kết luận kiến trúc nào tối ưu. "
              "Checkpoint và confidence đều chọn trên validation nhỏ; chỉ một seed, mất cân bằng lớp và ảnh âm, góc nhìn/nền/vạch sơn còn nhiễu. "
              "Các ảnh lỗi và bảng cho biết pipeline chưa giải quyết được mọi trường hợp, chưa chứng minh nhân quả riêng của C.", "",
              "Các phần còn thiếu để nghiệm thu TV2: tích hợp P do Khôi bàn giao, thống nhất protocol cuối với Tiến/Đạt, quyền chạy Evaluation của An, E1 chính thức và diễn tập. "
              "Không coi báo cáo này là E1 hoặc toàn bộ TV2 đã hoàn thành.", "", "## Tái lập báo cáo", "", "```powershell",
              "& '.\\.venv\\Scripts\\python.exe' TV2\\build_detector_report.py --output results\\detector_summary\\report_recheck_01", "```", "",
              "Lệnh chỉ đọc artifact Development đã lưu, kiểm tra hash/chọn checkpoint và tạo CSV/PNG/Markdown trong output mới; không nạp model, train hoặc đọc Evaluation. "
              "Để tái lập dự đoán/huấn luyện, dùng lệnh detector đã ghi trong tài liệu TV2 và các run_config/training_config tương ứng."]
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    after = {path: digest(path) for path in tracked}
    assert after == tracked, "A source artifact changed during report generation"
    (output / "manifest.json").write_text(json.dumps({"input_hashes": {str(path.relative_to(PROJECT)): value for path, value in tracked.items()},
                                                    "inputs_unchanged": after == tracked,
                                                    "report_script_sha256": digest(Path(__file__)),
                                                    "scope": "Development artifact report only; no Evaluation/model inference"}, indent=2), encoding="utf-8")
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, default=PROJECT / "Du_lieu_thu_nghiem")
    args = parser.parse_args()
    try:
        summaries = build_report(args.output, args.data_root)
    except (OSError, ValueError, AssertionError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(json.dumps(summaries, ensure_ascii=False, indent=2))
    print(f"Output: {args.output.resolve()}")


if __name__ == "__main__":
    main()
