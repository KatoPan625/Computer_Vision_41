"""Chặn đường dẫn trước I/O ảnh; mọi Development/Evaluation ở đây đều là fixture."""

import builtins
import io
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from TV3.src.proposed_method import training


@pytest.fixture
def discovery(tmp_path):
    """Dùng discovery thật, không khởi tạo label cache hoặc optimizer."""
    dataset = object.__new__(training.PDataset)
    dataset.prefix = ''
    dataset.fraction = 1.0
    dataset.synthetic_fixture_root = tmp_path
    return dataset


@pytest.fixture
def toy(tmp_path):
    images = tmp_path / 'images/train'
    images.mkdir(parents=True)
    image = images / 'sample.png'
    cv2.imwrite(str(image), np.full((24, 40, 3), 72, dtype=np.uint8))
    sealed = tmp_path / 'Evaluation/sealed.png'
    sealed.parent.mkdir()
    sealed.write_bytes(b'fake sealed Evaluation image; never decode')
    return images, image, sealed


@pytest.fixture
def image_reads(monkeypatch):
    """Theo dõi cả speed probe, PIL/OpenCV và NumPy; metadata/list được phép."""
    calls = []
    original_open, original_io_open = builtins.open, io.open

    def record_open(original, file, *args, **kwargs):
        if isinstance(file, (str, os.PathLike)) and Path(file).suffix.lower() == '.png':
            calls.append(str(file))
        return original(file, *args, **kwargs)

    monkeypatch.setattr(builtins, 'open', lambda file, *a, **k: record_open(original_open, file, *a, **k))
    monkeypatch.setattr(io, 'open', lambda file, *a, **k: record_open(original_io_open, file, *a, **k))
    for module, name in ((np, 'fromfile'), (cv2, 'imread'), (cv2, 'imdecode')):
        original = getattr(module, name)

        def observe(*args, original=original, name=name, **kwargs):
            calls.append(name)
            return original(*args, **kwargs)

        monkeypatch.setattr(module, name, observe)
    return calls


@pytest.mark.parametrize('alias', ['image_symlink', 'directory_symlink', 'hardlink', 'list'])
def test_rejects_alias_before_any_image_bytes(discovery, toy, image_reads, alias, symlink_or_skip):
    images, image, sealed = toy
    image.unlink()
    if alias in ('image_symlink', 'list'):
        symlink_or_skip(image, sealed)
    elif alias == 'hardlink':
        image.hardlink_to(sealed)
    else:
        images.rmdir()
        symlink_or_skip(images, sealed.parent, target_is_directory=True)
    source = images
    if alias == 'list':
        source = images.parent.parent / 'train.txt'
        source.write_text('./images/train/sample.png\n', encoding='utf-8')
    with pytest.raises(ValueError):
        discovery.get_img_files(str(source))
    assert image_reads == [], 'Rejected alias was opened by upstream discovery/speed probe'


@pytest.mark.parametrize('namespace', ['Evaluation', 'eVaLuAtIoN', 'Du_lieu_thu_nghiem', 'rawdata'])
def test_rejects_forbidden_lexical_path_before_metadata(discovery, tmp_path, monkeypatch, namespace):
    source = tmp_path / namespace / 'absent.png'
    original_stat, original_lstat = os.stat, os.lstat
    touched = []

    def guarded(original, file, *args, **kwargs):
        if isinstance(file, (str, os.PathLike)) and namespace in Path(file).parts:
            touched.append(str(file))
        return original(file, *args, **kwargs)

    monkeypatch.setattr(os, 'stat', lambda file, *a, **k: guarded(original_stat, file, *a, **k))
    monkeypatch.setattr(os, 'lstat', lambda file, *a, **k: guarded(original_lstat, file, *a, **k))
    with pytest.raises(ValueError):
        discovery.get_img_files(str(source))
    assert touched == [], 'Lexical blocker must run before resolve/stat'


def test_preflights_entire_input_list_before_any_image_read(discovery, toy, image_reads, symlink_or_skip):
    images, image, sealed = toy
    unsafe = images / 'zz_alias.png'
    symlink_or_skip(unsafe, sealed)
    with pytest.raises(ValueError):
        discovery.get_img_files([str(image), str(unsafe)])
    assert image_reads == []


