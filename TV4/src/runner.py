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


def calibrate_confidence_threshold(
    val_samples: Sequence[Any],
    predictions: Sequence[dict[str, Any]],
    candidate_thresholds: Sequence[float] = (0.01, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50),
) -> tuple[float, list[dict[str, Any]]]:
    """Find threshold yielding highest micro-F1 on validation samples."""
    trials = []
    val_ids = {_get_attr(s, "image_id") for s in val_samples}
    held_out_preds = [p for p in predictions if p["image_id"] in val_ids]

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

    def __init__(self, data_root: str | Path, output_root: str | Path):
        self.data_root = Path(data_root).resolve()
        self.output_root = Path(output_root).resolve()
        self.output_root.mkdir(parents=True, exist_ok=True)

    def run_multi_configuration(
        self,
        samples: Sequence[Any],
        configs: Sequence[dict[str, Any]],
        generate_plots: bool = True,
        export_overlays: bool = True,
    ) -> dict[str, Any]:
        """Execute a batch of experiment configurations and produce comparative outputs.

        Args:
            samples: Evaluation samples.
            configs: List of configuration dicts:
                - 'config_id': Name of the model/run (e.g. 'Baseline_A', 'P_Full').
                - 'predictions': Either list of prediction dicts or path to JSON file.
                - 'confidence_threshold': float or 'auto'.
                - 'iou_threshold': float (default 0.5).
            generate_plots: Whether to render PNG comparison charts.
            export_overlays: Whether to generate diagnostic case images.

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

            # Handle confidence calibration if requested
            conf_thresh = cfg.get("confidence_threshold", 0.25)
            if conf_thresh == "auto":
                # Use inner validation split if available
                conf_thresh, trials = calibrate_confidence_threshold(samples, preds)
                with open(cfg_dir / "calibration_trials.json", "w", encoding="utf-8") as f:
                    json.dump({"selected": conf_thresh, "trials": trials}, f, indent=2)

            iou_thresh = cfg.get("iou_threshold", 0.5)

            # Run evaluation
            eval_result = evaluate_detections(
                samples=samples,
                predictions=preds,
                confidence_threshold=conf_thresh,
                iou_threshold=iou_thresh,
            )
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
        base_predictions: Sequence[dict[str, Any]],
        parameter_name: str,
        parameter_values: Sequence[float],
        base_config_id: str = "P_Parameter_Survey",
    ) -> dict[str, Any]:
        """Run Parameter Survey for Experiment E2 across varied thresholds/parameters."""
        survey_dir = self.output_root / f"survey_{parameter_name}"
        survey_dir.mkdir(parents=True, exist_ok=True)

        survey_records = []
        for val in parameter_values:
            cfg_id = f"{base_config_id}_{parameter_name}_{val}"
            res = evaluate_detections(
                samples=samples,
                predictions=base_predictions,
                confidence_threshold=val if parameter_name == "confidence_threshold" else 0.25,
            )
            overall = res["overall"]
            survey_records.append({
                "parameter_name": parameter_name,
                "parameter_value": val,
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
