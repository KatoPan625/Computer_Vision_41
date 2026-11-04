"""YOLOv8 baseline training with one common COCO AP50 checkpoint selector."""

import csv
from hashlib import sha256
import json
from math import isfinite
import os
from pathlib import Path
import shutil
from time import perf_counter

import numpy as np
import torch
import yaml

from src.image_io import read_image
from src.detector_data import CLASSES, apply_clahe


WORKSPACE = Path(__file__).resolve().parents[2]


def _configure_ultralytics():
    config = WORKSPACE / ".cache" / "ultralytics"
    os.environ["YOLO_CONFIG_DIR"] = str(config)
    os.environ["YOLO_AUTOINSTALL"] = "False"
    os.environ["YOLO_OFFLINE"] = "True"
    config.mkdir(parents=True, exist_ok=True)
    font = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "arial.ttf"
    if font.is_file() and not (config / "Arial.ttf").exists():
        shutil.copyfile(font, config / "Arial.ttf")
    from ultralytics import YOLO, settings
    settings.update({key: False for key in (
        "sync", "clearml", "comet", "dvc", "mlflow", "raytune", "tensorboard", "wandb")})
    return YOLO


def load_yolo(checkpoint: Path):
    """Load local weights; COCO names are allowed here for subsequent fine-tuning."""
    checkpoint = Path(checkpoint).resolve()
    if not checkpoint.is_file():
        raise FileNotFoundError(f"Missing local YOLO weights: {checkpoint}")
    model = _configure_ultralytics()(str(checkpoint), task="detect")
    model._tv2_threads = 4
    model.add_callback("on_predict_start", lambda _: torch.set_num_threads(model._tv2_threads))
    return model


def _positive_integer(value, name, minimum=1):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


def predict_yolo(model, image_bgr: np.ndarray, imgsz: int = 640,
                 preprocess: str = "raw") -> dict:
    if preprocess not in ("raw", "clahe"):
        raise ValueError("preprocess must be raw or clahe")
    _positive_integer(imgsz, "imgsz", 32)
    if (not isinstance(image_bgr, np.ndarray) or image_bgr.dtype != np.uint8
            or image_bgr.ndim != 3 or image_bgr.shape[2] != 3 or not image_bgr.size):
        raise ValueError("Expected a nonempty BGR uint8 image")
    names = model.names
    names = [name for _, name in sorted(names.items())] if isinstance(names, dict) else list(names)
    if names != list(CLASSES):
        raise ValueError("YOLO prediction requires fine-tuned D00/D10/D20 class names")
    source = apply_clahe(image_bgr) if preprocess == "clahe" else image_bgr
    result = model.predict(source, imgsz=imgsz, device="cpu", conf=0.001, iou=0.5,
                           max_det=100, agnostic_nms=False, verbose=False, save=False)[0]
    if result.boxes is None:
        return {"boxes": [], "class_ids": [], "scores": []}
    labels = result.boxes.cls.detach().cpu().tolist()
    if any(not isfinite(value) or int(value) != value or not 0 <= value < len(CLASSES)
           for value in labels):
        raise ValueError("YOLO output class does not match D00/D10/D20")
    return {"boxes": result.boxes.xyxy.detach().cpu().tolist(),
            "class_ids": [int(value) for value in labels],
            "scores": result.boxes.conf.detach().cpu().tolist()}


def _validate_training(data_yaml, val_samples, output, initial_weights, preprocess):
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    if preprocess not in ("raw", "clahe"):
        raise ValueError("preprocess must be raw or clahe")
    for path in (data_yaml, initial_weights):
        if not path.is_file():
            raise FileNotFoundError(path)
        if any(part.lower() == "evaluation" for part in path.parts):
            raise ValueError("Evaluation paths are forbidden in Development training")
    manifest_path = data_yaml.parent.parent / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("split") != "Development":
        raise ValueError("YOLO training requires a derived Development manifest")
    expected = manifest.get("dataset_paths", {}).get(preprocess)
    if expected is None or Path(expected).resolve() != data_yaml:
        raise ValueError("Dataset YAML does not match raw/CLAHE Development manifest")
    ids = [sample.image_id for sample in val_samples]
    if (not ids or len(set(ids)) != len(ids)
            or set(ids) != set(manifest["split_ids"]["val_ids"])):
        raise ValueError("Validation sample IDs must match the frozen Development manifest")
    config = yaml.safe_load(data_yaml.read_text(encoding="utf-8"))
    if config.get("names") != list(CLASSES):
        raise ValueError("Dataset names must be D00/D10/D20 in canonical order")
    dataset_root = Path(config.get("path", data_yaml.parent)).resolve()
    for key in ("train", "val"):
        path = (dataset_root / config[key]).resolve()
        if any(part.lower() == "evaluation" for part in path.parts):
            raise ValueError("Evaluation cannot be a YOLO train/validation path")
    roots = [dataset_root]
    for sample in val_samples:
        path = Path(sample.image_path).resolve()
        if any(part.lower() == "evaluation" for part in path.parts):
            raise ValueError("Evaluation samples cannot select a checkpoint")
        roots.extend(parent.parent for parent in path.parents if parent.name == "Chia_tap_du_lieu")
        roots.append(path.parent)
    if any(output == root or output.is_relative_to(root) for root in roots):
        raise ValueError("Output must be outside source and derived datasets")
    if not any(sample.boxes for sample in val_samples):
        raise ValueError("Validation needs target ground truth for AP50 selection")


