# BoxQuery

Explore COCO 2017 validation photos by category, draw a rectangle, and inspect the objects it covers. Coverage is the fraction of each object's bounding box inside your selection. Blue marks the selection and yellow marks matching objects.

## Quick start

Run these commands in a Linux or WSL terminal with Python 3.12, venv, Git, curl, and unzip installed.

```bash
git clone https://github.com/SurviveAll/BoxQuery.git
cd BoxQuery
python3.12 -m venv ../.venv
source ../.venv/bin/activate
python -m pip install -r requirements.txt
```

Get the [COCO 2017 Train/Val annotations](https://cocodataset.org/#download). Extract the validation instance file into the location expected by the app:

```bash
mkdir -p data
curl --fail --location --retry 2 https://s3.amazonaws.com/images.cocodataset.org/annotations/annotations_trainval2017.zip -o data/annotations_trainval2017.zip
unzip -o -j data/annotations_trainval2017.zip annotations/instances_val2017.json -d data
```

Run the tests, then start the app:

```bash
pytest
streamlit run app.py
```

Open [BoxQuery on localhost](http://localhost:8501). Filter images by category in the sidebar, choose an image ID, then drag across the photo. Adjust the minimum coverage and inspect a matching annotation's ID, category, and original box. To try the default image (61471), select the whole photo to see all three objects.

Photos load on demand over the internet. For offline use, place the JPEGs you want to inspect in `data/val2017/` using their original COCO filenames. The tests use a small fixture included in the repository and can also run before downloading the annotations.

## Reproduce the benchmark

```bash
python scripts/benchmark.py
```

The benchmark checks query results before timing. Compare `scan_ms` with `grid_total_ms` for the same batch size. Grid total includes one index build. See [SPEC.md](SPEC.md) for the query contract, complexity, and measured results.
