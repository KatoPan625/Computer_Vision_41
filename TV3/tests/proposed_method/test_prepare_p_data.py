"""Fixture chỉ kiểm converter; không dùng ảnh toy làm thí nghiệm detection."""

import builtins
from collections import Counter
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
TV3 = ROOT / 'TV3'
SCRIPT = TV3 / 'scripts/proposed_method/prepare_p_data.py'
sys.path.insert(0, str(ROOT))
os.environ.setdefault('YOLO_CONFIG_DIR', str(TV3 / '.cache/ultralytics'))
os.environ['YOLO_OFFLINE'] = 'True'
os.environ['YOLO_AUTOINSTALL'] = 'False'


# RED trước implementation: converter thật phải tồn tại, không thay bằng nhãn tính sẵn.
def test_converter_source_exists():
    assert SCRIPT.is_file(), 'Chưa có công cụ xuất raw YOLO theo split đã khóa'


# Nạp script thật theo đường dẫn; test gọi API giống CLI chuẩn bị dữ liệu.
@pytest.fixture
def tool():
    spec = importlib.util.spec_from_file_location('tv3_prepare_p_data', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


# Tạo63fixture theo3tầng, mỗi tầng15/6; 21zero-target, mỗi target class14box.
# Mọi file tạm ở TV3/.cache, gồm cả ảnh Evaluation giả cố ý không được đọc.
@pytest.fixture
def inputs():
    (TV3 / '.cache').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='prepare_data_test_', dir=TV3 / '.cache') as tmp:
        root = Path(tmp); data = root / 'data'; dev = data / 'Chia_tap_du_lieu/Development'
        rows, train, val = [], [], []
        tiers = ('Tuong_phan_thap', 'Tuong_phan_trung_binh', 'Tuong_phan_cao')
        for c, tier in enumerate(tiers):
            (dev / tier).mkdir(parents=True)
            (dev / 'XML_tuong_ung' / tier).mkdir(parents=True)
            for j in range(21):
                name = f'fixture_{c}_{j:03}'
                image = dev / tier / (name + '.png')
                xml = dev / 'XML_tuong_ung' / tier / (name + '.xml')
                pixels = np.random.default_rng(c * 21 + j).integers(30, 150, (30, 50, 3), dtype=np.uint8)
                cv2.imwrite(str(image), pixels)
                labels = ['D40'] + ([] if j % 3 == 0 else [('D00','D10','D20')[c]])
                objects = ''.join(f'<object><name>{label}</name><bndbox><xmin>3</xmin><ymin>4</ymin>'
                                  '<xmax>20</xmax><ymax>14</ymax></bndbox></object>' for label in labels)
                xml.write_text(f'<annotation><filename>{image.name}</filename><size><width>50</width>'
                               f'<height>30</height></size>{objects}</annotation>')
                rows.append({'image_id':name, 'stratum':tier,
                             'image_path':image.relative_to(data).as_posix(),
                             'annotation_path':xml.relative_to(data).as_posix(),
                             'image_sha256':sha256(image.read_bytes()).hexdigest(),
                             'annotation_sha256':sha256(xml.read_bytes()).hexdigest(),
                             'width':50,'height':30,'target_count':len(labels)-1,'labels':dict(Counter(labels))})
                (train if j < 15 else val).append(name)
        split = root / 'published_split.json'
        split.write_text(json.dumps({'train_ids':train,'val_ids':val,'seed':42,'val_per_tier':6}))
        audit = root / 'audit.json'
        audit.write_text(json.dumps({'data_root':str(data),'error_count':0,'development_manifest':rows}))
        sealed = data / 'Chia_tap_du_lieu/Evaluation/sealed.jpg'
        sealed.parent.mkdir(parents=True);sealed.write_bytes(b'do not open Evaluation')
        yield {'data':data,'split':split,'audit':audit,'out':root/'export','rows':rows,'root':root,'sealed':sealed}


# So nhãn với box tay (xmin-1,ymin-1,xmax,ymax), giữ zero-target và raw bytes, không tạo CLAHE.
def test_export_preserves_split_raw_pixels_and_all_three_class_ids(tool, inputs):
    r = tool.prepare_dataset(inputs['data'],inputs['split'],inputs['audit'],inputs['out'],verify=False)
    assert r['summary']['train']['images'] == 45 and r['summary']['val']['images'] == 18
    assert r['summary']['train']['zero_target'] == 15 and r['summary']['val']['zero_target'] == 6
    assert r['summary']['train']['boxes_by_class'] == {'D00':10,'D10':10,'D20':10}
    assert r['summary']['val']['boxes_by_class'] == {'D00':4,'D10':4,'D20':4}
    assert r['errors'] == []
    for c in range(3):
        row=(inputs['out']/f'labels/train/fixture_{c}_001.txt').read_text(encoding='utf-8').split()
        assert row[0] == str(c)
        np.testing.assert_allclose(list(map(float,row[1:])),[.22,17/60,.36,11/30],atol=1e-10)
    assert (inputs['out']/'labels/train/fixture_0_000.txt').read_bytes()==b''
    assert (inputs['out']/'images/train/fixture_0_001.png').read_bytes()==(
        inputs['data']/'Chia_tap_du_lieu/Development/Tuong_phan_thap/fixture_0_001.png').read_bytes()
    assert not (inputs['out']/'clahe').exists()


