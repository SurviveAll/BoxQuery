"""Load COCO annotations and query bounding boxes within a single image."""

import json
from collections.abc import Iterable
from math import ceil, floor
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "instances_val2017.json"


def load_coco(path: Path = DATA_FILE) -> dict:
    """Index COCO records by ID. Each image has a list, even if it has no annotations."""
    with open(path, encoding="utf-8") as file:
        data = json.load(file)

    images = {image["id"]: image for image in data["images"]}
    category_names = {category["id"]: category["name"] for category in data["categories"]}
    annotations_by_image = {image_id: [] for image_id in images}
    for annotation in data["annotations"]:
        annotations_by_image[annotation["image_id"]].append(annotation)

    return {
        "images": images,
        "category_names": category_names,
        "annotations_by_image": annotations_by_image,
    }


def print_image_report(data: dict, image_id: int) -> None:
    """Print the image dimensions and one line per annotation for a known image ID."""
    image = data["images"][image_id]
    print(f"{image['file_name']} ({image['width']} x {image['height']} pixels)")
    for annotation in data["annotations_by_image"][image_id]:
        category_name = data["category_names"][annotation["category_id"]]
        print(f"Annotation ID: {annotation['id']}, Category Name: {category_name}, BBox: {annotation['bbox']}")


def box_coverage(box: list, region: list) -> float:
    """Return the fraction of a COCO box covered by region; empty boxes have zero coverage."""
    x, y, width, height = box
    rx, ry, region_width, region_height = region
    if width <= 0 or height <= 0:
        return 0.0

    shared_width = min(width, max(0.0, min(x + width, rx + region_width) - max(x, rx)))
    shared_height = min(height, max(0.0, min(y + height, ry + region_height) - max(y, ry)))
    if rx <= x and rx + region_width >= x + width:
        shared_width = width
    if ry <= y and ry + region_height >= y + height:
        shared_height = height
    return (shared_width * shared_height) / (width * height)


def linear_query(annotations: Iterable[dict], region: list, min_coverage: float = 0.0) -> set:
    """Scan one image for positive coverage at or above min_coverage."""
    if not 0 <= min_coverage <= 1:
        raise ValueError("min_coverage must be between 0 and 1.")
    result = set()
    for annotation in annotations:
        coverage = box_coverage(annotation["bbox"], region)
        if coverage > 0 and coverage >= min_coverage:
            result.add(annotation["id"])
    return result


class SpatialGrid:
    """Index one image with unique annotation IDs in every cell their boxes overlap."""

    def __init__(self, annotations: list, cell_size: int):
        """Build a grid of square cells measured in pixels."""
        if cell_size <= 0:
            raise ValueError("cell_size must be positive.")
        self.cell_size = cell_size
        self.annotations = {}
        self.cells = {}
        for annotation in annotations:
            annotation_id = annotation["id"]
            self.annotations[annotation_id] = annotation
            for cell in self._cells_for(annotation["bbox"]):
                self.cells.setdefault(cell, set()).add(annotation_id)

    def _cells_for(self, box):
        """Yield cells touched by the interior of a nonempty box."""
        x, y, width, height = box
        if width <= 0 or height <= 0:
            return
        for row in range(floor(y / self.cell_size), ceil((y + height) / self.cell_size)):
            for col in range(floor(x / self.cell_size), ceil((x + width) / self.cell_size)):
                yield row, col

    def query(self, region: list, min_coverage: float = 0.0) -> set:
        """Filter candidate IDs using the same coverage rule as linear_query."""
        candidate_ids = set()
        for cell in self._cells_for(region):
            candidate_ids.update(self.cells.get(cell, ()))
        candidates = (self.annotations[key] for key in candidate_ids)
        return linear_query(candidates, region, min_coverage)


def main() -> None:
    """Print the report for the example image used in the first exercise."""
    data = load_coco()
    print_image_report(data, 61471)


if __name__ == "__main__":
    main()
