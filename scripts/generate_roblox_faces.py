#!/usr/bin/env python3
"""
Synthesizes supersampled (2x cell -> Lanczos downsample) lively hand-inked 2D Roblox-style
facial expression texture atlases (2048x2048 RGBA with transparent background) +
clean solid skin base textures.

Matches the expressive modern 2D Roblox aesthetic:
  - Bold tapered brush-inked upper eyelash arches with crisp corner flicks
  - Large luminous glossy eyes with dual catchlights & open lower rim
  - Soft horizontal rosy/peach blush band + cute stylized nose mark
  - Dynamic expressive brows & lively mouths (:3 tongue, grins, smirks, etc.)

Human 3x2 grid slots:
  (0,0)=Neutral, (1,0)=Happy, (2,0)=Nervous
  (0,1)=Sleep,   (1,1)=Eat,   (2,1)=Determined

Zombie 2x2 grid slots:
  (0,0)=Neutral, (1,0)=Alert
  (0,1)=Lunge,   (1,1)=PoundDoor
"""
import os
import math
from PIL import Image, ImageDraw, ImageChops, ImageFilter

OUT_DIR = os.path.abspath("assets/textures/faces")
os.makedirs(OUT_DIR, exist_ok=True)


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


def eval_cubic_bezier(p0, p1, p2, p3, steps: int = 48):
    pts = []
    for i in range(steps + 1):
        t = i / float(steps)
        u = 1.0 - t
        x = (u**3) * p0[0] + 3 * (u**2) * t * p1[0] + 3 * u * (t**2) * p2[0] + (t**3) * p3[0]
        y = (u**3) * p0[1] + 3 * (u**2) * t * p1[1] + 3 * u * (t**2) * p2[1] + (t**3) * p3[1]
        pts.append((x, y))
    return pts


def draw_tapered_ribbon(draw: ImageDraw.ImageDraw, pts: list, w_func, fill):
    """Draws a smooth variable-width hand-inked brush stroke along a polyline."""
    n = len(pts)
    if n < 2:
        return
    left_side = []
    right_side = []
    for i in range(n):
        t = i / float(n - 1)
        if i == 0:
            dx = pts[1][0] - pts[0][0]
            dy = pts[1][1] - pts[0][1]
        elif i == n - 1:
            dx = pts[-1][0] - pts[-2][0]
            dy = pts[-1][1] - pts[-2][1]
        else:
            dx = pts[i + 1][0] - pts[i - 1][0]
            dy = pts[i + 1][1] - pts[i - 1][1]
        ln = math.hypot(dx, dy)
        if ln < 1e-6:
            nx, ny = 0.0, -1.0
        else:
            nx, ny = -dy / ln, dx / ln
        half_w = 0.5 * w_func(t)
        left_side.append((pts[i][0] + nx * half_w, pts[i][1] + ny * half_w))
        right_side.append((pts[i][0] - nx * half_w, pts[i][1] - ny * half_w))
    poly = left_side + list(reversed(right_side))
    draw.polygon(poly, fill=fill)
    for idx, t in [(0, 0.0), (-1, 1.0)]:
        r = 0.45 * w_func(t)
        if r > 0.8:
            p = pts[idx]
            draw.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill)


def draw_tapered_bezier(draw: ImageDraw.ImageDraw, p0, p1, p2, p3, w_start: float, w_mid: float, w_end: float, fill, steps: int = 56):
    pts = eval_cubic_bezier(p0, p1, p2, p3, steps=steps)
    def wf(t):
        if t < 0.5:
            u = t * 2.0
            u = u * u * (3.0 - 2.0 * u)
            return w_start + (w_mid - w_start) * u
        else:
            u = (t - 0.5) * 2.0
            u = u * u * (3.0 - 2.0 * u)
            return w_mid + (w_end - w_mid) * u
    draw_tapered_ribbon(draw, pts, wf, fill)


def draw_blush_band(target_img: Image.Image, cx: float, cy: float, S: float, style: dict, expr: str):
    """Soft horizontal rosy/peach blush band across cheeks + nose bridge (matching reference style!)."""
    strength = 1.0 if expr in ("Happy", "Eat") else (0.78 if expr in ("Neutral", "Sleep") else 0.55)
    base_rgb = style.get("blush_rgb", (236, 132, 152))
    alpha = int(style.get("blush_alpha", 96) * strength)
    if alpha <= 0:
        return

    layer = Image.new("RGBA", target_img.size, base_rgb + (0,))
    ld = ImageDraw.Draw(layer, "RGBA")
    bw = S * 0.320
    bh = S * 0.044
    by = cy + S * 0.072
    ld.rounded_rectangle([cx - bw, by - bh, cx + bw, by + bh], radius=int(bh * 0.95), fill=base_rgb + (alpha,))
    for side in (-1, 1):
        ox = cx + side * S * 0.21
        ld.ellipse([ox - S * 0.088, by - bh * 1.05, ox + S * 0.088, by + bh * 1.05], fill=base_rgb + (int(alpha * 0.55),))
    r, g, b, a_ch = layer.split()
    a_ch = a_ch.filter(ImageFilter.GaussianBlur(radius=S * 0.011))
    layer = Image.merge("RGBA", (r, g, b, a_ch))
    target_img.alpha_composite(layer)


