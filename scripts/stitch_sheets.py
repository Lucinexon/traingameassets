#!/usr/bin/env python3
"""Stitches individual Cycles render tiles into labeled category contact sheets."""
import os
import sys
import glob
import math
from PIL import Image, ImageDraw, ImageFont

TILES_DIR = os.path.abspath("_renders/tiles")
OUT_DIR = os.path.abspath("_renders")


def stitch_group(group: str, out_name: str, cols: int = 4):
    paths = sorted(glob.glob(os.path.join(TILES_DIR, f"{group}__*.png")))
    if not paths:
        print(f"No tiles for {group}")
        return
    tile_w, tile_h = 360, 360
    label_h = 34
    cell_w, cell_h = tile_w, tile_h + label_h
    rows = math.ceil(len(paths) / cols)
    header_h = 56
    sheet = Image.new("RGB", (cols * cell_w, header_h + rows * cell_h), (24, 28, 34))
    draw = ImageDraw.Draw(sheet)

    try:
        font_hdr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        font_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    except Exception:
        font_hdr = ImageFont.load_default()
        font_lbl = ImageFont.load_default()

    draw.text((18, 16), f"ASSET CONTACT SHEET: {group.upper()} ({len(paths)} views)", fill=(235, 240, 248), font=font_hdr)

    for idx, p in enumerate(paths):
        r = idx // cols
        c = idx % cols
        x = c * cell_w
        y = header_h + r * cell_h
        im = Image.open(p).convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        draw.rectangle([x, y, x + tile_w - 1, y + cell_h - 1], outline=(55, 64, 78), width=1)
        base = os.path.basename(p).replace(".png", "")
        parts = base.split("__")
        label = f"{parts[1]} ({parts[2]})" if len(parts) >= 3 else base
        draw.rectangle([x, y + tile_h, x + tile_w, y + cell_h], fill=(32, 37, 45))
        draw.text((x + 10, y + tile_h + 8), label, fill=(220, 228, 240), font=font_lbl)

    out_path = os.path.join(OUT_DIR, out_name)
    sheet.save(out_path, optimize=True)
    print(f"Saved {out_path} ({sheet.size})")


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    groups = [
        ("train", "contact_sheet_train.png", 2),
        ("characters", "contact_sheet_characters.png", 4),
        ("expressions", "contact_sheet_expressions.png", 4),
        ("animations", "contact_sheet_animations.png", 4),
        ("starter", "contact_sheet_starter.png", 4),
        ("decor", "contact_sheet_decor.png", 5),
        ("world", "contact_sheet_world.png", 5),
    ]
    for grp, out_name, cols in groups:
        if only is None or only == grp or (only == "characters" and grp in ("characters", "expressions", "animations")):
            stitch_group(grp, out_name, cols=cols)


if __name__ == "__main__":
    main()
