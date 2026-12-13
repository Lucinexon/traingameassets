#!/usr/bin/env python3
"""
Synthesizes supersampled (2x cell -> Lanczos downsample) pure-2D Roblox-style facial expression
texture atlases (2048x2048 RGBA with transparent background for curved overlay meshes) +
clean solid skin base textures.

Human 3x2 grid slots:
  (0,0)=Neutral, (1,0)=Happy, (2,0)=Nervous
  (0,1)=Sleep,   (1,1)=Eat,   (2,1)=Determined

Zombie 2x2 grid slots:
  (0,0)=Neutral, (1,0)=Alert
  (0,1)=Lunge,   (1,1)=PoundDoor
"""
import os
import math
from PIL import Image, ImageDraw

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


def draw_thick_arc(draw: ImageDraw.ImageDraw, bbox, start: float, end: float, fill, width: int):
    """Draws a smooth thick arc with rounded endcaps."""
    draw.arc(bbox, start=start, end=end, fill=fill, width=width)
    cx = 0.5 * (bbox[0] + bbox[2])
    cy = 0.5 * (bbox[1] + bbox[3])
    rx = 0.5 * (bbox[2] - bbox[0]) - width * 0.5
    ry = 0.5 * (bbox[3] - bbox[1]) - width * 0.5
    r_cap = width * 0.46
    for ang_deg in (start, end):
        rad = math.radians(ang_deg)
        px = cx + math.cos(rad) * rx
        py = cy + math.sin(rad) * ry
        draw.ellipse([px - r_cap, py - r_cap, px + r_cap, py + r_cap], fill=fill)


def draw_roblox_eye(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    S: float,
    iris_outer,
    iris_inner,
    pupil_scale: float = 1.0,
    determined_lid: bool = False,
    wide: bool = False,
    lashes: bool = False,
    side: int = 1,
):
    """Draws a crisp signature 2D Roblox oval eye with colored iris, pupil, lash arch, and dual glossy catchlights."""
    ew = S * (0.088 if wide else 0.076)
    eh = S * (0.146 if wide else 0.132)
    ink = (22, 18, 20, 255)

    # Outer outline + bright sclera
    draw.ellipse(
        [cx - ew, cy - eh, cx + ew, cy + eh],
        fill=(249, 249, 251, 255),
        outline=ink,
        width=max(4, int(S * 0.011)),
    )

    # Iris
    iw = ew * 0.72
    ih = eh * 0.74
    iy = cy + (eh * 0.11 if determined_lid else eh * 0.05)
    draw.ellipse([cx - iw, iy - ih, cx + iw, iy + ih], fill=iris_outer + (255,))
    # Lower glowing iris crescent
    draw.ellipse(
        [cx - iw * 0.78, iy - ih * 0.22, cx + iw * 0.78, iy + ih * 0.86],
        fill=iris_inner + (255,),
    )

    # Pupil
    pw = iw * 0.52 * pupil_scale
    ph = ih * 0.54 * pupil_scale
    draw.ellipse([cx - pw, iy - ph, cx + pw, iy + ph], fill=ink)

    if determined_lid:
        # Sharp confident Roblox "focused" angled upper lid:
        # Cut off the very top 22% of the eye cleanly with an inward-sloping thick lash line
        # leaving the full iris & upper-left catchlight crisp and visible!
        lid_outer_y = cy - eh * 0.62
        lid_inner_y = cy - eh * 0.34
        ox = cx + side * ew * 1.15
        ix = cx - side * ew * 1.15
        # Erase top sclera slice above the lid line using RGBA destination masking via polygon?
        # Even better: draw on a local RGBA eye canvas or punch alpha to 0 above lid!
        # Since we want transparent skin to show through above the lid, punch transparent polygon:
        top_y = cy - eh * 1.3
        # PIL ImageDraw with RGBA over existing pixels replaces when fill=(0,0,0,0) only on Image.alpha_composite or composite=False.
        # On RGBA ImageDraw, draw.polygon with fill=(0,0,0,0) overwrites alpha when ImageDraw mode is RGBA? Actually in PIL, ImageDraw("RGBA") alpha-blends!
        # Let's draw a crisp dark-indigo/ink brow-hood cap only on the very top 20% OR mask cleanly in a temp eye image!
        pass

    # Signature dual white glossy catchlights (positioned below determined lid line!)
    r1 = ew * 0.29
    c1x = cx - ew * 0.25
    c1y = cy - (eh * 0.14 if determined_lid else eh * 0.28)
    draw.ellipse([c1x - r1, c1y - r1 * 1.12, c1x + r1, c1y + r1 * 1.12], fill=(255, 255, 255, 255))

    r2 = ew * 0.13
    c2x = cx + ew * 0.26
    c2y = cy + eh * 0.32
    draw.ellipse([c2x - r2, c2y - r2, c2x + r2, c2y + r2], fill=(255, 255, 255, 240))

    if not determined_lid:
        # Thick classic Roblox upper eyelash arch
        draw_thick_arc(
            draw,
            [cx - ew * 1.07, cy - eh * 1.05, cx + ew * 1.07, cy + eh * 0.84],
            195,
            345,
            ink,
            max(6, int(S * 0.018)),
        )
        if lashes:
            # Cute outer wing eyelash flicks
            lx0 = cx + side * ew * 0.92
            ly0 = cy - eh * 0.42
            draw.line([(lx0, ly0), (lx0 + side * S * 0.028, ly0 - S * 0.020)], fill=ink, width=max(5, int(S * 0.014)))
            draw.line([(lx0 + side * S * 0.006, ly0 + S * 0.025), (lx0 + side * S * 0.032, ly0 + S * 0.012)], fill=ink, width=max(4, int(S * 0.011)))