def train_yolo(data_yaml: Path, val_samples: list, output_dir: Path,
               initial_weights: Path, preprocess: str = "raw", epochs: int = 20,
               imgsz: int = 640, batch_size: int = 4, seed: int = 42,
               threads: int = 4) -> dict:
    """Train the matching raw/CLAHE pipeline; native best.pt is not the selector."""
    for value, name in ((epochs, "epochs"), (batch_size, "batch_size"), (threads, "threads")):
        _positive_integer(value, name)
    _positive_integer(imgsz, "imgsz", 32)
    _positive_integer(seed, "seed", 0)
    data_yaml, output_dir, initial_weights = map(lambda p: Path(p).resolve(),
                                                 (data_yaml, output_dir, initial_weights))
    val_samples = list(val_samples)
    _validate_training(data_yaml, val_samples, output_dir, initial_weights, preprocess)
    model = load_yolo(initial_weights)
    model._tv2_threads = threads
    torch.set_num_threads(threads)
    train_kwargs = {
        "data": str(data_yaml), "epochs": epochs, "imgsz": imgsz, "batch": batch_size,
        "seed": seed, "device": "cpu", "workers": 0, "deterministic": True,
        "optimizer": "AdamW", "lr0": 0.001, "lrf": 0.1, "freeze": 10,
        "amp": False, "patience": 0, "pretrained": True,
        "project": str(output_dir.parent), "name": output_dir.name, "exist_ok": False,
        "plots": False, "val": True, "cache": False, "save": True,
        "conf": 0.001, "iou": 0.5, "max_det": 100,
        "hsv_h": 0.0, "hsv_s": 0.0, "hsv_v": 0.0, "bgr": 0.0,
        "mosaic": 0.0, "close_mosaic": 0, "mixup": 0.0, "cutmix": 0.0,
        "copy_paste": 0.0, "degrees": 0.0, "translate": 0.0, "scale": 0.0,
        "shear": 0.0, "perspective": 0.0, "flipud": 0.0, "fliplr": 0.0,
    }
    history, best_score, best_epoch = [], -1.0, 0
    best = output_dir / "best_common_map50.pt"
    started = perf_counter()

    def common_validation(trainer):
        nonlocal best_score, best_epoch
        epoch = trainer.epoch + 1
        # final_eval emits this callback again at epochs+1 after optimizer stripping.
        if epoch > epochs or any(row["epoch"] == epoch for row in history):
            return
        if not Path(trainer.last).is_file():
            raise FileNotFoundError(f"Missing per-epoch checkpoint: {trainer.last}")
        inference = load_yolo(trainer.last)
        inference._tv2_threads = threads
        predictions = [{"image_id": sample.image_id,
                        **predict_yolo(inference, read_image(sample.image_path), imgsz, preprocess)}
                       for sample in val_samples]
        from src.detector_metrics import evaluate_detections
        metrics = evaluate_detections(val_samples, predictions)["overall"]
        score = metrics["map50"]
        if score is None or not isfinite(score):
            raise ValueError("Validation AP50 must be defined for checkpoint selection")
        if score > best_score:
            best_score, best_epoch = float(score), epoch
            shutil.copyfile(trainer.last, best)
        row = {"epoch": epoch, "val_map50": float(score),
               "val_map50_95": metrics["map50_95"], "cumulative_seconds": perf_counter() - started}
        history.append(row)
        with (output_dir / "common_validation.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(row))
            writer.writeheader()
            writer.writerows(history)
        print(f"YOLO {preprocess} epoch {epoch}/{epochs}: common AP50={score:.6f}", flush=True)

    model.add_callback("on_fit_epoch_end", common_validation)
    model.add_callback("on_train_start", lambda _: torch.set_num_threads(threads))
    model.add_callback("on_val_start", lambda _: torch.set_num_threads(threads))
    model.train(**train_kwargs)
    if len(history) != epochs or not best.is_file():
        raise ValueError("Training ended without all requested common validation epochs")
    last = output_dir / "weights" / "last.pt"
    metadata = {
        "architecture": "yolov8n", "classes": list(CLASSES), "preprocess": preprocess,
        "clahe": {"color_space": "LAB", "channel": "L", "clip_limit": 2.0, "tile_grid_size": 8}
                 if preprocess == "clahe" else None,
        "initial_weights": str(initial_weights),
        "initial_weights_sha256": sha256(initial_weights.read_bytes()).hexdigest(),
        "dataset_yaml": str(data_yaml), "validation_ids": [sample.image_id for sample in val_samples],
        "train_kwargs": train_kwargs, "threads": threads,
        "checkpoint_selection": "highest common COCO held-out AP50; earliest on ties; native best.pt ignored",
        "best_epoch": best_epoch, "best_map50": best_score,
        "best_checkpoint_sha256": sha256(best.read_bytes()).hexdigest(),
        "last_checkpoint_sha256": sha256(last.read_bytes()).hexdigest(),
    }
    metadata_path = output_dir / "training_config.json"
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return {"best_checkpoint": str(best), "last_checkpoint": str(last),
            "best_epoch": best_epoch, "best_map50": best_score,
            "history_path": str(output_dir / "common_validation.csv"),
            "metadata_path": str(metadata_path)}
