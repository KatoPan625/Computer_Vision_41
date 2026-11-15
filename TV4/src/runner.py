"""Unified Multi-Configuration Runner and Experiment Benchmark Suite.

Supports:
1. Batch execution across multiple model configurations (A/B/C/P/Ablations).
2. Parameter survey evaluation for Experiment E2.
3. Automatic confidence calibration on inner-validation subsets.
4. Comprehensive multi-config comparison tables (CSV) and figures (PNG) for team reuse (TV1/TV5).
"""

import argparse
from collections.abc import Sequence
import csv
import json
from pathlib import Path
import sys
from typing import Any

from .evaluator import TV4Evaluator
from .matcher import CLASSES
from .metrics import evaluate_detections, export_evaluation_csvs
from .visualizer import export_case_visualizations, plot_stratified_comparison


def load_dataset_samples(data_root: str | Path, split: str = "Development") -> list[Any]:
    """Load dataset samples from data directory without modifying source files."""
    root = Path(data_root).resolve()
    # Try importing TV2 loader if available
    try:
        from TV2.src.dataset import load_samples
        return load_samples(root, split=split, classes=CLASSES)
    except Exception:
        pass

    # Fallback native loader
    from dataclasses import dataclass
    import xml.etree.ElementTree as ET

    @dataclass(frozen=True)
    class FallbackSample:
        image_id: str
        stratum: str
        image_path: Path
        annotation_path: Path
        width: int
        height: int
        boxes: tuple[tuple[float, float, float, float], ...]
        labels: tuple[str, ...]

    split_dir = root / "Chia_tap_du_lieu" / split
    tiers = ("Tuong_phan_thap", "Tuong_phan_trung_binh", "Tuong_phan_cao")
    samples = []

    for tier in tiers:
        img_dir = split_dir / tier
        xml_dir = split_dir / "XML_tuong_ung" / tier
        if not img_dir.is_dir():
            continue
        for img_p in sorted(img_dir.glob("*.jpg")):
            xml_p = xml_dir / f"{img_p.stem}.xml"
            if not xml_p.is_file():
                continue
            tree = ET.parse(xml_p)
            r = tree.getroot()
            w = int(r.findtext("size/width", "600"))
            h = int(r.findtext("size/height", "600"))
            boxes = []
            labels = []
            for obj in r.findall("object"):
                lbl = obj.findtext("name", "").strip()
                if lbl in CLASSES:
                    bnd = obj.find("bndbox")
                    xmin = float(bnd.findtext("xmin"))
                    ymin = float(bnd.findtext("ymin"))
                    xmax = float(bnd.findtext("xmax"))
                    ymax = float(bnd.findtext("ymax"))
                    # VOC 1-based inclusive -> 0-based half-open
                    boxes.append((max(0.0, xmin - 1.0), max(0.0, ymin - 1.0), xmax, ymax))
                    labels.append(lbl)
            samples.append(FallbackSample(
                image_id=img_p.stem,
                stratum=tier,
                image_path=img_p,
                annotation_path=xml_p,
                width=w,
                height=h,
                boxes=tuple(boxes),
                labels=tuple(labels),
            ))
    return samples


def _get_attr(s: Any, attr: str, default: Any = None) -> Any:
    if hasattr(s, attr):
        return getattr(s, attr)
    if isinstance(s, dict):
        return s.get(attr, default)
    return default


def load_official_inner_val_ids(split_json_path: str | Path | None = None) -> set[str]:
    """Load and verify the 18 official inner-validation IDs from TV2 split.json."""
    if split_json_path is not None:
        p = Path(split_json_path).resolve()
    else:
        candidates = [
            Path("TV2/reports/tv2_development/split.json").resolve(),
            Path(__file__).resolve().parents[2] / "TV2/reports/tv2_development/split.json",
        ]
        p = next((c for c in candidates if c.is_file()), candidates[0])

    if not p.is_file():
        raise FileNotFoundError(f"split.json không tìm thấy tại: {p}")

    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    val_ids = set(data.get("val_ids", []))
    if len(val_ids) != 18:
        raise ValueError(f"Kỳ vọng đúng 18 validation IDs trong {p}, nhưng nhận được {len(val_ids)}")
    return val_ids


