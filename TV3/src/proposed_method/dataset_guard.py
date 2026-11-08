"""Preflight đường dẫn P trước speed probe, label scan hoặc đọc/cache ảnh.

Chỉ mở ảnh derived đã khớp manifest Development. Fixture tổng hợp phải khai báo
root riêng trong TV3/.cache; tên thư mục pytest không tự cấp quyền truy cập.
"""

from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from typing import Any

from ultralytics.data.utils import IMG_FORMATS

TV3 = Path(__file__).resolve().parents[2]
BLOCKED_NAMES = {'evaluation', 'du_lieu_thu_nghiem', 'rawdata'}


def development_reference(value: str | Path) -> tuple[Path, Path]:
    """Tách root Development đã ghi và tên tương đối, không I/O ở root cũ.

    Đường dẫn chỉ là provenance; identity vẫn là ID/split và checksum raw.
    Giữ layout nhóm cố định khi repo được chuyển sang thư mục khác.
    """
    path = Path(value)
    if (not path.is_absolute() or '..' in path.parts
            or any(part.casefold() == 'evaluation' for part in path.parts)):
        raise ValueError('Unsafe recorded Development source path')
    marker = ('Du_lieu_thu_nghiem', 'Chia_tap_du_lieu', 'Development')
    positions = [i for i in range(len(path.parts) - 2) if path.parts[i:i + 3] == marker]
    if len(positions) != 1:
        raise ValueError('Expected recorded raw Development layout')
    end = positions[0] + 3
    relative = Path(*path.parts[end:])
    if len(relative.parts) not in (2, 3):
        raise ValueError('Expected a Development image or annotation reference')
    return Path(*path.parts[:end]), relative


def lexical_path(value: str | Path) -> Path:
    """Trả absolute path; cấm namespace nguồn/Evaluation trước mọi metadata I/O."""
    path = Path(value)
    if '..' in path.parts or any(part.casefold() in BLOCKED_NAMES for part in path.parts):
        raise ValueError(f'Unsafe source/Evaluation path: {path}')
    return path.absolute()


def safe_existing(value: str | Path, root: Path) -> tuple[Path, os.stat_result]:
    """Kiểm containment, từng component không symlink và file không hardlink.

    lstat dừng ngay tại symlink, không resolve/stat đích (có thể là Evaluation).
    Chỉ resolve sau khi tất cả component của đường dẫn đã an toàn.
    """
    path = lexical_path(value)
    if not path.is_relative_to(root):
        raise ValueError(f'Path outside allowed Development/fixture directory: {path}')
    current = Path(path.anchor)
    try:
        for component in path.parts[1:]:
            current /= component
            metadata = current.lstat()
            if stat.S_ISLNK(metadata.st_mode):
                raise ValueError(f'Unsafe symlink component: {current}')
        if not (stat.S_ISREG(metadata.st_mode) or stat.S_ISDIR(metadata.st_mode)):
            raise ValueError(f'Expected regular file/directory: {path}')
        if stat.S_ISREG(metadata.st_mode) and metadata.st_nlink != 1:
            raise ValueError(f'Unsafe hardlink: {path}')
        if path.resolve(strict=True) != path:
            raise ValueError(f'Unsafe realpath: {path}')
    except OSError as error:
        raise ValueError(f'Missing/unsafe Development path: {path}') from error
    return path, metadata


