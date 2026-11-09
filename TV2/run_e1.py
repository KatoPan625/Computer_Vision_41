"""Run frozen ABCP on Evaluation only after explicit protocol and caller authorization."""

import argparse
import csv
from datetime import datetime
import importlib.metadata
import json
from math import isfinite
from numbers import Real
from pathlib import Path

from freeze_tv2 import checked_path, file_hash, PACKAGES
from run_detectors import (WORKSPACE, load_config, load_predictor, draw_detection,
                           write_json, write_metrics)
from src.dataset import load_samples
from src.detector_data import CLASSES
from src.image_io import read_image, write_csv, write_image


REQUIRED_SOURCES = (
    'TV2/run_e1.py', 'TV2/run_detectors.py', 'TV2/freeze_tv2.py',
    'TV2/src/dataset.py', 'TV2/src/image_io.py', 'TV2/src/detector_data.py',
    'TV2/src/detector_metrics.py', 'TV2/src/box_utils.py',
    'TV2/src/yolo_baseline.py', 'TV2/src/faster_rcnn_baseline.py',
    'TV3/src/proposed_method/detector.py', 'TV3/src/proposed_method/preprocessing.py',
    'TV3/src/proposed_method/attention.py', 'TV3/src/proposed_method/clahe.py',
    'TV2/requirements.txt', 'TV2/requirements-detectors.txt',
)
INFERENCE = {'score_floor': .001, 'nms_iou': .5, 'max_detections': 100}


def verify_inputs(project, hashes):
    if not isinstance(hashes, dict) or not hashes:
        raise ValueError('Protocol needs input_sha256')
    # Validate every entry before opening any of the referenced files.
    paths = {}
    for name, expected in hashes.items():
        if (not isinstance(name, str) or Path(name).is_absolute()
                or not isinstance(expected, str) or len(expected) != 64
                or any(value not in '0123456789abcdef' for value in expected)):
            raise ValueError('Invalid frozen input path or SHA256')
        paths[name] = checked_path(project, name)
    for name, path in paths.items():
        if not path.is_file() or file_hash(path) != hashes[name]:
            raise ValueError(f'Frozen input changed or missing: {name}')


