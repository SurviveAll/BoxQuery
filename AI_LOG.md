# AI Log

## 2026-12-05 18:55 EST - COCO records and region queries

I asked Codex to walk me through a real COCO annotation, how its IDs link to the image and category records, and how to read its bounding box. Working through one image helped me decide how to organize the lookups. I chose to load the records once and group annotations by image ID.

I wanted the query to distinguish a small overlap from a selection covering most of an object. After discussing possible denominators, I chose the fraction of the object box covered and an inclusive minimum threshold for both search methods. I kept positive overlap as the default so touching only an edge would not count. Codex helped implement the loader and grid, explained how the grid enumerates cells, and checked my linear scan and the grid results against boundary examples and real COCO records.

## 2026-12-05 19:07 EST - Test design

I designed the test plan for loading COCO data, printing image reports, measuring coverage, and checking both query methods, and asked Codex to refine the boundary cases and implement the suite and fixture. I kept the hand-calculated tail example because it catches both a missed grid cell and an incorrect strict threshold.

## 2026-12-07 12:00 EST - Benchmark design and interpretation

I wrote the initial timing loops and asked Codex to review them. I kept separate timings for scanning, building the grid, and querying it because a user pays the build cost once per image. Codex helped verify the results before timing and summarize repeated runs.

Two images and one seed seemed too narrow, so I asked to add images, seeds, and groups with 10, 20, 30, and 40 annotations while keeping the query batches at 1, 10, and 100. Codex updated the script and ran the comparison. On that run, 20 annotations was the first tested group where building a grid saved time on average over 10 queries. I treat that as a workload-specific guideline because the experiment skipped counts between 10 and 20.

## 2026-12-07 13:14 EST - Specification draft

I asked Codex to draft SPEC.md from my design decisions and prompts. I chose to measure coverage against the object's bounding box and to include matches exactly at the threshold. Codex organized those decisions into the four required sections and checked the wording against the code, tests, and benchmark results. I kept the bus-tail example because a reader can work out the expected result by hand and use it to test both query methods.

## 2026-12-07 13:30 EST - Streamlit interface and setup

I asked Codex to build an image browser with drag selection and gave it discretion over how to show the results. I kept the blue selection, labeled yellow boxes, and coverage-ranked results because I can see which objects matched and inspect their coordinates. Codex connected the interface to my spatial grid, set up the project environment, and checked dragging and clearing a selection in a browser. I also asked Codex to document the setup, data download, tests, and launch commands, and to exclude generated caches from the submission.