class ImagePathGuard:
    """Giữ phạm vi fixture hoặc metadata audit để preflight trước khi đọc ảnh."""

    def __init__(self, synthetic_fixture_root: str | Path | None = None,
                 preparation_manifest: dict[str, Any] | None = None) -> None:
        self.synthetic_root: Path | None = None
        self.preparation_manifest = preparation_manifest
        self.manifests: dict[Path, dict[str, str]] = {}
        if synthetic_fixture_root is not None:
            root = lexical_path(synthetic_fixture_root)
            cache = TV3 / '.cache'
            if root == cache or not root.is_relative_to(cache):
                raise ValueError('Synthetic fixture root must be a private directory under TV3/.cache')
            root, metadata = safe_existing(root, cache)
            if not stat.S_ISDIR(metadata.st_mode):
                raise ValueError('Synthetic fixture root must be a directory')
            self.synthetic_root = root

    def input_path(self, value: str | Path) -> tuple[Path, os.stat_result]:
        """Preflight input directory/image/list trong phạm vi đã khai báo."""
        path = lexical_path(value)
        root = self.synthetic_root or TV3 / 'derived'
        return safe_existing(path, root)

    def _image_layout(self, path: Path) -> tuple[Path, str]:
        if path.parent.name not in ('train', 'val') or path.parent.parent.name != 'images':
            raise ValueError(f'Expected images/train or images/val path: {path}')
        return path.parents[2], path.parent.name

    def _manifest(self, root: Path) -> dict[str, str]:
        if root in self.manifests:
            return self.manifests[root]
        if not root.is_relative_to(TV3 / 'derived'):
            raise ValueError('Use audited TV3 derived Development only')
        manifest_path, _ = safe_existing(root / 'manifest.json', TV3 / 'derived')
        try:
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
            if not isinstance(manifest, dict):
                raise ValueError('Development manifest must be a JSON object')
            preparing = self.preparation_manifest is not None
            if preparing and manifest != json.loads(json.dumps(self.preparation_manifest)):
                raise ValueError('Preparation manifest differs from the exported manifest')
            expected_status = 'exported_geometry_not_verified' if preparing else 'ready_data_only'
            if (manifest.get('split') != 'Development' or manifest.get('p_input_stage') != 'raw'
                    or manifest.get('classes') != ['D00', 'D10', 'D20']
                    or manifest.get('status') != expected_status
                    or (not preparing and manifest.get('source_inputs_unchanged') is not True)):
                raise ValueError('Expected audited raw Development manifest')
            split = manifest['split_ids']
            ids = split['train_ids'] + split['val_ids']
            if ([len(split[k]) for k in ('train_ids', 'val_ids')] != [45, 18]
                    or any(not isinstance(item, str) or not item for item in ids)
                    or len({item.casefold() for item in ids}) != 63):
                raise ValueError('Expected disjoint frozen Development split 45/18')
            frozen_path = TV3.parent / 'TV2/reports/tv2_development/split.json'
            frozen_path, _ = safe_existing(frozen_path, TV3.parent / 'TV2/reports/tv2_development')
            frozen = json.loads(frozen_path.read_text(encoding='utf-8'))
            if split != {key: frozen[key] for key in ('train_ids', 'val_ids')}:
                raise ValueError('Manifest differs from the published Development split')
            rows = manifest['samples']
            if len(rows) != 63 or {row['image_id'] for row in rows} != set(ids):
                raise ValueError('Manifest image IDs differ from the frozen Development population')
            expected: dict[str, str] = {}
            recorded_development = None
            for row in rows:
                image_id = row['image_id']
                partition = 'train' if image_id in split['train_ids'] else 'val'
                relative = Path(row['derived_image'])
                if (relative.is_absolute() or relative.parent != Path('images') / partition
                        or relative.stem != image_id or row['partition'] != partition):
                    raise ValueError('Image path/partition does not match its Development ID')
                lexical_path(root / relative)
                # Chỉ kiểm chuỗi provenance; không stat/resolve hoặc mở nguồn/Evaluation.
                source = Path(row['image_path'])
                source_root, source_relative = development_reference(source)
                if recorded_development is None:
                    recorded_development = source_root
                if (source_root != recorded_development or len(source_relative.parts) != 2
                        or source.stem != image_id):
                    raise ValueError('Expected source provenance within Development')
                digest = manifest['source_sha256'][str(source)]
                if (not isinstance(digest, str) or len(digest) != 64
                        or any(char not in '0123456789abcdef' for char in digest)):
                    raise ValueError('Missing audited raw image checksum')
                if not preparing and manifest['derived_sha256'][relative.as_posix()] != digest:
                    raise ValueError('Derived raw checksum differs from audited Development')
                expected[relative.as_posix()] = digest
        except (OSError, KeyError, TypeError, json.JSONDecodeError) as error:
            raise ValueError('Missing/invalid Development manifest or frozen split') from error
        self.manifests[root] = expected
        return expected

    def image(self, value: str | Path) -> Path:
        """Kiểm namespace/alias/ID của một ảnh; không mở byte ảnh."""
        path, metadata = self.input_path(value)
        if not stat.S_ISREG(metadata.st_mode) or path.suffix[1:].lower() not in IMG_FORMATS:
            raise ValueError(f'Expected a regular raw image: {path}')
        root, _ = self._image_layout(path)
        if self.synthetic_root is not None:
            if root != self.synthetic_root:
                raise ValueError('Image outside explicitly declared synthetic fixture layout')
        elif path.relative_to(root).as_posix() not in self._manifest(root):
            raise ValueError(f'Unknown Development image ID: {path.stem}')
        return path

    def verify_content(self, paths: list[Path]) -> None:
        """So checksum chỉ sau khi toàn bộ candidate đã qua preflight namespace."""
        if self.synthetic_root is not None:
            return
        for path in paths:
            # Kiểm lại metadata trước byte I/O, kể cả khi discovery đã kiểm xong.
            path = self.image(path)
            root, _ = self._image_layout(path)
            expected = self._manifest(root)[path.relative_to(root).as_posix()]
            if sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(f'Derived raw image differs from audited Development: {path}')

    def companions(self, paths: list[str | Path]) -> None:
        """Chặn alias ở label/cache trước hash, pickle hoặc scan của Ultralytics.

        Label/parent chưa tồn tại vẫn hợp lệ (ảnh âm); mọi component đang tồn tại
        phải qua lstat từ ngoài vào, không đi xuyên symlink tới Evaluation.
        """
        for value in paths:
            image = self.image(value)
            root, partition = self._image_layout(image)
            label = root / 'labels' / partition / f'{image.stem}.txt'
            cache = root / 'labels' / f'{partition}.cache'
            for companion in (label, cache):
                current, _ = safe_existing(root, root)
                for component in companion.relative_to(root).parts:
                    current /= component
                    try:
                        current.lstat()
                    except FileNotFoundError:
                        break
                    safe_existing(current, root)

    def discover(self, img_path: str | Path | list[str]) -> list[str]:
        """Trả candidates đã preflight; list ./ tương đối theo file như Ultralytics.

        Không gọi BaseDataset.get_img_files: speed probe của nó mở ảnh quá sớm.
        """
        inputs = img_path if isinstance(img_path, list) else [img_path]
        paths = [lexical_path(item) for item in inputs]
        candidates: list[Path] = []
        for path in paths:
            path, metadata = self.input_path(path)
            if stat.S_ISDIR(metadata.st_mode):
                if path.name not in ('train', 'val') or path.parent.name != 'images':
                    raise ValueError('Expected a Development images/train or images/val directory')
                # scandir chỉ liệt kê tên; preflight từng entry trước khi xét file/dir.
                with os.scandir(path) as entries:
                    for entry in entries:
                        child, child_metadata = self.input_path(Path(entry.path))
                        if stat.S_ISDIR(child_metadata.st_mode):
                            raise ValueError('Unexpected subdirectory in audited image partition')
                        if child.suffix[1:].lower() in IMG_FORMATS:
                            candidates.append(child)
            elif path.suffix[1:].lower() in IMG_FORMATS:
                candidates.append(path)
            elif path.suffix.casefold() == '.txt':
                for line in path.read_text(encoding='utf-8').strip().splitlines():
                    value = path.parent / line[2:] if line.startswith('./') else Path(line)
                    if value.suffix[1:].lower() in IMG_FORMATS:
                        candidates.append(lexical_path(value))
            else:
                raise ValueError('Expected an image, partition directory or .txt image list')
        # Toàn bộ file, không chỉ fraction hoặc mẫu speed probe, phải qua guard.
        checked = [self.image(path) for path in sorted(candidates)]
        if not checked:
            raise FileNotFoundError(f'No images found in {img_path}')
        self.companions(checked)
        self.verify_content(checked)
        return [str(path) for path in checked]