def test_inspect_relocated_audit_uses_only_current_development(tool, inputs, monkeypatch):
    recorded = inputs['root'] / 'absent_original/TV3/Du_lieu_thu_nghiem'
    current = inputs['root'] / 'clone/TV3/Du_lieu_thu_nghiem'
    shutil.copytree(inputs['data'] / 'Chia_tap_du_lieu/Development',
                    current / 'Chia_tap_du_lieu/Development')
    audit = json.loads(inputs['audit'].read_text(encoding='utf-8'))
    audit['data_root'] = str(recorded)
    inputs['audit'].write_text(json.dumps(audit))
    original_bytes = inputs['audit'].read_bytes()
    original_stat, original_open = os.stat, Path.open

    def check(value):
        if isinstance(value, (str, os.PathLike)):
            assert not Path(value).is_relative_to(recorded.parents[1])
            assert 'Evaluation' not in Path(value).parts

    def metadata(path, *args, **kwargs):
        check(path)
        return original_stat(path, *args, **kwargs)

    def opened(path, *args, **kwargs):
        check(path)
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(os, 'stat', metadata)
    monkeypatch.setattr(Path, 'open', opened)
    samples, report = tool.inspect_development(current, inputs['split'], inputs['audit'])
    assert len(samples) == 63 and len(report['source_sha256']) == 126
    assert all(sample.image_path.is_relative_to(current) for sample in samples)
    assert inputs['audit'].read_bytes() == original_bytes


# Một ID bị trộn vào cả hai tập phải chặn trước khi tạo output, không tự chia lại.
def test_overlap_in_published_split_is_rejected(tool, inputs):
    split=json.loads(inputs['split'].read_text(encoding='utf-8'));split['val_ids'][0]=split['train_ids'][0]
    inputs['split'].write_text(json.dumps(split))
    with pytest.raises(ValueError):
        tool.prepare_dataset(inputs['data'],inputs['split'],inputs['audit'],inputs['out'],verify=False)
    assert not inputs['out'].exists()


# XML thiếu/hỏng/box sai/size sai và ảnh hỏng phải cho báo lỗi thật, không clamp hay bỏ ảnh.
@pytest.mark.parametrize('case,code',[('missing','missing_xml'),('malformed','malformed_xml'),
                                     ('box','invalid_target_box'),('size','xml_image_size_mismatch'),
                                     ('corrupt','image_decode_error')])
def test_source_errors_prevent_export(tool, inputs, case, code):
    row=next(r for r in inputs['rows'] if r['image_id']=='fixture_0_001')
    xml=inputs['data']/row['annotation_path'];image=inputs['data']/row['image_path']
    if case=='missing':xml.unlink()
    elif case=='malformed':xml.write_bytes(b'<annotation>')
    elif case=='box':xml.write_text(xml.read_text(encoding='utf-8').replace('<xmin>3</xmin>','<xmin>0</xmin>'))
    elif case=='size':xml.write_text(xml.read_text(encoding='utf-8').replace('<width>50</width>','<width>51</width>'))
    else:image.write_bytes(b'broken image')
    with pytest.raises(tool.PreparationError) as error:
        tool.prepare_dataset(inputs['data'],inputs['split'],inputs['audit'],inputs['out'],verify=False)
    assert code in {e['code'] for e in error.value.report['errors']}
    assert not inputs['out'].exists()


# File ảnh đã thay so với audit phải chặn dù ảnh vẫn decode được.
def test_changed_source_since_audit_is_rejected(tool, inputs):
    row=inputs['rows'][0];path=inputs['data']/row['image_path']
    path.write_bytes(path.read_bytes()+b'changed')
    with pytest.raises(tool.PreparationError) as error:
        tool.prepare_dataset(inputs['data'],inputs['split'],inputs['audit'],inputs['out'],verify=False)
    assert 'source_changed_since_audit' in {e['code'] for e in error.value.report['errors']}


