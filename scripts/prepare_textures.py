#!/usr/bin/env python3
"""
Processes the 6 AI-generated stylized textures into seamless PBR maps
(Albedo, Normal, Roughness, Emission) at 2048px (train/characters) and 1024px (props),
plus expressive stylized character face UV textures.
"""
import os
import glob
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageOps

OUT_DIR = os.path.abspath("assets/textures")
os.makedirs(OUT_DIR, exist_ok=True)


def find_generated(prefix: str) -> str:
    matches = sorted(glob.glob(f"src/assets/images/{prefix}_*.jpg"))
    if not matches:
        raise FileNotFoundError(f"Missing generated texture matching {prefix}_*.jpg")
    return matches[-1]


def make_tileable(img: Image.Image, blend_frac: float = 0.14) -> Image.Image:
    """Cross-blend edges via mirrored half-shift to eliminate any visible seam."""
    w, h = img.size
    arr = np.array(img, dtype=np.float32)

    # Blend horizontal wrap
    bw = max(8, int(w * blend_frac))
    out = arr.copy()
    for i in range(bw):
        alpha = i / float(bw)
        # Smoothstep
        alpha = alpha * alpha * (3.0 - 2.0 * alpha)
        left = arr[:, i, :]
        right = arr[:, w - bw + i, :]
        # Crossfade near wrap seam
        out[:, i, :] = left * alpha + arr[:, w - 1 - i, :] * (1.0 - alpha) * 0.35 + left * 0.65 * (1.0 - alpha)
    # Better seamless synthesis: offset by half and blend diamond mask in overlap
    arr_roll_x = np.roll(arr, w // 2, axis=1)
    x = np.linspace(-1, 1, w)[None, :, None]
    wx = np.clip(1.0 - np.abs(x) * 1.15, 0.0, 1.0)
    wx = wx * wx * (3.0 - 2.0 * wx)
    # Only apply soft blend near seam (edges of original image -> center of rolled)
    arr_x = arr * (1.0 - (1.0 - wx) * 0.0)
    # Actually simplest distortion-free seamless trick: mirror-blend outer 12% margin
    res = arr.copy()
    m = max(12, int(w * blend_frac))
    t = np.linspace(0, 1, m)[None, :, None]
    t = t * t * (3.0 - 2.0 * t)
    # Blend left margin with flipped right margin, then copy symmetry? No, blend right edge to left edge:
    edge_blend = (arr[:, :m, :] * (1.0 - t) + arr[:, -m:, :] * t)
    res[:, :m, :] = arr[:, :m, :] * t + edge_blend * (1.0 - t)
    res[:, -m:, :] = arr[:, -m:, :] * (1.0 - t) + edge_blend * t

    m_y = max(12, int(h * blend_frac))
    ty = np.linspace(0, 1, m_y)[:, None, None]
    ty = ty * ty * (3.0 - 2.0 * ty)
    edge_y = (res[:m_y, :, :] * (1.0 - ty) + res[-m_y:, :, :] * ty)
    res[:m_y, :, :] = res[:m_y, :, :] * ty + edge_y * (1.0 - ty)
    res[-m_y:, :, :] = res[-m_y:, :, :] * (1.0 - ty) + edge_y * ty
    return Image.fromarray(np.clip(res, 0, 255).astype(np.uint8))


def generate_normal_map(albedo_img: Image.Image, strength: float = 2.6, blur_radius: float = 0.6) -> Image.Image:
    """Computes a tangent-space normal map from image luminance via Sobel gradients."""
    gray = albedo_img.convert("L")
    if blur_radius > 0:
        gray = gray.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    h = np.array(gray, dtype=np.float32) / 255.0
    # Periodic boundary gradients
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * strength
    nx = -dx
    ny = dy  # OpenGL +Y up normal convention for glTF
    nz = np.ones_like(h)
    length = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx /= length
    ny /= length
    nz /= length
    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def generate_roughness_map(albedo_img: Image.Image, base_rough: float, variance: float, invert: bool = True) -> Image.Image:
    """Computes calibrated grayscale roughness map from surface detail."""
    gray = np.array(albedo_img.convert("L"), dtype=np.float32) / 255.0
    centered = (gray - gray.mean())
    if invert:
        centered = -centered
    rough = np.clip(base_rough + centered * variance, 0.08, 0.98)
    return Image.fromarray((rough * 255.0).astype(np.uint8), mode="L")


def save_pbr_set(name: str, img: Image.Image, size: int, norm_strength: float, base_rough: float, rough_var: float, tileable: bool = True):
    im = img.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    if tileable:
        im = make_tileable(im, 0.08)
    im.save(os.path.join(OUT_DIR, f"{name}_albedo.png"), optimize=True)
    norm = generate_normal_map(im, strength=norm_strength)
    norm.save(os.path.join(OUT_DIR, f"{name}_normal.png"), optimize=True)
    rough = generate_roughness_map(im, base_rough=base_rough, variance=rough_var)
    rough.save(os.path.join(OUT_DIR, f"{name}_roughness.png"), optimize=True)
    print(f"Saved PBR set: {name} ({size}x{size})")


def tint_image(img: Image.Image, color_mult: tuple[float, float, float], sat: float = 1.0, bright: float = 1.0) -> Image.Image:
    im = ImageEnhance.Color(img).enhance(sat)
    im = ImageEnhance.Brightness(im).enhance(bright)
    arr = np.array(im, dtype=np.float32)
    arr[:, :, 0] *= color_mult[0]
    arr[:, :, 1] *= color_mult[1]
    arr[:, :, 2] *= color_mult[2]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def build_face_texture(skin_swatch: Image.Image, name: str, zombie: bool = False, eye_color=(65, 45, 32), beard: bool = False, freckles: bool = False, size: int = 2048):
    """
    Creates a stylized 2048x2048 UV face texture mapped cleanly to the front hemisphere of our head mesh.
    Head UV layout: U in [0..1] (0.5 = nose center), V in [0..1] (0.5 = eye line).
    """
    base = skin_swatch.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    base = make_tileable(base, 0.15)
    # Soften skin slightly for clean stylized look
    base = base.filter(ImageFilter.GaussianBlur(radius=size * 0.004))

    draw = ImageDraw.Draw(base, "RGBA")
    cx = size * 0.5
    cy = size * 0.52

    if zombie:
        # Hollow dark frostbitten eye sockets & bruising
        for side in (-1, 1):
            ex = cx + side * size * 0.085
            ey = cy - size * 0.03
            draw.ellipse([ex - size*0.055, ey - size*0.042, ex + size*0.055, ey + size*0.042], fill=(38, 46, 56, 175))
            draw.ellipse([ex - size*0.038, ey - size*0.028, ex + size*0.038, ey + size*0.028], fill=(12, 18, 24, 235))
            # Glowing cyan iris core (also goes into emission map)
            draw.ellipse([ex - size*0.020, ey - size*0.020, ex + size*0.020, ey + size*0.020], fill=(80, 245, 255, 255))
            draw.ellipse([ex - size*0.008, ey - size*0.008, ex + size*0.008, ey + size*0.008], fill=(215, 255, 255, 255))
        # Cracked dark frostbitten mouth & scars
        draw.rounded_rectangle([cx - size*0.07, cy + size*0.11, cx + size*0.07, cy + size*0.145], radius=int(size*0.015), fill=(35, 32, 42, 220))
        for i in range(-3, 4):
            tx = cx + i * size * 0.018
            draw.rectangle([tx - size*0.006, cy + size*0.112, tx + size*0.006, cy + size*0.128], fill=(175, 182, 170, 210))
        # Emission mask for zombie eyes
        em = Image.new("RGB", (size, size), (0, 0, 0))
        edraw = ImageDraw.Draw(em)
        for side in (-1, 1):
            ex = cx + side * size * 0.085
            ey = cy - size * 0.03
            edraw.ellipse([ex - size*0.024, ey - size*0.024, ex + size*0.024, ey + size*0.024], fill=(40, 220, 255))
            edraw.ellipse([ex - size*0.012, ey - size*0.012, ex + size*0.012, ey + size*0.012], fill=(200, 255, 255))
        em = em.filter(ImageFilter.GaussianBlur(radius=size * 0.006))
        em.save(os.path.join(OUT_DIR, f"{name}_emission.png"), optimize=True)
    else:
        # Expressive stylized human face
        # Warm rosy cheeks & nose bridge
        for side in (-1, 1):
            ckx = cx + side * size * 0.11
            cky = cy + size * 0.045
            draw.ellipse([ckx - size*0.05, cky - size*0.032, ckx + size*0.05, cky + size*0.032], fill=(218, 115, 102, 75))
        draw.ellipse([cx - size*0.028, cy + size*0.025, cx + size*0.028, cy + size*0.065], fill=(208, 128, 110, 85))

        # Eyes (clean stylized sclera + iris + pupil + specular catchlight)
        for side in (-1, 1):
            ex = cx + side * size * 0.082
            ey = cy - size * 0.025
            # Soft eyelid shadow
            draw.ellipse([ex - size*0.042, ey - size*0.030, ex + size*0.042, ey + size*0.028], fill=(125, 82, 68, 95))
            # Sclera
            draw.ellipse([ex - size*0.034, ey - size*0.022, ex + size*0.034, ey + size*0.022], fill=(246, 244, 240, 255))
            # Iris
            draw.ellipse([ex - size*0.019, ey - size*0.019, ex + size*0.019, ey + size*0.019], fill=eye_color + (255,))
            # Pupil
            draw.ellipse([ex - size*0.009, ey - size*0.009, ex + size*0.009, ey + size*0.009], fill=(18, 16, 18, 255))
            # Catchlight
            draw.ellipse([ex - size*0.006 + side*size*0.003, ey - size*0.010, ex + size*0.003 + side*size*0.003, ey - size*0.001], fill=(255, 255, 255, 245))
            # Expressive eyebrow
            bx0 = ex - size*0.042
            bx1 = ex + size*0.042
            by = ey - size*0.048
            draw.line([(bx0, by + size*0.006), (ex, by - size*0.005), (bx1, by + size*0.004)], fill=(52, 36, 28, 235), width=int(size*0.013))

        # Nose shadow
        draw.arc([cx - size*0.022, cy + size*0.042, cx + size*0.022, cy + size*0.068], start=15, end=165, fill=(145, 92, 78, 150), width=int(size*0.006))

        # Mouth (warm subtle expression)
        draw.arc([cx - size*0.046, cy + size*0.095, cx + size*0.046, cy + size*0.132], start=15, end=165, fill=(145, 78, 70, 215), width=int(size*0.009))

        if freckles:
            for fx, fy in [(-0.10, 0.04), (-0.08, 0.052), (-0.12, 0.048), (0.10, 0.04), (0.08, 0.052), (0.12, 0.048)]:
                draw.ellipse([cx + fx*size - 4, cy + fy*size - 4, cx + fx*size + 4, cy + fy*size + 4], fill=(155, 95, 72, 140))

        if beard:
            draw.chord([cx - size*0.14, cy + size*0.06, cx + size*0.14, cy + size*0.24], start=0, end=180, fill=(65, 48, 38, 110))

    base = base.filter(ImageFilter.GaussianBlur(radius=0.6))
    save_pbr_set(name, base, size=size, norm_strength=1.2, base_rough=0.62, rough_var=0.12, tileable=False)


def main():
    wood_path = find_generated("tex_wood_planks")
    steel_path = find_generated("tex_steel_riveted")
    cozy_path = find_generated("tex_cozy_fabric")
    tactical_path = find_generated("tex_tactical_gear")
    nature_path = find_generated("tex_winter_nature")
    details_path = find_generated("tex_character_details")

    wood = Image.open(wood_path).convert("RGB")
    steel = Image.open(steel_path).convert("RGB")
    cozy = Image.open(cozy_path).convert("RGB")
    tactical = Image.open(tactical_path).convert("RGB")
    nature = Image.open(nature_path).convert("RGB")
    details = Image.open(details_path).convert("RGB")

    # 1. Train & Architecture 2048px textures
    save_pbr_set("wood_planks_2k", wood, 2048, norm_strength=3.0, base_rough=0.68, rough_var=0.18)
    save_pbr_set("steel_riveted_2k", steel, 2048, norm_strength=3.2, base_rough=0.45, rough_var=0.25)

    # Interior painted wood wall (warm cream-sage tinted planks)
    wall_wood = tint_image(wood, (1.05, 1.08, 1.02), sat=0.55, bright=1.35)
    save_pbr_set("train_wall_2k", wall_wood, 2048, norm_strength=2.4, base_rough=0.70, rough_var=0.14)

    # Dark trim metal
    dark_steel = tint_image(steel, (0.65, 0.65, 0.68), sat=0.5, bright=0.72)
    save_pbr_set("steel_dark_1k", dark_steel, 1024, norm_strength=2.8, base_rough=0.40, rough_var=0.22)

    # Rusted orange-brown steel for freight containers / depot
    rusted_steel = tint_image(steel, (1.25, 0.85, 0.65), sat=1.35, bright=0.95)
    save_pbr_set("steel_rusted_1k", rusted_steel, 1024, norm_strength=3.4, base_rough=0.65, rough_var=0.22)

    # 2. Prop-scale 1024px wood, cozy fabric, tactical gear
    save_pbr_set("wood_planks_1k", wood, 1024, norm_strength=2.8, base_rough=0.65, rough_var=0.18)
    light_wood = tint_image(wood, (1.18, 1.12, 0.98), sat=0.85, bright=1.22)
    save_pbr_set("wood_light_1k", light_wood, 1024, norm_strength=2.4, base_rough=0.62, rough_var=0.15)

    save_pbr_set("cozy_plaid_1k", cozy, 1024, norm_strength=2.6, base_rough=0.88, rough_var=0.10)
    cozy_red = tint_image(cozy, (1.30, 0.78, 0.72), sat=1.15, bright=1.05)
    save_pbr_set("cozy_amber_1k", cozy_red, 1024, norm_strength=2.6, base_rough=0.88, rough_var=0.10)

    save_pbr_set("tactical_gear_2k", tactical, 2048, norm_strength=2.8, base_rough=0.76, rough_var=0.18)
    save_pbr_set("tactical_gear_1k", tactical, 1024, norm_strength=2.8, base_rough=0.76, rough_var=0.18)

    # 3. Slice tex_winter_nature into Pine Needles, Pine Bark, Snowy Gravel Ballast
    nw, nh = nature.size
    pine_needles = nature.crop((0, 0, nw, int(nh * 0.34)))
    pine_bark = nature.crop((0, int(nh * 0.36), nw, int(nh * 0.64)))
    snow_ballast = nature.crop((0, int(nh * 0.68), nw, nh))
    save_pbr_set("pine_needles_1k", pine_needles, 1024, norm_strength=3.2, base_rough=0.82, rough_var=0.15)
    save_pbr_set("pine_bark_1k", pine_bark, 1024, norm_strength=3.8, base_rough=0.90, rough_var=0.10)
    save_pbr_set("snow_ballast_1k", snow_ballast, 1024, norm_strength=3.4, base_rough=0.85, rough_var=0.15)

    # 4. Slice tex_character_details swatches
    human_skin = details.crop((32, 72, 329, 369))
    zombie_skin = details.crop((364, 72, 660, 369))
    olive_knit = details.crop((696, 72, 993, 369))
    amber_metal = details.crop((128, 536, 461, 877))
    concrete = details.crop((558, 536, 893, 877))

    save_pbr_set("olive_knit_2k", olive_knit, 2048, norm_strength=3.0, base_rough=0.90, rough_var=0.08)
    save_pbr_set("amber_emissive_1k", amber_metal, 1024, norm_strength=2.2, base_rough=0.45, rough_var=0.18)
    save_pbr_set("concrete_1k", concrete, 1024, norm_strength=3.0, base_rough=0.86, rough_var=0.14)

    # Also save pure warm emission map derived from amber_metal center glow
    amber_res = amber_metal.resize((1024, 1024), Image.Resampling.LANCZOS)
    amber_res.save(os.path.join(OUT_DIR, "amber_emissive_1k_emission.png"), optimize=True)

    # 5. Expressive character face UV textures (2048px)
    build_face_texture(human_skin, "face_player_2k", zombie=False, eye_color=(62, 95, 72), beard=True, size=2048)
    build_face_texture(human_skin, "face_surv01_2k", zombie=False, eye_color=(58, 86, 128), freckles=True, size=2048)
    build_face_texture(tint_image(human_skin, (0.94, 0.90, 0.86)), "face_surv02_2k", zombie=False, eye_color=(72, 48, 34), beard=True, size=2048)
    build_face_texture(tint_image(human_skin, (1.03, 0.98, 0.95)), "face_surv03_2k", zombie=False, eye_color=(68, 108, 76), size=2048)
    build_face_texture(zombie_skin, "face_zombie_2k", zombie=True, size=2048)

    # 6. Clean powdery snow & smooth ceramic/linen base (speckle-free subtle multi-scale grain)
    rng = np.random.default_rng(42)
    low = rng.normal(0.0, 1.0, (128, 128)).astype(np.float32)
    hi = rng.normal(0.0, 1.0, (512, 512)).astype(np.float32)
    low_im = Image.fromarray(np.clip(low * 18 + 128, 0, 255).astype(np.uint8), "L").resize((1024, 1024), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(radius=14))
    hi_im = Image.fromarray(np.clip(hi * 10 + 128, 0, 255).astype(np.uint8), "L").resize((1024, 1024), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=2.5))
    n_low = (np.array(low_im, dtype=np.float32) - 128.0) * 0.28
    n_hi = (np.array(hi_im, dtype=np.float32) - 128.0) * 0.16
    val = np.clip(244.0 + n_low + n_hi, 228.0, 254.0)
    snow_rgb = np.stack([val * 0.97, val * 0.985, np.clip(val * 1.01, 0, 255)], axis=-1).astype(np.uint8)
    snow_bright = Image.fromarray(snow_rgb, "RGB")
    save_pbr_set("snow_clean_1k", snow_bright, 1024, norm_strength=0.9, base_rough=0.72, rough_var=0.06)

    print("All textures prepared successfully in", OUT_DIR)


if __name__ == "__main__":
    main()