def draw_nose_mark(draw: ImageDraw.ImageDraw, cx: float, cy: float, S: float, style: dict):
    """Cute stylized 2D nose squiggle/tick over the blush band like the reference image."""
    ncol = style.get("nose_color", (176, 94, 108)) + (210,)
    ny = cy + S * 0.068
    p0 = (cx - S * 0.024, ny + S * 0.008)
    p1 = (cx - S * 0.006, ny - S * 0.012)
    p2 = (cx + S * 0.008, ny + S * 0.014)
    p3 = (cx + S * 0.026, ny - S * 0.004)
    draw_tapered_bezier(draw, p0, p1, p2, p3, S * 0.006, S * 0.011, S * 0.006, ncol, steps=28)


def draw_expressive_eye(
    target_img: Image.Image,
    cx: float,
    cy: float,
    S: float,
    style: dict,
    side: int,
    pupil_scale: float = 1.0,
    pupil_offset: tuple[float, float] = (0.0, 0.0),
    lid_cut: float = 0.0,   # 0.0 = wide open, 0.32 = determined/relaxed slant
    wide: bool = False,
):
    """
    Draws a lively, high-craft 2D Roblox/anime eye matching the attached reference:
      - Large dark glossy eye with colorful lower iris gradient & crisp sclera
      - Bold tapered brush-inked upper lash arch with pointed outer wing & tiny lash dot
      - Open/soft lower rim (no stiff 360° wire cage)
      - Big luminous white specular catchlights
    """
    ink = (16, 14, 18, 255)
    iris_out = style["iris_outer"]
    iris_in = style["iris_inner"]
    lashes = bool(style.get("lashes", False))

    pad = int(S * 0.25)
    box_s = pad * 2
    eye_im = Image.new("RGBA", (box_s, box_s), (0, 0, 0, 0))
    ed = ImageDraw.Draw(eye_im, "RGBA")
    ecx, ecy = float(pad), float(pad)

    ew = S * (0.114 if wide else 0.106)
    eh = S * (0.146 if wide else 0.136)

    # Soft sclera base with delicate warm-gray outer outline (very subtle on bottom)
    ed.ellipse([ecx - ew, ecy - eh, ecx + ew, ecy + eh], fill=(251, 251, 253, 255))

    # Rich big iris + glossy pupil filling the expressive Roblox eye cleanly
    iw = ew * 0.80
    ih = eh * 0.84
    ix = ecx + pupil_offset[0] * ew - side * ew * 0.05
    iy = ecy + eh * 0.06 + pupil_offset[1] * eh

    # Outer deep iris ring
    ed.ellipse([ix - iw, iy - ih, ix + iw, iy + ih], fill=iris_out + (255,))
    # Bright luminous lower iris glow
    ed.ellipse([ix - iw * 0.84, iy - ih * 0.15, ix + iw * 0.84, iy + ih * 0.90], fill=iris_in + (255,))
    # Deep glossy core pupil (large & soulful like reference!)
    pw = iw * 0.72 * pupil_scale
    ph = ih * 0.74 * pupil_scale
    ed.ellipse([ix - pw, iy - ph * 1.04, ix + pw, iy + ph * 0.92], fill=ink)

    # Crisp dual glossy catchlights
    r1 = ew * 0.28
    c1x = ix - iw * 0.26
    c1y = iy - ih * (0.12 if lid_cut > 0.15 else 0.34)
    ed.ellipse([c1x - r1, c1y - r1 * 1.15, c1x + r1, c1y + r1 * 1.15], fill=(255, 255, 255, 255))

    r2 = ew * 0.13
    c2x = ix + iw * 0.32
    c2y = iy + ih * 0.38
    ed.ellipse([c2x - r2, c2y - r2, c2x + r2, c2y + r2], fill=(255, 255, 255, 242))

    # Optional eyelid mask (for Determined or relaxed half-lid gaze)
    if lid_cut > 0.01:
        mask = Image.new("L", (box_s, box_s), 255)
        md = ImageDraw.Draw(mask)
        lid_outer_y = ecy - eh * (0.85 - lid_cut * 0.9)
        lid_inner_y = ecy - eh * (0.85 - lid_cut * 1.95)
        ox = ecx + side * ew * 1.35
        ix_m = ecx - side * ew * 1.35
        md.polygon([(ox, 0), (ix_m, 0), (ix_m, lid_inner_y), (ox, lid_outer_y)], fill=0)
        r, g, b, a = eye_im.split()
        eye_im = Image.merge("RGBA", (r, g, b, ImageChops.multiply(a, mask)))

    target_img.alpha_composite(eye_im, (int(cx - pad), int(cy - pad)))

    # Bold tapered hand-inked upper eyelash arch directly over composite!
    td = ImageDraw.Draw(target_img, "RGBA")
    if lid_cut > 0.12:
        p_in = (cx - side * ew * 1.06, cy - eh * (0.82 - lid_cut * 1.92))
        p_out = (cx + side * ew * 1.10, cy - eh * (0.82 - lid_cut * 0.88))
        c1 = (cx - side * ew * 0.35, cy - eh * (0.95 - lid_cut * 1.55))
        c2 = (cx + side * ew * 0.45, cy - eh * (0.95 - lid_cut * 1.05))
        draw_tapered_bezier(td, p_in, c1, c2, p_out, S * 0.014, S * 0.032, S * 0.018, ink)
        w_tip = (p_out[0] + side * S * 0.028, p_out[1] - S * 0.018)
        draw_tapered_bezier(td, p_out, (p_out[0] + side * S * 0.012, p_out[1] - S * 0.005), w_tip, w_tip, S * 0.018, S * 0.010, S * 0.003, ink, steps=16)
    else:
        # Classic bold rounded-arch Roblox lash with tapered tips + cute tiny corner flick!
        p_in = (cx - side * ew * 0.96, cy - eh * 0.12)
        p_out = (cx + side * ew * 1.04, cy - eh * 0.04)
        c1 = (cx - side * ew * 0.68, cy - eh * 1.22)
        c2 = (cx + side * ew * 0.72, cy - eh * 1.22)
        draw_tapered_bezier(td, p_in, c1, c2, p_out, S * 0.011, S * 0.036, S * 0.015, ink)

        # Tiny outer corner lash dot/tick (exact signature detail from reference image!)
        dot_x = p_out[0] - side * S * 0.004
        dot_y = cy + eh * 0.42
        dr = S * 0.009
        td.ellipse([dot_x - dr, dot_y - dr * 1.25, dot_x + dr, dot_y + dr * 1.25], fill=ink)

        if lashes:
            # Extra feminine outer wing flicks
            f0 = (cx + side * ew * 0.96, cy - eh * 0.44)
            f1 = (f0[0] + side * S * 0.032, f0[1] - S * 0.024)
            draw_tapered_bezier(td, f0, ((f0[0] + f1[0]) * 0.5, f0[1] - S * 0.006), f1, f1, S * 0.018, S * 0.010, S * 0.003, ink, steps=16)
            f2 = (cx + side * ew * 1.02, cy - eh * 0.18)
            f3 = (f2[0] + side * S * 0.028, f2[1] - S * 0.008)
            draw_tapered_bezier(td, f2, ((f2[0] + f3[0]) * 0.5, f2[1]), f3, f3, S * 0.013, S * 0.008, S * 0.002, ink, steps=14)

    # Delicate tapered subtle lower lash accent (open breathy look)
    lb_in = (cx - side * ew * 0.52, cy + eh * 0.92)
    lb_out = (cx + side * ew * 0.62, cy + eh * 0.88)
    draw_tapered_bezier(
        td, lb_in,
        (cx - side * ew * 0.15, cy + eh * 1.04),
        (cx + side * ew * 0.25, cy + eh * 1.02),
        lb_out, S * 0.003, S * 0.011, S * 0.004, ink, steps=28
    )


