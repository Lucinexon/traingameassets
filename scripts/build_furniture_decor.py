#!/usr/bin/env python3
"""
Builds and deeply polishes all 19 Scavengable & Customizable Decor Catalog models in /assets/models/furniture/decor/:
  Floor: armchair_plush, sofa_cozy, bunk_bed_double, bookshelf_tall,
         wood_stove_heater, hydroponic_grow_rack, storage_trunk, rug_round_knit
  Wall: curtain_window (Open & Closed animations), string_fairy_lights,
        wall_poster_frame, wall_spice_rack, wall_sconce_lamp
  Tabletop: radio_vintage, table_lamp, potted_plant_small, coffee_mug,
            candle_jar, stack_of_books
"""
import os
import sys
import math
import json
import bpy
import bmesh

sys.path.insert(0, os.path.abspath("scripts"))
import blender_common as bc

OUT_DIR = os.path.abspath("assets/models/furniture/decor")
os.makedirs(OUT_DIR, exist_ok=True)


def _make_rosette_plant(prefix: str, cx: float, cy: float, cz: float, scale: float, mat_leaf):
    """Creates sculpted, gently arched tapered plant leaf blades."""
    objs = []
    for ring_i, (n_leaves, z_off, reach, arch_z, leaf_w) in enumerate([
        (6, 0.006 * scale, 0.072 * scale, 0.036 * scale, 0.017 * scale),
        (4, 0.018 * scale, 0.048 * scale, 0.056 * scale, 0.014 * scale),
    ]):
        for i in range(n_leaves):
            ang = (2.0 * math.pi * i / n_leaves) + ring_i * 0.52
            ca, sa = math.cos(ang), math.sin(ang)
            pts = [
                (cx + ca * 0.008 * scale, cy + sa * 0.008 * scale, cz + z_off, leaf_w * 0.55, 0.003 * scale),
                (cx + ca * reach * 0.45, cy + sa * reach * 0.45, cz + z_off + arch_z * 0.85, leaf_w, 0.0035 * scale),
                (cx + ca * reach * 0.82, cy + sa * reach * 0.82, cz + z_off + arch_z * 0.92, leaf_w * 0.72, 0.0028 * scale),
                (cx + ca * reach * 1.05, cy + sa * reach * 1.05, cz + z_off + arch_z * 0.62, 0.002 * scale, 0.0015 * scale),
            ]
            objs.append(bc.create_hair_strand(f"{prefix}_L{ring_i}_{i}", pts, segs=8, mat=mat_leaf))
    return objs


def build_armchair_plush():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.85, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.85, tex_size=1024)
    mat_trim = bc.make_pbr_material("MAT_TRIM", "tactical_gear_1k", tint=(1.42, 1.32, 1.14), metallic=0.0, normal_strength=0.30, tex_size=512)
    objs = []
    # Tapered turned oak feet grounded at z=0
    for sx in (-0.33, 0.33):
        for sy in (-0.31, 0.31):
            leg = bc.create_cone(f"Leg_{sx}_{sy}", 0.024, 0.036, 0.14, (sx, sy, 0.07), segs=14, mat=mat_primary)
            objs.append(leg)
    # Chunky plush body + rolled arms + sculpted seat & back cushions
    objs.append(bc.create_box("Armchair_Base", (0.78, 0.74, 0.16), (0, 0, 0.21), bevel=0.032, mat=mat_accent, uv_scale=0.65))
    objs.append(bc.create_cushion_mesh("Armchair_Seat", (0.56, 0.60, 0.14), loc=(0, 0.05, 0.35), crown=0.022, mat=mat_trim, uv_scale=0.8))
    objs.append(bc.create_box("Armchair_Back", (0.76, 0.18, 0.58), (0, -0.29, 0.56), bevel=0.055, mat=mat_accent, uv_scale=0.65))
    back_cush = bc.create_cushion_mesh("Armchair_BackCush", (0.54, 0.14, 0.44), loc=(0, -0.17, 0.60), crown=0.02, mat=mat_trim, uv_scale=0.8)
    back_cush.rotation_euler = (math.radians(-8), 0, 0)
    objs.append(back_cush)
    for sx in (-0.34, 0.34):
        objs.append(bc.create_box(f"Armchair_Arm_{sx}", (0.14, 0.72, 0.32), (sx, 0.0, 0.42), bevel=0.045, mat=mat_accent, uv_scale=0.65))
        objs.append(bc.create_cylinder(f"Armchair_ArmRoll_{sx}", 0.072, 0.70, (sx, 0.0, 0.54), rot=(math.pi * 0.5, 0, 0), segs=14, bevel=0.015, mat=mat_accent, uv_scale=0.65))
    pillow = bc.create_cushion_mesh("Armchair_ThrowPillow", (0.32, 0.10, 0.26), loc=(-0.10, -0.06, 0.52), crown=0.018, mat=mat_accent, uv_scale=0.75)
    pillow.rotation_euler = (math.radians(-18), 0, math.radians(16))
    objs.append(pillow)
    return bc.export_glb(objs, os.path.join(OUT_DIR, "armchair_plush.glb"), "floor", True)


