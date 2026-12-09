"""Build one overview sheet from all harness renders, grouped into sections.

Writes renders/overview.png (one big image, from the harness PNGs) and
harnesses/overview.html (vector, from the harness SVGs, open in a browser).
render.py calls this at the end of a full run (no arguments), passing the folder
it rendered the harness PNGs into. Run render.py to rebuild it.

Edit SECTIONS to change the grouping. A harness not listed goes into "Other".
"""
import html
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
HARNESS_DIR = ROOT / "harnesses"
RENDER_DIR = ROOT / "renders"
OUT_NAME = "overview"
SHEET_TITLE = "Harness overview"

# Section title -> harness file names (without .yml), in display order
SECTIONS = {
    "Junction box": ["junction_box"],
    "BMS master (Inside the junction box)": ["master_main", "can_bus", "master_programming"],
    "isoSPI (for CMU)": ["isospi_chain"],
    "CMU": ["cmu_cell_taps", "cmu_ntc"],
}

# PNG layout (pixels)
MARGIN = 60          # around the whole sheet
PAD = 40             # inside each section box
GAP = 60             # between sections
ITEM_GAP = 50        # between harnesses inside a section
SHEET_TITLE_SIZE = 72
SECTION_TITLE_SIZE = 52
ITEM_TITLE_SIZE = 36
BOX_WIDTH = 6
HEADER_COLOR = (45, 45, 45)
BOX_COLOR = (45, 45, 45)
BG_COLOR = (255, 255, 255)
TEXT_COLOR = (20, 20, 20)
MUTED_COLOR = (110, 110, 110)


def group_harnesses():
    """Return [(section title, [harness stems])], skipping empty sections."""
    stems = [p.stem for p in sorted(HARNESS_DIR.glob("*.yml"))]
    groups = [(title, [s for s in names if s in stems]) for title, names in SECTIONS.items()]
    listed = {s for _, names in groups for s in names}
    other = [s for s in stems if s not in listed]
    if other:
        groups.append(("Other", other))
    return [(title, names) for title, names in groups if names]