def draw_wink_arch(draw: ImageDraw.ImageDraw, cx: float, cy: float, S: float, side: int, lashes: bool = False):
    """Draws a super lively bold tapered winking/smiling eye arch matching the left eye of the reference image!"""
    ink = (16, 14, 18, 255)
    ew = S * 0.104
    eh = S * 0.125
    p_in = (cx - side * ew * 0.92, cy + eh * 0.34)
    p_out = (cx + side * ew * 0.98, cy + eh * 0.28)
    c1 = (cx - side * ew * 0.64, cy - eh * 1.02)
    c2 = (cx + side * ew * 0.68, cy - eh * 0.98)
    draw_tapered_bezier(draw, p_in, c1, c2, p_out, S * 0.011, S * 0.035, S * 0.014, ink)

    # Signature tiny outer corner drop dot
    dot_x = p_out[0] - side * S * 0.005
    dot_y = p_out[1] + S * 0.040
    dr = S * 0.009
    draw.ellipse([dot_x - dr, dot_y - dr * 1.2, dot_x + dr, dot_y + dr * 1.2], fill=ink)

    if lashes:
        f0 = (cx + side * ew * 0.90, cy - eh * 0.14)
        f1 = (f0[0] + side * S * 0.032, f0[1] - S * 0.022)
        draw_tapered_bezier(draw, f0, ((f0[0] + f1[0]) * 0.5, f0[1] - S * 0.005), f1, f1, S * 0.016, S * 0.009, S * 0.003, ink, steps=14)


