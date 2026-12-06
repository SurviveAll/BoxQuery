"""Check COCO lookups and spatial queries using hand-calculated expectations."""

from pathlib import Path

import pytest

from scripts.spatial import SpatialGrid, box_coverage, linear_query, load_coco, print_image_report


@pytest.fixture
def dataset():
    return load_coco(Path(__file__).with_name("coco_fixture.json"))


def test_load_coco(dataset):
    assert set(dataset["images"]) == {42, 107}
    assert dataset["images"][42]["width"] == 80
    assert dataset["images"][42]["height"] == 40
    assert dataset["category_names"] == {18: "bus"}
    assert {a["id"] for a in dataset["annotations_by_image"][42]} == {7, 91}
    assert dataset["annotations_by_image"][107] == []


def test_report_keeps_both_objects_of_the_same_category(dataset, capsys):
    print_image_report(dataset, 42)
    header, *records = capsys.readouterr().out.splitlines()
    assert header == "street.jpg (80 x 40 pixels)"
    assert sorted(records) == [
        "Annotation ID: 7, Category Name: bus, BBox: [0, 0, 30, 10]",
        "Annotation ID: 91, Category Name: bus, BBox: [21, 1, 2, 2]",
    ]


@pytest.mark.parametrize(("region", "expected"), [
    ([11, 11, 3, 3], 0),
    ([10, 2, 3, 3], 0),
    ([10, 10, 3, 3], 0),
    ([1, 0, 10, 10], 0.9),
    ([0, 0, 0, 10], 0),
    ([9.5, 0, 1, 10], 0.05),
])
def test_coverage_geometry(region, expected):
    assert box_coverage([0, 0, 10, 10], region) == pytest.approx(expected)


def test_coverage_uses_object_area():
    large, small = [0, 0, 30, 10], [24, 0, 6, 10]
    assert box_coverage(large, small) == pytest.approx(0.2)
    assert box_coverage(small, large) == 1
    assert box_coverage([0, 0, 0, 10], large) == 0


@pytest.mark.parametrize("method", ["scan", "grid"])
@pytest.mark.parametrize(("region", "threshold", "expected"), [
    ([24, 0, 6, 10], 0.2, {7}),
    ([24, 0, 6, 10], 0.21, set()),
    ([30, 0, 2, 2], 0, set()),
    ([0, 0, 30, 10], 1, {7, 91}),
], ids=["tail-at-threshold", "tail-below-threshold", "edge-only", "full-boxes"])
def test_region_query(dataset, method, region, threshold, expected):
    rows = dataset["annotations_by_image"][42]
    if method == "scan":
        result = linear_query(rows, region, threshold)
    else:
        result = SpatialGrid(rows, 10).query(region, threshold)
    assert result == expected


@pytest.mark.parametrize("threshold", [-0.1, 1.1])
def test_invalid_threshold(threshold):
    region = [0, 0, 1, 1]
    with pytest.raises(ValueError):
        linear_query([], region, threshold)
    with pytest.raises(ValueError):
        SpatialGrid([], 10).query(region, threshold)


@pytest.mark.parametrize("size", [0, -1])
def test_invalid_cell_size(size):
    with pytest.raises(ValueError):
        SpatialGrid([], size)


def test_cells_stop_at_grid_line():
    grid = SpatialGrid([], 10)
    assert set(grid._cells_for([5, 0, 15, 10])) == {(0, 0), (0, 1)}


def test_default_query_excludes_disjoint_box_in_same_cell(dataset):
    rows = dataset["annotations_by_image"][42]
    region = [23, 1, 1, 1]
    assert linear_query(rows, region) == {7}
    assert SpatialGrid(rows, 10).query(region) == {7}