def calibrate_confidence_threshold(
    samples: Sequence[Any],
    predictions: Sequence[dict[str, Any]],
    candidate_thresholds: Sequence[float] = (0.005, 0.01, 0.025, 0.05, 0.075, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50),
    validation_ids: Sequence[str] | set[str] | None = None,
    split_json_path: str | Path | None = None,
) -> tuple[float, list[dict[str, Any]]]:
    """Find threshold yielding highest micro-F1 on the 18 inner-validation samples.

    Raises:
        ValueError: If validation_ids is not provided, does not have exactly 18 IDs,
            does not match the 18 official inner-validation IDs from split.json,
            or if provided samples do not contain all 18 validation samples.
    """
    if validation_ids is None:
        raise ValueError(
            "Chế độ 'auto' bắt buộc phải truyền riêng 18 ID inner-validation "
            "(đọc từ TV2/reports/tv2_development/split.json) và kiểm tra đúng split trước khi chọn. "
            "Không truyền thì không thể thực hiện hiệu chuẩn."
        )

    expected_val_ids = load_official_inner_val_ids(split_json_path)
    provided_ids = set(validation_ids)

    if len(provided_ids) != 18 or provided_ids != expected_val_ids:
        raise ValueError(
            f"validation_ids không khớp với 18 ID inner-validation chính thức của TV2/reports/tv2_development/split.json. "
            f"Kỳ vọng 18 ID hợp lệ, nhưng nhận được {len(provided_ids)} ID."
        )

    val_samples = [s for s in samples if _get_attr(s, "image_id") in expected_val_ids]
    if len(val_samples) != 18:
        raise ValueError(
            f"Tập samples truyền vào chỉ tìm thấy {len(val_samples)} mẫu khớp với 18 ID inner-validation. "
            f"Bắt buộc tập samples phải chứa đầy đủ 18 mẫu inner-validation thuộc tập Development."
        )

    held_out_preds = [p for p in predictions if p.get("image_id") in expected_val_ids]
    if not held_out_preds:
        raise ValueError("Không tìm thấy dự đoán nào cho 18 ảnh inner-validation.")

    trials = []
    for thresh in candidate_thresholds:
        res = evaluate_detections(val_samples, held_out_preds, confidence_threshold=thresh)
        overall = res["overall"]
        trials.append({
            "confidence_threshold": thresh,
            "tp": overall["tp"],
            "fp": overall["fp"],
            "fn": overall["fn"],
            "precision": overall["precision"],
            "recall": overall["recall"],
            "f1": overall["f1"],
        })

    # Pick highest F1, tie-break with higher confidence
    best = max(trials, key=lambda t: (t["f1"], t["confidence_threshold"]))
    return best["confidence_threshold"], trials