def draw_sleep_arch(draw: ImageDraw.ImageDraw, cx: float, cy: float, S: float, side: int, lashes: bool = False):
    """Peaceful curved-down sleeping eyelash arch with soft outer tips."""
    ink = (16, 14, 18, 255)
    ew = S * 0.098
    eh = S * 0.075
    p_in = (cx - side * ew * 0.92, cy - eh * 0.18)
    p_out = (cx + side * ew * 0.96, cy - eh * 0.14)
    c1 = (cx - side * ew * 0.45, cy + eh * 0.85)
    c2 = (cx + side * ew * 0.48, cy + eh * 0.85)
    draw_tapered_bezier(draw, p_in, c1, c2, p_out, S * 0.009, S * 0.026, S * 0.011, ink)
    if lashes:
        f0 = (p_out[0] - side * S * 0.008, p_out[1] + S * 0.006)
        f1 = (p_out[0] + side * S * 0.025, p_out[1] + S * 0.024)
        draw_tapered_bezier(draw, f0, f0, f1, f1, S * 0.012, S * 0.007, S * 0.002, ink, steps=12)


def draw_tapered_brow(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    S: float,
    side: int,
    color,
    tilt_deg: float = 0.0,
    lift: float = 0.0,
    v_hook: bool = False,
):
    """Expressive hand-inked eyebrow: crisp arched or playful V-tick brow like reference image."""
    col = color + (255,)
    w = S * 0.088
    rad = math.radians(tilt_deg)
    dx = math.cos(rad) * w
    dy = math.sin(rad) * w
    by = cy - lift * S

    if v_hook:
        # Cheeky angled V-tick brow like the top-right brow in the reference image!
        p_in = (cx - side * dx * 0.72, by + dy * 0.9)
        p_mid = (cx - side * dx * 0.25, by + dy * 1.35 + S * 0.018)
        p_out = (cx + side * dx * 0.85, by - dy * 1.1 - S * 0.012)
        draw_tapered_bezier(draw, p_in, p_in, p_mid, p_mid, S * 0.012, S * 0.016, S * 0.016, col, steps=16)
        draw_tapered_bezier(draw, p_mid, p_mid, p_out, p_out, S * 0.016, S * 0.015, S * 0.008, col, steps=20)
    else:
        p_in = (cx - side * dx, by + dy)
        p_out = (cx + side * dx, by - dy)
        c1 = (cx - side * dx * 0.35, by + dy * 0.2 - S * 0.022)
        c2 = (cx + side * dx * 0.35, by - dy * 0.2 - S * 0.022)
        draw_tapered_bezier(draw, p_in, c1, c2, p_out, S * 0.014, S * 0.022, S * 0.010, col, steps=28)


def draw_cat_tongue_mouth(draw: ImageDraw.ImageDraw, cx: float, cy: float, S: float):
    """Playful :3 cat-smile mouth with bright pink tongue sticking out (direct homage to attached reference!)."""
    ink = (16, 14, 18, 255)
    my = cy + S * 0.165

    # Pink tongue on right side tucked cleanly under right smile curve
    tx, ty = cx + S * 0.078, my + S * 0.022
    tw, th = S * 0.048, S * 0.052
    draw.ellipse([tx - tw, ty - th * 0.75, tx + tw, ty + th], fill=(224, 96, 178, 255), outline=ink, width=max(6, int(S * 0.016)))
    # Subtle tongue center crease
    draw_tapered_bezier(
        draw,
        (tx - tw * 0.45, ty - th * 0.15),
        (tx, ty - th * 0.05),
        (tx + tw * 0.35, ty + th * 0.25),
        (tx + tw * 0.50, ty + th * 0.45),
        S * 0.005, S * 0.010, S * 0.004, (148, 36, 132, 220), steps=16
    )

    # Left lobe of :3
    p_l = (cx - S * 0.118, my - S * 0.008)
    p_m = (cx - S * 0.006, my - S * 0.004)
    p_r = (cx + S * 0.104, my - S * 0.028)
    draw_tapered_bezier(draw, p_l, (cx - S * 0.095, my + S * 0.048), (cx - S * 0.025, my + S * 0.044), p_m, S * 0.011, S * 0.019, S * 0.016, ink, steps=24)
    draw_tapered_bezier(draw, p_m, (cx + S * 0.018, my + S * 0.036), (cx + S * 0.085, my + S * 0.028), p_r, S * 0.016, S * 0.018, S * 0.010, ink, steps=24)


def draw_personality_accents(target_img: Image.Image, cx: float, cy: float, S: float, style: dict, expr: str):
    """Draws soft blush band, nose squiggle, freckles, beard/stubble, or scar."""
    draw_blush_band(target_img, cx, cy, S, style, expr)
    draw = ImageDraw.Draw(target_img, "RGBA")
    draw_nose_mark(draw, cx, cy, S, style)

    if style.get("freckles"):
        fcol = (174, 92, 74, 185)
        for side in (-1, 1):
            for ox, oy in [(0.195, 0.068), (0.235, 0.084), (0.268, 0.064)]:
                fx = cx + side * S * ox
                fy = cy + S * oy
                fr = S * 0.0085
                draw.ellipse([fx - fr, fy - fr, fx + fr, fy + fr], fill=fcol)

    if style.get("beard"):
        bcol = style["brow_color"] + (215,)
        chin_dy = 0.038 if expr == "Happy" else 0.0
        # Neat stylized goatee
        draw.chord([cx - S * 0.145, cy + S * (0.18 + chin_dy), cx + S * 0.145, cy + S * (0.37 + chin_dy)], start=15, end=165, fill=bcol)
        # Tapered stylized mustache cleanly framed above mouth
        my = cy + S * 0.118
        for side in (-1, 1):
            draw_tapered_bezier(
                draw,
                (cx, my),
                (cx + side * S * 0.045, my - S * 0.012),
                (cx + side * S * 0.095, my + S * 0.008),
                (cx + side * S * 0.125, my + S * 0.024),
                S * 0.016, S * 0.020, S * 0.007, bcol, steps=20
            )

    if style.get("scar"):
        scol = (168, 92, 86, 195)
        draw_tapered_bezier(
            draw,
            (cx + S * 0.21, cy + S * 0.025),
            (cx + S * 0.24, cy + S * 0.045),
            (cx + S * 0.26, cy + S * 0.065),
            (cx + S * 0.28, cy + S * 0.082),
            S * 0.004, S * 0.010, S * 0.003, scol, steps=14
        )