def test_unknown_cache_directory_is_not_a_development_whitelist(discovery, toy, image_reads):
    images, _, _ = toy
    discovery.synthetic_fixture_root = None
    with pytest.raises(ValueError):
        discovery.get_img_files(str(images))
    assert image_reads == []


@pytest.mark.parametrize('buffered', [False, True])
def test_load_image_rechecks_alias_even_before_ram_buffer(discovery, toy, image_reads, buffered,
                                                        symlink_or_skip):
    _, image, sealed = toy
    image.unlink()
    symlink_or_skip(image, sealed)
    discovery.im_files = [str(image)]
    discovery.ims = [np.zeros((4, 4, 3), np.uint8) if buffered else None]
    discovery.im_hw0 = discovery.im_hw = [(4, 4)]
    with pytest.raises(ValueError):
        discovery.load_image(0)
    assert image_reads == []


@pytest.fixture
def audited(tmp_path, monkeypatch, discovery):
    """Manifest đủ 45/18 ID; chỉ tạo một ảnh được chọn, không dùng dữ liệu thật."""
    tv3 = tmp_path / 'project/TV3'
    discovery.synthetic_fixture_root = None
    # Module guard dùng cùng root với training; monkeypatch sau khi import để RED chạy trên bản cũ.
    guard = getattr(training, 'dataset_guard', None)
    if guard is not None:
        monkeypatch.setattr(guard, 'TV3', tv3)
    data = tv3 / 'derived/data'
    image = data / 'images/train/train_00.png'
    image.parent.mkdir(parents=True)
    cv2.imwrite(str(image), np.full((24, 40, 3), 72, np.uint8))
    split = {'train_ids': [f'train_{i:02}' for i in range(45)],
             'val_ids': [f'val_{i:02}' for i in range(18)]}
    frozen = tv3.parent / 'TV2/reports/tv2_development/split.json'
    frozen.parent.mkdir(parents=True)
    frozen.write_text(json.dumps(split))
    rows = [{'image_id': name, 'partition': part, 'derived_image': f'images/{part}/{name}.png',
             'image_path': str(tv3 / f'Du_lieu_thu_nghiem/Chia_tap_du_lieu/Development/tier/{name}.png')}
            for part in ('train', 'val') for name in split[f'{part}_ids']]
    digest = sha256(image.read_bytes()).hexdigest()
    manifest = {'split': 'Development', 'status': 'ready_data_only', 'p_input_stage': 'raw',
                'source_inputs_unchanged': True, 'classes': ['D00', 'D10', 'D20'],
                'split_ids': split, 'samples': rows,
                'source_sha256': {row['image_path']: digest for row in rows},
                'derived_sha256': {row['derived_image']: digest for row in rows}}
    (data / 'manifest.json').write_text(json.dumps(manifest))
    return data, image, manifest


@pytest.mark.parametrize('change', ['unknown_id', 'wrong_partition', 'wrong_split', 'wrong_population', 'missing_manifest'])
def test_requires_audited_development_identity_before_image_read(discovery, audited, image_reads, change):
    data, image, manifest = audited
    if change == 'unknown_id':
        renamed = image.with_name('unregistered.png')
        image.rename(renamed)
        image = renamed
    elif change == 'wrong_partition':
        manifest['samples'][0]['partition'] = 'val'
    elif change == 'wrong_split':
        manifest['split'] = 'Evaluation'
    elif change == 'wrong_population':
        manifest['split_ids']['train_ids'][0] = 'renamed'
    if change == 'missing_manifest':
        (data / 'manifest.json').unlink()
    else:
        (data / 'manifest.json').write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        discovery.get_img_files(str(image))
    assert image_reads == []


def test_valid_audited_development_image_keeps_discovery(discovery, audited):
    _, image, _ = audited
    assert discovery.get_img_files(str(image)) == [str(image)]