def build_sofa_cozy():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.85, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.85, tex_size=1024)
    mat_trim = bc.make_pbr_material("MAT_TRIM", "tactical_gear_1k", tint=(1.42, 1.32, 1.14), metallic=0.0, normal_strength=0.30, tex_size=512)
    mat_blanket = bc.make_pbr_material("MAT_BLANKET", "olive_knit_2k", tint=(1.25, 0.82, 0.52), metallic=0.0, normal_strength=0.8, tex_size=512)
    objs = []
    for sx in (-0.72, 0.72):
        for sy in (-0.34, 0.34):
            objs.append(bc.create_cone(f"SofaLeg_{sx}_{sy}", 0.024, 0.036, 0.14, (sx, sy, 0.07), segs=14, mat=mat_primary))
    objs.append(bc.create_box("Sofa_Base", (1.58, 0.78, 0.16), (0, 0, 0.21), bevel=0.032, mat=mat_accent, uv_scale=0.6))
    for cx in (-0.34, 0.34):
        objs.append(bc.create_cushion_mesh(f"Sofa_Seat_{cx:.2f}", (0.66, 0.64, 0.14), loc=(cx, 0.05, 0.35), crown=0.022, mat=mat_trim, uv_scale=0.8))
        bc_c = bc.create_cushion_mesh(f"Sofa_BackCush_{cx:.2f}", (0.64, 0.15, 0.42), loc=(cx, -0.20, 0.60), crown=0.020, mat=mat_trim, uv_scale=0.8)
        bc_c.rotation_euler = (math.radians(-8), 0, 0)
        objs.append(bc_c)
    objs.append(bc.create_box("Sofa_Back", (1.56, 0.18, 0.58), (0, -0.31, 0.56), bevel=0.055, mat=mat_accent, uv_scale=0.6))
    for sx in (-0.72, 0.72):
        objs.append(bc.create_box(f"Sofa_Arm_{sx:.2f}", (0.16, 0.76, 0.32), (sx, 0, 0.42), bevel=0.045, mat=mat_accent, uv_scale=0.6))
        objs.append(bc.create_cylinder(f"Sofa_ArmRoll_{sx:.2f}", 0.078, 0.74, (sx, 0, 0.54), rot=(math.pi * 0.5, 0, 0), segs=14, bevel=0.015, mat=mat_accent, uv_scale=0.6))
    # Soft knitted throw blanket draped naturally over the right arm & seat cushion
    objs.append(bc.create_cushion_mesh("Sofa_BlanketSeat", (0.38, 0.56, 0.045), loc=(0.48, 0.08, 0.435), crown=0.010, mat=mat_blanket, uv_scale=0.9))
    objs.append(bc.create_cushion_mesh("Sofa_BlanketArm", (0.18, 0.48, 0.042), loc=(0.68, 0.06, 0.59), crown=0.008, mat=mat_blanket, uv_scale=0.9))
    objs.append(bc.create_cushion_mesh("Sofa_BlanketDrop", (0.045, 0.46, 0.28), loc=(0.795, 0.06, 0.46), crown=0.006, mat=mat_blanket, uv_scale=0.9))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "sofa_cozy.glb"), "floor", True)


def build_bunk_bed_double():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.85, tex_size=1024)
    mat_sheet = bc.make_pbr_material("MAT_SHEET", "cozy_plaid_1k", tint=(1.42, 1.38, 1.28), metallic=0.0, normal_strength=0.45, tex_size=512)
    objs = []
    # 4 corner posts with finials
    for sx in (-0.45, 0.45):
        for sy in (-0.96, 0.96):
            objs.append(bc.create_box(f"BunkPost_{sx}_{sy}", (0.072, 0.072, 1.72), (sx, sy, 0.86), bevel=0.012, mat=mat_primary))
            objs.append(bc.create_uv_sphere(f"BunkFinial_{sx}_{sy}", 0.042, (sx, sy, 1.735), scale=(1, 1, 0.85), segs=12, rings=8, mat=mat_primary))
    for idx, bz in enumerate((0.28, 1.18)):
        objs.append(bc.create_box(f"BunkFrame_{idx}", (0.94, 1.94, 0.10), (0, 0, bz), bevel=0.010, mat=mat_primary))
        # Headboard & footboard slats
        for end_y in (-0.96, 0.96):
            objs.append(bc.create_box(f"BunkEndRail_{idx}_{end_y}", (0.86, 0.045, 0.24), (0, end_y, bz + 0.18), bevel=0.008, mat=mat_primary))
        objs.append(bc.create_cushion_mesh(f"BunkMattress_{idx}", (0.86, 1.84, 0.16), loc=(0, 0, bz + 0.12), crown=0.010, mat=mat_sheet))
        objs.append(bc.create_cushion_mesh(f"BunkDuvet_{idx}", (0.89, 1.22, 0.055), loc=(0, 0.29, bz + 0.205), crown=0.018, mat=mat_accent))
        objs.append(bc.create_cushion_mesh(f"BunkCuff_{idx}", (0.89, 0.18, 0.052), loc=(0, -0.33, bz + 0.215), crown=0.012, mat=mat_sheet))
        pil = bc.create_cushion_mesh(f"BunkPillow_{idx}", (0.54, 0.34, 0.115), loc=(0, -0.70, bz + 0.235), crown=0.020, mat=mat_sheet)
        pil.rotation_euler = (math.radians(7), 0, 0)
        objs.append(pil)
    # Top guard rail + rear guard rail
    objs.append(bc.create_box("Bunk_GuardRailFront", (0.04, 1.44, 0.06), (0.46, -0.18, 1.54), bevel=0.008, mat=mat_primary))
    objs.append(bc.create_box("Bunk_GuardRailRear", (0.04, 1.86, 0.06), (-0.46, 0.0, 1.54), bevel=0.008, mat=mat_primary))
    # Climbing ladder on front-right
    for sy in (0.52, 0.88):
        objs.append(bc.create_cylinder(f"LadderRail_{sy}", 0.022, 1.54, (0.49, sy, 0.77), segs=10, mat=mat_primary))
    for rz in (0.30, 0.62, 0.94, 1.26):
        objs.append(bc.create_cylinder(f"LadderRung_{rz:.2f}", 0.016, 0.36, (0.49, 0.70, rz), rot=(math.pi * 0.5, 0, 0), segs=10, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "bunk_bed_double.glb"), "floor", True)


def build_bookshelf_tall():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "tactical_gear_1k", tint=(1.28, 0.48, 0.38), metallic=0.0, normal_strength=0.45, tex_size=512)
    mat_book2 = bc.make_pbr_material("MAT_BOOK2", "tactical_gear_1k", tint=(0.56, 0.88, 0.76), metallic=0.0, normal_strength=0.45, tex_size=512)
    mat_book3 = bc.make_pbr_material("MAT_BOOK3", "tactical_gear_1k", tint=(1.32, 0.98, 0.42), metallic=0.0, normal_strength=0.45, tex_size=512)
    mat_pages = bc.make_pbr_material("MAT_PAGES", "train_wall_2k", tint=(1.32, 1.28, 1.18), metallic=0.0, normal_strength=0.2, tex_size=512)
    objs = []
    h, w, d = 1.76, 0.96, 0.34
    for sx in (-w * 0.5 + 0.025, w * 0.5 - 0.025):
        objs.append(bc.create_box(f"Side_{sx:.2f}", (0.045, d, h), (sx, 0, h * 0.5), bevel=0.008, mat=mat_primary))
    objs.append(bc.create_box("BackPanel", (w - 0.04, 0.025, h - 0.04), (0, -d * 0.5 + 0.015, h * 0.5), bevel=0.005, mat=mat_primary))
    objs.append(bc.create_box("CrownTrim", (w + 0.04, d + 0.03, 0.036), (0, 0.01, h - 0.025), bevel=0.008, mat=mat_primary))
    shelf_zs = [0.06, 0.48, 0.90, 1.32, h - 0.025]
    for i, sz in enumerate(shelf_zs):
        objs.append(bc.create_box(f"Shelf_{i}", (w, d, 0.036), (0, 0, sz), bevel=0.008, mat=mat_primary))
    mats_cycle = [mat_accent, mat_book2, mat_book3]
    for s_idx, sz in enumerate(shelf_zs[1:4]):
        bx = -0.35
        for b in range(7):
            bh = 0.24 + ((b * 7 + s_idx * 3) % 5) * 0.02
            bt = 0.044 + (b % 2) * 0.014
            bm = mats_cycle[(b + s_idx) % 3]
            bk = bc.create_box(f"Book_{s_idx}_{b}", (bt, 0.22, bh), (bx, 0.02, sz + 0.018 + bh * 0.5), bevel=0.005, mat=bm)
            pg = bc.create_box(f"BookPg_{s_idx}_{b}", (bt - 0.012, 0.205, bh - 0.014), (bx, 0.025, sz + 0.018 + bh * 0.5), bevel=0.002, mat=mat_pages)
            if b == 6:
                bk.rotation_euler = (0, math.radians(-16), 0)
                bk.location.x += 0.03
                pg.rotation_euler = (0, math.radians(-16), 0)
                pg.location.x += 0.03
            objs.extend([bk, pg])
            bx += bt + 0.012
        # Horizontal small book stack on right end of shelf 2
        if s_idx == 1:
            for k in range(2):
                objs.append(bc.create_box(f"FlatBook_{k}", (0.18, 0.24, 0.042), (0.31, 0.02, sz + 0.039 + k * 0.042), bevel=0.005, mat=mats_cycle[(k + 1) % 3]))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "bookshelf_tall.glb"), "floor", True, surface_z=h - 0.007)


