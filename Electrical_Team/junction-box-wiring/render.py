"""Render the WireViz harnesses with the shared connector library.

Usage:
    .venv\\Scripts\\python.exe render.py
    .venv\\Scripts\\python.exe render.py harnesses\\isospi_chain.yml

Every library/*.yml file is merged into each harness before rendering, so a
connector is defined once in library/ and used by name in any harness file.
Outputs (.svg, .html, .bom.tsv) land next to the harness YAML. Harness PNGs go to
renders/ only if listed in KEEP_HARNESS_PNGS. A full run (no arguments) clears
renders/*.png first, so it never holds stale images.
Then one board page per board (renders/board_MCU.png, board_CMU.png, ...) is
drawn from the connector library, see BOARDS. Finally the overview sheet (all
harness renders on one page) is rebuilt, see overview.py.

Adds colour code "HV": orange swatch, printed as "HV". Use it in pincolors
(or wire colors) to mark high-voltage pins.
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

import yaml
from wireviz import wireviz as wv
from wireviz import wv_colors

from overview import build_overview

ROOT = Path(__file__).resolve().parent
LIBRARY_DIR = ROOT / "library"
HARNESS_DIR = ROOT / "harnesses"
RENDER_DIR = ROOT / "renders"
MERGED_SECTIONS = ("connectors", "cables")
OUTPUT_FORMATS = ("html", "png", "svg", "tsv")

# Board pages: one PNG per board with every library connector on it, whether a
# harness uses it yet or not. Page name -> connector name prefixes. A connector
# that matches no prefix goes on an "Other" page.
BOARDS = {
    "MCU": ["MASTER_"],
    "CMU": ["CMU_"],
    "DCDC": ["DCDC"],
    "IMD": ["IMD"],
}
BOARD_PREFIX = "board_"  # renders/board_MCU.png, ...

# Harness PNGs worth keeping in renders/ (file names without .yml). The others
# are still drawn, but only into a temporary folder to build the overview.
KEEP_HARNESS_PNGS = ["isospi_chain"]

# Custom colour codes
CUSTOM_COLORS = {
    "HV": "#ff8000",  # same orange as OG
}

for code, hex_value in CUSTOM_COLORS.items():
    wv_colors._color_hex[code] = hex_value
    wv_colors._color_full[code] = code
    wv_colors._color_ger[code] = code

# Graphviz is installed here but may not be on PATH in every shell
GRAPHVIZ_BIN = r"C:\Program Files\Graphviz\bin"
if shutil.which("dot") is None and os.path.isdir(GRAPHVIZ_BIN):
    os.environ["PATH"] += os.pathsep + GRAPHVIZ_BIN


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def merge_into(target, data, source, seen):
    """Add data's connectors/cables to target; refuse duplicate names."""
    for section in MERGED_SECTIONS:
        for name, value in (data.get(section) or {}).items():
            if name in seen:
                sys.exit(f"Error: '{name}' is defined in both {seen[name]} and {source}")
            seen[name] = source
            target.setdefault(section, {})[name] = value


def load_library():
    merged, seen = {}, {}
    for path in sorted(LIBRARY_DIR.glob("*.yml")):
        merge_into(merged, load_yaml(path), path.name, seen)
    return merged, seen


def render(harness_path, library, seen, png_dir):
    harness = load_yaml(harness_path)
    data = {section: dict(library.get(section, {})) for section in MERGED_SECTIONS}
    merge_into(data, harness, harness_path.name, dict(seen))
    for key, value in harness.items():
        if key not in MERGED_SECTIONS:
            data[key] = value
    # Only pass the library parts this harness uses (avoids "not referenced" warnings)
    used = {
        name.split(".")[0]
        for conn_set in data.get("connections") or []
        for item in conn_set
        if isinstance(item, dict)
        for name in item
    }
    for section in MERGED_SECTIONS:
        data[section] = {k: v for k, v in data[section].items() if k in used}
    print("Rendering", harness_path.relative_to(ROOT))
    wv.parse(
        data,
        output_formats=OUTPUT_FORMATS,
        output_dir=harness_path.parent,
        output_name=harness_path.stem,
        image_paths=[harness_path.parent, LIBRARY_DIR],
    )
    # WireViz writes every format to one folder: move the PNG out of harnesses/
    png = harness_path.with_suffix(".png")
    if png.exists():
        shutil.move(png, png_dir / png.name)


def group_boards(connectors):
    """Return {page name: {connector name: definition}}, in BOARDS order."""
    pages = {page: {} for page in BOARDS}
    for name, definition in connectors.items():
        page = next((p for p, prefixes in BOARDS.items()
                     if any(name.startswith(prefix) for prefix in prefixes)), "Other")
        pages.setdefault(page, {})[name] = definition
    return {page: conns for page, conns in pages.items() if conns}


def render_boards(library):
    """Render one PNG per board into renders/, from the connector library alone."""
    for page, connectors in group_boards(library.get("connectors", {})).items():
        # WireViz hides connectors that aren't in a connection: list each one on
        # its own (its first pin), which draws it without any wire.
        connections = [[{name: [(conn.get("pins") or [1])[0]]}] for name, conn in connectors.items()]
        print(f"Rendering board page {page} ({len(connectors)} connectors)")
        wv.parse(
            {"connectors": connectors, "connections": connections},
            output_formats=("png",),
            output_dir=RENDER_DIR,
            output_name=f"{BOARD_PREFIX}{page}",
            image_paths=[LIBRARY_DIR],
        )


if __name__ == "__main__":
    library, seen = load_library()
    RENDER_DIR.mkdir(exist_ok=True)
    full_run = not sys.argv[1:]
    paths = [Path(p).resolve() for p in sys.argv[1:]] or sorted(HARNESS_DIR.glob("*.yml"))
    if full_run:
        for old in RENDER_DIR.glob("*.png"):  # clear stale PNGs
            old.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        png_dir = Path(tmp)
        for path in paths:
            render(path, library, seen, png_dir)
        for stem in KEEP_HARNESS_PNGS:
            if (png_dir / f"{stem}.png").exists():
                shutil.copy(png_dir / f"{stem}.png", RENDER_DIR)
        render_boards(library)
        if full_run:
            build_overview(png_dir)
        else:
            print("Overview not rebuilt (only some harnesses rendered): run render.py with no arguments for that.")
