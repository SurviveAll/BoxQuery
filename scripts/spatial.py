"""Load COCO annotations and query bounding boxes within a single image."""

import json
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


def intersection_area(box: list, region: list) -> float:
    """Return the shared area in square pixels for two COCO [x, y, width, height] boxes."""
    x, y, width, height = box
    rx, ry, rw, rh = region
    shared_width = max(0.0, min(x + width, rx + rw) - max(x, rx))
    shared_height = max(0.0, min(y + height, ry + rh) - max(y, ry))
    return shared_width * shared_height


def linear_query(annotations: list, region: list) -> set:
    """Return the IDs of all annotations whose boxes overlap the region in one image."""
    result = set()
    for annotation in annotations:
        if intersection_area(annotation["bbox"], region) > 0:
            result.add(annotation["id"])
    return result


class SpatialGrid:
    """Index one image. Each occupied cell stores the IDs of boxes covering it."""

    def __init__(self, annotations: list, cell_size: int):
        """Build the index for one image using a positive cell size in pixels."""
        raise NotImplementedError

    def query(self, region: list) -> set:
        """Return the same annotation IDs as linear_query for this region."""
        raise NotImplementedError


def main() -> None:
    """Print the report for the example image used in the first exercise."""
    data = load_coco()
    print_image_report(data, 61471)


if __name__ == "__main__":
    main()
