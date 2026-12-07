"""Compare repeated region queries on sparse and dense COCO images."""

from random import Random
from statistics import mean, median
from time import perf_counter

import numpy as np

from spatial import SpatialGrid, linear_query, load_coco

SEEDS = (100, 101, 102, 103, 104)
BATCH_SIZES = (1, 10, 100)
CELL_SIZE = 32
MIN_COVERAGE = 0.2
REPEATS = 9


def check_queries(annotations, grid, region, min_coverage, expected=None):
    """Compare both methods for one region, optionally checking a hand-verified answer."""
    linear_ids = linear_query(annotations, region, min_coverage)
    grid_ids = grid.query(region, min_coverage)
    assert linear_ids == grid_ids, "Query results don't match!"
    if expected is not None:
        assert linear_ids == expected, "Expected IDs don't match!"
    return linear_ids


def time_queries(annotations, regions, min_coverage):
    """Measure scan, grid construction, and indexed query times for one batch."""
    start = perf_counter()
    for region in regions:
        linear_query(annotations, region, min_coverage)
    scan_time = perf_counter() - start

    start = perf_counter()
    grid = SpatialGrid(annotations, CELL_SIZE)
    grid_time = perf_counter() - start

    start = perf_counter()
    for region in regions:
        grid.query(region, min_coverage)
    query_time = perf_counter() - start

    return scan_time, grid_time, query_time


def make_regions(image, seed):
    """Generate one repeatable sequence of in-bounds regions for both methods."""
    width, height = image["width"], image["height"]
    rng = np.random.RandomState(seed)
    regions = []
    for _ in range(max(BATCH_SIZES)):
        x = rng.randint(0, width)
        y = rng.randint(0, height)
        regions.append([x, y, rng.randint(1, width - x + 1), rng.randint(1, height - y + 1)])
    return regions


def main():
    """Compare equally weighted image and seed workloads within each annotation-count group."""
    data = load_coco()
    records = data["annotations_by_image"]
    dense = sorted(i for i, rows in records.items() if 52 <= len(rows) <= 63)
    sparse_pool = sorted(i for i, rows in records.items() if len(rows) == 3 and i != 61471)
    sparse = [61471] + Random(507).sample(sparse_pool, len(dense) - 1)
    groups = [("Sparse", sparse)]
    for target in (10, 20, 30, 40):
        pool = sorted(i for i, rows in records.items() if len(rows) == target)
        ids = Random(507).sample(pool, min(len(dense), len(pool)))
        groups.append((f"{target} annotations", ids))
    groups.append(("Dense", dense))
    timings = {}
    print(f"Seeds: {SEEDS} | Cell size: {CELL_SIZE} | Minimum coverage: {MIN_COVERAGE:.0%}")
    print(f"Mean across images and seeds after taking the median of {REPEATS} timed runs.")
    for image_id in [i for _, ids in groups for i in ids]:
        image = data["images"][image_id]
        annotations = records[image_id]
        grid = SpatialGrid(annotations, CELL_SIZE)
        if image_id == 61471:
            check_queries(annotations, grid, [0, 0, image["width"], image["height"]], 1.0,
                          expected={1773, 83689, 1097222})
        for seed in SEEDS:
            regions = make_regions(image, seed)
            for region in regions:
                check_queries(annotations, grid, region, MIN_COVERAGE)
            for count in BATCH_SIZES:
                batch = regions[:count]
                runs = [time_queries(annotations, batch, MIN_COVERAGE) for _ in range(REPEATS)]
                scan = median(s for s, _, _ in runs)
                total = median(b + q for _, b, q in runs)
                build = median(b for _, b, _ in runs)
                query = median(q for _, _, q in runs)
                timings[image_id, seed, count] = tuple(1000 * t for t in (scan, build, query, total))

    for label, ids in groups:
        print(f"\n{label} - image ID (annotations): " +
              ", ".join(f"{i} ({len(records[i])})" for i in ids))
        print("queries    scan_ms   build_ms   query_ms   grid_total_ms")
        for count in BATCH_SIZES:
            samples = [timings[i, seed, count] for i in ids for seed in SEEDS]
            scan, build, query, total = (mean(column) for column in zip(*samples))
            print(f"{count:7d} {scan:10.4f} {build:10.4f} {query:10.4f} {total:15.4f}")


if __name__ == "__main__":
    main()
