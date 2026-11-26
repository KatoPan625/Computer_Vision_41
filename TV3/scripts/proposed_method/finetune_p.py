"""Fine-tune P bằng PTrainer hiện có, Development45/18; không chạy E1–E4."""

import argparse
from dataclasses import asdict
from datetime import datetime
from hashlib import sha256
import importlib.metadata
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
from time import perf_counter
from zoneinfo import ZoneInfo

TV3 = Path(__file__).resolve().parents[2]
REPO = TV3.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / 'TV2'))
os.environ['YOLO_CONFIG_DIR'] = str(TV3 / '.cache/ultralytics')
os.environ['MPLCONFIGDIR'] = str(TV3 / '.cache/matplotlib')
os.environ['YOLO_OFFLINE'] = 'True'
os.environ['YOLO_AUTOINSTALL'] = 'False'

import cv2
import numpy as np
import torch
import yaml
from ultralytics import settings
from ultralytics.nn.tasks import load_checkpoint as load_ultralytics
from ultralytics.utils import ROOT as ULTRA_ROOT

from src.detector_metrics import evaluate_detections
from TV3.scripts.proposed_method.prepare_p_data import inspect_development, safe_input_path, allowed_source
from TV3.scripts.proposed_method.export_p03 import safe_path
from TV3.src.proposed_method.detector import PDetector, PModel, load_checkpoint, save_checkpoint
from TV3.src.proposed_method.preprocessing import PConfig
from TV3.src.proposed_method.training import PTrainer
from TV3.src.proposed_method.dataset_guard import development_reference

PRETRAINED_URL = 'https://github.com/ultralytics/assets/releases/download/v8.4.0/yolov8s.pt'
PRETRAINED_SHA256 = '1f47a78bf100391c2a140b7ac73a1caae18c32779be7d310658112f7ac9aa78a'
LICENSE_URL = 'https://github.com/ultralytics/ultralytics/blob/main/LICENSE'


def digest(path: str | Path) -> str:
    """Hash byte của artifact local; không dựa vào tên hoặc timestamp."""
    return sha256(Path(path).read_bytes()).hexdigest()


def write_json(path: str | Path, value: object) -> None:
    """Ghi metadata mới; mode x bảo vệ log/config của các lượt trước."""
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def is_better(score: float | None, best: float | None) -> bool:
    """AP50 phải hữu hạn; bằng điểm giữ epoch sớm hơn theo quy tắc đã ghi."""
    if score is None or not math.isfinite(score):
        raise ValueError('Validation AP50 must be finite and defined')
    return best is None or score > best


def initialize_pretrained(model: PModel, path: str | Path) -> dict[str, object]:
    """Nạp YOLOv8-s đúng SHA, kiểm từng tensor; không ghi đè CA khởi tạo mới."""
    path = safe_path(Path(path).absolute(), TV3)
    if digest(path) != PRETRAINED_SHA256:
        raise ValueError('Official YOLOv8-s SHA256 mismatch; refusing unverified weights')
    source_model, payload = load_ultralytics(path, fuse=False, device='cpu')
    initial_ca_state = {k: v.clone() for k, v in model.model[22].state_dict().items()}
    report = model.initialize_from_model(source_model)
    target = model.state_dict()
    skipped = set(report['skipped_classifier_keys'])
    # Detect nguồn ở22 chuyển sang23; CA22 không có trọng số tương ứng trong COCO.
    for key, value in source_model.state_dict().items():
        mapped = key.replace('model.22.', 'model.23.', 1) if key.startswith('model.22.') else key
        if mapped not in skipped and not torch.equal(target[mapped], value):
            raise ValueError(f'Pretrained transfer was not exact: {key}')
    if not all(torch.equal(value, initial_ca_state[key]) for key, value in model.model[22].state_dict().items()):
        raise ValueError('CA initialization was overwritten by pretrained transfer')
    return dict(report, transferred_exact=True, ca_unchanged=True, source_checkpoint_version=payload.get('version'),
                source_url=PRETRAINED_URL, sha256=PRETRAINED_SHA256, license='AGPL-3.0', license_url=LICENSE_URL)