def draw_human_expression(cell_img: Image.Image, expr: str, style: dict):
    S = float(cell_img.size[0])
    cx, cy = S * 0.5, S * 0.50
    ink = (16, 14, 18, 255)
    brow_col = style["brow_color"]
    lashes = bool(style.get("lashes", False))

    # Tighter cohesive placement filling the front face naturally like the reference image!
    eye_dx = S * 0.182
    eye_y = cy - S * 0.052
    brow_y = eye_y - S * 0.175

    draw_personality_accents(cell_img, cx, cy, S, style, expr)
    draw = ImageDraw.Draw(cell_img, "RGBA")

    if expr == "Neutral":
        for side in (-1, 1):
            draw_expressive_eye(cell_img, cx + side * eye_dx, eye_y, S, style, side=side, lid_cut=0.0)
            draw_tapered_brow(draw, cx + side * eye_dx, brow_y, S, side, brow_col, tilt_deg=(6 if side == 1 else 2), lift=0.005)
        my = cy + S * 0.165
        draw_tapered_bezier(
            draw,
            (cx - S * 0.110, my - S * 0.014),
            (cx - S * 0.048, my + S * 0.050),
            (cx + S * 0.050, my + S * 0.050),
            (cx + S * 0.115, my - S * 0.020),
            S * 0.009, S * 0.021, S * 0.010, ink, steps=32
        )

    elif expr == "Happy":
        draw_wink_arch(draw, cx - eye_dx, eye_y + S * 0.008, S, side=-1, lashes=lashes)
        draw_tapered_brow(draw, cx - eye_dx, brow_y - S * 0.01, S, -1, brow_col, tilt_deg=-8, lift=0.012)

        draw_expressive_eye(cell_img, cx + eye_dx, eye_y, S, style, side=1, wide=True)
        draw_tapered_brow(draw, cx + eye_dx, brow_y - S * 0.02, S, 1, brow_col, tilt_deg=12, lift=0.016, v_hook=True)

        if style.get("cat_tongue", True):
            draw_cat_tongue_mouth(draw, cx, cy, S)
        else:
            # Lively wide happy grin with curved tongue (tapered outer stroke)
            mx0, mx1 = cx - S * 0.135, cx + S * 0.135
            top_y, bot_y = cy + S * 0.145, cy + S * 0.270
            box_y0 = 2.0 * top_y - bot_y
            draw.chord([mx0, box_y0, mx1, bot_y], start=0, end=180, fill=(138, 32, 48, 255))
            draw.chord([cx - S * 0.075, top_y + S * 0.042, cx + S * 0.075, bot_y - S * 0.01], start=0, end=180, fill=(238, 102, 165, 255))
            draw.chord([mx0 + S * 0.016, top_y - S * 0.04, mx1 - S * 0.016, top_y + S * 0.042], start=0, end=180, fill=(252, 252, 252, 255))
            draw_tapered_bezier(draw, (mx0, top_y), (cx - S * 0.05, top_y + S * 0.012), (cx + S * 0.05, top_y + S * 0.012), (mx1, top_y), S * 0.011, S * 0.017, S * 0.011, ink, steps=24)
            draw_tapered_bezier(draw, (mx0, top_y), (cx - S * 0.08, bot_y + S * 0.01), (cx + S * 0.08, bot_y + S * 0.01), (mx1, top_y), S * 0.011, S * 0.018, S * 0.011, ink, steps=32)

    elif expr == "Nervous":
        for side in (-1, 1):
            draw_expressive_eye(cell_img, cx + side * eye_dx, eye_y, S, style, side=side, pupil_scale=0.62, pupil_offset=(0.06, 0.04), wide=True)
            draw_tapered_brow(draw, cx + side * eye_dx, brow_y - S * 0.015, S, side, brow_col, tilt_deg=-20, lift=0.015)
        # Smooth sinusoidal wavy mouth using tapered ribbon
        my = cy + S * 0.178
        wpts = []
        for k in range(33):
            u = -1.0 + 2.0 * (k / 32.0)
            wx = cx + u * S * 0.115
            wy = my + math.sin(u * math.pi * 2.0) * S * 0.016
            wpts.append((wx, wy))
        draw_tapered_ribbon(draw, wpts, lambda t: S * (0.008 + 0.010 * math.sin(t * math.pi)), ink)
        # Glossy 2D sweat drop
        sx, sy = cx + S * 0.31, eye_y - S * 0.11
        drop = [(sx, sy - S * 0.072), (sx + S * 0.044, sy + S * 0.012), (sx, sy + S * 0.052), (sx - S * 0.044, sy + S * 0.012)]
        draw.polygon(drop, fill=(116, 212, 255, 245), outline=(42, 118, 188, 255))
        draw.ellipse([sx - S * 0.038, sy - S * 0.012, sx + S * 0.038, sy + S * 0.056], fill=(116, 212, 255, 245), outline=(42, 118, 188, 255), width=max(4, int(S * 0.009)))
        draw.ellipse([sx - S * 0.018, sy + S * 0.005, sx - S * 0.001, sy + S * 0.030], fill=(255, 255, 255, 245))

    elif expr == "Sleep":
        for side in (-1, 1):
            draw_sleep_arch(draw, cx + side * eye_dx, eye_y + S * 0.015, S, side=side, lashes=lashes)
            draw_tapered_brow(draw, cx + side * eye_dx, brow_y + S * 0.022, S, side, brow_col, tilt_deg=-6)
        # Cute small relaxed sleeping mouth + tiny cozy Zzz
        draw.ellipse([cx - S * 0.038, cy + S * 0.155, cx + S * 0.038, cy + S * 0.215], fill=(172, 68, 92, 245), outline=ink, width=max(6, int(S * 0.015)))
        zcol = (94, 158, 238, 245)
        zx, zy = cx + S * 0.25, eye_y - S * 0.18
        draw.line([(zx, zy), (zx + S * 0.07, zy), (zx, zy + S * 0.08), (zx + S * 0.07, zy + S * 0.08)], fill=zcol, width=max(6, int(S * 0.015)), joint="curve")
        zx2, zy2 = zx + S * 0.085, zy - S * 0.06
        draw.line([(zx2, zy2), (zx2 + S * 0.045, zy2), (zx2, zy2 + S * 0.055), (zx2 + S * 0.045, zy2 + S * 0.055)], fill=zcol, width=max(5, int(S * 0.012)), joint="curve")

    elif expr == "Eat":
        for side in (-1, 1):
            draw_wink_arch(draw, cx + side * eye_dx, eye_y + S * 0.008, S, side=side, lashes=lashes)
            draw_tapered_brow(draw, cx + side * eye_dx, brow_y - S * 0.012, S, side, brow_col, tilt_deg=-6)
        # Cute puffed chewing cheek curves + happy open mouth
        for side in (-1, 1):
            px = cx + side * S * 0.148
            draw_tapered_bezier(
                draw,
                (px - side * S * 0.015, cy + S * 0.125),
                (px + side * S * 0.042, cy + S * 0.155),
                (px + side * S * 0.042, cy + S * 0.205),
                (px - side * S * 0.012, cy + S * 0.235),
                S * 0.008, S * 0.014, S * 0.008, ink, steps=18
            )
        draw.ellipse([cx - S * 0.068, cy + S * 0.145, cx + S * 0.068, cy + S * 0.230], fill=(168, 46, 68, 255), outline=ink, width=max(6, int(S * 0.016)))
        draw.chord([cx - S * 0.052, cy + S * 0.162, cx + S * 0.052, cy + S * 0.224], start=0, end=180, fill=(238, 108, 165, 255))

    elif expr == "Determined":
        for side in (-1, 1):
            draw_expressive_eye(cell_img, cx + side * eye_dx, eye_y, S, style, side=side, lid_cut=0.34)
            draw_tapered_brow(draw, cx + side * eye_dx, brow_y + S * 0.016, S, side, brow_col, tilt_deg=22)
        if style.get("grit_smile"):
            draw.rounded_rectangle([cx - S * 0.12, cy + S * 0.150, cx + S * 0.12, cy + S * 0.228], radius=int(S * 0.032), fill=(252, 252, 252, 255), outline=ink, width=max(6, int(S * 0.016)))
            draw.line([(cx - S * 0.11, cy + S * 0.189), (cx + S * 0.11, cy + S * 0.189)], fill=ink, width=max(4, int(S * 0.009)))
        else:
            # Confident asymmetrical tapered smirk
            my = cy + S * 0.168
            draw_tapered_bezier(
                draw,
                (cx - S * 0.095, my + S * 0.012),
                (cx - S * 0.02, my + S * 0.032),
                (cx + S * 0.06, my + S * 0.015),
                (cx + S * 0.125, my - S * 0.032),
                S * 0.008, S * 0.019, S * 0.011, ink, steps=28
            )