# Alias trỏ Evaluation phải bị chặn trước khi mở; thử cả symlink và hardlink.
@pytest.mark.parametrize('kind',['symlink','hardlink'])
def test_source_alias_is_rejected_without_opening_evaluation(tool, inputs, monkeypatch, kind,
                                                           symlink_or_skip):
    path=inputs['data']/inputs['rows'][0]['image_path'];path.unlink()
    if kind=='symlink':symlink_or_skip(path, inputs['sealed'])
    else:path.hardlink_to(inputs['sealed'])
    original=builtins.open
    original_path_open=Path.open
    # Guard chỉ bảo vệ file Evaluation, không trả dữ liệu giả cho implementation.
    def guarded_open(file,*args,**kwargs):
        if isinstance(file,(str,Path)):
            assert not Path(file).samefile(inputs['sealed']) if Path(file).exists() else True
        return original(file,*args,**kwargs)
    # Path.read_bytes dùng Path.open; khóa cả API này để test phát hiện lần đọc alias đầu tiên.
    def guarded_path_open(path,*args,**kwargs):
        assert not (path.exists() and path.samefile(inputs['sealed']))
        return original_path_open(path,*args,**kwargs)
    monkeypatch.setattr(builtins,'open',guarded_open)
    monkeypatch.setattr(Path,'open',guarded_path_open)
    with pytest.raises(tool.PreparationError):
        tool.prepare_dataset(inputs['data'],inputs['split'],inputs['audit'],inputs['out'],verify=False)


# Cấm đọc nội dung mọi đường Evaluation trong lúc converter chạy, kể cả khi biết metadata của nó.
def test_converter_never_opens_evaluation(tool, inputs, monkeypatch):
    original=Path.open
    # Ghi nhận/khóa đường dẫn thật; không mock loader hoặc toán học nhãn.
    def guarded_open(path,*args,**kwargs):
        assert 'Evaluation' not in path.parts
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,'open',guarded_open)
    tool.prepare_dataset(inputs['data'],inputs['split'],inputs['audit'],inputs['out'],verify=False)


def test_source_symlink_is_rejected_before_evaluation_target_metadata(tool, inputs, monkeypatch,
                                                                    symlink_or_skip):
    """Chỉ dùng Evaluation giả; guard không được resolve/stat đích alias."""
    image = inputs['data'] / inputs['rows'][0]['image_path']
    image.unlink()
    symlink_or_skip(image, inputs['sealed'])
    original_stat, original_lstat = os.stat, os.lstat
    touched = []

    def observe(original, value, *args, **kwargs):
        if isinstance(value, (str, os.PathLike)) and 'Evaluation' in Path(value).parts:
            touched.append(str(value))
        return original(value, *args, **kwargs)

    monkeypatch.setattr(os, 'stat', lambda path, *a, **k: observe(original_stat, path, *a, **k))
    monkeypatch.setattr(os, 'lstat', lambda path, *a, **k: observe(original_lstat, path, *a, **k))
    with pytest.raises(tool.PreparationError):
        tool.prepare_dataset(inputs['data'], inputs['split'], inputs['audit'], inputs['out'], verify=False)
    assert touched == [], 'Source preflight touched the Evaluation symlink target'


def test_relative_input_from_evaluation_fixture_is_blocked_before_metadata(tool, inputs, monkeypatch):
    """Cwd Evaluation giả không được làm đường tương đối vượt lexical guard."""
    monkeypatch.chdir(inputs['sealed'].parent)
    original = os.lstat
    touched = []

    def observe(path, *args, **kwargs):
        if isinstance(path, (str, os.PathLike)) and 'Evaluation' in Path(path).parts:
            touched.append(str(path))
        return original(path, *args, **kwargs)

    monkeypatch.setattr(os, 'lstat', observe)
    with pytest.raises(ValueError):
        tool.safe_input_path(Path('.'))
    assert touched == []


# Output cũ không được ghi đè, và không được ghi vào dữ liệu gốc.
def test_output_safety(tool, inputs):
    inputs['out'].mkdir();(inputs['out']/'keep.txt').write_text('keep')
    with pytest.raises(FileExistsError):
        tool.prepare_dataset(inputs['data'],inputs['split'],inputs['audit'],inputs['out'],verify=False)
    assert (inputs['out']/'keep.txt').read_text(encoding='utf-8')=='keep'
    with pytest.raises(ValueError):
        tool.prepare_dataset(inputs['data'],inputs['split'],inputs['audit'],inputs['data']/'derived',verify=False)