def build_wood_stove_heater():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", tint=(1.18, 1.20, 1.24), metallic=0.72, normal_strength=0.85, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "wood_planks_1k", metallic=0.0, normal_strength=0.85, tex_size=512)
    mat_brass = bc.make_pbr_material("MAT_BRASS", "amber_emissive_1k", tint=(1.05, 0.78, 0.30), metallic=0.82, normal_strength=0.4, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.98, 0.88, 0.76, 1.0), alpha=0.28)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.46, 0.08, 1.0), strength=6.5)
    objs = []
    # Hearth pad + curved legs grounded at z=0
    objs.append(bc.create_box("Stove_HearthPad", (0.68, 0.64, 0.04), (0, 0, 0.02), bevel=0.012, mat=mat_primary))
    for sx in (-0.22, 0.22):
        for sy in (-0.18, 0.18):
            objs.append(bc.create_box(f"Stove_Leg_{sx}_{sy}", (0.06, 0.06, 0.24), (sx, sy, 0.15), bevel=0.014, mat=mat_primary))
    for lx in (-0.08, 0.02, 0.11):
        objs.append(bc.create_cylinder(f"Log_{lx:.2f}", 0.045, 0.34, (lx, 0, 0.10), rot=(math.pi * 0.5, 0, 0.08), segs=10, mat=mat_accent))
    # Cast-iron firebox with recessed front opening so bright fire glows clearly!
    objs.append(bc.create_box("Stove_BackWall", (0.54, 0.10, 0.52), (0, -0.18, 0.50), bevel=0.02, mat=mat_primary))
    for sx in (-0.22, 0.22):
        objs.append(bc.create_box(f"Stove_SideWall_{sx:.2f}", (0.10, 0.46, 0.52), (sx, 0, 0.50), bevel=0.02, mat=mat_primary))
    objs.append(bc.create_box("Stove_FloorPlate", (0.54, 0.46, 0.08), (0, 0, 0.28), bevel=0.015, mat=mat_primary))
    objs.append(bc.create_box("Stove_TopPlate", (0.60, 0.54, 0.045), (0, 0, 0.77), bevel=0.015, mat=mat_primary))
    # Brass stove-top trivet ring
    objs.append(bc.create_torus_ring("Stove_HotplateRing", 0.12, 0.010, loc=(0, 0.06, 0.798), segs=22, mat=mat_brass))
    # Glowing ember logs & crisp flame tongues visible through front door
    objs.append(bc.create_box("Stove_EmberBed", (0.32, 0.22, 0.07), (0, 0.03, 0.345), bevel=0.02, mat=mat_emissive))
    for fx, fh in [(-0.07, 0.16), (0.0, 0.22), (0.07, 0.15)]:
        objs.append(bc.create_cone(f"Stove_Flame_{fx:.2f}", 0.055, 0.01, fh, (fx, 0.05, 0.38 + fh * 0.45), segs=10, mat=mat_emissive))
    # Framed glass door + brass latch + draft spinner
    objs.append(bc.create_box("Stove_DoorTop", (0.38, 0.04, 0.06), (0, 0.23, 0.71), bevel=0.008, mat=mat_primary))
    objs.append(bc.create_box("Stove_DoorBot", (0.38, 0.04, 0.06), (0, 0.23, 0.31), bevel=0.008, mat=mat_primary))
    for sx in (-0.17, 0.17):
        objs.append(bc.create_box(f"Stove_DoorSide_{sx:.2f}", (0.045, 0.04, 0.36), (sx, 0.23, 0.51), bevel=0.008, mat=mat_primary))
    objs.append(bc.create_box("Stove_DoorGlass", (0.30, 0.018, 0.34), (0, 0.235, 0.51), bevel=0.003, mat=mat_glass))
    objs.append(bc.create_cylinder("Stove_BrassLatch", 0.014, 0.07, (0.17, 0.258, 0.51), rot=(0, 0.3, 0), segs=10, mat=mat_brass))
    objs.append(bc.create_cylinder("Stove_DraftWheel", 0.035, 0.015, (0, 0.255, 0.31), rot=(math.pi * 0.5, 0, 0), segs=12, mat=mat_brass))
    # Stovepipe chimney flue + brass damper collar
    objs.append(bc.create_cylinder("Stove_FlueCollar", 0.095, 0.08, (0, -0.07, 0.82), segs=18, mat=mat_primary))
    objs.append(bc.create_cylinder("Stove_FluePipe", 0.075, 1.45, (0, -0.07, 1.56), segs=18, mat=mat_primary))
    objs.append(bc.create_cylinder("Stove_DamperHandle", 0.008, 0.18, (0.06, -0.07, 1.05), rot=(0, math.pi * 0.5, 0), segs=8, mat=mat_brass))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "wood_stove_heater.glb"), "floor", True)