def load_font(size, bold=False):
    names = ["arialbd.ttf", "Arial Bold.ttf"] if bold else ["arial.ttf", "Arial.ttf"]
    names += ["DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def text_height(font):
    top, bottom = font.getbbox("Ag")[1::2]
    return bottom - top


def build_png(groups, stamp, png_dir):
    sheet_font = load_font(SHEET_TITLE_SIZE, bold=True)
    section_font = load_font(SECTION_TITLE_SIZE, bold=True)
    item_font = load_font(ITEM_TITLE_SIZE, bold=True)
    small_font = load_font(ITEM_TITLE_SIZE)
    header_h = text_height(section_font) + 2 * 24
    item_title_h = text_height(item_font) + 20

    # Load images and measure each section
    sections = []
    for title, stems in groups:
        items = []
        for stem in stems:
            png = png_dir / f"{stem}.png"
            if not png.exists():
                print(f"Overview: no render for {stem}, skipped (run render.py)")
                continue
            items.append((stem, Image.open(png).convert("RGB")))
        if not items:
            continue
        inner_w = max(img.width for _, img in items)
        inner_h = sum(item_title_h + img.height for _, img in items) + ITEM_GAP * (len(items) - 1)
        sections.append((title, items, inner_w, inner_h))
    if not sections:
        return None

    sheet_title_h = text_height(sheet_font) + text_height(small_font) + 40
    box_w = max(w for *_, w, _ in sections) + 2 * PAD
    width = box_w + 2 * MARGIN
    height = (2 * MARGIN + sheet_title_h + GAP
              + sum(header_h + 2 * PAD + h for *_, h in sections) + GAP * (len(sections) - 1))

    sheet = Image.new("RGB", (width, height), BG_COLOR)
    draw = ImageDraw.Draw(sheet)

    y = MARGIN
    draw.text((MARGIN, y), SHEET_TITLE, font=sheet_font, fill=TEXT_COLOR)
    y += text_height(sheet_font) + 30
    draw.text((MARGIN, y), f"Generated {stamp}", font=small_font, fill=MUTED_COLOR)
    y = MARGIN + sheet_title_h + GAP

    for title, items, _, inner_h in sections:
        box_h = header_h + 2 * PAD + inner_h
        x0, y0, x1, y1 = MARGIN, y, MARGIN + box_w, y + box_h
        draw.rectangle([x0, y0, x1, y0 + header_h], fill=HEADER_COLOR)
        draw.text((x0 + PAD, y0 + header_h / 2), title, font=section_font,
                  fill=(255, 255, 255), anchor="lm")
        draw.rectangle([x0, y0, x1, y1], outline=BOX_COLOR, width=BOX_WIDTH)

        iy = y0 + header_h + PAD
        for stem, img in items:
            draw.text((x0 + PAD, iy), f"{stem}.yml", font=item_font, fill=TEXT_COLOR)
            iy += item_title_h
            sheet.paste(img, (x0 + PAD, iy))
            iy += img.height + ITEM_GAP
        y = y1 + GAP

    out = RENDER_DIR / f"{OUT_NAME}.png"
    sheet.save(out, optimize=True)
    return out


def build_html(groups, stamp):
    parts = []
    nav = []
    for i, (title, stems) in enumerate(groups):
        anchor = f"s{i}"
        nav.append(f'<a href="#{anchor}">{html.escape(title)}</a>')
        figs = []
        for stem in stems:
            if not (HARNESS_DIR / f"{stem}.svg").exists():
                continue
            src = f"{stem}.svg"  # overview.html sits in harnesses/ next to the SVGs
            figs.append(
                f'<figure><figcaption>{html.escape(stem)}.yml</figcaption>'
                f'<a href="{src}"><img src="{src}" alt="{html.escape(stem)} render"></a></figure>'
            )
        if figs:
            parts.append(f'<section id="{anchor}"><h2>{html.escape(title)}</h2>{"".join(figs)}</section>')

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SHEET_TITLE}</title>
<style>
  body {{ font-family: Arial, Helvetica, sans-serif; background: #fff; color: #141414; margin: 24px; }}
  h1 {{ margin: 0 0 4px; }}
  .stamp {{ color: #6e6e6e; margin: 0 0 16px; }}
  nav {{ position: sticky; top: 0; background: #fff; padding: 8px 0; border-bottom: 1px solid #ddd; margin-bottom: 24px; z-index: 1; }}
  nav a {{ margin-right: 16px; color: #2d2d2d; font-weight: bold; }}
  section {{ border: 3px solid #2d2d2d; border-radius: 6px; margin: 0 0 32px; scroll-margin-top: 56px; }}
  section > h2 {{ margin: 0; padding: 12px 20px; background: #2d2d2d; color: #fff; }}
  figure {{ margin: 20px; overflow-x: auto; }}
  figcaption {{ font-weight: bold; margin-bottom: 8px; }}
  img {{ max-width: none; display: block; }}
</style>
</head>
<body>
<h1>{SHEET_TITLE}</h1>
<p class="stamp">Generated {stamp}. Click a drawing to open it on its own.</p>
<nav>{"".join(nav)}</nav>
{"".join(parts)}
</body>
</html>
"""
    out = HARNESS_DIR / f"{OUT_NAME}.html"
    out.write_text(page, encoding="utf-8")
    return out


def build_overview(png_dir):
    """png_dir: folder holding every harness PNG (render.py passes its temp folder)."""
    RENDER_DIR.mkdir(exist_ok=True)
    groups = group_harnesses()
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    png = build_png(groups, stamp, Path(png_dir))
    page = build_html(groups, stamp)
    for out in (png, page):
        if out:
            print("Overview:", out.relative_to(ROOT))

