"""CPU-friendly Faster R-CNN baseline; image-only inference, no split discovery."""

import csv
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from torchvision.models.detection import fasterrcnn_resnet50_fpn
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor

from src.image_io import read_image


CLASSES = ("D00", "D10", "D20")


def image_to_tensor(image_bgr: np.ndarray) -> torch.Tensor:
    if (not isinstance(image_bgr, np.ndarray) or image_bgr.dtype != np.uint8
            or image_bgr.ndim != 3 or image_bgr.shape[2] != 3 or not image_bgr.size):
        raise ValueError("Expected a nonempty BGR uint8 image")
    return torch.from_numpy(image_bgr[:, :, ::-1].copy()).permute(2, 0, 1).float() / 255


def make_target(sample) -> dict:
    if len(sample.boxes) != len(sample.labels):
        raise ValueError("Sample boxes and labels must align")
    return {"boxes": torch.tensor(sample.boxes, dtype=torch.float32).reshape(-1, 4),
            "labels": torch.tensor([CLASSES.index(label) + 1 for label in sample.labels], dtype=torch.int64)}


def build_model(initial_weights: Path | None, device: str = "cpu", min_size: int = 640,
                max_size: int = 1024, seed: int = 42):
    """Load a local COCO state dict, then initialize three crack classes plus background.

    For an already fine-tuned state dict, call with None, then load_state_dict.
    No network requests are made here, including for the backbone.
    """
    if initial_weights is not None and not Path(initial_weights).is_file():
        raise FileNotFoundError(f"Missing COCO initial weights: {initial_weights}")
    if (isinstance(min_size, bool) or not isinstance(min_size, int) or min_size < 32
            or isinstance(max_size, bool) or not isinstance(max_size, int) or max_size < min_size):
        raise ValueError("Image sizes must be integers with 32 <= min_size <= max_size")
    torch.manual_seed(seed)
    model = fasterrcnn_resnet50_fpn(
        weights=None, weights_backbone=None, num_classes=91,
        min_size=min_size, max_size=max_size, box_score_thresh=0.001,
        box_nms_thresh=0.5, box_detections_per_img=100,
    )
    if initial_weights is not None:
        model.load_state_dict(torch.load(initial_weights, map_location="cpu", weights_only=True))
    inputs = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(inputs, len(CLASSES) + 1)
    for parameter in model.backbone.parameters():
        parameter.requires_grad_(False)
    # The local COCO factory path uses BatchNorm rather than automatic FrozenBatchNorm.
    for module in model.backbone.modules():
        if isinstance(module, torch.nn.BatchNorm2d):
            module.eps = 0.0
    return model.to(device)


def predict_faster(model, image_bgr: np.ndarray, device: str = "cpu") -> dict:
    tensor = image_to_tensor(image_bgr).to(device)
    model.eval()
    with torch.inference_mode():
        output = model([tensor])[0]
    labels = output["labels"].detach().cpu()
    if ((labels < 1) | (labels > len(CLASSES))).any():
        raise ValueError("Detector output class does not match D00/D10/D20")
    return {"boxes": output["boxes"].detach().cpu().tolist(),
            "class_ids": (labels - 1).tolist(),
            "scores": output["scores"].detach().cpu().tolist()}


def _training_samples(samples, train_ids, val_ids, output_dir):
    samples = list(samples)
    lookup = {sample.image_id: sample for sample in samples}
    train, val = list(train_ids), list(val_ids)
    if (len(lookup) != len(samples) or not train or not val or len(set(train)) != len(train)
            or len(set(val)) != len(val) or set(train) & set(val)
            or not (set(train) | set(val)) <= lookup.keys()):
        raise ValueError("Train/validation IDs must be unique, known, nonempty and disjoint")
    for sample in samples:
        source = Path(sample.image_path).resolve()
        if any(part.lower() == "evaluation" for part in source.parts):
            raise ValueError("Evaluation data is forbidden for this training function")
        ancestors = [parent.parent for parent in source.parents if parent.name == "Chia_tap_du_lieu"]
        data_root = ancestors[0] if ancestors else source.parent
        if output_dir == data_root or output_dir.is_relative_to(data_root):
            raise ValueError("Output must be outside the source dataset")
    if output_dir.exists():
        raise FileExistsError(f"Output already exists: {output_dir}")
    if not any(lookup[image_id].boxes for image_id in val):
        raise ValueError("Validation must contain target ground truth for checkpoint selection")
    return [lookup[image_id] for image_id in train], [lookup[image_id] for image_id in val]