def test_relocated_manifest_keeps_raw_image_hash_and_never_touches_old_root(
        discovery, audited, tmp_path, monkeypatch):
    data, image, manifest = audited
    current_tv3 = data.parents[1]
    recorded_tv3 = tmp_path / 'absent_original/TV3'
    for row in manifest['samples']:
        row['image_path'] = str(recorded_tv3 / Path(row['image_path']).relative_to(current_tv3))
    digest = sha256(image.read_bytes()).hexdigest()
    manifest['source_sha256'] = {row['image_path']: digest for row in manifest['samples']}
    manifest_path = data / 'manifest.json'
    manifest_path.write_text(json.dumps(manifest))
    original_bytes = manifest_path.read_bytes()
    original_stat, original_open = os.stat, Path.open

    def check(path):
        if isinstance(path, (str, os.PathLike)):
            assert not Path(path).is_relative_to(recorded_tv3.parent)

    def metadata(path, *args, **kwargs):
        check(path)
        return original_stat(path, *args, **kwargs)

    def opened(path, *args, **kwargs):
        check(path)
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(os, 'stat', metadata)
    monkeypatch.setattr(Path, 'open', opened)
    assert discovery.get_img_files(str(image)) == [str(image)]
    assert manifest_path.read_bytes() == original_bytes
    image.write_bytes(image.read_bytes() + b'tampered')
    with pytest.raises(ValueError, match='differs'):
        discovery.get_img_files(str(image))


@pytest.mark.parametrize('escape', ['..', 'Evaluation', 'different_root'])
def test_relocated_manifest_rejects_source_root_escape(discovery, audited, tmp_path, image_reads, escape):
    data, image, manifest = audited
    recorded_tv3 = tmp_path / 'absent_original/TV3'
    current_tv3 = data.parents[1]
    for row in manifest['samples']:
        row['image_path'] = str(recorded_tv3 / Path(row['image_path']).relative_to(current_tv3))
    source = Path(manifest['samples'][1]['image_path'])
    if escape == 'different_root':
        source = tmp_path / 'another/TV3' / source.relative_to(recorded_tv3)
    else:
        source = source.parent / escape / source.name
    manifest['samples'][1]['image_path'] = str(source)
    digest = manifest['derived_sha256'][manifest['samples'][0]['derived_image']]
    manifest['source_sha256'] = {row['image_path']: digest for row in manifest['samples']}
    (data / 'manifest.json').write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        discovery.get_img_files(str(image))
    assert image_reads == []


def test_valid_synthetic_list_keeps_relative_paths_and_fraction(discovery, toy):
    images, image, _ = toy
    second = image.with_name('second.png')
    second.write_bytes(image.read_bytes())
    listing = images.parent.parent / 'train.txt'
    listing.write_text('./images/train/second.png\n./images/train/sample.png\n')
    discovery.fraction = .5
    assert discovery.get_img_files(str(listing)) == [str(image)]


@pytest.mark.parametrize('namespace', ['Evaluation', 'rawdata'])
def test_list_entry_is_lexically_blocked_before_target_metadata(discovery, toy, monkeypatch, namespace):
    images, _, _ = toy
    listing = images.parents[1] / 'unsafe.txt'
    listing.write_text(f'./{namespace}/absent.png\n')
    original = os.lstat
    touched = []

    def observe(file, *args, **kwargs):
        if namespace in Path(file).parts:
            touched.append(str(file))
        return original(file, *args, **kwargs)

    monkeypatch.setattr(os, 'lstat', observe)
    with pytest.raises(ValueError):
        discovery.get_img_files(str(listing))
    assert touched == []


@pytest.mark.parametrize('namespace', ['Evaluation', 'rawdata'])
def test_symlink_target_is_never_resolved_or_statted(discovery, toy, monkeypatch, namespace,
                                                  symlink_or_skip):
    images, image, _ = toy
    image.unlink()
    target = images.parents[1] / namespace / 'absent.png'
    symlink_or_skip(image, target)
    original_stat, original_lstat = os.stat, os.lstat
    touched = []

    def observe(original, file, *args, **kwargs):
        if isinstance(file, (str, os.PathLike)) and namespace in Path(file).parts:
            touched.append(str(file))
        return original(file, *args, **kwargs)

    monkeypatch.setattr(os, 'stat', lambda file, *a, **k: observe(original_stat, file, *a, **k))
    monkeypatch.setattr(os, 'lstat', lambda file, *a, **k: observe(original_lstat, file, *a, **k))
    with pytest.raises(ValueError):
        discovery.get_img_files(str(images))
    assert touched == []