def draw_determined_eye(target_img: Image.Image, cx: float, cy: float, S: float, iris_outer, iris_inner, side: int, lashes: bool = False):
    """Renders a focused Roblox eye cleanly clipped with an inward-sloping determined upper eyelid."""
    pad = int(S * 0.22)
    box_s = pad * 2
    eye_im = Image.new("RGBA", (box_s, box_s), (0, 0, 0, 0))
    ed = ImageDraw.Draw(eye_im, "RGBA")
    ecx, ecy = float(pad), float(pad)
    ew = S * 0.078
    eh = S * 0.132
    ink = (22, 18, 20, 255)

    ed.ellipse([ecx - ew, ecy - eh, ecx + ew, ecy + eh], fill=(249, 249, 251, 255), outline=ink, width=max(4, int(S * 0.011)))
    iw, ih = ew * 0.72, eh * 0.74
    iy = ecy + eh * 0.08
    ed.ellipse([ecx - iw, iy - ih, ecx + iw, iy + ih], fill=iris_outer + (255,))
    ed.ellipse([ecx - iw * 0.78, iy - ih * 0.22, ecx + iw * 0.78, iy + ih * 0.86], fill=iris_inner + (255,))
    pw, ph = iw * 0.52, ih * 0.54
    ed.ellipse([ecx - pw, iy - ph, ecx + pw, iy + ph], fill=ink)

    # Catchlights carefully placed inside visible lower 70%
    r1 = ew * 0.28
    c1x, c1y = ecx - ew * 0.26, ecy - eh * 0.06
    ed.ellipse([c1x - r1, c1y - r1 * 1.1, c1x + r1, c1y + r1 * 1.1], fill=(255, 255, 255, 255))
    r2 = ew * 0.13
    c2x, c2y = ecx + ew * 0.25, ecy + eh * 0.34
    ed.ellipse([c2x - r2, c2y - r2, c2x + r2, c2y + r2], fill=(255, 255, 255, 240))

    # Build alpha mask that slices the top eyelid cleanly at a sharp confident inward slant
    mask = Image.new("L", (box_s, box_s), 255)
    md = ImageDraw.Draw(mask)
    lid_outer_y = ecy - eh * 0.58
    lid_inner_y = ecy - eh * 0.24
    ox = ecx + side * ew * 1.35
    ix = ecx - side * ew * 1.35
    md.polygon([(ox, 0), (ix, 0), (ix, lid_inner_y), (ox, lid_outer_y)], fill=0)

    # Composite clipped eye onto target
    r, g, b, a = eye_im.split()
    from PIL import ImageChops
    clipped_a = ImageChops.multiply(a, mask)
    eye_clipped = Image.merge("RGBA", (r, g, b, clipped_a))
    px, py = int(cx - pad), int(cy - pad)
    target_img.alpha_composite(eye_clipped, (px, py))

    # Draw crisp angled upper lash line directly on target_img
    td = ImageDraw.Draw(target_img, "RGBA")
    p_out = (cx + side * ew * 1.05, cy - eh * 0.54)
    p_in = (cx - side * ew * 1.05, cy - eh * 0.22)
    th = max(7, int(S * 0.020))
    td.line([p_out, p_in], fill=ink, width=th)
    rc = th * 0.45
    for p in (p_out, p_in):
        td.ellipse([p[0] - rc, p[1] - rc, p[0] + rc, p[1] + rc], fill=ink)
    if lashes:
        td.line([p_out, (p_out[0] + side * S * 0.026, p_out[1] - S * 0.018)], fill=ink, width=max(5, int(S * 0.013)))


