#!/usr/bin/env python3
"""
Extracts and refines the 10 custom hand-inked 2D comic/Roblox expressions directly
from the user's two reference sprite sheets into crisp 2048x2048 RGBA texture atlases
with transparent backgrounds, preserved white eye scleras/teeth, soft anti-aliased
ink fringes, and glowing icy-cyan zombie eye emission maps.

Human 3x2 grid slots:
  (0,0)=Neutral, (1,0)=Happy, (2,0)=Nervous
  (0,1)=Sleep,   (1,1)=Eat,   (2,1)=Determined

Zombie 2x2 grid slots:
  (0,0)=Neutral, (1,0)=Alert
  (0,1)=Lunge,   (1,1)=PoundDoor
"""
import os
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = os.path.abspath("assets/textures/faces")
os.makedirs(OUT_DIR, exist_ok=True)

SHEET_A_PATH = os.path.abspath("public/assets/aistudio/1797145906258_eeb3d8dd.jpg")
SHEET_B_PATH = os.path.abspath("public/assets/aistudio/1797145905262_f9dffe40.jpg")


def make_skin_solid(name: str, rgb: tuple[int, int, int], size: int = 512):
    """Creates a clean, smooth stylized skin tone base texture with subtle top-down warmth."""
    im = Image.new("RGB", (size, size), rgb)
    arr = im.load()
    for y in range(size):
        t = y / float(size - 1)
        f = 1.03 - 0.06 * t
        c = (
            max(0, min(255, int(rgb[0] * f))),
            max(0, min(255, int(rgb[1] * f))),
            max(0, min(255, int(rgb[2] * f))),
        )
        for x in range(size):
            arr[x, y] = c
    im.save(os.path.join(OUT_DIR, f"{name}_skin.png"), optimize=True)


def extract_sheet_boxes(fname: str):
    """Detects the 5 face bounding boxes (3 top, 2 bottom) in a reference sheet."""
    im = Image.open(fname).convert("RGB")
    arr = np.array(im)
    mask = np.min(arr, axis=2) < 235
    h, w = mask.shape
    boxes = []
    for y0, y1 in [(0, int(h * 0.52)), (int(h * 0.52), h)]:
        sub = mask[y0:y1, :]
        col_sum = sub.sum(axis=0) > 3
        segs, in_seg, sx = [], False, 0
        for x in range(w):
            if col_sum[x] and not in_seg:
                in_seg = True
                sx = x
            elif not col_sum[x] and in_seg:
                if x - sx > 20:
                    segs.append((sx, x))
                in_seg = False
        if in_seg and w - sx > 20:
            segs.append((sx, w))
        merged = []
        for s, e in segs:
            if merged and s - merged[-1][1] < 65:
                merged[-1] = (merged[-1][0], e)
            else:
                merged.append((s, e))
        for s, e in merged:
            ys = np.where(sub[:, s:e].sum(axis=1) > 2)[0]
            if len(ys):
                boxes.append((
                    max(0, s - 30),
                    max(0, y0 + int(ys[0]) - 30),
                    min(w, e + 30),
                    min(h, y0 + int(ys[-1]) + 30),
                ))
    if len(boxes) != 5:
        raise RuntimeError(f"Expected 5 faces in {fname}, found {len(boxes)}")
    return im, boxes


# Invisible floodfill-barrier closing lines so open sketch corners preserve white scleras
EYE_BARRIER_LINES = {
    ("A", 1): [
        ((0.41, 0.34), (0.37, 0.56)), ((0.10, 0.44), (0.19, 0.55)),
        ((0.58, 0.34), (0.61, 0.58)), ((0.93, 0.36), (0.82, 0.58)),
    ],
    ("A", 4): [
        ((0.61, 0.29), (0.63, 0.44)), ((0.93, 0.31), (0.83, 0.48)),
    ],
    ("B", 0): [
        ((0.39, 0.40), (0.42, 0.58)), ((0.42, 0.58), (0.31, 0.72)),
        ((0.08, 0.48), (0.16, 0.70)),
        ((0.60, 0.40), (0.57, 0.58)), ((0.57, 0.58), (0.69, 0.72)),
        ((0.92, 0.48), (0.84, 0.70)),
    ],
}


