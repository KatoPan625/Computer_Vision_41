"""Execution and Analysis Script for Experiment E2 (Parameter Survey on Development).

Evaluates the 6 inference ablation configurations from TV3/deliverables/e2_development_20261114/:
- clip_limit = 1.0, 2.0, 4.0
- Coordinate Attention (CA) = ON, OFF
Tested on the 18 inner-validation Development images under the locked 0.30 cutoff.
Generates:
1. Comprehensive CSV comparisons (overall, by stratum, by class, per image).
2. Stratified visualization bar charts (mAP50, F1).
3. Intermediate preprocessing images (Raw vs CLAHE clip 1, 2, 4) on low-contrast cases.
4. Diagnostic detection overlay cases.
5. Analytical report with mechanism commentary.
"""

import json
from pathlib import Path
import sys

import cv2
import matplotlib.pyplot as plt
import numpy as np

# Add repository root to path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from TV4.src.metrics import evaluate_detections
from TV4.src.runner import (
    UnifiedRunner,
    load_dataset_samples,
    load_official_inner_val_ids,
)
from TV4.src.visualizer import read_image_safe, write_image_safe
from TV3.src.proposed_method.preprocessing import PConfig, preprocess


def generate_intermediate_clahe_images(val_samples, output_dir: Path):
    """Generate side-by-side intermediate images comparing Raw and CLAHE at clip=1, 2, 4."""
    img_dir = output_dir / "intermediate_images"
    img_dir.mkdir(parents=True, exist_ok=True)

    # Pick 3 representative images: low, medium, and high contrast
    target_ids = ["Japan_000070", "Japan_000091", "Japan_001180"]
    selected_samples = [s for s in val_samples if getattr(s, "image_id", None) in target_ids]

    clip_values = [1.0, 2.0, 4.0]
    comparison_paths = []

    for s in selected_samples:
        img_id = s.image_id
        img_path = s.image_path
        stratum = s.stratum
        bgr = read_image_safe(img_path)
        if bgr is None:
            continue

        processed_images = {"Raw": bgr.copy()}
        for clip in clip_values:
            cfg = PConfig(clip_limit=clip, enable_clahe=True, enable_ca=True)
            p_img = preprocess(bgr, cfg)
            processed_images[f"CLAHE_clip_{clip}"] = p_img

            # Save individual processed image
            single_out = img_dir / f"{img_id}_clahe_clip{int(clip)}.jpg"
            write_image_safe(single_out, p_img)

        # Build 1x4 comparison figure (saved as lightweight JPG < 1 MB)
        fig, axes = plt.subplots(1, 4, figsize=(16, 4), dpi=100)
        titles = [
            f"Ảnh Gốc (Raw)\n{img_id} [{stratum}]",
            "CLAHE (clip_limit=1.0)\nTăng nhẹ độ tương phản",
            "CLAHE (clip_limit=2.0)\nCấu hình P đã khóa",
            "CLAHE (clip_limit=4.0)\nTăng mạnh (Dễ khuếch đại nhiễu)",
        ]
        keys = ["Raw", "CLAHE_clip_1.0", "CLAHE_clip_2.0", "CLAHE_clip_4.0"]

        for ax, title, key in zip(axes, titles, keys):
            rgb = cv2.cvtColor(processed_images[key], cv2.COLOR_BGR2RGB)
            ax.imshow(rgb)
            ax.set_title(title, fontsize=10, fontweight="bold", pad=6)
            ax.axis("off")

        plt.tight_layout()
        comp_fig_path = img_dir / f"{img_id}_clahe_sweep_comparison.jpg"
        fig.savefig(comp_fig_path, bbox_inches="tight", dpi=100, pil_kwargs={"quality": 85})
        plt.close(fig)
        comparison_paths.append(comp_fig_path)

    print(f"Generated {len(comparison_paths)} intermediate CLAHE comparison figures in {img_dir}")
    return comparison_paths