def build_hydroponic_grow_rack():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", tint=(1.38, 1.40, 1.44), metallic=0.72, normal_strength=0.6, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "snow_clean_1k", tint=(0.38, 0.86, 0.34), metallic=0.0, normal_strength=0.18, tex_size=512)
    mat_pot = bc.make_pbr_material("MAT_POT", "snow_clean_1k", tint=(0.35, 0.38, 0.42), metallic=0.0, normal_strength=0.15, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.42, 0.78, 1.0), strength=5.0)
    objs = []
    w, d, h = 1.12, 0.48, 1.58
    for sx in (-w * 0.5 + 0.025, w * 0.5 - 0.025):
        for sy in (-d * 0.5 + 0.025, d * 0.5 - 0.025):
            objs.append(bc.create_cylinder(f"RackPost_{sx}_{sy}", 0.018, h, (sx, sy, h * 0.5), segs=10, mat=mat_primary))
    for tz in (0.22, 0.88):
        objs.append(bc.create_box(f"Tray_{tz:.2f}", (w - 0.04, d - 0.04, 0.08), (0, 0, tz), bevel=0.01, mat=mat_pot))
        led_z = tz + 0.56
        objs.append(bc.create_box(f"LEDHood_{tz:.2f}", (w - 0.08, 0.24, 0.03), (0, 0, led_z + 0.02), bevel=0.008, mat=mat_primary))
        objs.append(bc.create_box(f"LEDBar_{tz:.2f}", (w - 0.14, 0.16, 0.018), (0, 0, led_z), bevel=0.004, mat=mat_emissive))
        for px in (-0.36, -0.12, 0.12, 0.36):
            objs.append(bc.create_cone(f"Pot_{tz:.2f}_{px:.2f}", 0.052, 0.068, 0.09, (px, 0, tz + 0.08), segs=12, mat=mat_pot))
            objs.extend(_make_rosette_plant(f"Hydro_{tz:.2f}_{px:.2f}", px, 0.0, tz + 0.125, scale=1.05, mat_leaf=mat_accent))
    objs.append(bc.create_box("Rack_TopCap", (w, d, 0.03), (0, 0, h - 0.015), bevel=0.008, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "hydroponic_grow_rack.glb"), "floor", True)


def build_storage_trunk():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", tint=(1.18, 0.94, 0.52), metallic=0.78, normal_strength=0.65, tex_size=512)
    objs = []
    objs.append(bc.create_box("Trunk_Body", (0.94, 0.52, 0.36), (0, 0, 0.18), bevel=0.015, mat=mat_primary))
    # Gently arched steamer lid (flat top plateau at z=0.51 for surfaceY stacking)
    objs.append(bc.create_box("Trunk_Lid", (0.96, 0.54, 0.14), (0, 0, 0.44), bevel=0.028, mat=mat_primary))
    for sx in (-0.34, 0.34):
        objs.append(bc.create_box(f"Trunk_Strap_{sx:.2f}", (0.046, 0.56, 0.505), (sx, 0, 0.26), bevel=0.006, mat=mat_accent))
        objs.append(bc.create_box(f"Trunk_Latch_{sx:.2f}", (0.065, 0.032, 0.09), (sx, 0.275, 0.36), bevel=0.005, mat=mat_accent))
    objs.append(bc.create_box("Trunk_CenterLock", (0.10, 0.035, 0.11), (0, 0.276, 0.35), bevel=0.006, mat=mat_accent))
    # Brass corner protectors & side bail handles
    for sx in (-0.46, 0.46):
        for sy in (-0.25, 0.25):
            for sz in (0.03, 0.34):
                objs.append(bc.create_box(f"Corner_{sx}_{sy}_{sz}", (0.055, 0.055, 0.055), (sx, sy, sz), bevel=0.006, mat=mat_accent))
    for sx in (-0.49, 0.49):
        objs.append(bc.create_box(f"Trunk_HandlePlate_{sx:.2f}", (0.025, 0.15, 0.06), (sx, 0, 0.23), bevel=0.005, mat=mat_accent))
        objs.append(bc.create_tube_path(f"Trunk_HandleBail_{sx:.2f}", [
            (sx, -0.05, 0.23, 0.009),
            (sx + (0.03 if sx > 0 else -0.03), -0.05, 0.18, 0.009),
            (sx + (0.03 if sx > 0 else -0.03), 0.05, 0.18, 0.009),
            (sx, 0.05, 0.23, 0.009),
        ], segs=8, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "storage_trunk.glb"), "floor", True, surface_z=0.51)


def build_rug_round_knit():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "olive_knit_2k", metallic=0.0, normal_strength=0.95, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", metallic=0.0, normal_strength=0.85, tex_size=512)
    mat_trim = bc.make_pbr_material("MAT_TRIM", "cozy_plaid_1k", metallic=0.0, normal_strength=0.8, tex_size=512)
    objs = []
    objs.append(bc.create_cylinder("RoundRug_Center", 0.56, 0.022, (0, 0, 0.011), segs=36, bevel=0.008, mat=mat_primary))
    objs.append(bc.create_torus_ring("RoundRug_InnerBraid", 0.59, 0.015, loc=(0, 0, 0.012), segs=36, ring_segs=8, mat=mat_accent))
    objs.append(bc.create_torus_ring("RoundRug_MidBraid", 0.69, 0.016, loc=(0, 0, 0.012), segs=36, ring_segs=8, mat=mat_trim))
    objs.append(bc.create_torus_ring("RoundRug_OuterBraid", 0.80, 0.017, loc=(0, 0, 0.013), segs=36, ring_segs=8, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "rug_round_knit.glb"), "floor", True)


