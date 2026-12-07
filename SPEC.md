# BoxQuery specification

## 1. Purpose, inputs, and outputs

BoxQuery finds labeled objects in a rectangular region of one COCO image. Given the image's annotations, a query rectangle, and a minimum coverage from 0 to 1 (default 0), both query methods return a set of matching annotation IDs. Two objects of the same category keep their separate IDs. The image report prints the filename and dimensions, followed by each annotation's ID, category name, and bounding box.

In Streamlit, users filter images by category, drag a rectangle on a photo, and inspect individual annotations. The category filter limits the image list. The region query considers every category in the selected image. The slider starts at 20%, and results appear as labeled boxes on the photo and a list ranked by coverage.

Coverage is the area shared by the query rectangle and the object box divided by the area of the object box. A match requires positive coverage at or above the threshold. Edge or corner contact gives zero coverage, as does an empty box. A threshold outside [0, 1] raises ValueError. Coverage measures the labeled rectangle, which can include background pixels.

## 2. Data contract

The input is instances_val2017.json from the [COCO 2017 Train/Val annotations download](https://cocodataset.org/#download).

| JSON array | Required fields | Loader behavior |
|---|---|---|
| images | id, file_name, width, height | Index images by ID and initialize an empty annotation list for each image. |
| categories | id, name | Map category IDs to names. |
| annotations | id, image_id, category_id, bbox | Group records by image_id, preserving their IDs, coordinates, and order within each image. Crowd annotations are included. |

The app joins each validation JPEG to its image record by file_name and uses the recorded width and height to map the selection to image pixels. It reads local photos from data/val2017/ or fetches the matching COCO validation JPEG on demand.

IDs must be unique within each array, and annotation references must resolve. Boxes and query rectangles use finite pixel coordinates in [x, y, width, height] order, measured from the top left, with nonnegative dimensions. The loader preserves fractional coordinates. An image with no annotations has an empty list and returns an empty set for any valid query.

## 3. Data structure and algorithm decision

A linear scan checks every box in the selected image. SpatialGrid builds a dictionary keyed by (row, column), registering an annotation in every cell its box overlaps with positive area. A query visits the cells overlapped by the selection, collects distinct candidate IDs, and checks their exact coverage. A box spanning three cells can therefore be found by its far end. Grid construction requires a positive cell size.

After JSON parsing, indexing the dataset takes expected O(I + A + C) time for I images, A annotations, and C categories. For one image with n annotations, the two query strategies have these expected costs under ordinary dictionary and set lookup:

| Operation | Linear scan | Spatial grid |
|---|---|---|
| Prepare one image after loading | O(1) to look up its annotation list | O(n + M) time and extra space for M total box-to-cell memberships |
| Query one rectangle | O(n) time | O(g + m + k) time for g visited cells, m membership entries read, and k distinct candidates checked |
| Compute coverage for one box | O(1) | O(1) |

Large boxes can appear in many cells. A selection covering most of the image can require checking all n boxes after collecting the candidates.

In a local run of scripts/benchmark.py, both methods agreed on 17,000 regions across 34 validation images and five seeds. With 32-pixel cells and a 20% threshold, the mean times below cover ten queries on the same image. Each image-seed timing is the median of nine runs. Grid time includes one index build.

| Annotations per image | Scan (ms) | Grid (ms) |
|---|---:|---:|
| 3 | 0.028 | 0.061 |
| 10 | 0.087 | 0.092 |
| 20 | 0.170 | 0.120 |
| 30 | 0.256 | 0.167 |
| 40 | 0.337 | 0.207 |
| 52-63 | 0.475 | 0.259 |

For ten queries, 20 annotations was the first measured group where building the grid paid off on average. For one query the scan won in every group. For 100 queries the grid already won in the 10-annotation group. Intermediate counts from 11 to 19 were unmeasured. The interface builds one 32-pixel grid when an image is selected and reuses it for subsequent queries. The benchmark compares this policy with scanning.

## 4. Falsification line

On image 42 in tests/coco_fixture.json, if either method returns anything other than {7} for region [24, 0, 6, 10] at threshold 0.20, or anything other than the empty set at 0.21, it violates the coverage contract.