def draw_brow(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    S: float,
    side: int,
    color,
    tilt_deg: float = 0.0,
    lift: float = 0.0,
    arch: float = 0.010,
):
    """
    Unambiguous brow helper:
      side = -1 (left eye, on screen left), +1 (right eye, on screen right).
      tilt_deg > 0 -> fierce / determined (inner end LOWER, outer end HIGHER: \ /)
      tilt_deg < 0 -> worried / nervous (inner end HIGHER, outer end LOWER: / \)
    """
    w = S * 0.095
    th = max(6, int(S * 0.022))
    rad = math.radians(tilt_deg)
    dx = math.cos(rad) * w
    dy = math.sin(rad) * w

    # Inner end is toward center (cx - side * dx); outer end is away (cx + side * dx)
    # Positive tilt_deg -> dy > 0 -> inner_y LOWER (+dy in PIL), outer_y HIGHER (-dy in PIL)
    base_y = cy - lift * S
    p_inner = (cx - side * dx, base_y + dy + arch * S * 0.4)
    p_mid = (cx, base_y - arch * S)
    p_outer = (cx + side * dx, base_y - dy + arch * S * 0.6)

    pts = [p_inner, p_mid, p_outer] if side == 1 else [p_outer, p_mid, p_inner]
    draw.line(pts, fill=color + (255,), width=th, joint="curve")
    r_cap = th * 0.46
    for p in (p_inner, p_outer):
        draw.ellipse([p[0] - r_cap, p[1] - r_cap, p[0] + r_cap, p[1] + r_cap], fill=color + (255,))