def _create_pleated_curtain_panel(name: str, width: float, height: float, loc: tuple, mat):
    """Creates a wavy sinusoidal pleated fabric curtain panel centered at `loc`."""
    nx, nz = 20, 6
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    grid_f = []
    grid_b = []
    thick = 0.018
    for iz in range(nz + 1):
        fz = iz / float(nz)
        z = (fz - 0.5) * height
        row_f = []
        row_b = []
        for ix in range(nx + 1):
            fx = ix / float(nx)
            x = (fx - 0.5) * width
            wave = math.sin(fx * math.pi * 6.0) * 0.022 * (0.45 + 0.55 * (1.0 - fz))
            row_f.append(bm.verts.new((x, wave + thick * 0.5, z)))
            row_b.append(bm.verts.new((x, wave - thick * 0.5, z)))
        grid_f.append(row_f)
        grid_b.append(row_b)

    for iz in range(nz):
        for ix in range(nx):
            f1 = bm.faces.new((grid_f[iz][ix], grid_f[iz][ix + 1], grid_f[iz + 1][ix + 1], grid_f[iz + 1][ix]))
            f2 = bm.faces.new((grid_b[iz][ix + 1], grid_b[iz][ix], grid_b[iz + 1][ix], grid_b[iz + 1][ix + 1]))
            for face in (f1, f2):
                for loop in face.loops:
                    v = loop.vert.co
                    loop[uv_layer].uv = ((v.x / width) + 0.5, (v.z / height) + 0.5)
    # Close border edges
    for ix in range(nx):
        bm.faces.new((grid_b[0][ix], grid_b[0][ix + 1], grid_f[0][ix + 1], grid_f[0][ix]))
        bm.faces.new((grid_f[nz][ix], grid_f[nz][ix + 1], grid_b[nz][ix + 1], grid_b[nz][ix]))
    for iz in range(nz):
        bm.faces.new((grid_b[iz][0], grid_f[iz][0], grid_f[iz + 1][0], grid_b[iz + 1][0]))
        bm.faces.new((grid_f[iz][nx], grid_b[iz][nx], grid_b[iz + 1][nx], grid_f[iz + 1][nx]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    bc.set_smooth(obj, True)
    bc.assign_material(obj, mat)
    return obj


def build_curtain_window():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", tint=(1.15, 0.90, 0.52), metallic=0.78, normal_strength=0.55, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.85, tex_size=1024)
    rod = bc.create_cylinder("Curtain_Rod", 0.016, 1.66, (0, 0.055, 0.58), rot=(0, math.pi * 0.5, 0), segs=14, mat=mat_primary)
    fin_l = bc.create_uv_sphere("Curtain_FinialL", 0.030, (-0.85, 0.055, 0.58), mat=mat_primary)
    fin_r = bc.create_uv_sphere("Curtain_FinialR", 0.030, (0.85, 0.055, 0.58), mat=mat_primary)
    br_l = bc.create_box("Curtain_BracketL", (0.03, 0.065, 0.04), (-0.76, 0.03, 0.58), bevel=0.005, mat=mat_primary)
    br_r = bc.create_box("Curtain_BracketR", (0.03, 0.065, 0.04), (0.76, 0.03, 0.58), bevel=0.005, mat=mat_primary)

    # Pleated fabric curtain panels (closed at rest: x=±0.37, scale.x=1.0)
    panel_l = _create_pleated_curtain_panel("Curtain_PanelL", 0.72, 1.12, (-0.37, 0.065, 0.0), mat_accent)
    panel_r = _create_pleated_curtain_panel("Curtain_PanelR", 0.72, 1.12, (0.37, 0.065, 0.0), mat_accent)

    for p in (panel_l, panel_r):
        p.animation_data_create()

    def make_curtain_clip(clip_name: str):
        x_closed, x_open = 0.37, 0.64
        sx_closed, sx_open = 1.0, 0.34
        for sgn, p in [(-1, panel_l), (1, panel_r)]:
            act = bpy.data.actions.new(name=f"{clip_name}_{p.name}")
            p.animation_data.action = act
            if clip_name == "Open":
                p.location.x, p.scale.x = sgn * x_closed, sx_closed
                p.keyframe_insert("location", frame=1)
                p.keyframe_insert("scale", frame=1)
                p.location.x, p.scale.x = sgn * x_open, sx_open
                p.keyframe_insert("location", frame=20)
                p.keyframe_insert("scale", frame=20)
            else:
                p.location.x, p.scale.x = sgn * x_open, sx_open
                p.keyframe_insert("location", frame=1)
                p.keyframe_insert("scale", frame=1)
                p.location.x, p.scale.x = sgn * x_closed, sx_closed
                p.keyframe_insert("location", frame=20)
                p.keyframe_insert("scale", frame=20)
            track = p.animation_data.nla_tracks.new()
            track.name = clip_name
            strip = track.strips.new(clip_name, 1, act)
            strip.action_frame_end = 20
            p.animation_data.action = None
            p.location.x = sgn * x_closed
            p.scale.x = sx_closed

    make_curtain_clip("Open")
    make_curtain_clip("Closed")
    for sgn, p in [(-1, panel_l), (1, panel_r)]:
        p.location.x = sgn * 0.37
        p.scale.x = 1.0

    objs = [rod, fin_l, fin_r, br_l, br_r, panel_l, panel_r]
    return bc.export_glb(objs, os.path.join(OUT_DIR, "curtain_window.glb"), "wall", True)


def build_string_fairy_lights():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.4, normal_strength=0.5, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(1.0, 0.94, 0.80, 1.0), alpha=0.38)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.78, 0.35, 1.0), strength=5.5)
    objs = []
    n = 9
    wire_pts = []
    for i in range(25):
        t = i / 24.0
        x = (t - 0.5) * 1.80
        z = -0.20 * math.sin(t * math.pi)
        wire_pts.append((x, 0.025, z, 0.004))
    objs.append(bc.create_tube_path("FairyLights_Cable", wire_pts, segs=6, mat=mat_primary))
    for sx in (-0.90, 0.90):
        objs.append(bc.create_cylinder(f"FairyLights_Hook_{sx:.1f}", 0.012, 0.025, (sx, 0.015, 0.0), rot=(math.pi * 0.5, 0, 0), segs=10, mat=mat_primary))
    for i in range(n):
        t = i / (n - 1)
        x = (t - 0.5) * 1.80
        z = -0.20 * math.sin(t * math.pi)
        objs.append(bc.create_cylinder(f"BulbSocket_{i}", 0.010, 0.024, (x, 0.025, z - 0.014), segs=10, mat=mat_primary))
        objs.append(bc.create_uv_sphere(f"BulbFilament_{i}", 0.012, (x, 0.025, z - 0.038), scale=(0.8, 0.8, 1.3), segs=10, rings=8, mat=mat_emissive))
        objs.append(bc.create_uv_sphere(f"BulbGlass_{i}", 0.021, (x, 0.025, z - 0.039), scale=(0.9, 0.9, 1.25), segs=12, rings=10, mat=mat_glass))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "string_fairy_lights.glb"), "wall", True)


