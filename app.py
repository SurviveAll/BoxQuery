"""Inspect COCO annotations by drawing a region on a validation image."""

import base64
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import streamlit as st

from scripts.spatial import DATA_FILE, SpatialGrid, box_coverage, load_coco

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="BoxQuery", layout="wide")

canvas = st.components.v2.component(
    "boxquery_canvas",
    html='<canvas aria-label="Draw a rectangular region on the selected COCO image"></canvas>',
    css="canvas {display:block; max-width:100%; height:auto; cursor:crosshair; touch-action:none;}",
    js=(ROOT / "scripts" / "selection.js").read_text(),
)


@st.cache_resource
def catalog():
    """Index categories for browsing, keeping each image once per category."""
    data = load_coco()
    by_category = {key: [] for key in data["category_names"]}
    for image_id, rows in data["annotations_by_image"].items():
        for category in {row["category_id"] for row in rows}:
            by_category[category].append(image_id)
    return data, by_category


@st.cache_data(max_entries=32)
def photo(filename):
    """Read a local validation JPEG when available, otherwise fetch it on demand."""
    path = DATA_FILE.parent / "val2017" / filename
    if path.is_file():
        raw = path.read_bytes()
    else:
        with urlopen(f"https://s3.amazonaws.com/images.cocodataset.org/val2017/{filename}",
                     timeout=12) as response:
            raw = response.read()
    return "data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii")


st.title("BoxQuery: Exploring COCO Annotations with a Spatial Index.")
if not DATA_FILE.exists():
    st.error(f"Place the COCO 2017 validation annotations at {DATA_FILE}.")
    st.stop()

data, by_category = catalog()
names = data["category_names"]
with st.sidebar:
    st.header("Image browser")
    category = st.selectbox("Filter images by category", [None, *sorted(names, key=names.get)],
                            format_func=lambda c: "All categories" if c is None else names[c])
    ids = sorted(data["images"] if category is None else by_category[category])
    image_id = st.selectbox("Image ID", ids, index=ids.index(61471) if 61471 in ids else 0)
    percent = st.slider("Minimum object coverage (%)", 0, 100, 20)
    if st.button("Clear selection"):
        st.session_state.region = None

info = data["images"][image_id]
rows = data["annotations_by_image"][image_id]
if st.session_state.get("active_image") != image_id:
    st.session_state.active_image = image_id
    st.session_state.grid = SpatialGrid(rows, 32)
    st.session_state.region = None

region = st.session_state.region
grid = st.session_state.grid
hits = grid.query(region, percent / 100) if region else set()
matches = sorted(((key, box_coverage(grid.annotations[key]["bbox"], region)) for key in hits),
                 key=lambda item: (-item[1], item[0]))
st.subheader(info["file_name"])
st.caption(f'{info["width"]} × {info["height"]} px · {len(rows)} annotations')
left, right = st.columns([2, 1])
with left:
    st.write("Drag across the photo to select a region.")
    try:
        source = photo(info["file_name"])
    except (URLError, OSError) as error:
        st.error(f"Could not load this photo. Retry or place it in data/val2017/. {error}")
        st.stop()
    result = canvas(
        key=f"canvas_{image_id}", on_selection_change=lambda: None,
        data=dict(source=source, width=info["width"], height=info["height"], region=region,
                  boxes=[dict(id=key, box=grid.annotations[key]["bbox"]) for key, _ in matches]),
    )
    if result.selection is not None and result.selection != region:
        st.session_state.region = result.selection
        st.rerun()

with right:
    st.subheader("Region results")
    if region:
        st.caption("Selection (x, y, width, height): " + ", ".join(map(str, region)))
        noun = "annotation" if len(matches) == 1 else "annotations"
        st.write(f"**{len(matches)} matching {noun}**")
        if matches:
            summary = [{"ID": key, "Category": names[grid.annotations[key]["category_id"]],
                        "Coverage (%)": round(100 * share, 2)} for key, share in matches]
            st.dataframe(summary, hide_index=True)
        else:
            st.caption("Try a larger region or lower the minimum coverage.")
    else:
        st.caption("Select a region to see matching objects and their coverage.")

    if rows:
        st.subheader("Annotation details")
        keys = [key for key, _ in matches] or sorted(grid.annotations)
        key = st.selectbox("Inspect annotation", keys, format_func=lambda i:
                           f"{i} · {names[grid.annotations[i]['category_id']]}")
        row = grid.annotations[key]
        st.write("Bounding box (x, y, width, height)")
        st.code(str(row["bbox"]))
        if region:
            st.caption(f'Object coverage: {100 * box_coverage(row["bbox"], region):.2f}%')