def preflight(protocol_path, project=WORKSPACE):
    """Check only frozen non-Evaluation inputs; does not grant Evaluation access."""
    project = Path(project).resolve()
    protocol_path = checked_path(project, protocol_path)
    protocol_hash = file_hash(protocol_path)
    protocol = json.loads(protocol_path.read_text(encoding='utf-8'))
    if (not isinstance(protocol, dict) or type(protocol.get('schema')) is not int
            or protocol.get('schema') != 1 or protocol.get('classes') != list(CLASSES)
            or protocol.get('inference') != INFERENCE):
        raise ValueError('Unsupported E1 class or inference protocol')
    metric = protocol.get('metrics', {})
    if (not isinstance(metric, dict) or metric.get('backend') != 'pycocotools' or metric.get('version') != '2.0.11'
            or metric.get('fallback_allowed') is not False
            or metric.get('iou_threshold') != .5 or metric.get('max_dets') != 100):
        raise ValueError('E1 requires the frozen pycocotools 2.0.11 metric protocol')
    versions = protocol.get('environment_versions', {})
    if not isinstance(versions, dict) or any(versions.get(name) != importlib.metadata.version(name) for name in PACKAGES):
        raise ValueError('Installed environment differs from frozen versions')
    if versions.get('pycocotools') != '2.0.11':
        raise ValueError('pycocotools 2.0.11 is required')
    models = protocol.get('models', [])
    if (not isinstance(models, list) or len(models) != 4
            or any(not isinstance(model, dict) for model in models)
            or sorted(model.get('model_id', '') for model in models) != list('ABCP')):
        raise ValueError('Exactly one model each A/B/C/P is required')
    hashes = protocol.get('input_sha256', {})
    if not isinstance(hashes, dict):
        raise ValueError('Protocol needs input_sha256 mapping')
    required = set(REQUIRED_SOURCES)
    required.update(protocol['development'][key] for key in ('canonical_split','manifest'))
    for model in models:
        required.update((model['config'], model['checkpoint']))
    if not required <= hashes.keys():
        raise ValueError('Protocol does not cover all inference sources/configs/checkpoints')
    verify_inputs(project, hashes)
    configs = {}
    for model in models:
        confidence = model.get('confidence_threshold')
        if isinstance(confidence, bool) or not isinstance(confidence, Real) or not isfinite(confidence) or not 0 <= confidence <= 1:
            raise ValueError('Model confidence must be finite in [0,1]')
        config = load_config(checked_path(project, model['config']))
        if (config['inference'] != protocol['inference']
                or config['metrics'] != {'confidence_threshold': model['confidence_threshold'],
                                         'iou_threshold': .5, 'max_dets': 100}
                or hashes[model['checkpoint']] != model['checkpoint_sha256']):
            raise ValueError('Model config/checkpoint differs from frozen protocol')
        configs[model['model_id']] = config
    split = json.loads(checked_path(project, protocol['development']['canonical_split']).read_text(encoding='utf-8'))
    manifest = json.loads(checked_path(project, protocol['development']['manifest']).read_text(encoding='utf-8'))
    if (manifest.get('split') != 'Development' or manifest.get('classes') != list(CLASSES)
            or any(split[key] != manifest['split_ids'][key] for key in ('train_ids','val_ids'))
            or set(split['train_ids']) & set(split['val_ids'])):
        raise ValueError('Locked Development split/manifest differs')
    if file_hash(protocol_path) != protocol_hash:
        raise ValueError('Protocol changed during preflight')
    return protocol, protocol_hash, configs, manifest