def test_pending_manifest_cannot_be_used_for_normal_training(discovery, audited, image_reads):
    data, image, manifest = audited
    manifest['status'] = 'exported_geometry_not_verified'
    (data / 'manifest.json').write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        discovery.get_img_files(str(image))
    assert image_reads == []


def test_explicit_preparation_context_keeps_development_qa(discovery, audited):
    data, image, manifest = audited
    manifest['status'] = 'exported_geometry_not_verified'
    manifest.pop('derived_sha256')
    manifest.pop('source_inputs_unchanged')
    (data / 'manifest.json').write_text(json.dumps(manifest))
    discovery._image_guard = training.dataset_guard.ImagePathGuard(preparation_manifest=manifest)
    assert discovery.get_img_files(str(image)) == [str(image)]


@pytest.mark.parametrize('root', ['cache_itself', 'outside_cache', 'evaluation'])
def test_synthetic_opt_in_cannot_expand_namespace(tmp_path, root):
    candidates = {'cache_itself': ROOT / 'TV3/.cache',
                  'outside_cache': ROOT / 'TV3/derived',
                  'evaluation': tmp_path / 'Evaluation'}
    with pytest.raises(ValueError):
        training.dataset_guard.ImagePathGuard(synthetic_fixture_root=candidates[root])


def build_synthetic_dataset(images):
    """Dựng loader thật, chỉ ghi label cache vào root fixture riêng."""
    from ultralytics.cfg import get_cfg
    return training.PDataset(img_path=str(images), synthetic_fixture_root=images.parents[1],
                             imgsz=64, batch_size=1, augment=False, hyp=get_cfg(),
                             data={'names': {0: 'D00', 1: 'D10', 2: 'D20'}, 'nc': 3, 'channels': 3})


@pytest.mark.parametrize('alias', ['label_directory', 'label_file', 'cache_file'])
def test_label_namespace_is_checked_before_upstream_reads(toy, image_reads, alias, symlink_or_skip):
    images, _, sealed = toy
    root = images.parents[1]
    labels = root / 'labels/train'
    labels.mkdir(parents=True)
    if alias == 'label_directory':
        labels.rmdir()
        symlink_or_skip(labels, sealed.parent, target_is_directory=True)
    elif alias == 'label_file':
        symlink_or_skip(labels / 'sample.txt', sealed)
    else:
        symlink_or_skip(root / 'labels/train.cache', sealed)
    with pytest.raises(ValueError):
        build_synthetic_dataset(images)
    assert image_reads == []


def test_label_cache_cannot_replace_preflighted_image_namespace(toy, image_reads, monkeypatch):
    images, _, sealed = toy
    root = images.parents[1]
    labels = root / 'labels/train'
    labels.mkdir(parents=True)
    (labels / 'sample.txt').write_text('0 .5 .5 .2 .2\n')
    build_synthetic_dataset(images)
    cache_path = root / 'labels/train.cache'
    cache = np.load(cache_path, allow_pickle=True).item()
    cache['labels'][0]['im_file'] = str(sealed)
    with cache_path.open('wb') as stream:
        np.save(stream, cache)
    image_reads.clear()
    original_stat, original_lstat = os.stat, os.lstat
    touched = []

    def observe(original, file, *args, **kwargs):
        if isinstance(file, (str, os.PathLike)) and 'Evaluation' in Path(file).parts:
            touched.append(str(file))
        return original(file, *args, **kwargs)

    monkeypatch.setattr(os, 'stat', lambda file, *a, **k: observe(original_stat, file, *a, **k))
    monkeypatch.setattr(os, 'lstat', lambda file, *a, **k: observe(original_lstat, file, *a, **k))
    with pytest.raises(ValueError):
        build_synthetic_dataset(images)
    assert touched == []
    assert image_reads == []