def train_faster(samples, train_ids: list, val_ids: list, output_dir: Path,
                 initial_weights: Path, epochs: int = 8, batch_size: int = 2,
                 device: str = "cpu", lr: float = 0.005, min_size: int = 640,
                 max_size: int = 1024, seed: int = 42, threads: int = 4) -> dict:
    """Fine-tune RPN/ROI heads; select the earliest best held-out AP50 checkpoint."""
    output_dir = Path(output_dir).resolve()
    train_samples, val_samples = _training_samples(samples, train_ids, val_ids, output_dir)
    for name, value in (("epochs", epochs), ("batch_size", batch_size), ("threads", threads)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    if isinstance(lr, bool) or not isinstance(lr, (int, float)) or not isfinite(lr) or lr <= 0:
        raise ValueError("lr must be positive and finite")
    torch.set_num_threads(threads)
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = build_model(initial_weights, device, min_size, max_size, seed)
    output_dir.mkdir(parents=True)
    optimizer = torch.optim.SGD([p for p in model.parameters() if p.requires_grad],
                                lr=lr, momentum=0.9, weight_decay=0.0005)
    generator = torch.Generator().manual_seed(seed)
    history, best_score, best_epoch = [], -1.0, 0
    from src.detector_metrics import evaluate_detections

    for epoch in range(1, epochs + 1):
        started = perf_counter()
        model.train()
        model.backbone.eval()
        order = torch.randperm(len(train_samples), generator=generator).tolist()
        loss_total = 0.0
        for offset in range(0, len(order), batch_size):
            batch = [train_samples[index] for index in order[offset:offset + batch_size]]
            images, targets = [], []
            for sample in batch:
                image = read_image(sample.image_path)
                if image.shape[:2] != (sample.height, sample.width):
                    raise ValueError(f"Decoded size differs from XML: {sample.image_id}")
                images.append(image_to_tensor(image).to(device))
                targets.append({key: value.to(device) for key, value in make_target(sample).items()})
            losses = model(images, targets)
            loss = sum(losses.values())
            if not torch.isfinite(loss):
                raise ValueError(f"Nonfinite training loss in epoch {epoch}")
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            loss_total += float(loss.detach()) * len(batch)
        predictions = [{"image_id": sample.image_id,
                        **predict_faster(model, read_image(sample.image_path), device)}
                       for sample in val_samples]
        metrics = evaluate_detections(val_samples, predictions)["overall"]
        score = metrics["map50"]
        if score is None or not isfinite(score):
            raise ValueError("Validation AP50 must be defined for checkpoint selection")
        state = {name: tensor.detach().cpu() for name, tensor in model.state_dict().items()}
        torch.save(state, output_dir / "last.pt")
        if score > best_score:
            best_score, best_epoch = float(score), epoch
            torch.save(state, output_dir / "best.pt")
        row = {"epoch": epoch, "loss": loss_total / len(train_samples),
               "val_map50": float(score), "val_map50_95": metrics["map50_95"],
               "elapsed_seconds": perf_counter() - started}
        history.append(row)
        with (output_dir / "training_history.csv").open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(row))
            writer.writeheader()
            writer.writerows(history)
        print(f"C epoch {epoch}/{epochs}: loss={row['loss']:.5f}, val AP50={score:.6f}, "
              f"seconds={row['elapsed_seconds']:.1f}", flush=True)

    metadata = {"architecture": "fasterrcnn_resnet50_fpn", "classes": list(CLASSES),
                "initial_weights": str(Path(initial_weights).resolve()),
                "initial_weights_sha256": sha256(Path(initial_weights).read_bytes()).hexdigest(),
                "train_ids": list(train_ids), "val_ids": list(val_ids),
                "epochs": epochs, "batch_size": batch_size, "device": device, "lr": lr,
                "optimizer": "SGD", "momentum": 0.9, "weight_decay": 0.0005,
                "backbone_frozen": True, "augmentations": "none", "seed": seed,
                "threads": threads, "min_size": min_size, "max_size": max_size,
                "score_floor": 0.001, "nms_iou": 0.5, "max_detections": 100,
                "checkpoint_selection": "highest held-out validation AP50; earliest on ties",
                "best_epoch": best_epoch, "best_map50": best_score,
                "torch": torch.__version__}
    for name in ("best", "last"):
        metadata[f"{name}_checkpoint_sha256"] = sha256((output_dir / f"{name}.pt").read_bytes()).hexdigest()
    (output_dir / "training_config.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return {"best_checkpoint": str(output_dir / "best.pt"),
            "last_checkpoint": str(output_dir / "last.pt"), "best_epoch": best_epoch,
            "best_map50": best_score, "history_path": str(output_dir / "training_history.csv"),
            "metadata_path": str(output_dir / "training_config.json")}
