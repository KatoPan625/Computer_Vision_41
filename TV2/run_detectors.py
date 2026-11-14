"""Train A/B/C, infer A/B/C/P or score supplied predictions on Development only."""

import argparse
from dataclasses import asdict
from datetime import datetime
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys
from time import perf_counter

import cv2
import numpy as np

from src.image_io import read_image, write_csv, write_image
from src.dataset import load_samples
from src.detector_data import CLASSES, apply_clahe, create_inner_split, prepare_development, to_yolo_labels
from src.detector_metrics import evaluate_detections


PROJECT = Path(__file__).resolve().parent
WORKSPACE = PROJECT.parent
os.environ.setdefault("YOLO_CONFIG_DIR", str(WORKSPACE / ".cache" / "ultralytics"))
os.environ.setdefault("TORCH_HOME", str(WORKSPACE / ".cache" / "torch"))
os.environ.setdefault("YOLO_AUTOINSTALL", "false")


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def development_path(path):
    path = Path(path)
    if any(part.casefold() == "evaluation" for part in path.parts):
        raise ValueError("Evaluation paths are forbidden in this Development runner")
    path = path.resolve()
    if any(part.casefold() == "evaluation" for part in path.parts):
        raise ValueError("Evaluation paths are forbidden in this Development runner")
    return path


def check_output(output, data_root, derived):
    output = development_path(output)
    if any(output == Path(root).resolve() or output.is_relative_to(Path(root).resolve())
           for root in (data_root, derived)):
        raise ValueError("Output must be outside original and derived datasets")
    if output.exists():
        raise FileExistsError(f"Choose a new output: {output}")