class UnifiedRunner:
    """Multi-configuration benchmark runner for Detection Experiments."""

    def __init__(
        self,
        data_root: str | Path,
        output_root: str | Path,
        validation_ids: Sequence[str] | set[str] | None = None,
        split_json_path: str | Path | None = None,
    ):
        self.data_root = Path(data_root).resolve()
        self.output_root = Path(output_root).resolve()
        self.output_root.mkdir(parents=True, exist_ok=True)
        self.validation_ids = validation_ids
        self.split_json_path = split_json_path

    def run_multi_configuration(
        self,
        samples: Sequence[Any],
        configs: Sequence[dict[str, Any]],
        generate_plots: bool = True,
        export_overlays: bool = True,
        validation_ids: Sequence[str] | set[str] | None = None,
        split_json_path: str | Path | None = None,
    ) -> dict[str, Any]:
        """Execute a batch of experiment configurations and produce comparative outputs.

        Args:
            samples: Evaluation samples.
            configs: List of configuration dicts:
                - 'config_id': Name of the model/run (e.g. 'Baseline_A', 'P_Full').
                - 'predictions': Either list of prediction dicts or path to JSON file.
                - 'confidence_threshold': float (fixed) or 'auto' (requires validation_ids).
                - 'iou_threshold': float (default 0.5).
                - 'experiment': Optional experiment tag (e.g. 'E1', 'E2', 'E3', 'E4').
            generate_plots: Whether to render PNG comparison charts.
            export_overlays: Whether to generate diagnostic case images.
            validation_ids: Optional set/sequence of 18 inner-validation IDs for 'auto'.
            split_json_path: Optional path to TV2 split.json.

        Returns:
            Dict containing comparison tables, per-config outputs, and artifact paths.
        """
        all_comparison_rows = []
        all_class_rows = []
        per_config_results = {}

        for cfg in configs:
            cfg_id = cfg["config_id"]
            cfg_dir = self.output_root / cfg_id
            cfg_dir.mkdir(parents=True, exist_ok=True)

            # Load predictions
            raw_preds = cfg["predictions"]
            if isinstance(raw_preds, (str, Path)):
                pred_path = Path(raw_preds)
                with open(pred_path, encoding="utf-8") as f:
                    preds = json.load(f)
            else:
                preds = list(raw_preds)

            if isinstance(preds, dict) and "predictions" in preds:
                preds = preds["predictions"]

            # Cấu hình E1, E3 và E4 chỉ nhận cutoff cố định (P = 0.30)
            exp_tag = str(cfg.get("experiment") or cfg.get("experiment_id") or "").upper()
            is_fixed_experiment = (
                exp_tag in ("E1", "E3", "E4") or
                any(cfg_id.upper().startswith(p) for p in ("E1", "E3", "E4", "E1_", "E3_", "E4_")) or
                cfg_id.upper() in ("E1", "E3", "E4")
            )

            raw_thresh = cfg.get("confidence_threshold")

            if is_fixed_experiment:
                if raw_thresh == "auto":
                    raise ValueError(
                        f"Cấu hình '{cfg_id}' thuộc thí nghiệm {exp_tag or 'E1/E3/E4'} chỉ nhận cutoff cố định (P = 0.30). "
                        "Chế độ 'auto' bị cấm đối với E1, E3 và E4 để bảo đảm so sánh công bằng và tránh data leakage."
                    )
                if raw_thresh is None:
                    # Cutoff mặc định theo mô hình: P = 0.30, A = 0.15, B = 0.05, C = 0.10
                    if any(k in cfg_id for k in ("Baseline_A", "detector_A")):
                        conf_thresh = 0.15
                    elif any(k in cfg_id for k in ("Baseline_B", "detector_B")):
                        conf_thresh = 0.05
                    elif any(k in cfg_id for k in ("Baseline_C", "detector_C")):
                        conf_thresh = 0.10
                    else:
                        conf_thresh = 0.30
                else:
                    conf_thresh = float(raw_thresh)
            else:
                # E2 hoặc các cấu hình tự do
                if raw_thresh == "auto":
                    active_val_ids = cfg.get("validation_ids") or validation_ids or self.validation_ids
                    active_split_path = cfg.get("split_json_path") or split_json_path or self.split_json_path

                    if active_val_ids is None:
                        raise ValueError(
                            f"Cấu hình '{cfg_id}' yêu cầu confidence_threshold='auto' nhưng không truyền riêng 18 ID inner-validation. "
                            "Bắt buộc truyền 'validation_ids' (đọc từ TV2/reports/tv2_development/split.json) và kiểm tra đúng split trước khi chọn."
                        )

                    conf_thresh, trials = calibrate_confidence_threshold(
                        samples=samples,
                        predictions=preds,
                        validation_ids=active_val_ids,
                        split_json_path=active_split_path,
                    )
                    with open(cfg_dir / "calibration_trials.json", "w", encoding="utf-8") as f:
                        json.dump({"selected": conf_thresh, "trials": trials}, f, indent=2)
                elif raw_thresh is None:
                    conf_thresh = 0.30
                else:
                    conf_thresh = float(raw_thresh)

            iou_thresh = cfg.get("iou_threshold", 0.5)

            # Run evaluation
            eval_result = evaluate_detections(
                samples=samples,
                predictions=preds,
                confidence_threshold=conf_thresh,
                iou_threshold=iou_thresh,
            )
            eval_result["confidence_threshold"] = conf_thresh
            eval_result["iou_threshold"] = iou_thresh
            eval_result["overall"]["confidence_threshold"] = conf_thresh
            eval_result["overall"]["iou_threshold"] = iou_thresh
            per_config_results[cfg_id] = eval_result

            # Export individual CSVs
            export_evaluation_csvs(eval_result, cfg_dir)

            # Export case overlays if requested
            if export_overlays:
                cases_dir = cfg_dir / "cases"
                export_case_visualizations(
                    samples=samples,
                    predictions=preds,
                    output_dir=cases_dir,
                    confidence_threshold=conf_thresh,
                )

            # Collect rows for comparison summary
            for s_row in eval_result["by_stratum"] + [eval_result["overall"]]:
                all_comparison_rows.append({
                    "config_id": cfg_id,
                    "confidence_threshold": conf_thresh,
                    "iou_threshold": iou_thresh,
                    "stratum": s_row["stratum"],
                    "images": s_row["images"],
                    "gt_count": s_row["gt_count"],
                    "pred_count": s_row["pred_count"],
                    "tp": s_row["tp"],
                    "fp": s_row["fp"],
                    "fn": s_row["fn"],
                    "precision": s_row["precision"],
                    "recall": s_row["recall"],
                    "f1": s_row["f1"],
                    "fp_on_negative_images": s_row["fp_on_negative_images"],
                    "map50": s_row["map50"],
                    "map50_95": s_row["map50_95"],
                })

            for c_row in eval_result["by_class"]:
                all_class_rows.append({
                    "config_id": cfg_id,
                    **c_row,
                })

        # Save unified comparison tables
        comp_summary_path = self.output_root / "comparison_summary.csv"
        if all_comparison_rows:
            with open(comp_summary_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(all_comparison_rows[0].keys()))
                writer.writeheader()
                writer.writerows(all_comparison_rows)

        comp_class_path = self.output_root / "comparison_by_class.csv"
        if all_class_rows:
            with open(comp_class_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(all_class_rows[0].keys()))
                writer.writeheader()
                writer.writerows(all_class_rows)

        # Generate comparative visualization plots for Đạt and TV5
        figures_dir = self.output_root / "figures"
        figures_dir.mkdir(parents=True, exist_ok=True)
        figure_paths = {}

        if generate_plots and all_comparison_rows:
            fig_map50 = figures_dir / "stratified_map50_comparison.png"
            plot_stratified_comparison(
                comparison_records=all_comparison_rows,
                metric_key="map50",
                metric_label="mAP@0.5",
                title="So sánh mAP@0.5 giữa các cấu hình theo độ tương phản",
                output_path=fig_map50,
            )
            figure_paths["map50_plot"] = fig_map50

            fig_f1 = figures_dir / "stratified_f1_comparison.png"
            plot_stratified_comparison(
                comparison_records=all_comparison_rows,
                metric_key="f1",
                metric_label="F1-Score",
                title="So sánh F1-Score giữa các cấu hình theo độ tương phản",
                output_path=fig_f1,
            )
            figure_paths["f1_plot"] = fig_f1

        return {
            "comparison_summary": comp_summary_path,
            "comparison_by_class": comp_class_path,
            "figures": figure_paths,
            "per_config": per_config_results,
        }

    def run_parameter_survey_e2(
        self,
        samples: Sequence[Any],
        base_predictions: Sequence[dict[str, Any]] | None = None,
        parameter_name: str = "confidence_threshold",
        parameter_values: Sequence[Any] = (),
        base_config_id: str = "P_Parameter_Survey",
        predictions_by_value: dict[Any, Sequence[dict[str, Any]] | str | Path] | None = None,
        confidence_threshold: float = 0.30,
    ) -> dict[str, Any]:
        """Run Parameter Survey for Experiment E2 across varied thresholds/parameters.

        Args:
            samples: Evaluation dataset samples.
            base_predictions: Prediction list used when parameter_name is 'confidence_threshold'.
            parameter_name: Name of parameter being surveyed (e.g. 'confidence_threshold', 'clip_limit', 'reduction').
            parameter_values: List of values to survey (e.g. [1, 2, 4] for clip_limit).
            base_config_id: Base prefix for naming configurations.
            predictions_by_value: Required dict mapping parameter value -> predictions (or path to json)
                when surveying model/preprocessing parameters other than confidence_threshold.
            confidence_threshold: Cutoff score used when surveying non-threshold parameters (default: 0.30).

        Raises:
            ValueError: If parameter_name != 'confidence_threshold' and predictions_by_value is not provided,
                or if any parameter value is missing from predictions_by_value.
        """
        survey_dir = self.output_root / f"survey_{parameter_name}"
        survey_dir.mkdir(parents=True, exist_ok=True)

        is_conf_survey = (parameter_name == "confidence_threshold")

        if not is_conf_survey:
            if not predictions_by_value:
                raise ValueError(
                    f"Khảo sát tham số '{parameter_name}' bắt buộc phải nhận 'predictions_by_value' "
                    "(dict ánh xạ giá trị → predictions đã suy luận lại với giá trị đó). "
                    "Tuyệt đối không được âm thầm dùng base_predictions vì các tham số mô hình/tiền xử lý "
                    "đòi hỏi tập dự đoán độc lập tương ứng với từng cấu hình."
                )

        survey_records = []
        for val in parameter_values:
            cfg_id = f"{base_config_id}_{parameter_name}_{val}"

            if is_conf_survey:
                if base_predictions is not None:
                    preds = base_predictions
                elif predictions_by_value and val in predictions_by_value:
                    preds = predictions_by_value[val]
                else:
                    raise ValueError("Khảo sát confidence_threshold cần base_predictions hoặc predictions_by_value.")
                active_conf = float(val)
            else:
                if val in predictions_by_value:
                    preds = predictions_by_value[val]
                elif str(val) in predictions_by_value:
                    preds = predictions_by_value[str(val)]
                else:
                    raise ValueError(
                        f"Thiếu predictions cho giá trị tham số '{val}' trong predictions_by_value. "
                        f"Các giá trị có sẵn: {list(predictions_by_value.keys())}"
                    )
                active_conf = confidence_threshold

            if isinstance(preds, (str, Path)):
                with open(preds, encoding="utf-8") as f:
                    preds = json.load(f)

            if isinstance(preds, dict) and "predictions" in preds:
                preds = preds["predictions"]

            res = evaluate_detections(
                samples=samples,
                predictions=preds,
                confidence_threshold=active_conf,
            )
            overall = res["overall"]
            survey_records.append({
                "parameter_name": parameter_name,
                "parameter_value": val,
                "confidence_threshold": active_conf,
                "map50": overall["map50"],
                "map50_95": overall["map50_95"],
                "tp": overall["tp"],
                "fp": overall["fp"],
                "fn": overall["fn"],
                "precision": overall["precision"],
                "recall": overall["recall"],
                "f1": overall["f1"],
                "fp_on_negative_images": overall["fp_on_negative_images"],
            })

        # Save survey CSV
        survey_csv = survey_dir / f"survey_{parameter_name}.csv"
        with open(survey_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(survey_records[0].keys()))
            writer.writeheader()
            writer.writerows(survey_records)

        return {
            "survey_csv": survey_csv,
            "survey_records": survey_records,
        }


def main():
    """Command-line interface for TV4 Unified Runner."""
    parser = argparse.ArgumentParser(description="TV4 Unified Experiment Runner and Visualizer")
    parser.add_argument("--data-root", type=Path, default=Path("Du_lieu_thu_nghiem"), help="Path to raw dataset")
    parser.add_argument("--split", type=str, default="Development", help="Dataset split (Development)")
    parser.add_argument("--batch-config", type=Path, required=True, help="Path to JSON batch config file")
    parser.add_argument("--output", type=Path, required=True, help="Output directory for CSVs and plots")
    parser.add_argument("--no-plots", action="store_true", help="Disable plotting")
    parser.add_argument("--no-overlays", action="store_true", help="Disable case overlay images")
    args = parser.parse_args()

    samples = load_dataset_samples(args.data_root, split=args.split)
    with open(args.batch_config, encoding="utf-8") as f:
        configs = json.load(f)

    runner = UnifiedRunner(args.data_root, args.output)
    result = runner.run_multi_configuration(
        samples=samples,
        configs=configs,
        generate_plots=not args.no_plots,
        export_overlays=not args.no_overlays,
    )
    print(f"Benchmarking complete. Comparison summary: {result['comparison_summary']}")


if __name__ == "__main__":
    main()