def build_wall_poster_frame():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=512)
    mat_matboard = bc.make_pbr_material("MAT_MATBOARD", "snow_clean_1k", tint=(1.02, 0.98, 0.90), metallic=0.0, normal_strength=0.08, tex_size=512)
    mat_sky = bc.make_pbr_material("MAT_SKY", "snow_clean_1k", tint=(0.58, 0.78, 0.98), metallic=0.0, normal_strength=0.08, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "snow_clean_1k", tint=(0.24, 0.48, 0.36), metallic=0.0, normal_strength=0.12, tex_size=512)
    mat_sun = bc.make_pbr_material("MAT_SUN", "amber_emissive_1k", tint=(1.3, 0.82, 0.32), metallic=0.0, normal_strength=0.1, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.92, 0.96, 1.0, 1.0), alpha=0.18)
    objs = []
    objs.append(bc.create_box("Poster_Back", (0.56, 0.02, 0.74), (0, 0.01, 0), bevel=0.004, mat=mat_primary))
    objs.append(bc.create_box("Poster_Matboard", (0.48, 0.008, 0.66), (0, 0.020, 0), bevel=0.002, mat=mat_matboard))
    # Clean alpine silhouette national-park poster inside matboard
    objs.append(bc.create_box("Poster_Sky", (0.38, 0.006, 0.54), (0, 0.024, 0), bevel=0.001, mat=mat_sky))
    objs.append(bc.create_cylinder("Poster_Sun", 0.072, 0.005, (0.06, 0.027, 0.14), rot=(math.pi * 0.5, 0, 0), segs=18, mat=mat_sun))
    peak = bc.create_cone("Poster_Mtn1", 0.16, 0.001, 0.22, (-0.05, 0.027, -0.04), rot=(0, 0, 0), segs=4, mat=mat_accent)
    peak.scale = (1.0, 0.04, 1.0)
    objs.append(peak)
    peak2 = bc.create_cone("Poster_Mtn2", 0.13, 0.001, 0.16, (0.08, 0.028, -0.07), rot=(0, 0, 0), segs=4, mat=mat_accent)
    peak2.scale = (1.0, 0.04, 1.0)
    objs.append(peak2)
    objs.append(bc.create_box("Poster_Fore", (0.38, 0.007, 0.15), (0, 0.029, -0.195), bevel=0.002, mat=mat_accent))
    objs.append(bc.create_box("Poster_Glass", (0.48, 0.004, 0.66), (0, 0.034, 0), bevel=0.001, mat=mat_glass))
    for sx in (-0.26, 0.26):
        objs.append(bc.create_box(f"FrameV_{sx:.2f}", (0.04, 0.042, 0.74), (sx, 0.021, 0), bevel=0.006, mat=mat_primary))
    for sz in (-0.35, 0.35):
        objs.append(bc.create_box(f"FrameH_{sz:.2f}", (0.56, 0.042, 0.04), (0, 0.021, sz), bevel=0.006, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "wall_poster_frame.glb"), "wall", True)


def build_wall_spice_rack():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_light_1k", metallic=0.0, normal_strength=0.85, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.86, 0.94, 0.92, 1.0), alpha=0.40)
    mat_brass = bc.make_pbr_material("MAT_BRASS", "amber_emissive_1k", tint=(1.0, 0.75, 0.32), metallic=0.78, normal_strength=0.4, tex_size=512)
    spice_mats = [
        bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", tint=(1.35, 0.35, 0.22), metallic=0.0, normal_strength=0.5, tex_size=512),
        bc.make_pbr_material("MAT_TURMERIC", "cozy_amber_1k", tint=(1.38, 0.95, 0.24), metallic=0.0, normal_strength=0.5, tex_size=512),
        bc.make_pbr_material("MAT_HERB", "pine_needles_1k", tint=(0.75, 1.15, 0.52), metallic=0.0, normal_strength=0.5, tex_size=512),
        bc.make_pbr_material("MAT_PEPPER", "pine_bark_1k", tint=(0.55, 0.48, 0.42), metallic=0.0, normal_strength=0.5, tex_size=512),
    ]
    objs = []
    objs.append(bc.create_box("Spice_Back", (0.58, 0.022, 0.22), (0, 0.011, 0.08), bevel=0.005, mat=mat_primary))
    objs.append(bc.create_box("Spice_Shelf", (0.58, 0.14, 0.028), (0, 0.07, -0.02), bevel=0.006, mat=mat_primary))
    for sx in (-0.275, 0.275):
        objs.append(bc.create_box(f"Spice_Side_{sx:.2f}", (0.025, 0.13, 0.11), (sx, 0.07, 0.035), bevel=0.005, mat=mat_primary))
    objs.append(bc.create_cylinder("Spice_BrassRail", 0.007, 0.55, (0, 0.135, 0.045), rot=(0, math.pi * 0.5, 0), segs=10, mat=mat_brass))
    for i, jx in enumerate((-0.18, -0.06, 0.06, 0.18)):
        objs.append(bc.create_cylinder(f"SpiceJar_{i}", 0.032, 0.095, (jx, 0.075, 0.042), segs=14, bevel=0.004, mat=mat_glass))
        objs.append(bc.create_cylinder(f"SpiceFill_{i}", 0.026, 0.065, (jx, 0.075, 0.032), segs=12, mat=spice_mats[i]))
        objs.append(bc.create_cylinder(f"SpiceLid_{i}", 0.030, 0.020, (jx, 0.075, 0.098), segs=14, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "wall_spice_rack.glb"), "wall", True)


def build_wall_sconce_lamp():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", tint=(1.12, 0.86, 0.48), metallic=0.82, normal_strength=0.5, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(1.0, 0.94, 0.80, 1.0), alpha=0.40)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.74, 0.30, 1.0), strength=5.5)
    objs = []
    # Turned wall escutcheon plate + curved swan-neck arm + flared tulip glass shade
    objs.append(bc.create_cylinder("Sconce_Plate", 0.075, 0.022, (0, 0.011, 0), rot=(math.pi * 0.5, 0, 0), segs=22, bevel=0.005, mat=mat_primary))
    objs.append(bc.create_tube_path("Sconce_SwanArm", [
        (0.0, 0.015, 0.0, 0.013),
        (0.0, 0.075, -0.015, 0.011),
        (0.0, 0.135, 0.015, 0.011),
        (0.0, 0.155, 0.055, 0.012),
    ], segs=10, mat=mat_primary))
    objs.append(bc.create_cylinder("Sconce_Socket", 0.026, 0.032, (0, 0.155, 0.068), segs=16, mat=mat_primary))
    shade_prof = [
        (0.028, 0.075), (0.045, 0.088), (0.082, 0.145),
        (0.098, 0.185), (0.094, 0.188), (0.078, 0.145), (0.028, 0.080),
    ]
    objs.append(bc.create_lathe_profile("Sconce_TulipShade", shade_prof, loc=(0, 0.155, 0.0), segs=22, mat=mat_glass))
    objs.append(bc.create_uv_sphere("Sconce_Bulb", 0.028, (0, 0.155, 0.118), mat=mat_emissive))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "wall_sconce_lamp.glb"), "wall", True)


