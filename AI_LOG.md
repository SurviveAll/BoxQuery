# AI Log

## 2026-12-05 18:55 EST - COCO records and region queries

I asked Codex to walk me through a real COCO annotation, how its IDs link to the image and category records, and how to read its bounding box. Working through one image helped me decide how to organize the lookups. I chose to load the records once and group annotations by image ID.

I wanted the query to distinguish a small overlap from a selection covering most of an object. After discussing possible denominators, I chose the fraction of the object box covered and an inclusive minimum threshold for both search methods. I kept positive overlap as the default so touching only an edge would not count. Codex helped explained how the grid enumerates cells, and checked my linear scan and the grid results against boundary examples and real COCO records.

## 2026-12-05 19:07 EST - Test design

I designed the test plan for loading COCO data, printing image reports, measuring coverage, and checking both query methods, and asked Codex to refine some of the boundary cases.