def draw_zombie_expression(cell_alb: Image.Image, cell_em: Image.Image, expr: str):
    """Lively, bold hand-inked frost-zombie faces with glowing cyan eyes (matching cohesive 2D Roblox style)."""
    S = float(cell_alb.size[0])
    da = ImageDraw.Draw(cell_alb, "RGBA")
    de = ImageDraw.Draw(cell_em, "RGBA")
    cx, cy = S * 0.5, S * 0.50
    ink = (18, 22, 30, 255)
    socket_col = (46, 58, 76, 200)
    cyan_glow = (68, 245, 255, 255)
    cyan_core = (232, 255, 255, 255)

    eye_dx = S * 0.182
    eye_y = cy - S * 0.052
    brow_y = eye_y - S * 0.175

    # Subtle desaturated frostbite bruise band + cheek cracks cleanly outside eye rims
    draw_blush_band(cell_alb, cx, cy, S, {"blush_rgb": (96, 118, 146), "blush_alpha": 70}, "Neutral")
    da = ImageDraw.Draw(cell_alb, "RGBA")
    crack_col = (58, 74, 96, 185)
    draw_tapered_bezier(da, (cx - S * 0.32, eye_y + S * 0.12), (cx - S * 0.28, eye_y + S * 0.16), (cx - S * 0.30, eye_y + S * 0.19), (cx - S * 0.32, eye_y + S * 0.24), S * 0.004, S * 0.010, S * 0.003, crack_col)
    draw_tapered_bezier(da, (cx + S * 0.32, eye_y - S * 0.13), (cx + S * 0.29, eye_y - S * 0.09), (cx + S * 0.27, eye_y - S * 0.07), (cx + S * 0.26, eye_y - S * 0.05), S * 0.004, S * 0.009, S * 0.003, crack_col)

    for side in (-1, 1):
        ex = cx + side * eye_dx
        ew = S * (0.105 if expr in ("Alert", "Lunge") else 0.095)
        eh = S * (0.145 if expr == "Alert" else (0.112 if expr == "PoundDoor" else 0.130))
        da.ellipse([ex - ew * 1.24, eye_y - eh * 1.12, ex + ew * 1.24, eye_y + eh * 1.12], fill=socket_col)
        da.ellipse([ex - ew, eye_y - eh, ex + ew, eye_y + eh], fill=cyan_glow)
        de.ellipse([ex - ew * 0.94, eye_y - eh * 0.94, ex + ew * 0.94, eye_y + eh * 0.94], fill=cyan_glow)

        pw, ph = ew * 0.44, eh * 0.46
        da.ellipse([ex - pw, eye_y - ph, ex + pw, eye_y + ph], fill=cyan_core)
        de.ellipse([ex - pw, eye_y - ph, ex + pw, eye_y + ph], fill=cyan_core)
        da.ellipse([ex - ew * 0.42, eye_y - eh * 0.48, ex - ew * 0.14, eye_y - eh * 0.18], fill=(255, 255, 255, 255))

        p_in = (ex - side * ew * 0.96, eye_y - eh * 0.12)
        p_out = (ex + side * ew * 1.04, eye_y - eh * 0.06)
        c1 = (ex - side * ew * 0.65, eye_y - eh * 1.16)
        c2 = (ex + side * ew * 0.68, eye_y - eh * 1.16)
        draw_tapered_bezier(da, p_in, c1, c2, p_out, S * 0.011, S * 0.032, S * 0.014, ink)

        ang = 24 if expr == "PoundDoor" else (20 if expr == "Lunge" else (14 if expr == "Alert" else 8))
        draw_tapered_brow(da, ex, brow_y + (S * 0.02 if expr in ("Lunge", "PoundDoor") else 0), S, side, (30, 38, 48), tilt_deg=ang)

    # Jagged stylized zombie mouth (fangs neatly inside!)
    if expr == "Neutral":
        da.rounded_rectangle([cx - S * 0.135, cy + S * 0.14, cx + S * 0.135, cy + S * 0.22], radius=int(S * 0.03), fill=(36, 34, 46, 255), outline=ink, width=max(6, int(S * 0.015)))
        for i in range(-2, 3):
            tx = cx + i * S * 0.044
            da.rectangle([tx - S * 0.014, cy + S * 0.146, tx + S * 0.014, cy + S * 0.180], fill=(204, 214, 206, 255))
    elif expr in ("Alert", "Lunge"):
        mh = S * 0.135 if expr == "Lunge" else S * 0.105
        da.ellipse([cx - S * 0.14, cy + S * 0.12, cx + S * 0.14, cy + S * 0.12 + mh], fill=(32, 26, 38, 255))
        for i in range(-2, 3):
            tx = cx + i * S * 0.040
            y_shrink = abs(i) * S * 0.008
            da.polygon([(tx - S * 0.014, cy + S * 0.128 + y_shrink), (tx + S * 0.014, cy + S * 0.128 + y_shrink), (tx, cy + S * 0.166)], fill=(210, 218, 208, 255))
            da.polygon([(tx - S * 0.013, cy + S * 0.112 + mh - y_shrink), (tx + S * 0.013, cy + S * 0.112 + mh - y_shrink), (tx, cy + S * 0.078 + mh)], fill=(210, 218, 208, 255))
        da.ellipse([cx - S * 0.14, cy + S * 0.12, cx + S * 0.14, cy + S * 0.12 + mh], outline=ink, width=max(6, int(S * 0.015)))
    else:
        da.rounded_rectangle([cx - S * 0.15, cy + S * 0.14, cx + S * 0.15, cy + S * 0.225], radius=int(S * 0.03), fill=(214, 222, 212, 255), outline=ink, width=max(6, int(S * 0.015)))
        da.line([(cx - S * 0.14, cy + S * 0.182), (cx + S * 0.14, cy + S * 0.182)], fill=ink, width=max(4, int(S * 0.010)))
        for i in range(-2, 3):
            tx = cx + i * S * 0.05
            da.line([(tx, cy + S * 0.145), (tx, cy + S * 0.220)], fill=ink, width=max(4, int(S * 0.009)))


