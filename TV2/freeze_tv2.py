"""Freeze or verify the current TV2 Development artifacts without opening Evaluation."""

import argparse
from datetime import datetime
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import sys


PROJECT = Path(__file__).resolve().parents[1]
PACKAGES = ('numpy', 'opencv-python', 'torch', 'torchvision', 'ultralytics',
            'pycocotools', 'PyYAML')
SCOPE = ('Development-only as-of snapshot; does not retroactively establish the '
         'exact source code at the original training time. No Evaluation or P.')


def checked_path(project, path):
    project, path = Path(project).resolve(), Path(path)
    if '..' in path.parts or any(part.casefold() == 'evaluation' for part in path.parts):
        raise ValueError('Evaluation and parent-traversal paths are forbidden')
    path = (project / path).resolve()
    if not path.is_relative_to(project) or any(part.casefold() == 'evaluation' for part in path.parts):
        raise ValueError('Path must remain inside the project and outside Evaluation')
    return path


def file_hash(path):
    digest = sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def environment():
    versions = {}
    for name in PACKAGES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return {'python': platform.python_version(), 'executable': sys.executable,
            'platform': platform.platform(), 'machine': platform.machine(),
            'processor': platform.processor() or os.environ.get('PROCESSOR_IDENTIFIER', ''),
            'logical_cpus': os.cpu_count(), 'packages': versions,
            'note': 'Records this interpreter; not a clean-install or retraining check.'}


def source_file(name):
    path = Path(name)
    if path.parts and path.parts[0] == 'TV2':
        path = Path(*path.parts[1:])
    if not path.parts:
        return False
    return ((path.suffix == '.py' and (len(path.parts) == 1 or path.parts[0] in ('src', 'tests', 'scripts')))
            or path.parts[0] == 'configs'
            or (len(path.parts) == 1 and (path.name.startswith('requirements') or path.name == '.python-version')))