def verify_data(data_dir):
    """Xác minh raw Development45/18 và hash nguồn/dẫn xuất trước khi train.

    Tái sử dụng audit hiện hữu; đường Evaluation bị chặn trước khi đọc nội dung.
    Không tin riêng số ảnh hoặc status của manifest khi split/hash không khớp.
    """
    data_dir = safe_input_path(data_dir)
    if not data_dir.is_relative_to(TV3 / 'derived'):
        raise ValueError('Use audited TV3 derived Development only')
    path = safe_path(data_dir / 'manifest.json', data_dir)
    manifest = json.loads(path.read_text())
    if (manifest.get('split') != 'Development' or manifest.get('status') != 'ready_data_only'
            or manifest.get('p_input_stage') != 'raw' or manifest.get('source_inputs_unchanged') is not True
            or manifest.get('classes') != ['D00', 'D10', 'D20']
            or manifest.get('class_mapping') != {'D00': 0, 'D10': 1, 'D20': 2}):
        raise ValueError('Manifest is not ready raw Development')
    split_path = REPO / 'TV2/reports/tv2_development/split.json'
    split_path = safe_path(split_path, REPO / 'TV2')
    split = json.loads(split_path.read_text())
    if digest(split_path) != manifest['split_sha256']:
        raise ValueError('Published Development split bytes changed')
    if (manifest['split_ids'] != {k: split[k] for k in ('train_ids', 'val_ids')}
            or [len(manifest['split_ids'][k]) for k in ('train_ids', 'val_ids')] != [45,18]):
        raise ValueError('Expected the frozen Development45/18 split')
    for relative, expected in manifest['derived_sha256'].items():
        if digest(safe_path(data_dir / relative, data_dir)) != expected:
            raise ValueError(f'Derived input changed: {relative}')
    # Bind provenance cũ vào layout repo hiện tại; tuyệt đối không stat/open root cũ.
    recorded_dev, _ = development_reference(manifest['samples'][0]['image_path'])
    recorded_tv3 = recorded_dev.parents[2]
    recorded_audit = Path(manifest['audit_source'])
    if ('..' in recorded_audit.parts
            or any(part.casefold() == 'evaluation' for part in recorded_audit.parts)
            or not recorded_audit.is_relative_to(recorded_tv3 / 'results/dataset_audit')
            or recorded_audit.parent != recorded_tv3 / 'results/dataset_audit'):
        raise ValueError('Unsafe recorded audit reference')
    audit_path = safe_path(TV3 / recorded_audit.relative_to(recorded_tv3), TV3)
    if digest(audit_path) != manifest['audit_sha256']:
        raise ValueError('Development audit bytes changed')
    source_hashes = {}
    for recorded, expected in manifest['source_sha256'].items():
        source_root, relative = development_reference(recorded)
        if source_root != recorded_dev:
            raise ValueError('Mixed source roots in Development provenance')
        source_hashes[str(TV3 / 'Du_lieu_thu_nghiem/Chia_tap_du_lieu/Development' / relative)] = expected
    samples, audit = inspect_development(TV3 / 'Du_lieu_thu_nghiem', split_path, audit_path)
    # Khi chuyển máy/đổi đường dẫn checkout rồi chạy lại prepare_p_data.py với audit lịch sử,
    # manifest mới ghi current_root thay vì recorded_root cũ; vẫn bắt buộc khớp toàn bộ SHA256 nguồn.
    allowed_roots = {audit['source_binding']['recorded_root'], audit['source_binding']['current_root']}
    if (str(recorded_dev.parents[1]) not in allowed_roots
            or audit['source_sha256'] != source_hashes):
        raise ValueError('Source Development differs from the derived manifest')
    return manifest, samples


