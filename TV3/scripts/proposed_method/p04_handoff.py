"""Cấu hình và snapshot candidate P04; không thực thi E2–E4 hay khóa khoa học."""

import argparse
from dataclasses import asdict
from datetime import datetime
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
from zoneinfo import ZoneInfo

TV3 = Path(__file__).resolve().parents[2]
REPO = TV3.parent
sys.path.insert(0, str(REPO))

from TV3.scripts.proposed_method.export_p03 import digest, safe_path
from TV3.scripts.proposed_method.finetune_p import verify_data
from TV3.scripts.proposed_method.prepare_p_data import safe_input_path
from TV3.src.proposed_method.detector import load_checkpoint
from TV3.src.proposed_method.inspection import PARAMETER_REFERENCE
from TV3.src.proposed_method.preprocessing import PConfig

REGISTRY = TV3 / 'configs/p04_variants.json'
INTEGRATION = TV3 / 'configs/p04_integration_contract.json'
DATA = TV3 / 'derived/p02_development_v1'
PACKAGES = ('torch', 'ultralytics', 'opencv-python', 'numpy', 'pycocotools')
FLAGS = {'enable_clahe', 'enable_ca', 'enable_c_block'}


def expand_variants(registry):
    """Mỗi survey đổi đúng một tham số đã đăng ký trong P01; không chạy sweep."""
    values = dict(registry['base'])
    values['tile_grid_size'] = tuple(values['tile_grid_size'])
    base = PConfig(**values)
    if base != PConfig():
        raise ValueError('Registry base must retain the current P default')
    configs = {}
    for name, overrides in registry['variants'].items():
        if not name or not name.replace('_', '').isalnum():
            raise ValueError('Unsafe variant name')
        configs[name] = PConfig(**{**values, **overrides})
    if configs.get('full') != base:
        raise ValueError('Missing unmodified full variant')
    used = {'full'}
    for field in ('clip_limit', 'reduction'):
        names = registry['surveys'][field]
        if [getattr(configs[n], field) for n in names] != PARAMETER_REFERENCE[field]['survey']:
            raise ValueError('Survey must match the P01 parameter domain')
        for name in names:
            if any(v != asdict(base)[k] for k, v in asdict(configs[name]).items() if k != field):
                raise ValueError('Survey must change only one factor')
        used.update(names)
    for name, flags in {'clahe_off': {'enable_clahe': False}, 'ca_off': {'enable_ca': False},
                        'both_off': {'enable_clahe': False, 'enable_ca': False}}.items():
        if configs.get(name) != PConfig(**{**values, **flags}):
            raise ValueError('Ablation must change only its named toggles')
        used.add(name)
    if set(configs) != used:
        raise ValueError('Unspecified variants require a separately confirmed design')
    return configs


def checkpoint_reuse(config, trained_config):
    """Shape-compatible clip changes still require matching train preprocessing."""
    return all(v == asdict(trained_config)[k] for k, v in asdict(config).items() if k not in FLAGS)