def draw_personality_accents(draw: ImageDraw.ImageDraw, cx: float, cy: float, S: float, style: dict, expr: str):
    """Draws consistent 2D personality marks (freckles, blush, beard/stubble, cheek scar)."""
    if style.get("blush") or expr in ("Happy", "Eat"):
        alpha = 115 if expr in ("Happy", "Eat") else 72
        for side in (-1, 1):
            bx = cx + side * S * 0.24
            by = cy + S * 0.08
            draw.ellipse([bx - S * 0.075, by - S * 0.038, bx + S * 0.075, by + S * 0.038], fill=(235, 115, 110, alpha))

    if style.get("freckles"):
        fcol = (165, 92, 68, 195)
        for side in (-1, 1):
            for ox, oy in [(0.19, 0.065), (0.23, 0.082), (0.26, 0.062)]:
                fx = cx + side * S * ox
                fy = cy + S * oy
                fr = S * 0.0085
                draw.ellipse([fx - fr, fy - fr, fx + fr, fy + fr], fill=fcol)

    # Consistent stylized 2D beard/goatee + mustache for rugged survivor (surv02)
    if style.get("beard"):
        bcol = style["brow_color"] + (225,)
        # Keep goatee cleanly on the chin across ALL 6 expressions (shift slightly lower on big open Happy mouth)
        chin_dy = 0.035 if expr == "Happy" else 0.0
        draw.chord([cx - S * 0.165, cy + S * (0.14 + chin_dy), cx + S * 0.165, cy + S * (0.37 + chin_dy)], start=12, end=168, fill=bcol)
        # Clean wide handlebar-style mustache above mouth (never forming an O with smile)
        my = cy + S * (0.095 if expr in ("Happy", "Eat") else 0.105)
        draw_thick_arc(draw, [cx - S * 0.125, my - S * 0.015, cx + S * 0.125, my + S * 0.075], 200, 340, bcol, int(S * 0.019))

    if style.get("scar"):
        scol = (158, 96, 86, 180)
        draw.line([(cx + S * 0.19, cy + S * 0.03), (cx + S * 0.25, cy + S * 0.08)], fill=scol, width=max(4, int(S * 0.009)))


