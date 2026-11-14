"""Recompute published E1 metrics from JSON labels/predictions, without images or models."""

import argparse
import csv
import importlib.metadata
import json
from math import isfinite
from numbers import Real
from pathlib import Path, PureWindowsPath
from types import SimpleNamespace

from freeze_tv2 import file_hash
from src.detector_metrics import CLASSES, evaluate_detections
from src.image_io import write_csv


WORKSPACE = Path(__file__).resolve().parent.parent
METADATA = {'model_id', 'split', 'config_sha256', 'checkpoint_sha256', 'prediction_sha256'}
TABLES = {'e1_results.csv': ('summary', ('model_id', 'stratum')),
          'e1_by_class.csv': ('by_class', ('model_id', 'stratum', 'class_id')),
          'e1_per_image.csv': ('per_image', ('model_id', 'image_id'))}


def verify_inputs(report, hashes):
    if not isinstance(hashes, dict) or not hashes:
        raise ValueError('Replay needs input hashes')
    paths = {}
    for name, expected in hashes.items():
        if (not isinstance(name, str) or Path(name).is_absolute() or PureWindowsPath(name).drive
                or '..' in Path(name).parts or '..' in PureWindowsPath(name).parts
                or not isinstance(expected, str) or len(expected) != 64
                or any(char not in '0123456789abcdef' for char in expected)):
            raise ValueError('Invalid relative replay path or SHA256')
        path = (report / name).resolve()
        if not path.is_relative_to(report):
            raise ValueError('Replay path escapes published inputs')
        paths[name] = path
    for name, path in paths.items():
        if not path.is_file() or file_hash(path) != hashes[name]:
            raise ValueError(f'Replay input hash changed or missing: {name}')


def compare_csv(path, expected, identity, hashes):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or set(fields) != set(expected[0]) | METADATA:
            raise ValueError(f'Published CSV fields differ: {path.name}')
        actual = list(reader)
    key = lambda row: tuple(str(row[field]) for field in identity)
    indexed = {key(row): row for row in actual}
    wanted = {key(row): row for row in expected}
    if len(indexed) != len(actual) or len(wanted) != len(expected) or indexed.keys() != wanted.keys():
        raise ValueError(f'Published CSV rows differ or are duplicated: {path.name}')
    for row_id, values in wanted.items():
        row = indexed[row_id]
        if (row.get('split') != 'Evaluation'
                or row.get('prediction_sha256') != hashes[f"predictions/{values['model_id']}.json"]):
            raise ValueError(f'Published CSV provenance differs: {path.name}')
        for field, expected_value in values.items():
            value = row.get(field)
            if isinstance(expected_value, Real):
                try:
                    valid = isfinite(float(value)) and abs(float(value) - expected_value) <= 1e-12
                except (TypeError, ValueError):
                    valid = False
            else:
                valid = value in ('', 'N/A') if expected_value is None else value == expected_value
            if not valid:
                raise ValueError(f'Published CSV metric differs: {path.name}, {row_id}, {field}')


def replay(report_dir, output):
    report, output = Path(report_dir).resolve(), Path(output).resolve()
    if output == report or output.is_relative_to(report) or report.is_relative_to(output):
        raise ValueError('Replay output must be outside published inputs')
    if output.exists():
        raise FileExistsError(f'Choose a new replay output: {output}')
    manifest_path = report / 'e1_replay_manifest.json'
    manifest_hash = file_hash(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if (not isinstance(manifest, dict) or type(manifest.get('schema')) is not int
            or manifest.get('schema') != 1 or manifest.get('split') != 'Evaluation'
            or manifest.get('classes') != list(CLASSES)
            or manifest.get('backend') != 'pycocotools' or manifest.get('version') != '2.0.11'
            or importlib.metadata.version('pycocotools') != '2.0.11'):
        raise ValueError('Unsupported published E1 replay protocol or backend version')
    models = manifest.get('models', [])
    if (not isinstance(models, list) or len(models) != 4
            or any(not isinstance(row, dict) or not isinstance(row.get('model_id'), str) for row in models)
            or sorted(row['model_id'] for row in models) != list('ABCP')):
        raise ValueError('Replay needs exactly one A/B/C/P model')
    hashes = manifest.get('files')
    required = {'evaluation_samples.json', *TABLES, *[f'predictions/{name}.json' for name in 'ABCP']}
    if not isinstance(hashes, dict) or not required <= hashes.keys():
        raise ValueError('Replay manifest does not cover all published inputs')
    verify_inputs(report, hashes)
    values = json.loads((report / 'evaluation_samples.json').read_text(encoding='utf-8'))
    if not isinstance(values, list) or not values or any(not isinstance(row, dict) for row in values):
        raise ValueError('Replay needs a nonempty sample list')
    samples = [SimpleNamespace(**row) for row in values]
    results, expected = {}, {name: [] for name in ('summary', 'by_class', 'per_image')}
    for model in models:
        name = model['model_id']
        predictions = json.loads((report / f'predictions/{name}.json').read_text(encoding='utf-8'))
        result = evaluate_detections(samples, predictions, confidence_threshold=model['confidence_threshold'],
                                     iou_threshold=.5, max_dets=100)
        if any(len(row['scores']) > 100 or any(score < .001 for score in row['scores']) for row in predictions):
            raise ValueError('Published predictions violate score floor or detection cap')
        results[name] = result
        for group, rows in [('summary', result['by_stratum'] + [result['overall']]),
                            ('by_class', result['by_class']), ('per_image', result['per_image'])]:
            expected[group].extend(dict(row, model_id=name) for row in rows)
    for filename, (group, identity) in TABLES.items():
        compare_csv(report / filename, expected[group], identity, hashes)
    output.mkdir(parents=True, exist_ok=False)
    for name, result in results.items():
        folder = output / name
        folder.mkdir()
        (folder / 'metrics.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
        for group in ('by_stratum', 'by_class', 'per_image'):
            write_csv(folder / f'{group}.csv', result[group])
    verify_inputs(report, hashes)
    if file_hash(manifest_path) != manifest_hash:
        raise ValueError('Replay manifest changed during export; output is incomplete')
    receipt = {'status': 'complete', 'scope': 'Published E1 cache/metric replay only',
               'models': list(results), 'images': len(samples), 'manifest_sha256': manifest_hash,
               'published_CSVs_match': True, 'source_inputs_unchanged': True,
               'model_inference_performed': False, 'original_dataset_accessed': False}
    (output / 'verification.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report-dir', type=Path, default=WORKSPACE/'TV2/reports/tv2_e1_20261109')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        results = WORKSPACE / 'results'
        if args.output.resolve() == results or not args.output.resolve().is_relative_to(results):
            raise ValueError('CLI replay output must be a new child of project/results')
        print(json.dumps(replay(args.report_dir, args.output), indent=2))
    except (OSError, ValueError, TypeError, KeyError, ImportError) as error:
        parser.exit(1, f'Error: {error}\n')


if __name__ == '__main__':
    main()