def write_json(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def source_files() -> list[Path]:
    """Include pipeline modules, tests and their declared read-only dependencies.

    Only named source/config folders are enumerated. New CLAHE or dataset-guard
    modules are included automatically; dataset/results trees are never scanned.
    """
    paths = [TV3 / 'README.md', TV3 / 'requirements.txt',
             TV3 / 'requirements-lock-linux-cpu.txt', TV3 / 'tests/conftest.py',
             TV3 / 'docs/proposed_method/P01_theory.md',
             TV3 / 'docs/proposed_method/P04_plan.md',
             TV3 / 'reports/proposed_method/p04_sheet_snapshot_20261108.json']
    handoff = safe_input_path(TV3 / 'docs/proposed_method/P04_handoff.md', must_exist=False)
    if handoff.exists():
        paths.append(handoff)
    for folder, pattern in [('src/proposed_method', '*.py'), ('scripts/proposed_method', '*.py'),
                            ('tests/proposed_method', '*.py'), ('configs', '*.json')]:
        directory = safe_input_path(TV3 / folder)
        paths.extend(sorted(directory.glob(pattern)))
    # requirements.txt includes TV2's detector pins and their base requirements.
    # finetune_p imports detector_metrics -> box_utils; prepare_p_data imports
    # dataset/detector_data -> image_io. Preserve those external sources read-only.
    paths.extend(REPO / name for name in ('TV2/docs/detector_protocol.md', 'TV2/docs/p_handoff_contract.md',
                                         'TV2/requirements-detectors.txt', 'TV2/requirements.txt',
                                         'TV2/src/detector_metrics.py', 'TV2/src/box_utils.py',
                                         'TV2/src/dataset.py', 'TV2/src/detector_data.py', 'TV2/src/image_io.py',
                                         'TV2/reports/tv2_development/split.json'))
    return [safe_path(p, REPO) for p in paths]


def create_candidate(training, training_source, output, *, data=DATA):
    """Link checkpoint/log thật và snapshot source, luôn chờ dependency nghiệm thu.

    Checkpoint/dataset được tham chiếu bằng hash, không nhân bản dữ liệu lớn.
    Archive training_source phải khớp hash nguồn đã ghi TRƯỚC lượt train gốc.
    """
    training, training_source, output = map(lambda p: Path(p).absolute(), (training, training_source, output))
    output = safe_input_path(output, must_exist=False)
    if not any(output.is_relative_to(TV3 / p) for p in ('results', '.cache')):
        raise ValueError('Output must be a new TV3 results/.cache directory')
    if output.exists():
        raise FileExistsError(output)
    if any(not p.is_relative_to(TV3) for p in (training, training_source)):
        raise ValueError('Training inputs and source archive must be under TV3')
    training, training_source = map(safe_input_path, (training, training_source))
    config_path = safe_path(training / 'training_config.json', TV3)
    result_path = safe_path(training / 'training_result.json', TV3)
    config, result = (json.loads(p.read_text()) for p in (config_path, result_path))
    checkpoint = safe_path(training / 'best.pt', TV3)
    if result.get('status') != 'trained_development' or digest(checkpoint) != result.get('best_sha256'):
        raise ValueError('Require a real Development training result and its best checkpoint')
    detector = load_checkpoint(checkpoint)
    if json.loads(json.dumps(asdict(detector.config))) != config['p_config']:
        raise ValueError('Checkpoint and recorded training config differ')
    data = safe_input_path(data)
    manifest, _ = verify_data(data)
    if digest(Path(data) / 'manifest.json') != config['manifest_sha256'] or manifest['split_ids'] != config['split_ids']:
        raise ValueError('Development dataset differs from training')
    p01 = TV3 / 'docs/proposed_method/P01_theory.md'
    if digest(p01) != config['p01_sha256']:
        raise ValueError('P01 changed after training')
    from hashlib import sha256
    prereg = p01.read_bytes().split(b'<!-- BEGIN PREREGISTRATION P01-v1.0 -->')[1].split(
        b'<!-- END PREREGISTRATION P01-v1.0 -->')[0]
    originals = {}
    for relative, expected in config['source_sha256'].items():
        path = safe_path(training_source / relative, TV3)
        if digest(path) != expected:
            raise ValueError(f'Original training source changed: {relative}')
        originals[relative] = path
        # Launcher may evolve; inference/trainer core must match the trained version.
        if '/src/' in relative and digest(safe_path(REPO / relative, REPO)) != expected:
            raise ValueError(f'Trained core source changed: {relative}')
    configs = expand_variants(json.loads(REGISTRY.read_text()))
    metadata = [config_path, result_path] + [safe_path(training / name, TV3) for name in
                ('history.jsonl', 'resolved_trainer_args.json', 'dataset_manifest.json',
                 'development_predict_checks.json')]
    log = training.parent / 'training.log'
    if log.exists():
        metadata.append(safe_path(log, TV3))
    files = source_files() + metadata + [checkpoint, safe_path(Path(data) / 'manifest.json', TV3)] + list(originals.values())
    hashes = {str(p.relative_to(REPO)): digest(p) for p in files}
    external = json.loads(INTEGRATION.read_text())
    output.mkdir(parents=True, exist_ok=False)
    for path in source_files():
        dest = output / 'snapshot' / path.relative_to(REPO)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
    for relative, path in originals.items():
        dest = output / 'training_source' / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
    (output / 'training_metadata').mkdir()
    for path in metadata:
        shutil.copyfile(path, output / 'training_metadata' / path.name)
    (output / 'variants').mkdir()
    for name, variant in configs.items():
        write_json(output / 'variants' / f'{name}.json', asdict(variant))
    record = {'status': 'candidate_pending_dependencies', 'scientific_freeze': False, 'p04_complete': False,
              'created_at': datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(),
              'git_base_head': subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip(),
              'version_identity': 'base Git HEAD plus exact working-tree file SHA256; no new commit',
              'checkpoint': str(checkpoint.relative_to(REPO)), 'checkpoint_sha256': digest(checkpoint),
              'training_config': str(config_path.relative_to(REPO)), 'training_source_sha256': config['source_sha256'],
              'training_source_archive': str(training_source.relative_to(REPO)),
              'data': str(data.relative_to(REPO)), 'split': 'Development',
              'train_count': 45, 'validation_count': 18,
              'p01_preregistration_sha256': sha256(prereg).hexdigest(),
              'external_inputs': external, 'official_metrics': False,
              'validation_backend_used': 'TV2/src/detector_metrics.py; pycocotools; pending Tiến acceptance',
              'evaluation_content_read': False, 'experiments_executed': [],
              'variants': {name: {'checkpoint_reuse': checkpoint_reuse(v, detector.config),
                                  'readiness': 'runtime_toggle_ready' if checkpoint_reuse(v, detector.config)
                                  else 'requires_matching_variant_finetune'} for name, v in configs.items()},
              'packages': {name: importlib.metadata.version(name) for name in PACKAGES},
              'source_inventory': [str(p.relative_to(REPO)) for p in source_files()],
              'files_sha256': hashes,
              'bundle_sha256': {str(p.relative_to(output)): digest(p) for p in sorted(output.rglob('*')) if p.is_file()}}
    write_json(output / 'candidate.json', record)
    verify_candidate(output)
    return record


def verify_candidate(output):
    """Integrity verification within this checkout; PASS never grants acceptance."""
    output = Path(output).absolute()
    record = json.loads(safe_path(output / 'candidate.json', TV3).read_text())
    if record['status'] != 'candidate_pending_dependencies' or record['scientific_freeze'] or record['p04_complete']:
        raise ValueError('Candidate cannot declare final scientific acceptance')
    for root, entries in ((REPO, record['files_sha256']), (output, record['bundle_sha256'])):
        for relative, expected in entries.items():
            path = safe_path(root / relative, root)
            if digest(path) != expected:
                raise ValueError(f'Artifact changed: {relative}')
    if [str(p.relative_to(REPO)) for p in source_files()] != record['source_inventory']:
        raise ValueError('Source inventory changed')
    for name, version in record['packages'].items():
        if importlib.metadata.version(name) != version:
            raise ValueError(f'Package changed: {name}')
    verify_data(REPO / record['data'])
    return {'integrity': 'PASS', 'status': record['status'], 'scientific_freeze': False, 'p04_complete': False}


def verify_locked_production():
    """Verify locked production checkpoint, P01 preregistration, portable 07/11 training archive, and contract."""
    from hashlib import sha256
    checkpoint = safe_path(TV3 / 'results/p02_finetune/20261107T184550+0700/training/best.pt', TV3)
    ckpt_sha = digest(checkpoint)
    expected_ckpt_sha = '972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e'
    if ckpt_sha != expected_ckpt_sha:
        raise ValueError(f'Locked checkpoint SHA256 mismatch: {ckpt_sha}')
    detector = load_checkpoint(checkpoint)
    if detector.config != PConfig():
        raise ValueError(f'Locked checkpoint config differs from default PConfig: {detector.config}')
    archive = safe_input_path(TV3 / 'deliverables/p02_training_source_20261107')
    train_cfg = json.loads(safe_path(archive / 'training_metadata/training_config.json', TV3).read_text(encoding='utf-8'))
    p01 = safe_path(TV3 / 'docs/proposed_method/P01_theory.md', TV3)
    if digest(p01) != train_cfg['p01_sha256']:
        raise ValueError('P01 changed after training')
    prereg = p01.read_bytes().split(b'<!-- BEGIN PREREGISTRATION P01-v1.0 -->')[1].split(
        b'<!-- END PREREGISTRATION P01-v1.0 -->')[0]
    verified_sources = 0
    for relative, expected in train_cfg['source_sha256'].items():
        archived_file = safe_path(archive / relative, TV3)
        if digest(archived_file) != expected:
            raise ValueError(f'Portable training source archive mismatch: {relative}')
        verified_sources += 1
    contract = json.loads(safe_path(INTEGRATION, TV3).read_text(encoding='utf-8'))
    cutoff = contract.get('m04', {}).get('p_confidence')
    if cutoff != 0.30 or contract.get('m04', {}).get('selected_variant') != 'full':
        raise ValueError('Integration contract does not record locked production P')
    return {
        'integrity': 'PASS',
        'status': contract['status'],
        'checkpoint_sha256': ckpt_sha,
        'p01_preregistration_sha256': sha256(prereg).hexdigest(),
        'locked_cutoff': cutoff,
        'training_source_verified_count': verified_sources,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    create = sub.add_parser('create', help='snapshot candidate, no training/evaluation')
    create.add_argument('--training', type=Path, required=True)
    create.add_argument('--training-source', type=Path, required=True)
    create.add_argument('--data', type=Path, default=DATA)
    create.add_argument('--output', type=Path, required=True)
    verify = sub.add_parser('verify', help='verify referenced inputs and copied source/config')
    verify.add_argument('--output', type=Path, required=True)
    sub.add_parser('verify-locked', help='verify locked production P against portable 07/11 archive and contract')
    args = parser.parse_args()
    if args.command == 'verify-locked':
        print(json.dumps(verify_locked_production(), ensure_ascii=True))
        return
    if args.command == 'create':
        create_candidate(args.training, args.training_source, args.output, data=args.data)
    print(json.dumps(verify_candidate(args.output), ensure_ascii=False))


if __name__ == '__main__':
    main()