def run_e1(protocol_path, output, *, authorize_evaluation=False, project=WORKSPACE):
    if authorize_evaluation is not True:
        raise ValueError('Explicit Evaluation authorization is required before any input I/O')
    project = Path(project).resolve()
    protocol_path = checked_path(project, protocol_path)
    protocol, protocol_hash, configs, manifest = preflight(protocol_path, project)
    if (protocol.get('status') != 'ready_for_e1' or protocol.get('final_freeze') is not True
            or protocol.get('evaluation_authorized') is not True
            or not isinstance(protocol.get('authorization_evidence'), str)
            or not protocol['authorization_evidence'].strip()):
        raise ValueError('Frozen protocol needs recorded Evaluation authorization')
    output = checked_path(project, output)
    results_root = project/'results'
    if output == results_root or not output.is_relative_to(results_root):
        raise ValueError('E1 output must be a new child of project/results')
    if output.exists():
        raise FileExistsError(f'Choose a new E1 output: {output}')
    expected = protocol['future_e1']['expected_images_declared']
    if type(expected) is not int or expected < 1:
        raise ValueError('Expected Evaluation image count must be positive')
    data_root = project/'Du_lieu_thu_nghiem'
    evaluation_root = data_root/'Chia_tap_du_lieu/Evaluation'
    samples = load_samples(data_root, 'Evaluation', CLASSES)
    if len(samples) != expected:
        raise ValueError('Evaluation image count differs from declared protocol')
    development_ids = set(manifest['split_ids']['train_ids']) | set(manifest['split_ids']['val_ids'])
    development_ids.update(row['image_id'] for row in manifest['samples'])
    development_hashes = {row['image_sha256'] for row in manifest['samples']}
    sample_hashes = {}
    for sample in samples:
        if sample.image_id in development_ids:
            raise ValueError('Evaluation image ID overlaps Development')
        for path in (sample.image_path, sample.annotation_path):
            if not path.resolve().is_relative_to(evaluation_root):
                raise ValueError('Evaluation sample escapes its source directory')
            sample_hashes[path] = file_hash(path)
        if sample_hashes[sample.image_path] in development_hashes:
            raise ValueError('Evaluation image bytes overlap Development')
        image = read_image(sample.image_path)
        if image.shape[:2] != (sample.height, sample.width):
            raise ValueError('Decoded image dimensions differ from XML')
    output.mkdir(parents=True, exist_ok=False)
    summaries, classes, images, failures, model_results = [], [], [], [], {}
    for model in protocol['models']:
        model_id = model['model_id']
        config = configs[model_id]
        predict, method = load_predictor(model_id, checked_path(project, model['checkpoint']),
                                         config, manifest['split_ids'])
        predictions = []
        for sample in samples:
            image = read_image(sample.image_path)
            predictions.append({'image_id': sample.image_id, **predict(image)})
        if any(len(row['scores']) > 100 or any(score < .001 for score in row['scores'])
               for row in predictions):
            raise ValueError('Predictions violate frozen score floor/detection cap')
        folder = output/model_id
        folder.mkdir()
        result = write_metrics(folder/'metrics', samples, predictions, config['metrics'])
        write_json(folder/'predictions.json', predictions)
        (folder/'overlays').mkdir()
        for sample, prediction in zip(samples, predictions):
            write_image(folder/'overlays'/(sample.image_id+'.png'),
                        draw_detection(read_image(sample.image_path), sample, prediction,
                                       config['metrics']['confidence_threshold']))
        metadata = {'model_id': model_id, 'split': 'Evaluation',
                    'config_sha256': protocol['input_sha256'][model['config']],
                    'checkpoint_sha256': model['checkpoint_sha256'],
                    'prediction_sha256': file_hash(folder/'predictions.json')}
        summaries.extend(dict(row, **metadata) for row in result['by_stratum']+[result['overall']])
        classes.extend(dict(row, **metadata) for row in result['by_class'])
        images.extend(dict(row, **metadata) for row in result['per_image'])
        failures.extend(dict(row, **metadata) for row in result['per_image'] if row['fp']+row['fn'] > 0)
        write_json(folder/'method.json', method)
        model_results[model_id] = result['overall']
    write_csv(output/'e1_results.csv', summaries)
    write_csv(output/'e1_by_class.csv', classes)
    write_csv(output/'e1_per_image.csv', images)
    write_csv(output/'failure_candidates.csv', failures)
    if not failures:
        with (output/'failure_candidates.csv').open('w', encoding='utf-8-sig', newline='') as stream:
            csv.DictWriter(stream, fieldnames=list(images[0])).writeheader()
    verify_inputs(project, protocol['input_sha256'])
    if file_hash(protocol_path) != protocol_hash:
        raise ValueError('Protocol changed during E1; output is incomplete')
    for path, expected_hash in sample_hashes.items():
        if file_hash(path) != expected_hash:
            raise ValueError('Evaluation input changed during E1; output is incomplete')
    if load_samples(data_root, 'Evaluation', CLASSES) != samples:
        raise ValueError('Evaluation membership or parsed labels changed during E1; output is incomplete')
    receipt = {'status': 'complete', 'split': 'Evaluation', 'models': model_results,
               'created_at': datetime.now().astimezone().isoformat(),
               'protocol_sha256': protocol_hash, 'input_sha256': protocol['input_sha256'],
               'evaluation_input_sha256': {path.relative_to(project).as_posix(): digest
                                            for path, digest in sample_hashes.items()},
               'environment_versions': protocol['environment_versions'],
               'authorization_evidence': protocol['authorization_evidence'],
               'source_inputs_unchanged': True,
               'note': 'Failure candidates require human analysis; no training or threshold selection.'}
    write_json(output/'run_config.json', receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--protocol', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--authorize-evaluation', action='store_true')
    args = parser.parse_args()
    try:
        result = run_e1(args.protocol, args.output, authorize_evaluation=args.authorize_evaluation)
    except (OSError, ValueError, ImportError, KeyError, TypeError) as error:
        parser.exit(1, f'Error: {error}\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