def run_e2_experiment():
    output_root = ROOT / "TV4" / "results" / "e2_survey"
    output_root.mkdir(parents=True, exist_ok=True)

    # 1. Load 18 official inner-validation samples
    val_ids = load_official_inner_val_ids()
    all_samples = load_dataset_samples(ROOT / "Du_lieu_thu_nghiem", split="Development")
    val_samples = [s for s in all_samples if getattr(s, "image_id", None) in val_ids]
    if len(val_samples) != 18:
        raise ValueError(f"Expected 18 validation samples, got {len(val_samples)}")
    print(f"Loaded {len(val_samples)} validation samples across 3 strata.")

    # 2. Setup 6 E2 configurations from TV3 deliverables
    e2_input_dir = ROOT / "TV3" / "deliverables" / "e2_development_20261114"
    config_specs = [
        ("E2_clip1_ca_off", e2_input_dir / "clip1_ca_off.json"),
        ("E2_clip1_ca_on", e2_input_dir / "clip1_ca_on.json"),
        ("E2_clip2_ca_off", e2_input_dir / "clip2_ca_off.json"),
        ("E2_clip2_ca_on", e2_input_dir / "clip2_ca_on.json"),  # Candidate
        ("E2_clip4_ca_off", e2_input_dir / "clip4_ca_off.json"),
        ("E2_clip4_ca_on", e2_input_dir / "clip4_ca_on.json"),
    ]

    configs = []
    for cfg_id, pred_path in config_specs:
        if not pred_path.is_file():
            raise FileNotFoundError(f"Missing E2 deliverable: {pred_path}")
        configs.append({
            "config_id": cfg_id,
            "predictions": pred_path,
            "confidence_threshold": 0.30,  # Fixed locked cutoff
            "iou_threshold": 0.5,
        })

    # 3. Run multi-configuration batch via UnifiedRunner
    runner = UnifiedRunner(data_root=ROOT / "Du_lieu_thu_nghiem", output_root=output_root)
    results = runner.run_multi_configuration(
        samples=val_samples,
        configs=configs,
        generate_plots=True,
        export_overlays=True,
    )
    print(f"Batch evaluation complete! Summary saved to {results['comparison_summary']}")

    # 4. Run parameter survey via run_parameter_survey_e2 for clip_limit with CA ON
    clip_preds_ca_on = {
        1.0: e2_input_dir / "clip1_ca_on.json",
        2.0: e2_input_dir / "clip2_ca_on.json",
        4.0: e2_input_dir / "clip4_ca_on.json",
    }
    survey_res_ca_on = runner.run_parameter_survey_e2(
        samples=val_samples,
        parameter_name="clip_limit_ca_on",
        parameter_values=[1.0, 2.0, 4.0],
        predictions_by_value=clip_preds_ca_on,
        confidence_threshold=0.30,
        base_config_id="E2_Survey_CA_ON",
    )
    print(f"Parameter survey for clip_limit (CA ON) complete: {survey_res_ca_on['survey_csv']}")

    # 5. Run parameter survey for clip_limit with CA OFF
    clip_preds_ca_off = {
        1.0: e2_input_dir / "clip1_ca_off.json",
        2.0: e2_input_dir / "clip2_ca_off.json",
        4.0: e2_input_dir / "clip4_ca_off.json",
    }
    survey_res_ca_off = runner.run_parameter_survey_e2(
        samples=val_samples,
        parameter_name="clip_limit_ca_off",
        parameter_values=[1.0, 2.0, 4.0],
        predictions_by_value=clip_preds_ca_off,
        confidence_threshold=0.30,
        base_config_id="E2_Survey_CA_OFF",
    )
    print(f"Parameter survey for clip_limit (CA OFF) complete: {survey_res_ca_off['survey_csv']}")

    # 6. Generate intermediate CLAHE images
    generate_intermediate_clahe_images(val_samples, output_root)

    return results


if __name__ == "__main__":
    run_e2_experiment()