HUMAN_CHARS = {
    "player": {
        "skin": (240, 198, 174),
        "iris_outer": (34, 72, 48),
        "iris_inner": (78, 146, 98),
        "brow_color": (44, 30, 22),
        "blush_rgb": (236, 128, 136),
        "blush_alpha": 78,
        "scar": True,
        "grit_smile": True,
        "cat_tongue": False,
    },
    "surv01": {
        "skin": (248, 208, 188),
        "iris_outer": (28, 66, 132),
        "iris_inner": (78, 152, 228),
        "brow_color": (72, 44, 30),
        "blush_rgb": (236, 128, 168),
        "blush_alpha": 106,
        "freckles": True,
        "lashes": True,
        "cat_tongue": True,
    },
    "surv02": {
        "skin": (222, 174, 144),
        "iris_outer": (56, 36, 22),
        "iris_inner": (124, 78, 44),
        "brow_color": (42, 28, 20),
        "blush_rgb": (224, 118, 112),
        "blush_alpha": 72,
        "beard": True,
        "grit_smile": True,
        "cat_tongue": False,
    },
    "surv03": {
        "skin": (244, 204, 184),
        "iris_outer": (36, 86, 62),
        "iris_inner": (84, 168, 124),
        "brow_color": (58, 38, 28),
        "blush_rgb": (238, 132, 168),
        "blush_alpha": 104,
        "lashes": True,
        "cat_tongue": True,
    },
}