def build_radio_vintage():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "wood_light_1k", metallic=0.0, normal_strength=0.7, tex_size=512)
    mat_cloth = bc.make_pbr_material("MAT_CLOTH", "olive_knit_2k", tint=(0.55, 0.52, 0.45), metallic=0.0, normal_strength=0.8, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.74, 0.28, 1.0), strength=3.6)
    mat_steel = bc.make_pbr_material("MAT_STEEL", "steel_dark_1k", tint=(1.45, 1.48, 1.52), metallic=0.80, normal_strength=0.4, tex_size=512)
    objs = []
    # Main rounded walnut radio cabinet + corner feet
    for sx in (-0.13, 0.13):
        for sy in (-0.065, 0.065):
            objs.append(bc.create_cylinder(f"RadioFoot_{sx}_{sy}", 0.016, 0.016, (sx, sy, 0.008), segs=10, mat=mat_steel))
    objs.append(bc.create_box("Radio_Cabinet", (0.34, 0.18, 0.21), (0, 0, 0.115), bevel=0.022, mat=mat_primary))
    # Left slatted wooden speaker grille over woven acoustic cloth
    objs.append(bc.create_box("Radio_ClothBack", (0.145, 0.014, 0.135), (-0.065, 0.088, 0.12), bevel=0.002, mat=mat_cloth))
    for lz in (-0.045, -0.015, 0.015, 0.045):
        objs.append(bc.create_box(f"Radio_Louver_{lz:.3f}", (0.15, 0.012, 0.012), (-0.065, 0.095, 0.12 + lz), bevel=0.003, mat=mat_accent))
    # Glowing amber tuning dial + bezel + twin rotary knobs
    objs.append(bc.create_box("Radio_DialBezel", (0.125, 0.014, 0.068), (0.085, 0.091, 0.145), bevel=0.004, mat=mat_steel))
    objs.append(bc.create_box("Radio_DialFace", (0.108, 0.010, 0.050), (0.085, 0.095, 0.145), bevel=0.002, mat=mat_emissive))
    objs.append(bc.create_box("Radio_Needle", (0.004, 0.008, 0.048), (0.070, 0.100, 0.145), bevel=0.001, mat=mat_steel))
    for kx in (0.055, 0.115):
        objs.append(bc.create_cylinder(f"Radio_Knob_{kx:.3f}", 0.019, 0.024, (kx, 0.098, 0.068), rot=(math.pi * 0.5, 0, 0), segs=14, bevel=0.003, mat=mat_steel))
    # Top carrying handle & angled telescoping antenna
    objs.append(bc.create_tube_path("Radio_Handle", [
        (-0.08, 0.0, 0.218, 0.008),
        (-0.08, 0.0, 0.252, 0.008),
        (0.08, 0.0, 0.252, 0.008),
        (0.08, 0.0, 0.218, 0.008),
    ], segs=8, mat=mat_steel))
    ant = bc.create_cylinder("Radio_Antenna", 0.0045, 0.28, (-0.12, -0.05, 0.35), rot=(0, math.radians(-12), 0), segs=8, mat=mat_steel)
    objs.append(ant)
    return bc.export_glb(objs, os.path.join(OUT_DIR, "radio_vintage.glb"), "tabletop", True)


def build_table_lamp():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_light_1k", metallic=0.0, normal_strength=0.75, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "snow_clean_1k", tint=(1.04, 0.96, 0.80), metallic=0.0, normal_strength=0.08, tex_size=512)
    mat_brass = bc.make_pbr_material("MAT_BRASS", "amber_emissive_1k", tint=(1.0, 0.76, 0.30), metallic=0.82, normal_strength=0.35, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.78, 0.36, 1.0), strength=4.5)
    objs = []
    # Turned lathe wood urn base grounded at z=0
    base_prof = [
        (0.0, 0.0), (0.085, 0.0), (0.085, 0.018), (0.062, 0.032),
        (0.048, 0.065), (0.056, 0.105), (0.030, 0.145), (0.022, 0.185), (0.0, 0.185),
    ]
    objs.append(bc.create_lathe_profile("Lamp_TurnedBase", base_prof, segs=24, mat=mat_primary))
    objs.append(bc.create_cylinder("Lamp_BrassNeck", 0.020, 0.035, (0, 0, 0.200), segs=16, mat=mat_brass))
    # Smooth open-bottom linen/parchment drum shade + brass trim rings
    shade_prof = [
        (0.145, 0.200), (0.088, 0.365), (0.084, 0.365), (0.141, 0.200),
    ]
    objs.append(bc.create_lathe_profile("Lamp_Shade", shade_prof, segs=28, mat=mat_accent))
    objs.append(bc.create_torus_ring("Lamp_ShadeRingBot", 0.143, 0.004, loc=(0, 0, 0.200), segs=28, mat=mat_brass))
    objs.append(bc.create_torus_ring("Lamp_ShadeRingTop", 0.086, 0.004, loc=(0, 0, 0.365), segs=28, mat=mat_brass))
    objs.append(bc.create_uv_sphere("Lamp_Bulb", 0.035, (0, 0, 0.255), mat=mat_emissive))
    objs.append(bc.create_cylinder("Lamp_PullChain", 0.0025, 0.065, (0.038, 0.02, 0.175), segs=6, mat=mat_brass))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "table_lamp.glb"), "tabletop", True)


def build_potted_plant_small():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "snow_clean_1k", tint=(0.86, 0.42, 0.24), metallic=0.0, normal_strength=0.10, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "snow_clean_1k", tint=(0.32, 0.78, 0.28), metallic=0.0, normal_strength=0.15, tex_size=512)
    mat_soil = bc.make_pbr_material("MAT_SOIL", "pine_bark_1k", metallic=0.0, normal_strength=0.75, tex_size=512)
    objs = []
    # Smooth turned terracotta pot + saucer tray grounded at z=0
    pot_prof = [
        (0.0, 0.0), (0.072, 0.0), (0.080, 0.016), (0.060, 0.016),
        (0.074, 0.112), (0.088, 0.114), (0.090, 0.138), (0.078, 0.138),
        (0.075, 0.118), (0.0, 0.118),
    ]
    objs.append(bc.create_lathe_profile("Terracotta_Pot", pot_prof, segs=24, mat=mat_primary))
    objs.append(bc.create_cylinder("Pot_Soil", 0.076, 0.012, (0, 0, 0.120), segs=18, mat=mat_soil))
    # Crisp layered green plant leaves
    objs.extend(_make_rosette_plant("PottedFern", 0.0, 0.0, 0.124, scale=1.45, mat_leaf=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "potted_plant_small.glb"), "tabletop", True)