# Đường trainer thật phải giữ box qua resize+letterbox và flip xác định, CLAHE trước resize đúng1lần.
def test_actual_training_geometry_and_clahe_order(tool, inputs):
    r=tool.prepare_dataset(inputs['data'],inputs['split'],inputs['audit'],inputs['out'],verify=True,imgsz=64)
    checks=r['training_validation']
    assert checks['status']=='passed' and checks['images_checked']==63
    assert checks['flip_images_checked']==45
    assert checks['clahe_before_resize_images_checked']==63
    assert checks['non_square_images_checked']==63


# Khóa cả thư mục Development symlink sang Evaluation, không chỉ alias tại từng ảnh.
def test_development_directory_alias_is_blocked_before_reading_content(tool, inputs, monkeypatch,
                                                                     symlink_or_skip):
    dev=inputs['data']/'Chia_tap_du_lieu/Development'
    hidden=inputs['data']/'Chia_tap_du_lieu/Evaluation/hidden_development'
    dev.rename(hidden)
    symlink_or_skip(dev, hidden, target_is_directory=True)
    original=Path.open
    # Bảo vệ đường resolve thực: ảnh gắn tên Development cũng không được lách vào Evaluation.
    def guarded_open(path,*args,**kwargs):
        assert 'Evaluation' not in path.resolve().parts
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,'open',guarded_open)
    with pytest.raises(ValueError):
        tool.prepare_dataset(inputs['data'],inputs['split'],inputs['audit'],inputs['out'],verify=False)
    assert not inputs['out'].exists()


# Ultralytics có thể tự repair JPEG; không được báo ready nếu raw đã bị recompress trong QA.
def test_jpeg_repair_cannot_silently_change_exported_raw(tool, inputs):
    row=next(r for r in inputs['rows'] if r['image_id']=='fixture_0_001')
    old=inputs['data']/row['image_path'];pixels=cv2.imdecode(np.fromfile(old,np.uint8),cv2.IMREAD_COLOR)
    jpg=old.with_suffix('.jpg');ok,encoded=cv2.imencode('.jpg',pixels);assert ok
    jpg.write_bytes(encoded.tobytes()+b'trailing bytes to trigger upstream JPEG repair')
    old.unlink()
    xml=inputs['data']/row['annotation_path']
    xml.write_text(xml.read_text(encoding='utf-8').replace(old.name,jpg.name))
    audit=json.loads(inputs['audit'].read_text(encoding='utf-8'))
    entry=next(r for r in audit['development_manifest'] if r['image_id']==row['image_id'])
    entry.update(image_path=jpg.relative_to(inputs['data']).as_posix(),
                 image_sha256=sha256(jpg.read_bytes()).hexdigest(),
                 annotation_sha256=sha256(xml.read_bytes()).hexdigest())
    inputs['audit'].write_text(json.dumps(audit))
    source_hash=sha256(jpg.read_bytes()).hexdigest()
    with pytest.raises(ValueError,match='Derived raw image changed'):
        tool.prepare_dataset(inputs['data'],inputs['split'],inputs['audit'],inputs['out'],verify=True,imgsz=64)
    assert sha256(jpg.read_bytes()).hexdigest()==source_hash
    assert json.loads((inputs['out']/'manifest.json').read_text(encoding='utf-8'))['status']=='verification_failed'


# Python -O không được tắt hàng rào phát hiện nguồn bị đổi sau QA hình học thật.
def test_optimized_python_still_rejects_source_changed_during_verification(inputs):
    import subprocess
    xml = inputs['data'] / inputs['rows'][0]['annotation_path']
    code = '''
import sys
from pathlib import Path
from TV3.scripts.proposed_method import prepare_p_data as tool
original = tool.verify_training_geometry
# Chèn lỗi vào fixture sau QA thật để thử hàng rào checksum cuối, không mock converter.
def mutate_after_geometry(*args, **kwargs):
    result = original(*args, **kwargs)
    xml = Path(sys.argv[5])
    xml.write_bytes(xml.read_bytes() + b'\\n')
    return result
tool.verify_training_geometry = mutate_after_geometry
tool.prepare_dataset(*map(Path, sys.argv[1:5]), imgsz=64)
'''
    result = subprocess.run([sys.executable, '-O', '-B', '-c', code,
                             str(inputs['data']), str(inputs['split']), str(inputs['audit']),
                             str(inputs['out']), str(xml)], cwd=ROOT, capture_output=True,
                            text=True, encoding='utf-8',
                            env=dict(os.environ, PYTHONIOENCODING='utf-8'))
    assert isinstance(result.stdout, str), 'Child stdout was lost to a reader-thread decoding error'
    assert result.returncode != 0, 'Optimized Python silently accepted changed source'
    assert 'Source changed during verification' in result.stderr
    assert json.loads((inputs['out'] / 'manifest.json').read_text(encoding='utf-8'))['status'] == 'verification_failed'