HUMAN_EXPRS = [
    ("Neutral", 0, 0),
    ("Happy", 1, 0),
    ("Nervous", 2, 0),
    ("Sleep", 0, 1),
    ("Eat", 1, 1),
    ("Determined", 2, 1),
]

ZOMBIE_EXPRS = [
    ("Neutral", 0, 0),
    ("Alert", 1, 0),
    ("Lunge", 0, 1),
    ("PoundDoor", 1, 1),
]


def build_human_atlas(char_id: str, style: dict):
    make_skin_solid(char_id, style["skin"], size=512)
    atlas = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    cell_px = 620
    hi_px = cell_px * 2

    for expr, col, row in HUMAN_EXPRS:
        cell = Image.new("RGBA", (hi_px, hi_px), (0, 0, 0, 0))
        draw_human_expression(cell, expr, style)
        cell_ds = cell.resize((cell_px, cell_px), Image.Resampling.LANCZOS)
        slot_w = 2048 / 3.0
        slot_h = 2048 / 2.0
        px = int((col + 0.5) * slot_w - cell_px * 0.5)
        py = int((row + 0.5) * slot_h - cell_px * 0.5)
        atlas.paste(cell_ds, (px, py), cell_ds)

    out_path = os.path.join(OUT_DIR, f"{char_id}_atlas.png")
    atlas.save(out_path, optimize=True)
    print(f"Saved {out_path}")


def build_zombie_atlas():
    make_skin_solid("zombie", (166, 182, 194), size=512)
    atlas_alb = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    atlas_em = Image.new("RGBA", (2048, 2048), (0, 0, 0, 255))
    cell_px = 900
    hi_px = cell_px * 2

    for expr, col, row in ZOMBIE_EXPRS:
        ca = Image.new("RGBA", (hi_px, hi_px), (0, 0, 0, 0))
        ce = Image.new("RGBA", (hi_px, hi_px), (0, 0, 0, 255))
        draw_zombie_expression(ca, ce, expr)
        ca_ds = ca.resize((cell_px, cell_px), Image.Resampling.LANCZOS)
        ce_ds = ce.resize((cell_px, cell_px), Image.Resampling.LANCZOS)
        slot_w = 1024.0
        slot_h = 1024.0
        px = int((col + 0.5) * slot_w - cell_px * 0.5)
        py = int((row + 0.5) * slot_h - cell_px * 0.5)
        atlas_alb.paste(ca_ds, (px, py), ca_ds)
        atlas_em.paste(ce_ds, (px, py))

    atlas_alb.save(os.path.join(OUT_DIR, "zombie_atlas.png"), optimize=True)
    atlas_em.convert("RGB").save(os.path.join(OUT_DIR, "zombie_atlas_emission.png"), optimize=True)
    print("Saved zombie_atlas.png & zombie_atlas_emission.png")


def main():
    for cid, style in HUMAN_CHARS.items():
        build_human_atlas(cid, style)
    build_zombie_atlas()


if __name__ == "__main__":
    main()
