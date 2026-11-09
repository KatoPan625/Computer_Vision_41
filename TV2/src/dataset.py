"""Load the selected split without using annotations to choose image content."""

from dataclasses import dataclass
from pathlib import Path
import xml.etree.ElementTree as ET


@dataclass(frozen=True)
class Sample:
    image_id: str
    stratum: str
    image_path: Path
    annotation_path: Path
    width: int
    height: int
    boxes: tuple[tuple[int, int, int, int], ...]
    labels: tuple[str, ...]


def load_samples(
    data_root: Path,
    split: str = "Development",
    classes: tuple[str, ...] = ("D00", "D10", "D20"),
) -> list[Sample]:
    """Read VOC boxes as 1-based inclusive and return 0-based half-open boxes.

    The coordinate convention is the project's confirmed VOC convention. Objects outside
    ``classes`` are ignored, including their bounding-box coordinates.
    """
    if split not in ("Development", "Evaluation"):
        raise ValueError("split must be Development or Evaluation")
    if not classes or not set(classes) <= {"D00", "D10", "D20"}:
        raise ValueError("classes must be a nonempty subset of D00, D10, D20")

    split_path = Path(data_root) / "Chia_tap_du_lieu" / split
    tiers = ("Tuong_phan_cao", "Tuong_phan_thap", "Tuong_phan_trung_binh")
    for tier in tiers:
        for directory in (split_path / tier, split_path / "XML_tuong_ung" / tier):
            if not directory.is_dir():
                raise FileNotFoundError(f"Missing required directory: {directory}")

    samples = []
    image_ids = set()
    for tier in tiers:
        for image_path in sorted((split_path / tier).iterdir()):
            if not image_path.is_file() or image_path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            if image_path.stem in image_ids:
                raise ValueError(f"Duplicate image ID: {image_path.stem}")
            image_ids.add(image_path.stem)
            annotation_path = split_path / "XML_tuong_ung" / tier / f"{image_path.stem}.xml"
            try:
                annotation = ET.parse(annotation_path).getroot()
            except ET.ParseError as error:
                raise ValueError(f"Malformed XML: {annotation_path}") from error
            if (annotation.findtext("filename") or "").strip() != image_path.name:
                raise ValueError(f"XML filename does not match image: {annotation_path}")
            try:
                width = int(annotation.findtext("size/width") or "")
                height = int(annotation.findtext("size/height") or "")
            except ValueError as error:
                raise ValueError(f"XML dimensions must be integers: {annotation_path}") from error
            if width <= 0 or height <= 0:
                raise ValueError(f"XML dimensions must be positive: {annotation_path}")

            boxes = []
            labels = []
            for obj in annotation.findall("object"):
                label = (obj.findtext("name") or "").strip()
                if label not in classes:
                    continue
                try:
                    xmin, ymin, xmax, ymax = (
                        int(obj.findtext(f"bndbox/{coordinate}") or "")
                        for coordinate in ("xmin", "ymin", "xmax", "ymax")
                    )
                except ValueError as error:
                    raise ValueError(f"Missing or noninteger target box: {annotation_path}") from error
                if not (1 <= xmin <= xmax <= width and 1 <= ymin <= ymax <= height):
                    raise ValueError(f"Target box outside valid VOC bounds: {annotation_path}")
                boxes.append((xmin - 1, ymin - 1, xmax, ymax))
                labels.append(label)

            samples.append(
                Sample(
                    image_id=image_path.stem,
                    stratum=tier,
                    image_path=image_path,
                    annotation_path=annotation_path,
                    width=width,
                    height=height,
                    boxes=tuple(boxes),
                    labels=tuple(labels),
                )
            )
    return samples