class DevelopmentTrainer(PTrainer):
    """Giữ nguyên loop/loss/optimizer/EMA; chỉ thay validation/selector/export của P."""

    def __init__(self, *args, val_samples, record, **kwargs):
        self.val_samples, self.record = val_samples, record
        self.history, self.selected_path, self.selected_epoch = [], None, None
        self.selected_score, self.optimizer_steps = None, 0
        self.started = perf_counter()
        super().__init__(*args, **kwargs)

    def optimizer_step(self):
        if torch.get_num_threads() != self.record['threads']:
            raise ValueError('Effective CPU threads differ from recorded training config')
        super().optimizer_step()
        self.optimizer_steps += 1

    def validate(self):
        if torch.get_num_threads() != self.record['threads']:
            raise ValueError('Effective CPU threads changed before validation')
        model = self.ema.ema.float().eval()
        predictor = PDetector(model, allow_technical=True)
        predictions = []
        for sample in self.val_samples:
            path = allowed_source(sample.image_path, TV3 / 'Du_lieu_thu_nghiem/Chia_tap_du_lieu/Development')
            image = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
            predictions.append({'image_id': sample.image_id, **predictor.predict(image)})
        overall = evaluate_detections(self.val_samples, predictions)['overall']
        score, epoch = overall['map50'], self.epoch + 1
        if not torch.isfinite(self.loss).all() or not all(math.isfinite(float(v)) for v in self.tloss.values()):
            raise ValueError('Nonfinite training loss; refusing checkpoint')
        if any(not torch.isfinite(v).all() for v in model.state_dict().values()):
            raise ValueError('Nonfinite EMA tensors; refusing checkpoint')
        selected = is_better(score, self.selected_score)
        row = {'epoch': epoch, 'train_loss': {k: float(v) for k,v in self.tloss.items()},
               'validation_ap50_diagnostic': score, 'validation_ap50_95_diagnostic': overall['map50_95'],
               'optimizer_steps': self.optimizer_steps, 'ema_updates': self.ema.updates,
               'learning_rates': [float(g['lr']) for g in self.optimizer.param_groups],
               'selected': selected, 'elapsed_seconds': perf_counter() - self.started}
        with (self.save_dir.parent / 'history.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row) + '\n')
        self.history.append(row)
        if selected:
            self.selected_score, self.selected_epoch = float(score), epoch
            self.selected_path = self.save_dir.parent / f'best_epoch_{epoch:03d}.pt'
            save_checkpoint(self.selected_path, model, training_metadata=self.training_metadata(epoch))
        print(f'P epoch {epoch}/{self.epochs}: shared AP50 diagnostic={score:.6f}, selected={selected}', flush=True)
        self.best_fitness = self.selected_score
        return {'metrics/common_AP50': float(score), 'metrics/common_AP50_95': overall['map50_95']}, float(score)

    def training_metadata(self, epoch):
        """Metadata của EMA epoch này; metric là tuning diagnostic, chưa nghiệm thu."""
        return dict(self.record, epoch=epoch, optimizer_steps=self.optimizer_steps,
                    ema_updates=self.ema.updates, validation=self.history[-1], weights='EMA_FP32')

    def save_model(self):
        # Bundle P độc quyền theo epoch được lưu trong validate; không ghi native last/best đè nhau.
        return False

    def final_eval(self):
        # Đã dùng common evaluator trên18val mỗi epoch; không chạy native final_eval/fuse khác pipeline.
        if self.selected_path is None:
            raise ValueError('Training finished without a selected checkpoint')


def _training_options(data_dir: Path, output: Path, *, epochs: int, imgsz: int,
                      batch: int, seed: int) -> dict[str, object]:
    """Các override hiện hữu; tạo dict/list mới cho mỗi lượt, không đổi ngân sách.

    CLAHE thuộc PDataset, không dùng augmentation CLAHE thứ hai của thư viện.
    Giữ augmentation ngẫu nhiên OFF để chỉ biến thể PConfig thay đổi trong E2.
    """
    return {
        'model': str(ULTRA_ROOT / 'cfg/models/v8/yolov8s.yaml'), 'task': 'detect',
        'data': str(data_dir / 'data.yaml'), 'epochs': epochs, 'imgsz': imgsz, 'batch': batch,
        'seed': seed, 'device': 'cpu', 'workers': 0, 'deterministic': True, 'optimizer': 'AdamW',
        'lr0': .001, 'lrf': .1, 'weight_decay': .0005, 'freeze': 0, 'nbs': batch,
        'amp': False, 'patience': 0, 'pretrained': False, 'project': str(output), 'name': 'trainer',
        'exist_ok': False, 'plots': False, 'val': True, 'cache': False, 'save': False, 'resume': False,
        'conf': .001, 'iou': .5, 'max_det': 100, 'multi_scale': 0., 'warmup_epochs': 3., 'augmentations': [],
        'hsv_h': 0., 'hsv_s': 0., 'hsv_v': 0., 'bgr': 0., 'mosaic': 0., 'close_mosaic': 0,
        'mixup': 0., 'cutmix': 0., 'copy_paste': 0., 'degrees': 0., 'translate': 0.,
        'scale': 0., 'shear': 0., 'perspective': 0., 'flipud': 0., 'fliplr': 0.,
    }


def _verify_checkpoint_predictions(best: Path, selected: Path, samples) -> tuple[tuple[str, ...], list[dict]]:
    """Kiểm reload và API trên ba ID Development cố định, không chọn ảnh theo kết quả."""
    loaded = load_checkpoint(best)
    original = load_checkpoint(selected)
    image_ids = ('Japan_000070', 'Japan_000087', 'Japan_000345')
    predictions = []
    for image_id in image_ids:
        sample = next(sample for sample in samples if sample.image_id == image_id)
        path = allowed_source(sample.image_path, TV3 / 'Du_lieu_thu_nghiem/Chia_tap_du_lieu/Development')
        image = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
        predicted = loaded.predict(image)
        if predicted != original.predict(image) or predicted != loaded.predict(image):
            raise ValueError('Checkpoint reload/repeated predictions differ')
        # Evaluator chung kiểm schema/box; không xuất chỉ số accuracy của ba ảnh này.
        evaluate_detections([sample], [{'image_id': image_id, **predicted}])
        predictions.append({'image_id': image_id, **predicted})
    return image_ids, predictions


def run_training(data_dir, pretrained, output, *, epochs=20, imgsz=640, batch=4, seed=42, p_config=None):
    """Fine-tune một PConfig all-ON bằng pretrained đã xác minh, trả metadata kết quả.

    Chỉ raw Development45/18, output mới trong TV3; lỗi config xảy ra trước đọc
    dữ liệu/tạo output. Runtime OFF thuộc PDetector, không là chế độ train khác.
    PTrainer giữ nguyên CLAHE trước resize, graph CA/P3, loss và optimizer loop.
    """
    config = PConfig(imgsz=imgsz) if p_config is None else p_config
    if not isinstance(config, PConfig):
        raise TypeError('p_config must be a PConfig')
    if type(imgsz) is not int or config.imgsz != imgsz:
        raise ValueError('PConfig imgsz must match training imgsz')
    if not all((config.enable_c_block, config.enable_clahe, config.enable_ca)):
        raise ValueError('Fine-tuning requires enable_c_block, enable_clahe and enable_ca=True; '
                         'use PDetector for runtime toggles')
    output = safe_input_path(output, must_exist=False)
    if output.exists():
        raise FileExistsError(output)
    if not any(output.is_relative_to(TV3 / p) for p in ('results','.cache')):
        raise ValueError('Training output must be a fresh TV3 results/.cache directory')
    if any(type(v) is not int or v <= 0 for v in (epochs,batch)) or type(seed) is not int or seed < 0:
        raise ValueError('Invalid epochs/batch/seed')
    data_dir, pretrained = safe_input_path(data_dir), Path(pretrained).absolute()
    manifest, samples = verify_data(data_dir)
    # Kiểm chứng relocation không sửa data.yaml lịch sử. Native trainer cần bản
    # export mới ghi đúng root hiện tại, tránh tự tìm hoặc đọc đường máy cũ.
    data_yaml = yaml.safe_load(safe_path(data_dir / 'data.yaml', data_dir).read_text())
    if Path(data_yaml['path']).absolute() != data_dir:
        raise ValueError('Data YAML records another root; prepare a new derived dataset before training')
    p01 = TV3 / 'docs/proposed_method/P01_theory.md'
    p01_hash = digest(p01)
    torch.set_num_threads(4)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    model = PModel(config)
    transfer = initialize_pretrained(model, pretrained)
    ca_before = {k:v.detach().clone() for k,v in model.model[22].named_parameters()}
    options = _training_options(data_dir, output, epochs=epochs, imgsz=imgsz, batch=batch, seed=seed)
    output.mkdir(parents=True,exist_ok=False)
    selection = {'metric':'shared COCO AP50 on 18 inner-validation', 'tie_break':'earliest epoch',
                 'official_metrics':False, 'precision_recall_f1_confidence_selected':False}
    source_files = [Path(__file__), *sorted((TV3 / 'src/proposed_method').glob('*.py')),
                    REPO / 'TV2/src/detector_metrics.py',REPO / 'TV2/src/dataset.py']
    record = {'created_at':datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(),
              'architecture':'YOLOv8-s+CLAHE(LAB/L)+CA(P3,node22)', 'p_config':asdict(config),
              'pretrained':transfer, 'train_options':options, 'selection':selection,
              'split':'Development','split_ids':manifest['split_ids'], 'manifest_sha256':digest(data_dir / 'manifest.json'),
              'p01_sha256':p01_hash, 'execution_argv':sys.argv,
              'source_sha256':{str(p.relative_to(REPO)):digest(p) for p in source_files},
              'git_head':subprocess.check_output(['git','-C',str(REPO),'rev-parse','HEAD'],text=True).strip(),
              'packages':{k:importlib.metadata.version(k) for k in ('torch','ultralytics','numpy','opencv-python','pycocotools')},
              'seed':seed,'threads':4, 'evaluation_content_read':False}
    write_json(output / 'dataset_manifest.json', manifest)
    settings.update({k:False for k in ('sync','clearml','comet','dvc','mlflow','raytune','tensorboard','wandb')})
    # Font local chỉ phục vụ library dataset checks; tránh tự tải dependency khi training offline.
    from matplotlib import font_manager
    import shutil
    font = TV3 / '.cache/ultralytics/Arial.ttf'
    if not font.exists():
        shutil.copyfile(font_manager.findfont('DejaVu Sans'),font)
    val_ids = set(manifest['split_ids']['val_ids'])
    trainer = DevelopmentTrainer(overrides=options, p_config=config,
                                 val_samples=[s for s in samples if s.image_id in val_ids], record=record)
    # select_device trong native constructor reset threads; khóa lại trước mọi forward train.
    torch.set_num_threads(4)
    record['effective_threads'] = torch.get_num_threads()
    if record['effective_threads'] != record['threads']:
        raise ValueError('Could not apply the declared CPU thread count')
    write_json(output / 'training_config.json', record)
    write_json(output / 'resolved_trainer_args.json',vars(trainer.args))
    trainer.model = model
    trainer.train()
    if len(trainer.history) != epochs or trainer.optimizer_steps <= 0:
        raise ValueError('Training did not complete the requested epoch/optimizer budget')
    ca_parameter_updates = {k:not torch.equal(v,ca_before[k]) for k,v in model.model[22].named_parameters()}
    ca_updated = any(ca_parameter_updates.values())
    if not ca_updated:
        raise ValueError('CA did not update during fine-tuning')
    last = output / 'last.pt'
    save_checkpoint(last,trainer.ema.ema.float().eval(),training_metadata=trainer.training_metadata(epochs))
    best = output / 'best.pt'
    shutil.copyfile(trainer.selected_path,best)
    image_ids, predictions = _verify_checkpoint_predictions(best, trainer.selected_path, samples)
    verify_data(data_dir)
    if digest(p01)!=p01_hash or any(digest(REPO / p)!=h for p,h in record['source_sha256'].items()):
        raise ValueError('P01/source changed during training')
    result = {'status':'trained_development', 'epochs_completed':epochs,'optimizer_steps':trainer.optimizer_steps,
              'effective_threads':torch.get_num_threads(),'ca_parameter_updates':ca_parameter_updates,
              'ca_updated':ca_updated,'source_inputs_unchanged':True,'best_epoch':trainer.selected_epoch,
              'best_checkpoint':str(best),'last_checkpoint':str(last), 'best_sha256':digest(best),
              'last_sha256':digest(last),'checkpoint_reload_predict_equal':True,
              'best_validation_ap50_diagnostic':trainer.selected_score,'official_metrics':False,
              'evaluation_content_read':False,'prediction_check_ids':list(image_ids)}
    write_json(output / 'development_predict_checks.json',predictions)
    write_json(output / 'training_result.json',result)
    print(json.dumps(result,ensure_ascii=False),flush=True)
    return result


def _load_p_config(path: Path) -> PConfig:
    """JSON chỉ chứa PConfig; kiểm path trước đọc, đổi grid JSON list sang tuple."""
    config_path = safe_path(path.absolute(), TV3)
    values = json.loads(config_path.read_text())
    if 'tile_grid_size' in values:
        values['tile_grid_size'] = tuple(values['tile_grid_size'])
    return PConfig(**values)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--pretrained', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--epochs', type=int, default=20)
    parser.add_argument('--imgsz', type=int, default=640)
    parser.add_argument('--batch', type=int, default=4)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--p-config', type=Path, help='JSON PConfig, all components enabled; no parameter sweep')
    args = parser.parse_args()
    config = _load_p_config(args.p_config) if args.p_config else None
    run_training(args.data, args.pretrained, args.output, epochs=args.epochs, imgsz=args.imgsz,
                 batch=args.batch, seed=args.seed, p_config=config)


if __name__=='__main__':
    main()