def extract_face_rgba(crop: Image.Image, barrier_lines=()) -> tuple[Image.Image, np.ndarray]:
    """
    Converts white paper background to clean transparent RGBA while preserving interior
    white eye scleras/teeth and de-contaminating anti-aliased edge pixels.
    """
    arr = np.array(crop).astype(np.float32)
    h, w, _ = arr.shape
    mn = arr.min(axis=2)
    mx = arr.max(axis=2)
    sat = mx - mn

    ink_barrier = (mn < 226) | (sat > 18)
    strong_ink = Image.fromarray(((mn < 175) * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(7))
    b_img = Image.fromarray(((ink_barrier | (np.array(strong_ink) > 128)) * 255).astype(np.uint8), "L")
    if barrier_lines:
        bd = ImageDraw.Draw(b_img)
        for p0, p1 in barrier_lines:
            bd.line([(p0[0] * w, p0[1] * h), (p1[0] * w, p1[1] * h)], fill=255, width=max(5, int(w * 0.018)))
    bridged_barrier = np.array(b_img) > 128

    ext_bridged = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if not bridged_barrier[0, x]:
            ext_bridged[0, x] = True
            q.append((0, x))
        if not bridged_barrier[h - 1, x]:
            ext_bridged[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if not bridged_barrier[y, 0] and not ext_bridged[y, 0]:
            ext_bridged[y, 0] = True
            q.append((y, 0))
        if not bridged_barrier[y, w - 1] and not ext_bridged[y, w - 1]:
            ext_bridged[y, w - 1] = True
            q.append((y, w - 1))
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not ext_bridged[ny, nx] and not bridged_barrier[ny, nx]:
                ext_bridged[ny, nx] = True
                q.append((ny, nx))

    is_paper = (mn >= 232) & (sat <= 18)
    ext_border = (np.array(Image.fromarray((ext_bridged * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(7))) > 128) & (~ext_bridged)
    alpha = np.where(ext_bridged, 0.0, 255.0)
    fringe = ext_border & is_paper
    alpha[fringe] = 0.0

    # Smooth un-premultiplied anti-aliasing on exterior neutral gray edges
    aa_mask = ext_border & (~is_paper) & (sat <= 22) & (mn > 80)
    t = np.clip((234.0 - mn[aa_mask]) / (234.0 - 80.0), 0.0, 1.0)
    alpha[aa_mask] = t * 255.0
    for c in range(3):
        arr[aa_mask, c] = np.clip((arr[aa_mask, c] - 255.0 * (1.0 - t)) / np.maximum(0.08, t), 0.0, 255.0)

    rgba = np.dstack([np.clip(arr, 0, 255).astype(np.uint8), np.clip(alpha, 0, 255).astype(np.uint8)])
    interior_white = (~ext_bridged) & (~fringe) & (mn >= 216) & (sat <= 24)
    return Image.fromarray(rgba, "RGBA"), interior_white


def fit_face_into_cell(face_img: Image.Image, cell_px: int, fill_frac: float = 0.78) -> Image.Image:
    """Centers extracted face neatly inside a square cell of `cell_px` with balanced padding."""
    cell = Image.new("RGBA", (cell_px, cell_px), (0, 0, 0, 0))
    # Trim excess transparent margin around face so all faces share uniform visual scale
    bbox = face_img.getbbox()
    cropped = face_img.crop(bbox) if bbox else face_img
    cw, ch = cropped.size
    target_w = cell_px * fill_frac
    target_h = cell_px * (fill_frac * 0.80)
    scale = min(target_w / max(1, cw), target_h / max(1, ch))
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
    ox = (cell_px - nw) // 2
    oy = int(cell_px * 0.50 - nh * 0.50)
    cell.paste(resized, (ox, oy), resized)
    return cell


def load_all_reference_faces() -> dict:
    imA, boxesA = extract_sheet_boxes(SHEET_A_PATH)
    imB, boxesB = extract_sheet_boxes(SHEET_B_PATH)
    faces = {}
    for tag, im, boxes in [("A", imA, boxesA), ("B", imB, boxesB)]:
        for idx, box in enumerate(boxes):
            crop = im.crop(box)
            faces[(tag, idx)] = extract_face_rgba(crop, EYE_BARRIER_LINES.get((tag, idx), ()))
    return faces


# Character skin tones + tailored expression assignments using all 10 reference faces
HUMAN_CHARS = {
    "player": {
        "skin": (240, 198, 174),
        "exprs": {
            "Neutral": ("A", 0),     # Cool half-lidded side-glance
            "Happy": ("A", 3),       # Cheeky fang :3 smirk
            "Nervous": ("B", 0),     # Panicked wide eyes + quivering mouth
            "Sleep": ("B", 4),       # Exhausted deadpan heavy-lidded stare
            "Eat": ("B", 2),         # Tightly squeezed >_< hot-soup blush wince
            "Determined": ("A", 4),  # Fierce one-eye squint + furrowed brows
        },
    },
    "surv01": {
        "skin": (248, 208, 188),
        "exprs": {
            "Neutral": ("B", 1),     # Confident smug winged-liner smirk
            "Happy": ("B", 3),       # Bright cheerful :3D smile + pink blush
            "Nervous": ("B", 0),     # Panicked wide eyes
            "Sleep": ("A", 2),       # Tired droopy eye-bags
            "Eat": ("B", 2),         # >_< squeezed pink-blush chew
            "Determined": ("A", 4),  # Fierce one-eye squint
        },
    },
    "surv02": {
        "skin": (222, 174, 144),
        "exprs": {
            "Neutral": ("A", 0),     # Cool half-lidded side-glance
            "Happy": ("A", 3),       # Cheeky fang grin
            "Nervous": ("B", 0),     # Panicked wide eyes
            "Sleep": ("A", 2),       # Tired droopy eye-bags
            "Eat": ("B", 3),         # Big happy open :3D smile
            "Determined": ("A", 1),  # Fierce manic wide-eyed fang grin
        },
    },
    "surv03": {
        "skin": (244, 204, 184),
        "exprs": {
            "Neutral": ("B", 1),     # Confident winged-liner smirk
            "Happy": ("B", 3),       # Cheerful glossy :3D smile
            "Nervous": ("B", 2),     # >_< squeezed distressed blush
            "Sleep": ("B", 4),       # Exhausted deadpan stare
            "Eat": ("A", 3),         # Cheeky fang :3 munch
            "Determined": ("A", 4),  # Fierce squint
        },
    },
}

HUMAN_SLOTS = [
    ("Neutral", 0, 0),
    ("Happy", 1, 0),
    ("Nervous", 2, 0),
    ("Sleep", 0, 1),
    ("Eat", 1, 1),
    ("Determined", 2, 1),
]

ZOMBIE_SLOTS = [
    ("Neutral", 0, 0, ("B", 4)),
    ("Alert", 1, 0, ("B", 0)),
    ("Lunge", 0, 1, ("A", 1)),
    ("PoundDoor", 1, 1, ("A", 4)),
]


def build_human_atlas(char_id: str, cfg: dict, ref_faces: dict):
    make_skin_solid(char_id, cfg["skin"], size=512)
    atlas = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    cell_px = 620
    slot_w = 2048 / 3.0
    slot_h = 2048 / 2.0

    for expr, col, row in HUMAN_SLOTS:
        face_img, _ = ref_faces[cfg["exprs"][expr]]
        cell = fit_face_into_cell(face_img, cell_px, fill_frac=0.80)
        px = int((col + 0.5) * slot_w - cell_px * 0.5)
        py = int((row + 0.5) * slot_h - cell_px * 0.5)
        atlas.paste(cell, (px, py), cell)

    out_path = os.path.join(OUT_DIR, f"{char_id}_atlas.png")
    atlas.save(out_path, optimize=True)
    print(f"Saved {out_path}")


def build_zombie_atlas(ref_faces: dict):
    make_skin_solid("zombie", (166, 182, 194), size=512)
    atlas_alb = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    atlas_em = Image.new("RGBA", (2048, 2048), (0, 0, 0, 255))
    cell_px = 900
    slot_w = 1024.0
    slot_h = 1024.0

    for expr, col, row, key in ZOMBIE_SLOTS:
        face_img, iwhite = ref_faces[key]
        arr = np.array(face_img).copy()
        h, w, _ = arr.shape
        yy = np.arange(h)[:, None] / float(h)
        xx = np.arange(w)[None, :] / float(w)
        # Only actual eye interiors (left or right eye region in upper 62%), never nose hatching!
        eye_region = (yy < 0.62) & ((xx < 0.44) | (xx > 0.56))
        glow_mask = iwhite & eye_region

        if expr == "Neutral":
            # Heavy-lidded B4 has shaded/open corners; paint crisp cyan eye glow strictly inside the two eye slits
            mn_px = arr[:, :, :3].min(axis=2)
            for ex_c in (0.28, 0.72):
                in_slit = ((xx - ex_c) ** 2) / (0.080 ** 2) + ((yy - 0.50) ** 2) / (0.042 ** 2) <= 1.0
                glow_mask = glow_mask | (in_slit & (mn_px > 120))

        # Tint zombie face shading slightly icy-cool & fill glowing cyan eyes
        arr[glow_mask, 0] = 88
        arr[glow_mask, 1] = 242
        arr[glow_mask, 2] = 255
        arr[glow_mask, 3] = 255

        em_arr = np.zeros((h, w, 4), dtype=np.uint8)
        em_arr[:, :, 3] = 255
        em_arr[glow_mask, 0] = 72
        em_arr[glow_mask, 1] = 240
        em_arr[glow_mask, 2] = 255

        # Preserve exact same crop bbox for both albedo & emission so eyes stay 100% aligned
        bbox = face_img.getbbox()
        alb_crop = Image.fromarray(arr, "RGBA").crop(bbox)
        em_crop = Image.fromarray(em_arr, "RGBA").crop(bbox)

        cw, ch = alb_crop.size
        scale = min((cell_px * 0.80) / max(1, cw), (cell_px * 0.64) / max(1, ch))
        nw, nh = max(1, int(round(cw * scale))), max(1, int(round(ch * scale)))

        alb_cell = Image.new("RGBA", (cell_px, cell_px), (0, 0, 0, 0))
        em_cell = Image.new("RGBA", (cell_px, cell_px), (0, 0, 0, 255))
        ox = (cell_px - nw) // 2
        oy = int(cell_px * 0.50 - nh * 0.50)
        alb_cell.paste(alb_crop.resize((nw, nh), Image.Resampling.LANCZOS), (ox, oy))
        em_cell.paste(em_crop.resize((nw, nh), Image.Resampling.LANCZOS), (ox, oy))

        px = int((col + 0.5) * slot_w - cell_px * 0.5)
        py = int((row + 0.5) * slot_h - cell_px * 0.5)
        atlas_alb.paste(alb_cell, (px, py), alb_cell)
        atlas_em.paste(em_cell, (px, py))

    atlas_alb.save(os.path.join(OUT_DIR, "zombie_atlas.png"), optimize=True)
    atlas_em.convert("RGB").save(os.path.join(OUT_DIR, "zombie_atlas_emission.png"), optimize=True)
    print("Saved zombie_atlas.png & zombie_atlas_emission.png")


def main():
    ref_faces = load_all_reference_faces()
    for cid, cfg in HUMAN_CHARS.items():
        build_human_atlas(cid, cfg, ref_faces)
    build_zombie_atlas(ref_faces)


if __name__ == "__main__":
    main()