def draw_human_expression(cell_img: Image.Image, expr: str, style: dict):
    S = float(cell_img.size[0])
    draw = ImageDraw.Draw(cell_img, "RGBA")
    cx, cy = S * 0.5, S * 0.48
    ink = (22, 18, 20, 255)
    brow_col = style["brow_color"]
    iris_out = style["iris_outer"]
    iris_in = style["iris_inner"]
    lashes = bool(style.get("lashes", False))

    eye_dx = S * 0.165
    eye_y = cy - S * 0.045
    brow_y = eye_y - S * 0.165

    draw_personality_accents(draw, cx, cy, S, style, expr)

    if expr == "Neutral":
        for side in (-1, 1):
            draw_roblox_eye(draw, cx + side * eye_dx, eye_y, S, iris_out, iris_in, lashes=lashes, side=side)
            draw_brow(draw, cx + side * eye_dx, brow_y, S, side, brow_col, tilt_deg=4)
        # Cute subtle 2D nose tick
        draw_thick_arc(draw, [cx - S * 0.022, cy + S * 0.048, cx + S * 0.022, cy + S * 0.082], 15, 165, (150, 95, 78, 165), max(4, int(S * 0.008)))
        # Classic friendly Roblox smile
        draw_thick_arc(draw, [cx - S * 0.105, cy + S * 0.105, cx + S * 0.105, cy + S * 0.225], 18, 162, ink, max(6, int(S * 0.017)))

    elif expr == "Happy":
        for side in (-1, 1):
            ex = cx + side * eye_dx
            # Cheerful joyful closed crescent ^ ^ eyes
            draw_thick_arc(draw, [ex - S * 0.085, eye_y - S * 0.055, ex + S * 0.085, eye_y + S * 0.115], 195, 345, ink, max(8, int(S * 0.025)))
            draw_brow(draw, ex, brow_y - S * 0.02, S, side, brow_col, tilt_deg=-6, lift=0.015)
        # Big open D-shaped Roblox grin with crisp horizontal top edge, teeth + tongue!
        mx0, mx1 = cx - S * 0.145, cx + S * 0.145
        top_y = cy + S * 0.135
        bot_y = cy + S * 0.275
        box_y0 = 2.0 * top_y - bot_y  # centers chord flat edge EXACTLY at y = top_y!
        draw.chord([mx0, box_y0, mx1, bot_y], start=0, end=180, fill=(135, 34, 42, 255))
        # White top teeth strip sitting flush under top lip
        draw.chord([mx0 + S * 0.015, top_y - S * 0.055, mx1 - S * 0.015, top_y + S * 0.055], start=0, end=180, fill=(252, 252, 252, 255))
        # Cute pink tongue in lower bowl
        draw.chord([cx - S * 0.078, top_y + S * 0.045, cx + S * 0.078, bot_y - S * 0.012], start=0, end=180, fill=(238, 118, 128, 255))
        # Clean D-mouth ink outline (bottom arc + exact flat top lip line)
        th_m = max(5, int(S * 0.015))
        draw_thick_arc(draw, [mx0, box_y0, mx1, bot_y], 0, 180, ink, th_m)
        draw.line([(mx0, top_y), (mx1, top_y)], fill=ink, width=th_m)

    elif expr == "Nervous":
        for side in (-1, 1):
            draw_roblox_eye(draw, cx + side * eye_dx, eye_y, S, iris_out, iris_in, pupil_scale=0.68, wide=True, lashes=lashes, side=side)
            # Negative tilt_deg => inner UP, outer DOWN (/ \) = worried!
            draw_brow(draw, cx + side * eye_dx, brow_y - S * 0.015, S, side, brow_col, tilt_deg=-18, lift=0.015)
        # Wavy anxious mouth
        pts = [
            (cx - S * 0.11, cy + S * 0.18),
            (cx - S * 0.055, cy + S * 0.15),
            (cx, cy + S * 0.18),
            (cx + S * 0.055, cy + S * 0.15),
            (cx + S * 0.11, cy + S * 0.18),
        ]
        draw.line(pts, fill=ink, width=max(6, int(S * 0.017)), joint="curve")
        # Crisp 2D sweat drop on upper right temple
        sx, sy = cx + S * 0.30, eye_y - S * 0.12
        drop = [(sx, sy - S * 0.07), (sx + S * 0.042, sy + S * 0.01), (sx, sy + S * 0.048), (sx - S * 0.042, sy + S * 0.01)]
        draw.polygon(drop, fill=(108, 204, 255, 245), outline=(42, 118, 182, 255))
        draw.ellipse([sx - S * 0.036, sy - S * 0.01, sx + S * 0.036, sy + S * 0.052], fill=(108, 204, 255, 245), outline=(42, 118, 182, 255), width=max(3, int(S * 0.008)))
        draw.ellipse([sx - S * 0.018, sy + S * 0.005, sx - S * 0.002, sy + S * 0.028], fill=(255, 255, 255, 240))

    elif expr == "Sleep":
        for side in (-1, 1):
            ex = cx + side * eye_dx
            draw_thick_arc(draw, [ex - S * 0.085, eye_y - S * 0.04, ex + S * 0.085, eye_y + S * 0.09], 12, 168, ink, max(7, int(S * 0.022)))
            draw_brow(draw, ex, brow_y + S * 0.02, S, side, brow_col, tilt_deg=-4)
        # Cute small sleeping "o" mouth
        draw.ellipse([cx - S * 0.040, cy + S * 0.150, cx + S * 0.040, cy + S * 0.215], fill=(155, 62, 72, 245), outline=ink, width=max(5, int(S * 0.014)))
        # Crisp 2D "Z z" floating glyphs
        zcol = (85, 145, 225, 245)
        zx, zy = cx + S * 0.26, eye_y - S * 0.18
        draw.line([(zx, zy), (zx + S * 0.07, zy), (zx, zy + S * 0.08), (zx + S * 0.07, zy + S * 0.08)], fill=zcol, width=max(5, int(S * 0.014)), joint="curve")
        zx2, zy2 = zx + S * 0.085, zy - S * 0.06
        draw.line([(zx2, zy2), (zx2 + S * 0.045, zy2), (zx2, zy2 + S * 0.055), (zx2 + S * 0.045, zy2 + S * 0.055)], fill=zcol, width=max(4, int(S * 0.011)), joint="curve")

    elif expr == "Eat":
        for side in (-1, 1):
            ex = cx + side * eye_dx
            draw_thick_arc(draw, [ex - S * 0.082, eye_y - S * 0.05, ex + S * 0.082, eye_y + S * 0.10], 195, 345, ink, max(7, int(S * 0.023)))
            draw_brow(draw, ex, brow_y - S * 0.01, S, side, brow_col, tilt_deg=-6)
        for side in (-1, 1):
            px = cx + side * S * 0.15
            draw_thick_arc(draw, [px - S * 0.05, cy + S * 0.11, px + S * 0.05, cy + S * 0.23], (285 if side == 1 else 105), (75 if side == 1 else 255), ink, max(4, int(S * 0.012)))
        draw.ellipse([cx - S * 0.068, cy + S * 0.140, cx + S * 0.068, cy + S * 0.228], fill=(165, 48, 56, 255), outline=ink, width=max(5, int(S * 0.015)))
        draw.chord([cx - S * 0.052, cy + S * 0.158, cx + S * 0.052, cy + S * 0.222], start=0, end=180, fill=(238, 120, 128, 255))

    elif expr == "Determined":
        for side in (-1, 1):
            draw_determined_eye(cell_img, cx + side * eye_dx, eye_y, S, iris_out, iris_in, side=side, lashes=lashes)
            # Positive tilt_deg => inner DOWN, outer UP (\ /) = fierce / determined!
            draw_brow(draw, cx + side * eye_dx, brow_y + S * 0.018, S, side, brow_col, tilt_deg=20, arch=0.006)
        if style.get("grit_smile"):
            draw.rounded_rectangle([cx - S * 0.12, cy + S * 0.145, cx + S * 0.12, cy + S * 0.225], radius=int(S * 0.03), fill=(250, 250, 250, 255), outline=ink, width=max(5, int(S * 0.015)))
            draw.line([(cx - S * 0.11, cy + S * 0.185), (cx + S * 0.11, cy + S * 0.185)], fill=ink, width=max(3, int(S * 0.008)))
        else:
            # Confident asymmetrical smirk
            draw_thick_arc(draw, [cx - S * 0.10, cy + S * 0.11, cx + S * 0.12, cy + S * 0.22], 12, 145, ink, max(6, int(S * 0.017)))