def freeze_files(project, output, paths):
    project = Path(project).resolve()
    output = checked_path(project, output)
    if output == project or any(output == project / folder or output.is_relative_to(project / folder)
                                for folder in ('Du_lieu_thu_nghiem', 'derived')):
        raise ValueError('Freeze output must be outside original and derived data')
    if output.exists():
        raise FileExistsError(f'Choose a new output: {output}')
    files = sorted({checked_path(project, path) for path in paths})
    if not files or any(not path.is_file() for path in files):
        raise ValueError('Every freeze input must be an existing file')
    if any(path.is_relative_to(output) for path in files):
        raise ValueError('Output cannot contain its own inputs')
    hashes = {path.relative_to(project).as_posix(): file_hash(path) for path in files}
    snapshot = [name for name in hashes if source_file(name)]
    output.mkdir(parents=True)
    for name in snapshot:
        destination = output / 'snapshot' / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(project / name, destination)
        if file_hash(destination) != hashes[name]:
            raise ValueError(f'Input changed while copying source: {name}')
    for name, expected in hashes.items():
        if file_hash(project / name) != expected:
            raise ValueError(f'Input changed during freeze: {name}')
    manifest = {'schema': 1, 'scope': SCOPE,
                'created_at': datetime.now().astimezone().isoformat(),
                'project_at_creation': str(project), 'environment': environment(),
                'files': hashes, 'snapshot_files': snapshot,
                'notes': ['Source/config/test files are copied under snapshot/. Data, weights and result artifacts are hash-only.',
                          'Keep the project artifacts alongside this manifest. No files are automatically restored or modified by verify.',
                          'Inner-validation selected checkpoints/confidence and is not official E1.']}
    (output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (output / 'README.md').write_text(
        '# TV2 Development — as-of snapshot\n\n' + SCOPE + '\n\n'
        'Verify from the project root (read-only):\n\n'
        '```powershell\n& \'.\\.venv\\Scripts\\python.exe\' -B TV2\\freeze_tv2.py verify --manifest '
        + (output / 'manifest.json').relative_to(project).as_posix() + '\n```\n\n'
        'A zero exit code means the listed bytes still match, not that training has been reproduced.\n', encoding='utf-8')
    return manifest


def verify_freeze(manifest_path, project):
    project = Path(project).resolve()
    manifest_path = checked_path(project, manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest.get('schema') != 1 or not isinstance(manifest.get('files'), dict) or not manifest['files']:
        raise ValueError('Invalid freeze manifest')
    files = manifest['files']
    snapshot = manifest.get('snapshot_files')
    if (not isinstance(snapshot, list) or any(not isinstance(name, str) for name in snapshot)
            or not set(snapshot) <= files.keys()):
        raise ValueError('Invalid snapshot file list')
    # Validate every untrusted entry before reading any referenced file.
    for name, expected in files.items():
        if (not isinstance(name, str) or Path(name).is_absolute()
                or not isinstance(expected, str) or len(expected) != 64
                or any(char not in '0123456789abcdef' for char in expected)):
            raise ValueError('Invalid relative path or SHA256 in manifest')
        checked_path(project, name)
        if name in snapshot:
            checked_path(project, manifest_path.parent / 'snapshot' / name)
    issues = []
    for location, base, names in [('project', project, files),
                                   ('snapshot', manifest_path.parent / 'snapshot', snapshot)]:
        for name in names:
            path = checked_path(project, base / name)
            actual = file_hash(path) if path.is_file() else None
            if actual != files[name]:
                issues.append({'location': location, 'path': name, 'expected_sha256': files[name],
                               'actual_sha256': actual})
    return issues


def collect_source_paths(project):
    """Select TV2 files and shared guides without scanning other members' work."""
    project = Path(project).resolve()
    module = project / 'TV2'
    files = set()
    for folder in (module, module / 'src', module / 'tests', module / 'scripts'):
        files.update(folder.glob('*.py'))
    for pattern in ('configs/*.json', 'requirements*.txt', '.python-version', 'README.md',
                    'docs/*.md', 'reports/tv2_development/*.*', 'reports/tv2_development/cases/*.*',
                    'deliverables/tv2_20261104/*.docx', 'deliverables/tv2_20261104/slides/*.pptx',
                    'deliverables/tv2_20261104/*.json'):
        files.update(module.glob(pattern))
    for pattern in ('README.md', 'CONTRIBUTING.md', '.gitignore', 'archive/legacy_20261104.*',
                    'deliverables/tv2_20261104/*.json',
                    'deliverables/tv2_20261104/_build/build_slides.mjs'):
        files.update(project.glob(pattern))
    return sorted(path for path in files if path.is_file())


def collect_paths(project):
    """Use explicit Development metadata; never recursively discover the data tree."""
    project = Path(project).resolve()
    files = set()

    def add(path, expected=None):
        path = checked_path(project, path)
        if not path.is_file():
            raise FileNotFoundError(path)
        if expected is not None and file_hash(path) != expected:
            raise ValueError(f'Artifact disagrees with recorded SHA256: {path}')
        files.add(path)
        return path

    for path in collect_source_paths(project):
        add(path)
    derived = project / 'derived/detection/development_v1'
    manifest = json.loads(add(derived / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('split') != 'Development' or manifest.get('classes') != ['D00', 'D10', 'D20']:
        raise ValueError('Only the three-class Development manifest is supported')
    add(derived / 'split.json')
    source_root = project / 'Du_lieu_thu_nghiem/Chia_tap_du_lieu/Development'
    for row in manifest['samples']:
        for key, hash_key in [('image_path', 'image_sha256'), ('annotation_path', 'annotation_sha256')]:
            path = checked_path(project, row[key])
            if not path.is_relative_to(source_root):
                raise ValueError('Source must be inside the explicit Development directory')
            add(path, row[hash_key])
        if row['partition'] not in ('train', 'val') or Path(row['image_id']).name != row['image_id']:
            raise ValueError('Invalid derived record path')
        for variant in ('raw', 'clahe'):
            add(derived / variant / 'images' / row['partition'] / (row['image_id'] + '.png'))
            add(derived / variant / 'labels' / row['partition'] / (row['image_id'] + '.txt'))
    for variant in ('raw', 'clahe'):
        add(derived / variant / 'data.yaml')
    sources = project / 'weights/pretrained/sources.json'
    for row in json.loads(add(sources).read_text(encoding='utf-8')):
        add(sources.parent / row['filename'], row['sha256'])
    for model in ('A', 'B', 'C'):
        training = project / 'results/detector_training' / (model + '_run01')
        metadata = json.loads(add(training / 'training_config.json').read_text(encoding='utf-8'))
        add(training / ('best.pt' if model == 'C' else 'best_common_map50.pt'), metadata['best_checkpoint_sha256'])
        add(metadata['initial_weights'], metadata['initial_weights_sha256'])
        add(training / 'experiment.json')
        add(training / ('training_history.csv' if model == 'C' else 'common_validation.csv'))
        runs = [project / 'results/detector_development' / (model + suffix)
                for suffix in ('_run01', '_calibrated01')]
        replay = project / 'results/tv2_integration_20261104' / (model + '_cache_replay02')
        if replay.is_dir():
            runs.append(replay)
        layout_replay = project / 'results/tv2_integration_20261104' / (model + '_layout_replay01')
        if layout_replay.is_dir():
            runs.append(layout_replay)
        for run in runs:
            config = json.loads(add(run / 'run_config.json').read_text(encoding='utf-8'))
            if config.get('split') != 'Development':
                raise ValueError('Only Development run metadata may be frozen')
            add(config['checkpoint'], config['checkpoint_sha256'])
            add(run / 'predictions.json')
            for subset in ('all_development', 'inner_train', 'inner_validation'):
                for filename in ('metrics.json', 'by_stratum.csv', 'by_class.csv', 'per_image.csv'):
                    add(run / subset / filename)
    for folder in ('results/detector_calibration/run01', 'results/detector_summary/final01',
                   'results/detector_summary/clean_20261104', 'results/detector_summary/layout_20261104'):
        for pattern in ('*.json', '*.csv', '*.md', '*.png'):
            for path in (project / folder).glob(pattern):
                add(path)
    return sorted(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('create').add_argument('--output', type=Path, required=True)
    commands.add_parser('verify').add_argument('--manifest', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'create':
            output = checked_path(PROJECT, args.output)
            manifest = freeze_files(PROJECT, output, collect_paths(PROJECT))
            result = {'files': len(manifest['files']), 'snapshot_files': len(manifest['snapshot_files']),
                      'manifest_sha256': file_hash(output / 'manifest.json'), 'scope': SCOPE}
        else:
            issues = verify_freeze(args.manifest, PROJECT)
            result = {'matches': not issues, 'issues': issues}
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return int(bool(issues))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f'Error: {error}\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