def load_config(path):
    config = json.loads(development_path(path).read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("Detector config must be an object")
    if config.get("status") != "development_only" or config.get("classes") != list(CLASSES):
        raise ValueError("Only Development with classes D00/D10/D20 is supported")
    if config.get("device") != "cpu":
        raise ValueError("This verified experiment is configured for CPU")
    for key in ("seed", "validation_per_tier", "threads"):
        value = config.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < (0 if key == "seed" else 1):
            raise ValueError(f"Invalid {key}")
    if config.get("inference") != {"score_floor": 0.001, "nms_iou": 0.5, "max_detections": 100}:
        raise ValueError("Inference contract requires score floor .001, NMS .5 and max 100")
    if config.get("clahe") != {"clip_limit": 2.0, "tile_grid_size": 8}:
        raise ValueError("This baseline freezes CLAHE at LAB L, clip 2.0, grid 8")
    return config


def ensure_data(data_root, derived, config):
    data_root, derived = development_path(data_root), development_path(derived)
    if not derived.exists():
        manifest = prepare_development(data_root, derived, config["seed"],
                                       config["validation_per_tier"], config["clahe"])
    else:
        manifest = json.loads((derived / "manifest.json").read_text(encoding="utf-8"))
    samples = load_samples(data_root, "Development", CLASSES)
    if manifest.get("split") != "Development" or manifest.get("classes") != list(CLASSES):
        raise ValueError("Derived manifest must describe Development")
    if manifest["clahe"] != config["clahe"]:
        raise ValueError("CLAHE configuration differs from derived data")
    records = {row["image_id"]: row for row in manifest["samples"]}
    if len(records) != len(samples) or set(records) != {sample.image_id for sample in samples}:
        raise ValueError("Derived manifest IDs differ from Development")
    split = json.loads((derived / "split.json").read_text(encoding="utf-8"))
    if split["seed"] != config["seed"] or split["val_per_tier"] != config["validation_per_tier"]:
        raise ValueError("Inner split configuration differs; choose a new derived directory")
    expected = create_inner_split(samples, config["seed"], config["validation_per_tier"])
    if manifest["split_ids"] != expected or any(split[key] != value for key, value in expected.items()):
        raise ValueError("Inner split IDs changed or no longer match the seeded disjoint split")
    val_ids = set(expected["val_ids"])
    import yaml
    for variant in ("raw", "clahe"):
        dataset = derived / variant
        yaml_path = dataset / "data.yaml"
        if Path(manifest["dataset_paths"][variant]).resolve() != yaml_path:
            raise ValueError("Dataset YAML path differs from the derived directory")
        settings = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        if settings != {"path": dataset.as_posix(), "train": "images/train", "val": "images/val", "names": list(CLASSES)}:
            raise ValueError("YOLO dataset path, class order or partitions changed")
        for partition, key in (("train", "train_ids"), ("val", "val_ids")):
            for kind, suffix in (("images", ".png"), ("labels", ".txt")):
                if {p.stem for p in (dataset/kind/partition).glob("*"+suffix)} != set(expected[key]):
                    raise ValueError("Derived directory IDs differ from the locked split")
    for sample in samples:
        row = records[sample.image_id]
        partition = "val" if sample.image_id in val_ids else "train"
        if (row["partition"] != partition or row["stratum"] != sample.stratum
                or row["boxes"] != [list(box) for box in sample.boxes]
                or row["class_ids"] != [CLASSES.index(label) for label in sample.labels]):
            raise ValueError("Derived record labels/partition differ from Development")
        for source, field in ((sample.image_path, "image_sha256"),
                              (sample.annotation_path, "annotation_sha256")):
            if sha256(source.read_bytes()).hexdigest() != row[field]:
                raise ValueError(f"Development input changed: {source}")
        image = read_image(sample.image_path)
        for variant, expected_image in (("raw", image), ("clahe", apply_clahe(image, **config["clahe"]))):
            path = derived/variant/"images"/partition/(sample.image_id+".png")
            if not path.resolve().is_relative_to(derived) or not np.array_equal(read_image(path), expected_image):
                raise ValueError("Derived image changed or differs from the declared preprocessing")
            labels = derived/variant/"labels"/partition/(sample.image_id+".txt")
            if not labels.resolve().is_relative_to(derived) or labels.read_text(encoding="utf-8") != to_yolo_labels(sample):
                raise ValueError("Derived labels differ from original XML")
    return samples, manifest


def write_metrics(output, samples, predictions, metrics_config):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    result = evaluate_detections(samples, predictions, **metrics_config)
    write_csv(output / "by_stratum.csv", result["by_stratum"] + [result["overall"]])
    write_csv(output / "by_class.csv", result["by_class"])
    write_csv(output / "per_image.csv", result["per_image"])
    write_json(output / "metrics.json", result)
    return result


def select_confidence(samples, predictions, thresholds, metrics_config=None):
    if not thresholds:
        raise ValueError("Confidence calibration needs at least one threshold")
    settings = {"iou_threshold":0.5,"max_dets":100} | (metrics_config or {})
    trials=[]
    for threshold in thresholds:
        settings["confidence_threshold"]=threshold
        row=evaluate_detections(samples,predictions,**settings)["overall"]
        trials.append({"confidence_threshold":threshold,**row})
    selected=max(trials,key=lambda row:(row["f1"],row["confidence_threshold"]))
    return selected["confidence_threshold"],trials


def calibrate(args, config, samples, manifest):
    check_output(args.output,args.data_root,args.derived)
    runs_root = development_path(args.runs_root)
    sources = []
    for model in ("A", "B", "C"):
        folder = runs_root/(model+"_run01")
        source = argparse.Namespace(model=model, predictions=folder/"predictions.json",
                                    provenance=folder/"run_config.json")
        predictions, metadata = load_prediction_cache(source, config, samples, manifest)
        sources.append((source, predictions, metadata))
    args.output.mkdir(parents=True)
    val_ids=set(manifest["split_ids"]["val_ids"])
    validation=[s for s in samples if s.image_id in val_ids]
    thresholds=[.005,.01,.025,.05,.075,.1,.15,.2,.25,.3,.4,.5]
    selected,all_trials=[],[]
    for source, predictions, metadata in sources:
        model = source.model
        held_out=[p for p in predictions if p["image_id"] in val_ids]
        confidence,trials=select_confidence(validation,held_out,thresholds,config["metrics"])
        all_trials.extend({"model_id":model,**row} for row in trials)
        chosen=json.loads(json.dumps(config))
        chosen["metrics"]["confidence_threshold"]=confidence
        write_json(args.output/("config_"+model+".json"),chosen)
        selected.append({"model_id":model,"confidence_threshold":confidence,
                         "checkpoint":metadata["checkpoint"],
                         "checkpoint_sha256":metadata["checkpoint_sha256"],
                         "validation_ids":sorted(val_ids),
                         "prediction_sha256":metadata["prediction_sha256"]})
    for source, _, metadata in sources:
        verify_cache_inputs(source, metadata)
    write_csv(args.output/"thresholds.csv",all_trials)
    write_json(args.output/"selection.json",{
        "split":"Development inner_validation", "selection":"maximum micro F1; highest confidence on ties",
        "thresholds":thresholds,"models":selected,
        "notes":"Calibration reuses checkpoint-selection validation; figures are tuning diagnostics, not independent E1. AP uses all scores and is unchanged."})
    return selected


def train(args, config, samples, manifest):
    check_output(args.output, args.data_root, args.derived)
    split = manifest["split_ids"]
    val_samples = [s for s in samples if s.image_id in set(split["val_ids"])]
    started = perf_counter()
    if args.model == "C":
        from src.faster_rcnn_baseline import train_faster
        result = train_faster(samples, split["train_ids"], split["val_ids"], args.output,
                              WORKSPACE / "weights/pretrained/fasterrcnn_resnet50_fpn_coco-258fb6c6.pth",
                              device=config["device"], seed=config["seed"], threads=config["threads"],
                              **config["faster"])
    else:
        from src.yolo_baseline import train_yolo
        variant = "clahe" if args.model == "B" else "raw"
        result = train_yolo(Path(manifest["dataset_paths"][variant]), val_samples, args.output,
                            WORKSPACE / "weights/pretrained/yolov8n.pt", preprocess=variant,
                            seed=config["seed"], threads=config["threads"], **config["yolo"])
    # Recheck source inputs after training; training never opens the held-out split.
    ensure_data(args.data_root, args.derived, config)
    write_json(args.output / "experiment.json", {
        "status": "complete", "split": "Development", "model_id": args.model,
        "config": config, "inner_split": split, "training_result": result,
        "elapsed_seconds": perf_counter() - started,
        "created_at": datetime.now().astimezone().isoformat(),
        "notes": "Checkpoint selected on inner Development validation; not official E1."})
    return result


def draw_detection(image, sample, prediction, threshold):
    overlay = image.copy()
    for box, label in zip(sample.boxes, sample.labels):
        x1, y1, x2, y2 = map(int, box)
        cv2.rectangle(overlay, (x1,y1), (x2-1,y2-1), (0,180,0), 1)
        cv2.putText(overlay, label, (x1,max(12,y1-3)), cv2.FONT_HERSHEY_SIMPLEX,.4,(0,180,0),1)
    for box, label, score in zip(prediction["boxes"],prediction["class_ids"],prediction["scores"]):
        if score < threshold:
            continue
        x1,y1,x2,y2 = map(int, box)
        cv2.rectangle(overlay,(x1,y1),(x2-1,y2-1),(0,0,255),1)
        cv2.putText(overlay,f"{CLASSES[label]} {score:.2f}",(x1,max(12,y1-3)),
                    cv2.FONT_HERSHEY_SIMPLEX,.4,(0,0,255),1)
    return overlay


def validate_p_training_metadata(training, split_ids):
    """Use the same declaration checks for P inference and cached reports."""
    if not isinstance(training, dict):
        raise ValueError("P needs dictionary training metadata")
    splits = [training[key] for key in ("inner_split", "split_ids") if key in training]
    evaluation = [training[key] for key in ("evaluation_used", "evaluation_content_read") if key in training]
    if (training.get("split", "Development") != "Development" or not splits
            or any(value != split_ids for value in splits)
            or not evaluation or any(value is not False for value in evaluation)):
        raise ValueError("P needs consistent locked Development split and no-Evaluation declarations")
    try:
        json.dumps(training, allow_nan=False)
    except (TypeError, ValueError) as error:
        raise ValueError("P training metadata must be finite JSON data") from error
    return training


def load_p(checkpoint, split_ids):
    checkpoint = development_path(checkpoint)
    import torch
    payload = torch.load(checkpoint, map_location="cpu", weights_only=True)
    if not isinstance(payload, dict) or payload.get("status") != "trained":
        raise ValueError("technical_only or unsupported checkpoint is not trained P")
    training = validate_p_training_metadata(payload.get("training_metadata"), split_ids)
    if str(WORKSPACE) not in sys.path:
        sys.path.insert(0, str(WORKSPACE))
    from TV3.src.proposed_method import detector as p_source
    detector = p_source.load_checkpoint(checkpoint)
    settings = asdict(detector.config)
    if not all(settings[key] for key in ("enable_c_block", "enable_clahe", "enable_ca")):
        raise ValueError("Disabled CLAHE/CA is an ablation, not the full P comparison")
    source = Path(p_source.__file__).resolve().parent
    return detector, {
        "provider": "TV3", "config": settings, "training_metadata": training,
        "source_sha256": {name: sha256((source/name).read_bytes()).hexdigest()
                          for name in ("detector.py", "preprocessing.py", "attention.py", "clahe.py")},
        # shortcut: declarations do not prove training; verify Khôi's logs before B04 acceptance.
        "training_provenance_verified": False,
    }


def load_predictor(model_id, checkpoint, config, split_ids):
    """Load image-only inference shared by Development and the separate E1 executor."""
    if model_id not in ("A", "B", "C", "P"):
        raise ValueError("Unknown model_id")
    checkpoint = development_path(checkpoint)
    import torch
    torch.set_num_threads(config["threads"])
    method = {}
    if model_id == "P":
        detector, method = load_p(checkpoint, split_ids)
        predict = detector.predict
    elif model_id == "C":
        from src.faster_rcnn_baseline import build_model, predict_faster
        model = build_model(None, min_size=config["faster"]["min_size"],
                            max_size=config["faster"]["max_size"])
        model.load_state_dict(torch.load(checkpoint,map_location="cpu",weights_only=True))
        predict = lambda image: predict_faster(model,image)
    else:
        from src.yolo_baseline import load_yolo, predict_yolo
        model = load_yolo(checkpoint)
        model._tv2_threads = config["threads"]
        predict = lambda image: predict_yolo(model,image,imgsz=config["yolo"]["imgsz"],
                                             preprocess="clahe" if model_id == "B" else "raw")
    return predict, method


def assess(args, config, samples, manifest):
    check_output(args.output, args.data_root, args.derived)
    checkpoint = development_path(args.checkpoint)
    if not checkpoint.is_file():
        raise FileNotFoundError(checkpoint)
    checkpoint_hash = sha256(checkpoint.read_bytes()).hexdigest()
    predict, method = load_predictor(args.model, checkpoint, config, manifest["split_ids"])
    predictions=[]
    for sample in samples:
        image=read_image(sample.image_path)
        predictions.append({"image_id":sample.image_id,**predict(image)})
    if sha256(checkpoint.read_bytes()).hexdigest() != checkpoint_hash:
        raise ValueError("Checkpoint changed during inference; output is incomplete")
    results = export_predictions(args, config, samples, manifest, predictions)
    if sha256(checkpoint.read_bytes()).hexdigest() != checkpoint_hash:
        raise ValueError("Checkpoint changed during export; output is incomplete")
    write_json(args.output/"run_config.json",{
        "status":"complete","split":"Development","model_id":args.model,
        "checkpoint":str(checkpoint),"checkpoint_sha256":checkpoint_hash,
        "prediction_sha256":sha256((args.output/"predictions.json").read_bytes()).hexdigest(),
        **({"method":method} if args.model == "P" else {}),
        "config":config,"inner_split":manifest["split_ids"],"python":platform.python_version(),
        "versions":{name:importlib.metadata.version(name) for name in
                    ("torch","torchvision","ultralytics","pycocotools","numpy","opencv-python")},
        "source_inputs_unchanged":True,"note":"Validation selects checkpoint/confidence; not independent E1. All Development includes training images."})
    return results


def export_predictions(args, config, samples, manifest, predictions):
    check_output(args.output, args.data_root, args.derived)
    evaluate_detections(samples, predictions, **config["metrics"])
    args.output.mkdir(parents=True)
    for name in ("overlays", "cases"):
        (args.output/name).mkdir()
    indexed = {row["image_id"]: row for row in predictions}
    for sample in samples:
        image = read_image(sample.image_path)
        write_image(args.output/"overlays"/(sample.image_id+".png"),
                    draw_detection(image,sample,indexed[sample.image_id],config["metrics"]["confidence_threshold"]))
    write_json(args.output/"predictions.json",predictions)
    results={}
    partitions={"all_development":{s.image_id for s in samples},
                "inner_train":set(manifest["split_ids"]["train_ids"]),
                "inner_validation":set(manifest["split_ids"]["val_ids"])}
    for name,ids in partitions.items():
        results[name]=write_metrics(args.output/name,[s for s in samples if s.image_id in ids],
                                    [p for p in predictions if p["image_id"] in ids],config["metrics"])
    candidates=[]
    rows=results["inner_validation"]["per_image"]
    for tier in sorted({row["stratum"] for row in rows}):
        failed=[row for row in rows if row["stratum"]==tier and row["fn"]+row["fp"]>0]
        if failed:
            candidates.append(min(failed,key=lambda r:(r["f1"],r["image_id"])))
    write_csv(args.output/"failure_candidates.csv",candidates)
    for row in candidates:
        sample=next(s for s in samples if s.image_id==row["image_id"])
        image=read_image(sample.image_path)
        write_image(args.output/"cases"/(sample.image_id+"_original.png"),image)
        if args.model=="B":
            write_image(args.output/"cases"/(sample.image_id+"_clahe.png"),apply_clahe(image,**config["clahe"]))
    ensure_data(args.data_root,args.derived,config)
    return {name:result["overall"] for name,result in results.items()}


def load_prediction_cache(args, config, samples, manifest):
    predictions_path, metadata_path = development_path(args.predictions), development_path(args.provenance)
    metadata_raw = metadata_path.read_bytes()
    metadata = json.loads(metadata_raw)
    if (not isinstance(metadata, dict) or metadata.get("split") != "Development"
            or metadata.get("status") != "complete" or metadata.get("model_id") != args.model
            or metadata.get("inner_split") != manifest["split_ids"]
            or metadata.get("source_inputs_unchanged") is not True):
        raise ValueError("Cache provenance must match model and locked Development split")
    settings = metadata.get("config", {})
    if not isinstance(settings, dict) or any(settings.get(key) != config[key]
                                           for key in ("classes", "inference", "metrics")):
        raise ValueError("Cache class order, inference or metric settings differ")
    if args.model in ("A", "B", "C") and settings != config:
        raise ValueError("Baseline cache preprocessing/resize/training settings differ from the locked config")
    checkpoint_name = metadata.get("checkpoint")
    if not isinstance(checkpoint_name, str) or not checkpoint_name:
        raise ValueError("Cache needs a checkpoint path and SHA256")
    checkpoint = development_path(checkpoint_name)
    if sha256(checkpoint.read_bytes()).hexdigest() != metadata.get("checkpoint_sha256"):
        raise ValueError("Cache checkpoint SHA256 differs")
    raw = predictions_path.read_bytes()
    if args.model == "P" and "prediction_sha256" not in metadata:
        raise ValueError("P handoff needs an explicit prediction SHA256")
    if metadata.get("prediction_sha256", sha256(raw).hexdigest()) != sha256(raw).hexdigest():
        raise ValueError("Cache prediction SHA256 differs")
    predictions = json.loads(raw)
    if not isinstance(predictions, list):
        raise ValueError("Prediction cache must be a list")
    evaluate_detections(samples, predictions, **config["metrics"])
    if any(len(row["scores"]) > config["inference"]["max_detections"]
           or any(score < config["inference"]["score_floor"] for score in row["scores"])
           for row in predictions):
        raise ValueError("Cache exceeds detection cap or contains scores below the declared floor")
    return predictions, metadata | {"prediction_sha256": sha256(raw).hexdigest(),
                                    "source_provenance_sha256": sha256(metadata_raw).hexdigest()}


def verify_cache_inputs(args, metadata):
    for path, key in ((args.predictions, "prediction_sha256"),
                      (args.provenance, "source_provenance_sha256"),
                      (metadata["checkpoint"], "checkpoint_sha256")):
        if sha256(development_path(path).read_bytes()).hexdigest() != metadata[key]:
            raise ValueError(f"Cache input changed during export: {path}; output is incomplete")


def score_cache(args, config, samples, manifest):
    check_output(args.output, args.data_root, args.derived)
    predictions, metadata = load_prediction_cache(args, config, samples, manifest)
    result = export_predictions(args, config, samples, manifest, predictions)
    verify_cache_inputs(args, metadata)
    write_json(args.output/"run_config.json", metadata | {
        "source_mode": "cached_predictions", "inference_performed": False,
        "source_predictions": str(args.predictions.resolve()),
        "source_provenance": str(args.provenance.resolve()),
        "cache_note": "Contract/hash and metrics replay only; declarations do not prove model implementation or train-data provenance. Not independent E1."})
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,default=PROJECT/"configs/detector_experiment.json")
    parser.add_argument("--data-root",type=Path,default=WORKSPACE/"Du_lieu_thu_nghiem")
    parser.add_argument("--derived",type=Path,default=WORKSPACE/"derived/detection/development_v1")
    subs=parser.add_subparsers(dest="command",required=True)
    subs.add_parser("prepare")
    calibration=subs.add_parser("calibrate")
    calibration.add_argument("--runs-root",type=Path,default=WORKSPACE/"results/detector_development")
    calibration.add_argument("--output",type=Path,required=True)
    scoring=subs.add_parser("score",help="Score a supplied Development cache; no P implementation or model inference")
    scoring.add_argument("--model",choices=("A","B","C","P"),required=True)
    scoring.add_argument("--predictions",type=Path,required=True)
    scoring.add_argument("--provenance",type=Path,required=True)
    scoring.add_argument("--output",type=Path,required=True)
    for name in ("train","evaluate"):
        part=subs.add_parser(name)
        part.add_argument("--model",choices=("A","B","C","P") if name=="evaluate" else ("A","B","C"),required=True)
        part.add_argument("--output",type=Path,required=True)
        if name=="evaluate":part.add_argument("--checkpoint",type=Path,required=True)
    args=parser.parse_args()
    try:
        for name, value in vars(args).items():
            if isinstance(value, Path):
                setattr(args, name, development_path(value))
        config=load_config(args.config)
        samples,manifest=ensure_data(args.data_root,args.derived,config)
        if args.command=="prepare":result={"train":len(manifest["split_ids"]["train_ids"]),"validation":len(manifest["split_ids"]["val_ids"]),"source_unchanged":manifest["source_unchanged"]}
        elif args.command=="calibrate":result=calibrate(args,config,samples,manifest)
        elif args.command=="train":result=train(args,config,samples,manifest)
        elif args.command=="score":result=score_cache(args,config,samples,manifest)
        else:result=assess(args,config,samples,manifest)
    except (OSError,ValueError,ImportError,cv2.error) as error:
        parser.exit(1,f"Error: {error}\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