def build_coffee_mug():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "snow_clean_1k", tint=(0.94, 0.46, 0.26), metallic=0.0, normal_strength=0.06, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "snow_clean_1k", tint=(0.24, 0.14, 0.08), metallic=0.0, normal_strength=0.05, tex_size=512)
    mat_foam = bc.make_pbr_material("MAT_FOAM", "snow_clean_1k", tint=(0.98, 0.88, 0.72), metallic=0.0, normal_strength=0.05, tex_size=512)
    objs = []
    # True hollow glazed ceramic mug with rounded lip & recessed coffee
    mug_prof = [
        (0.0, 0.0), (0.044, 0.0), (0.048, 0.008), (0.049, 0.100),
        (0.050, 0.106), (0.045, 0.108), (0.042, 0.103), (0.041, 0.014), (0.0, 0.014),
    ]
    objs.append(bc.create_lathe_profile("Mug_HollowCeramic", mug_prof, segs=26, mat=mat_primary))
    objs.append(bc.create_cylinder("Mug_CoffeeLiquid", 0.041, 0.008, (0, 0, 0.088), segs=22, mat=mat_accent))
    objs.append(bc.create_cylinder("Mug_LatteCrema", 0.022, 0.003, (0, 0, 0.092), segs=16, mat=mat_foam))
    objs.append(bc.create_tube_path("Mug_Handle", [
        (0.044, 0.0, 0.084, 0.0072),
        (0.064, 0.0, 0.085, 0.0072),
        (0.078, 0.0, 0.076, 0.0072),
        (0.084, 0.0, 0.060, 0.0072),
        (0.083, 0.0, 0.042, 0.0072),
        (0.074, 0.0, 0.029, 0.0072),
        (0.060, 0.0, 0.024, 0.0072),
        (0.044, 0.0, 0.024, 0.0072),
    ], segs=16, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "coffee_mug.glb"), "tabletop", True)


def build_candle_jar():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "snow_clean_1k", tint=(0.98, 0.92, 0.80), metallic=0.0, normal_strength=0.06, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.94, 0.92, 0.86, 1.0), alpha=0.34)
    mat_brass = bc.make_pbr_material("MAT_BRASS", "amber_emissive_1k", tint=(0.95, 0.72, 0.28), metallic=0.78, normal_strength=0.3, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.66, 0.18, 1.0), strength=5.8)
    objs = []
    # True hollow apothecary glass jar + brass collar rim + smooth beeswax + charred wick + flame
    jar_prof = [
        (0.0, 0.0), (0.046, 0.0), (0.049, 0.010), (0.049, 0.112),
        (0.046, 0.116), (0.044, 0.112), (0.043, 0.012), (0.0, 0.012),
    ]
    objs.append(bc.create_lathe_profile("Jar_HollowGlass", jar_prof, segs=24, mat=mat_glass))
    objs.append(bc.create_torus_ring("Jar_BrassRim", 0.047, 0.004, loc=(0, 0, 0.114), segs=24, mat=mat_brass))
    objs.append(bc.create_cylinder("Jar_SmoothWax", 0.041, 0.072, (0, 0, 0.048), segs=20, mat=mat_primary))
    objs.append(bc.create_cylinder("Jar_Wick", 0.0022, 0.016, (0, 0, 0.088), segs=6, mat=mat_brass))
    objs.append(bc.create_uv_sphere("Jar_Flame", 0.011, (0, 0, 0.102), scale=(0.8, 0.8, 1.6), mat=mat_emissive))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "candle_jar.glb"), "tabletop", True)


def build_stack_of_books():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "tactical_gear_1k", tint=(0.55, 0.78, 0.68), metallic=0.0, normal_strength=0.45, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "tactical_gear_1k", tint=(1.28, 0.56, 0.42), metallic=0.0, normal_strength=0.45, tex_size=512)
    mat_pages = bc.make_pbr_material("MAT_PAGES", "train_wall_2k", tint=(1.38, 1.34, 1.24), metallic=0.0, normal_strength=0.2, tex_size=512)
    mat_gold = bc.make_pbr_material("MAT_GOLD", "amber_emissive_1k", tint=(1.1, 0.85, 0.32), metallic=0.8, normal_strength=0.3, tex_size=512)
    objs = []
    books = [
        (0.24, 0.18, 0.045, 0.0, mat_primary),
        (0.22, 0.16, 0.040, 12.0, mat_accent),
        (0.19, 0.14, 0.036, -8.0, mat_primary),
    ]
    z = 0.0
    for idx, (w, d, h, rot_deg, mat) in enumerate(books):
        cov = bc.create_box(f"BookCover_{idx}", (w, d, h), (0, 0, z + h * 0.5), bevel=0.006, mat=mat)
        cov.rotation_euler = (0, 0, math.radians(rot_deg))
        objs.append(cov)
        pg = bc.create_box(f"BookPages_{idx}", (w - 0.015, d - 0.015, h - 0.012), (0.008, 0, z + h * 0.5), bevel=0.002, mat=mat_pages)
        pg.rotation_euler = (0, 0, math.radians(rot_deg))
        objs.append(pg)
        # Gold spine band
        band = bc.create_box(f"BookBand_{idx}", (0.012, d * 0.45, h + 0.002), (-w * 0.495, 0, z + h * 0.5), bevel=0.002, mat=mat_gold)
        band.rotation_euler = (0, 0, math.radians(rot_deg))
        objs.append(band)
        z += h
    return bc.export_glb(objs, os.path.join(OUT_DIR, "stack_of_books.glb"), "tabletop", True, surface_z=z)


def main():
    meta = {}
    meta["armchair_plush"] = build_armchair_plush()
    meta["sofa_cozy"] = build_sofa_cozy()
    meta["bunk_bed_double"] = build_bunk_bed_double()
    meta["bookshelf_tall"] = build_bookshelf_tall()
    meta["wood_stove_heater"] = build_wood_stove_heater()
    meta["hydroponic_grow_rack"] = build_hydroponic_grow_rack()
    meta["storage_trunk"] = build_storage_trunk()
    meta["rug_round_knit"] = build_rug_round_knit()

    meta["curtain_window"] = build_curtain_window()
    meta["string_fairy_lights"] = build_string_fairy_lights()
    meta["wall_poster_frame"] = build_wall_poster_frame()
    meta["wall_spice_rack"] = build_wall_spice_rack()
    meta["wall_sconce_lamp"] = build_wall_sconce_lamp()

    meta["radio_vintage"] = build_radio_vintage()
    meta["table_lamp"] = build_table_lamp()
    meta["potted_plant_small"] = build_potted_plant_small()
    meta["coffee_mug"] = build_coffee_mug()
    meta["candle_jar"] = build_candle_jar()
    meta["stack_of_books"] = build_stack_of_books()

    with open(os.path.join(OUT_DIR, "_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)


if __name__ == "__main__":
    main()