@pytest.mark.parametrize('change', ['drop', 'duplicate', 'append_duplicate'])
def test_label_cache_cannot_drop_or_duplicate_valid_images(toy, image_reads, change):
    images, image, _ = toy
    second = image.with_name('second.png')
    second.write_bytes(image.read_bytes())
    labels = images.parents[1] / 'labels/train'
    labels.mkdir(parents=True)
    for name in ('sample', 'second'):
        (labels / f'{name}.txt').write_text('0 .5 .5 .2 .2\n')
    build_synthetic_dataset(images)
    cache_path = labels.parent / 'train.cache'
    cache = np.load(cache_path, allow_pickle=True).item()
    first = cache['labels'][0]
    if change == 'drop':
        cache['labels'] = [first]
    elif change == 'duplicate':
        cache['labels'] = [first, first]
    else:
        cache['labels'].append(first)
    with cache_path.open('wb') as stream:
        np.save(stream, cache)
    image_reads.clear()
    with pytest.raises(ValueError):
        build_synthetic_dataset(images)
    assert image_reads == []


def test_label_cache_can_reorder_the_same_image_population(toy):
    images, image, _ = toy
    second = image.with_name('second.png')
    second.write_bytes(image.read_bytes())
    labels = images.parents[1] / 'labels/train'
    labels.mkdir(parents=True)
    for name in ('sample', 'second'):
        (labels / f'{name}.txt').write_text('0 .5 .5 .2 .2\n')
    build_synthetic_dataset(images)
    cache_path = labels.parent / 'train.cache'
    cache = np.load(cache_path, allow_pickle=True).item()
    cache['labels'].reverse()
    with cache_path.open('wb') as stream:
        np.save(stream, cache)
    dataset = build_synthetic_dataset(images)
    assert dataset.im_files == [str(second), str(image)]


@pytest.mark.parametrize('change', ['class', 'box', 'class_shape', 'box_shape', 'normalized',
                                   'bbox_format', 'segments', 'keypoints'])
def test_label_cache_cannot_change_ground_truth(toy, change):
    """Native cache paths/hash stay valid; only its GT payload is corrupted."""
    images, _, _ = toy
    labels = images.parents[1] / 'labels/train'
    labels.mkdir(parents=True)
    (labels / 'sample.txt').write_text('0 .5 .5 .2 .2\n')
    build_synthetic_dataset(images)
    cache_path = labels.parent / 'train.cache'
    cache = np.load(cache_path, allow_pickle=True).item()
    record = cache['labels'][0]
    if change == 'class':
        record['cls'][:] = 2
    elif change == 'box':
        record['bboxes'][:] = [.1, .1, .05, .05]
    elif change == 'class_shape':
        record['cls'] = record['cls'].reshape(-1)
    elif change == 'box_shape':
        record['bboxes'] = record['bboxes'].reshape(2, 2)
    elif change == 'normalized':
        record['normalized'] = False
    elif change == 'bbox_format':
        record['bbox_format'] = 'xyxy'
    elif change == 'segments':
        record['segments'] = [np.array([[.4, .4], [.6, .4], [.6, .6]], np.float32)]
    else:
        record['keypoints'] = np.array([[[.5, .5, 1.]]], np.float32)
    with cache_path.open('wb') as stream:
        np.save(stream, cache)
    corrupted_bytes = cache_path.read_bytes()
    with pytest.raises(ValueError, match='Label cache ground truth'):
        build_synthetic_dataset(images)
    assert cache_path.read_bytes() == corrupted_bytes, 'Reject without repairing a historical cache'


@pytest.mark.parametrize('source, classes', [
    ('2 .7 .6 .2 .3\n0 .2 .3 .1 .2\n', [2., 0.]),
    ('2 .7 .6 .2 .3\n0 .2 .3 .1 .2\n2 .7 .6 .2 .3\n', [0., 2.]),
])
def test_valid_label_cache_preserves_native_order_duplicates_and_negatives(toy, source, classes):
    images, image, _ = toy
    second = image.with_name('negative.png')
    second.write_bytes(image.read_bytes())
    labels = images.parents[1] / 'labels/train'
    labels.mkdir(parents=True)
    (labels / 'sample.txt').write_text(source)
    (labels / 'negative.txt').write_text('')
    build_synthetic_dataset(images)
    cache_path = labels.parent / 'train.cache'
    original_cache = cache_path.read_bytes()
    dataset = build_synthetic_dataset(images)
    records = {Path(row['im_file']).stem: row for row in dataset.labels}
    assert records['sample']['cls'].ravel().tolist() == classes
    assert records['negative']['cls'].shape == (0, 1)
    assert records['negative']['bboxes'].shape == (0, 4)
    assert cache_path.read_bytes() == original_cache