def draw_zombie_expression(cell_alb: Image.Image, cell_em: Image.Image, expr: str):
    S = float(cell_alb.size[0])
    da = ImageDraw.Draw(cell_alb, "RGBA")
    de = ImageDraw.Draw(cell_em, "RGBA")
    cx, cy = S * 0.5, S * 0.48
    ink = (22, 26, 34, 255)
    socket_col = (44, 54, 68, 225)
    cyan_glow = (65, 245, 255, 255)
    cyan_core = (225, 255, 255, 255)

    eye_dx = S * 0.165
    eye_y = cy - S * 0.045
    brow_y = eye_y - S * 0.165

    # Frostbite veins/cracks in 2D linework
    crack_col = (58, 72, 92, 165)
    da.line([(cx - S * 0.28, eye_y + S * 0.08), (cx - S * 0.22, eye_y + S * 0.14), (cx - S * 0.26, eye_y + S * 0.21)], fill=crack_col, width=max(4, int(S * 0.010)))
    da.line([(cx + S * 0.26, eye_y - S * 0.14), (cx + S * 0.22, eye_y - S * 0.09)], fill=crack_col, width=max(4, int(S * 0.009)))

    for side in (-1, 1):
        ex = cx + side * eye_dx
        ew = S * (0.094 if expr in ("Alert", "Lunge") else 0.082)
        eh = S * (0.142 if expr == "Alert" else (0.105 if expr == "PoundDoor" else 0.125))
        da.ellipse([ex - ew * 1.22, eye_y - eh * 1.15, ex + ew * 1.22, eye_y + eh * 1.15], fill=socket_col)
        da.ellipse([ex - ew, eye_y - eh, ex + ew, eye_y + eh], fill=cyan_glow, outline=ink, width=max(5, int(S * 0.013)))
        de.ellipse([ex - ew * 0.92, eye_y - eh * 0.92, ex + ew * 0.92, eye_y + eh * 0.92], fill=cyan_glow)
        pw, ph = ew * 0.42, eh * 0.45
        da.ellipse([ex - pw, eye_y - ph, ex + pw, eye_y + ph], fill=cyan_core)
        de.ellipse([ex - pw, eye_y - ph, ex + pw, eye_y + ph], fill=cyan_core)

        # Positive tilt_deg => fierce \ / brow!
        ang = 24 if expr == "PoundDoor" else (20 if expr == "Lunge" else (14 if expr == "Alert" else 8))
        draw_brow(da, ex, brow_y + (S * 0.02 if expr in ("Lunge", "PoundDoor") else 0), S, side, (34, 42, 54), tilt_deg=ang)

    # Jagged 2D Roblox zombie mouth
    if expr == "Neutral":
        da.rounded_rectangle([cx - S * 0.14, cy + S * 0.13, cx + S * 0.14, cy + S * 0.21], radius=int(S * 0.025), fill=(36, 34, 46, 255), outline=ink, width=max(5, int(S * 0.013)))
        for i in range(-2, 3):
            tx = cx + i * S * 0.048
            da.rectangle([tx - S * 0.016, cy + S * 0.136, tx + S * 0.016, cy + S * 0.172], fill=(195, 206, 198, 255))
    elif expr in ("Alert", "Lunge"):
        mh = S * 0.135 if expr == "Lunge" else S * 0.105
        da.ellipse([cx - S * 0.14, cy + S * 0.11, cx + S * 0.14, cy + S * 0.11 + mh], fill=(32, 26, 38, 255), outline=ink, width=max(5, int(S * 0.014)))
        for i in range(-2, 3):
            tx = cx + i * S * 0.048
            da.polygon([(tx - S * 0.018, cy + S * 0.116), (tx + S * 0.018, cy + S * 0.116), (tx, cy + S * 0.158)], fill=(204, 212, 202, 255))
            da.polygon([(tx - S * 0.016, cy + S * 0.104 + mh), (tx + S * 0.016, cy + S * 0.104 + mh), (tx, cy + S * 0.070 + mh)], fill=(204, 212, 202, 255))
    else:  # PoundDoor
        da.rounded_rectangle([cx - S * 0.15, cy + S * 0.13, cx + S * 0.15, cy + S * 0.22], radius=int(S * 0.025), fill=(210, 218, 208, 255), outline=ink, width=max(5, int(S * 0.014)))
        da.line([(cx - S * 0.14, cy + S * 0.175), (cx + S * 0.14, cy + S * 0.175)], fill=ink, width=max(4, int(S * 0.010)))
        for i in range(-2, 3):
            tx = cx + i * S * 0.05
            da.line([(tx, cy + S * 0.135), (tx, cy + S * 0.215)], fill=ink, width=max(3, int(S * 0.008)))


HUMAN_CHARS = {
    "player": {
        "skin": (236, 188, 158),
        "iris_outer": (52, 92, 62),
        "iris_inner": (98, 158, 108),
        "brow_color": (48, 34, 26),
        "scar": True,
        "grit_smile": True,
    },
    "surv01": {
        "skin": (244, 198, 172),
        "iris_outer": (42, 88, 152),
        "iris_inner": (88, 164, 232),
        "brow_color": (92, 54, 34),
        "freckles": True,
        "blush": True,
        "lashes": True,
    },
    "surv02": {
        "skin": (214, 164, 132),
        "iris_outer": (78, 48, 28),
        "iris_inner": (138, 92, 52),
        "brow_color": (44, 32, 24),
        "beard": True,
        "grit_smile": True,
    },
    "surv03": {
        "skin": (238, 192, 168),
        "iris_outer": (48, 106, 78),
        "iris_inner": (96, 178, 132),
        "brow_color": (64, 44, 32),
        "blush": True,
        "lashes": True,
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
    cell_px = 576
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
    cell_px = 860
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
