#!/usr/bin/env python3
"""
Builds all 19 Scavengable & Customizable Decor Catalog models in /assets/models/furniture/decor/:
  Floor: armchair_plush, sofa_cozy, bunk_bed_double, bookshelf_tall,
         wood_stove_heater, hydroponic_grow_rack, storage_trunk, rug_round_knit
  Wall/Ceiling: curtain_window (Open & Closed animations), string_fairy_lights,
                wall_poster_frame, wall_spice_rack, wall_sconce_lamp
  Tabletop: radio_vintage, table_lamp, potted_plant_small, coffee_mug,
            candle_jar, stack_of_books
"""
import os
import sys
import math
import json
import bpy

sys.path.insert(0, os.path.abspath("scripts"))
import blender_common as bc

OUT_DIR = os.path.abspath("assets/models/furniture/decor")
os.makedirs(OUT_DIR, exist_ok=True)


def build_armchair_plush():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_trim = bc.make_pbr_material("MAT_TRIM", "cozy_amber_1k", metallic=0.0, normal_strength=0.8, tex_size=512)
    objs = []
    for sx in (-0.34, 0.34):
        for sy in (-0.32, 0.32):
            objs.append(bc.create_cylinder(f"Leg_{sx}_{sy}", 0.032, 0.16, (sx, sy, 0.08), segs=12, mat=mat_primary))
    objs.append(bc.create_box("Armchair_Base", (0.78, 0.74, 0.16), (0, 0, 0.22), bevel=0.03, mat=mat_accent))
    objs.append(bc.create_box("Armchair_Seat", (0.58, 0.62, 0.14), (0, 0.04, 0.36), bevel=0.045, mat=mat_trim))
    objs.append(bc.create_box("Armchair_Back", (0.76, 0.18, 0.58), (0, -0.29, 0.56), bevel=0.05, mat=mat_accent))
    for sx in (-0.34, 0.34):
        objs.append(bc.create_box(f"Armchair_Arm_{sx}", (0.14, 0.72, 0.34), (sx, 0.0, 0.44), bevel=0.045, mat=mat_accent))
    pillow = bc.create_box("Armchair_Pillow", (0.34, 0.10, 0.28), (-0.08, -0.14, 0.52), bevel=0.035, mat=mat_trim)
    pillow.rotation_euler = (math.radians(-18), 0, math.radians(14))
    objs.append(pillow)
    return bc.export_glb(objs, os.path.join(OUT_DIR, "armchair_plush.glb"), "floor", True)


def build_sofa_cozy():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_trim = bc.make_pbr_material("MAT_TRIM", "cozy_amber_1k", metallic=0.0, normal_strength=0.8, tex_size=512)
    objs = []
    for sx in (-0.72, 0.72):
        for sy in (-0.34, 0.34):
            objs.append(bc.create_cylinder(f"SofaLeg_{sx}_{sy}", 0.032, 0.16, (sx, sy, 0.08), segs=12, mat=mat_primary))
    objs.append(bc.create_box("Sofa_Base", (1.58, 0.78, 0.16), (0, 0, 0.22), bevel=0.03, mat=mat_accent))
    for cx in (-0.34, 0.34):
        objs.append(bc.create_box(f"Sofa_Seat_{cx:.2f}", (0.66, 0.64, 0.14), (cx, 0.05, 0.36), bevel=0.045, mat=mat_trim))
        objs.append(bc.create_box(f"Sofa_BackCush_{cx:.2f}", (0.64, 0.16, 0.42), (cx, -0.22, 0.60), bevel=0.04, mat=mat_trim))
    objs.append(bc.create_box("Sofa_Back", (1.56, 0.18, 0.58), (0, -0.31, 0.56), bevel=0.05, mat=mat_accent))
    for sx in (-0.72, 0.72):
        objs.append(bc.create_box(f"Sofa_Arm_{sx:.2f}", (0.16, 0.76, 0.36), (sx, 0, 0.44), bevel=0.045, mat=mat_accent))
    # Draped throw blanket on right end
    objs.append(bc.create_box("Sofa_Blanket", (0.36, 0.52, 0.05), (0.48, 0.12, 0.45), bevel=0.02, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "sofa_cozy.glb"), "floor", True)


def build_bunk_bed_double():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.85, tex_size=1024)
    mat_sheet = bc.make_pbr_material("MAT_SHEET", "cozy_plaid_1k", tint=(1.35, 1.32, 1.24), metallic=0.0, normal_strength=0.5, tex_size=512)
    objs = []
    # 4 corner posts 1.72m tall
    for sx in (-0.45, 0.45):
        for sy in (-0.96, 0.96):
            objs.append(bc.create_box(f"BunkPost_{sx}_{sy}", (0.07, 0.07, 1.72), (sx, sy, 0.86), bevel=0.012, mat=mat_primary))
    for bz in (0.28, 1.18):
        objs.append(bc.create_box(f"BunkFrame_{bz:.2f}", (0.94, 1.94, 0.10), (0, 0, bz), bevel=0.01, mat=mat_primary))
        objs.append(bc.create_box(f"BunkMattress_{bz:.2f}", (0.86, 1.84, 0.16), (0, 0, bz + 0.12), bevel=0.035, mat=mat_sheet))
        objs.append(bc.create_box(f"BunkBlanket_{bz:.2f}", (0.89, 1.24, 0.05), (0, 0.28, bz + 0.20), bevel=0.02, mat=mat_accent))
        objs.append(bc.create_box(f"BunkPillow_{bz:.2f}", (0.54, 0.32, 0.11), (0, -0.70, bz + 0.23), bevel=0.04, mat=mat_sheet))
    # Top guard rail
    objs.append(bc.create_box("Bunk_GuardRail", (0.04, 1.50, 0.14), (0.46, -0.15, 1.50), bevel=0.008, mat=mat_primary))
    # Climbing ladder on front-right
    for lx in (0.48,):
        for sy in (0.52, 0.88):
            objs.append(bc.create_cylinder(f"LadderRail_{sy}", 0.022, 1.52, (lx, sy, 0.76), segs=10, mat=mat_primary))
        for rz in (0.30, 0.62, 0.94, 1.26):
            objs.append(bc.create_cylinder(f"LadderRung_{rz:.2f}", 0.016, 0.36, (lx, 0.70, rz), rot=(math.pi*0.5, 0, 0), segs=10, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "bunk_bed_double.glb"), "floor", True)


def build_bookshelf_tall():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "tactical_gear_1k", tint=(1.25, 0.55, 0.42), metallic=0.0, normal_strength=0.5, tex_size=512)
    mat_book2 = bc.make_pbr_material("MAT_BOOK2", "tactical_gear_1k", tint=(0.62, 0.88, 0.78), metallic=0.0, normal_strength=0.5, tex_size=512)
    objs = []
    h = 1.76
    w = 0.96
    d = 0.34
    for sx in (-w*0.5 + 0.025, w*0.5 - 0.025):
        objs.append(bc.create_box(f"Side_{sx:.2f}", (0.045, d, h), (sx, 0, h*0.5), bevel=0.008, mat=mat_primary))
    objs.append(bc.create_box("BackPanel", (w - 0.04, 0.025, h - 0.04), (0, -d*0.5 + 0.015, h*0.5), bevel=0.005, mat=mat_primary))
    shelf_zs = [0.06, 0.48, 0.90, 1.32, h - 0.025]
    for i, sz in enumerate(shelf_zs):
        objs.append(bc.create_box(f"Shelf_{i}", (w, d, 0.036), (0, 0, sz), bevel=0.008, mat=mat_primary))
    # Populate books on shelves 1..3
    for s_idx, sz in enumerate(shelf_zs[1:4]):
        bx = -0.34
        for b in range(7):
            bh = 0.24 + ((b * 7 + s_idx * 3) % 5) * 0.02
            bt = 0.045 + (b % 2) * 0.015
            bm = mat_accent if (b + s_idx) % 2 == 0 else mat_book2
            bk = bc.create_box(f"Book_{s_idx}_{b}", (bt, 0.22, bh), (bx, 0.02, sz + 0.018 + bh*0.5), bevel=0.005, mat=bm)
            if b == 6:
                bk.rotation_euler = (0, math.radians(-16), 0)
                bk.location.x += 0.03
            objs.append(bk)
            bx += bt + 0.012
    return bc.export_glb(objs, os.path.join(OUT_DIR, "bookshelf_tall.glb"), "floor", True, surface_z=h - 0.007)


def build_wood_stove_heater():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.72, normal_strength=0.95, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "wood_planks_1k", metallic=0.0, normal_strength=0.85, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.92, 0.84, 0.72, 1.0), alpha=0.45)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.44, 0.08, 1.0), strength=6.0)
    objs = []
    # Base hearth pad + legs
    objs.append(bc.create_box("Stove_HearthPad", (0.66, 0.62, 0.04), (0, 0, 0.02), bevel=0.01, mat=mat_primary))
    for sx in (-0.22, 0.22):
        for sy in (-0.18, 0.18):
            objs.append(bc.create_box(f"Stove_Leg_{sx}_{sy}", (0.06, 0.06, 0.24), (sx, sy, 0.15), bevel=0.012, mat=mat_primary))
    # Firewood logs tucked under stove
    for lx in (-0.08, 0.02, 0.11):
        objs.append(bc.create_cylinder(f"Log_{lx:.2f}", 0.045, 0.34, (lx, 0, 0.10), rot=(math.pi*0.5, 0, 0.08), segs=10, mat=mat_accent))
    # Cast-iron firebox body
    objs.append(bc.create_box("Stove_Body", (0.52, 0.46, 0.52), (0, 0, 0.50), bevel=0.025, mat=mat_primary))
    objs.append(bc.create_box("Stove_TopPlate", (0.58, 0.52, 0.04), (0, 0, 0.77), bevel=0.012, mat=mat_primary))
    # Front glass firebox door + glowing embers/flames
    objs.append(bc.create_box("Stove_DoorFrame", (0.34, 0.04, 0.32), (0, 0.24, 0.50), bevel=0.01, mat=mat_primary))
    objs.append(bc.create_box("Stove_DoorGlass", (0.24, 0.02, 0.22), (0, 0.245, 0.50), bevel=0.004, mat=mat_glass))
    objs.append(bc.create_box("Stove_EmberBed", (0.34, 0.24, 0.08), (0, 0.04, 0.35), bevel=0.02, mat=mat_emissive))
    objs.append(bc.create_cone("Stove_FlameCone", 0.09, 0.01, 0.18, (0, 0.04, 0.45), segs=10, mat=mat_emissive))
    # Stovepipe chimney flue rising cleanly
    objs.append(bc.create_cylinder("Stove_FlueCollar", 0.095, 0.08, (0, -0.06, 0.82), segs=18, mat=mat_primary))
    objs.append(bc.create_cylinder("Stove_FluePipe", 0.075, 1.45, (0, -0.06, 1.56), segs=18, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "wood_stove_heater.glb"), "floor", True)


def build_hydroponic_grow_rack():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", tint=(1.35, 1.38, 1.42), metallic=0.72, normal_strength=0.6, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "pine_needles_1k", tint=(0.95, 1.35, 0.75), metallic=0.0, normal_strength=0.8, tex_size=512)
    mat_pot = bc.make_pbr_material("MAT_POT", "concrete_1k", tint=(0.45, 0.48, 0.50), metallic=0.0, normal_strength=0.6, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.42, 0.78, 1.0), strength=5.0)
    objs = []
    w, d, h = 1.12, 0.48, 1.58
    for sx in (-w*0.5 + 0.025, w*0.5 - 0.025):
        for sy in (-d*0.5 + 0.025, d*0.5 - 0.025):
            objs.append(bc.create_cylinder(f"RackPost_{sx}_{sy}", 0.018, h, (sx, sy, h*0.5), segs=10, mat=mat_primary))
    for tz in (0.22, 0.88):
        objs.append(bc.create_box(f"Tray_{tz:.2f}", (w - 0.04, d - 0.04, 0.08), (0, 0, tz), bevel=0.01, mat=mat_pot))
        # Glowing pink-warm LED grow bars above each tray
        led_z = tz + 0.56
        objs.append(bc.create_box(f"LEDHood_{tz:.2f}", (w - 0.08, 0.24, 0.03), (0, 0, led_z + 0.02), bevel=0.008, mat=mat_primary))
        objs.append(bc.create_box(f"LEDBar_{tz:.2f}", (w - 0.14, 0.16, 0.018), (0, 0, led_z), bevel=0.004, mat=mat_emissive))
        # 4 potted lettuce/tomato plants per tier
        for px in (-0.36, -0.12, 0.12, 0.36):
            objs.append(bc.create_cone(f"Pot_{tz:.2f}_{px:.2f}", 0.055, 0.072, 0.09, (px, 0, tz + 0.08), segs=12, mat=mat_pot))
            for leaf_i in range(4):
                ang = leaf_i * math.pi * 0.5 + 0.3
                leaf = bc.create_uv_sphere(f"Leaf_{tz:.2f}_{px:.2f}_{leaf_i}", 0.055, (px + math.cos(ang)*0.035, math.sin(ang)*0.035, tz + 0.17), scale=(1.1, 0.7, 0.65), mat=mat_accent)
                objs.append(leaf)
            objs.append(bc.create_uv_sphere(f"Crown_{tz:.2f}_{px:.2f}", 0.048, (px, 0, tz + 0.21), scale=(0.9, 0.9, 1.1), mat=mat_accent))
    objs.append(bc.create_box("Rack_TopCap", (w, d, 0.03), (0, 0, h - 0.015), bevel=0.008, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "hydroponic_grow_rack.glb"), "floor", True)


def build_storage_trunk():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", tint=(1.15, 0.92, 0.55), metallic=0.75, normal_strength=0.7, tex_size=512)
    objs = []
    h = 0.52
    objs.append(bc.create_box("Trunk_Body", (0.94, 0.52, 0.36), (0, 0, 0.18), bevel=0.015, mat=mat_primary))
    objs.append(bc.create_box("Trunk_Lid", (0.96, 0.54, 0.14), (0, 0, 0.44), bevel=0.025, mat=mat_primary))
    for sx in (-0.34, 0.34):
        objs.append(bc.create_box(f"Trunk_Strap_{sx:.2f}", (0.045, 0.56, 0.50), (sx, 0, 0.26), bevel=0.006, mat=mat_accent))
        objs.append(bc.create_box(f"Trunk_Latch_{sx:.2f}", (0.06, 0.03, 0.08), (sx, 0.275, 0.36), bevel=0.005, mat=mat_accent))
    for sx in (-0.49, 0.49):
        objs.append(bc.create_box(f"Trunk_Handle_{sx:.2f}", (0.03, 0.14, 0.04), (sx, 0, 0.24), bevel=0.006, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "storage_trunk.glb"), "floor", True, surface_z=0.51)


def build_rug_round_knit():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "olive_knit_2k", metallic=0.0, normal_strength=1.0, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", metallic=0.0, normal_strength=0.9, tex_size=512)
    objs = []
    objs.append(bc.create_cylinder("RoundRug_Center", 0.62, 0.022, (0, 0, 0.011), segs=32, bevel=0.008, mat=mat_primary))
    objs.append(bc.create_torus_ring("RoundRug_MidRing", 0.72, 0.014, loc=(0, 0, 0.012), segs=32, ring_segs=8, mat=mat_accent))
    objs.append(bc.create_torus_ring("RoundRug_OuterRing", 0.84, 0.016, loc=(0, 0, 0.013), segs=32, ring_segs=8, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "rug_round_knit.glb"), "floor", True)


def build_curtain_window():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", tint=(1.1, 0.88, 0.52), metallic=0.75, normal_strength=0.6, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    # Wall mount: back at Y=0, protrudes into +Y
    rod = bc.create_cylinder("Curtain_Rod", 0.016, 1.66, (0, 0.05, 0.58), rot=(0, math.pi*0.5, 0), segs=12, mat=mat_primary)
    fin_l = bc.create_uv_sphere("Curtain_FinialL", 0.028, (-0.85, 0.05, 0.58), mat=mat_primary)
    fin_r = bc.create_uv_sphere("Curtain_FinialR", 0.028, (0.85, 0.05, 0.58), mat=mat_primary)
    br_l = bc.create_box("Curtain_BracketL", (0.03, 0.06, 0.04), (-0.76, 0.03, 0.58), bevel=0.005, mat=mat_primary)
    br_r = bc.create_box("Curtain_BracketR", (0.03, 0.06, 0.04), (0.76, 0.03, 0.58), bevel=0.005, mat=mat_primary)

    # Two animated curtain panels (Left & Right)
    panel_l = bc.create_box("Curtain_PanelL", (0.72, 0.04, 1.12), (-0.37, 0.06, 0.0), bevel=0.012, mat=mat_accent)
    panel_r = bc.create_box("Curtain_PanelR", (0.72, 0.04, 1.12), (0.37, 0.06, 0.0), bevel=0.012, mat=mat_accent)

    # Add Open & Closed NLA animations on the two panels
    for p in (panel_l, panel_r):
        p.animation_data_create()

    def make_curtain_clip(clip_name: str, open_state: bool):
        x_closed = 0.37
        x_open = 0.64
        sx_closed = 1.0
        sx_open = 0.36
        for sgn, p in [(-1, panel_l), (1, panel_r)]:
            act = bpy.data.actions.new(name=f"{clip_name}_{p.name}")
            p.animation_data.action = act
            if clip_name == "Open":
                p.location.x = sgn * x_closed
                p.scale.x = sx_closed
                p.keyframe_insert("location", frame=1)
                p.keyframe_insert("scale", frame=1)
                p.location.x = sgn * x_open
                p.scale.x = sx_open
                p.keyframe_insert("location", frame=20)
                p.keyframe_insert("scale", frame=20)
            else:
                p.location.x = sgn * x_open
                p.scale.x = sx_open
                p.keyframe_insert("location", frame=1)
                p.keyframe_insert("scale", frame=1)
                p.location.x = sgn * x_closed
                p.scale.x = sx_closed
                p.keyframe_insert("location", frame=20)
                p.keyframe_insert("scale", frame=20)
            track = p.animation_data.nla_tracks.new()
            track.name = clip_name
            strip = track.strips.new(clip_name, 1, act)
            strip.action_frame_end = 20
            p.animation_data.action = None
            p.location.x = sgn * x_closed
            p.scale.x = sx_closed

    make_curtain_clip("Open", True)
    make_curtain_clip("Closed", False)
    for sgn, p in [(-1, panel_l), (1, panel_r)]:
        p.location.x = sgn * 0.37
        p.scale.x = 1.0

    objs = [rod, fin_l, fin_r, br_l, br_r, panel_l, panel_r]
    return bc.export_glb(objs, os.path.join(OUT_DIR, "curtain_window.glb"), "wall", True)


def build_string_fairy_lights():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.2, normal_strength=0.5, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.78, 0.35, 1.0), strength=5.0)
    objs = []
    # Draped wire + 9 glowing bulbs across 1.8m span
    n = 9
    for i in range(n):
        t = i / (n - 1)
        x = (t - 0.5) * 1.8
        z = -0.18 * math.sin(t * math.pi)
        objs.append(bc.create_cylinder(f"BulbSocket_{i}", 0.008, 0.025, (x, 0.02, z - 0.012), segs=8, mat=mat_primary))
        objs.append(bc.create_uv_sphere(f"Bulb_{i}", 0.018, (x, 0.02, z - 0.036), scale=(0.9, 0.9, 1.25), mat=mat_emissive))
        if i < n - 1:
            t2 = (i + 1) / (n - 1)
            x2 = (t2 - 0.5) * 1.8
            z2 = -0.18 * math.sin(t2 * math.pi)
            mid_x = 0.5 * (x + x2)
            mid_z = 0.5 * (z + z2)
            dx, dz = x2 - x, z2 - z
            seg_len = math.hypot(dx, dz)
            w = bc.create_cylinder(f"Wire_{i}", 0.004, seg_len, (mid_x, 0.015, mid_z), rot=(0, math.pi*0.5 - math.atan2(dz, dx), 0), segs=6, bevel=0, mat=mat_primary)
            objs.append(w)
    return bc.export_glb(objs, os.path.join(OUT_DIR, "string_fairy_lights.glb"), "wall", True)


def build_wall_poster_frame():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "pine_needles_1k", tint=(1.05, 1.12, 1.20), metallic=0.0, normal_strength=0.4, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.88, 0.94, 0.98, 1.0), alpha=0.22)
    objs = []
    objs.append(bc.create_box("Poster_Back", (0.56, 0.02, 0.74), (0, 0.01, 0), bevel=0.004, mat=mat_primary))
    objs.append(bc.create_box("Poster_Art", (0.48, 0.01, 0.66), (0, 0.022, 0), bevel=0.002, mat=mat_accent))
    objs.append(bc.create_box("Poster_Glass", (0.48, 0.006, 0.66), (0, 0.029, 0), bevel=0.001, mat=mat_glass))
    for sx in (-0.26, 0.26):
        objs.append(bc.create_box(f"FrameV_{sx:.2f}", (0.04, 0.036, 0.74), (sx, 0.018, 0), bevel=0.006, mat=mat_primary))
    for sz in (-0.35, 0.35):
        objs.append(bc.create_box(f"FrameH_{sz:.2f}", (0.56, 0.036, 0.04), (0, 0.018, sz), bevel=0.006, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "wall_poster_frame.glb"), "wall", True)


def build_wall_spice_rack():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_light_1k", metallic=0.0, normal_strength=0.85, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", metallic=0.0, normal_strength=0.6, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.86, 0.94, 0.92, 1.0), alpha=0.45)
    objs = []
    objs.append(bc.create_box("Spice_Back", (0.58, 0.02, 0.22), (0, 0.01, 0.08), bevel=0.005, mat=mat_primary))
    objs.append(bc.create_box("Spice_Shelf", (0.58, 0.14, 0.028), (0, 0.07, -0.02), bevel=0.006, mat=mat_primary))
    objs.append(bc.create_box("Spice_Rail", (0.56, 0.015, 0.025), (0, 0.135, 0.03), bevel=0.004, mat=mat_primary))
    for jx in (-0.18, -0.06, 0.06, 0.18):
        objs.append(bc.create_cylinder(f"SpiceJar_{jx:.2f}", 0.032, 0.095, (jx, 0.075, 0.042), segs=12, mat=mat_glass))
        objs.append(bc.create_cylinder(f"SpiceFill_{jx:.2f}", 0.026, 0.065, (jx, 0.075, 0.032), segs=10, mat=mat_accent))
        objs.append(bc.create_cylinder(f"SpiceLid_{jx:.2f}", 0.030, 0.018, (jx, 0.075, 0.098), segs=12, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "wall_spice_rack.glb"), "wall", True)


def build_wall_sconce_lamp():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", tint=(1.1, 0.86, 0.50), metallic=0.78, normal_strength=0.6, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.96, 0.92, 0.82, 1.0), alpha=0.45)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.74, 0.30, 1.0), strength=5.0)
    objs = []
    objs.append(bc.create_cylinder("Sconce_Plate", 0.075, 0.025, (0, 0.0125, 0), rot=(math.pi*0.5, 0, 0), segs=18, mat=mat_primary))
    objs.append(bc.create_cylinder("Sconce_Arm", 0.014, 0.14, (0, 0.08, 0.02), rot=(math.pi*0.42, 0, 0), segs=10, mat=mat_primary))
    objs.append(bc.create_cone("Sconce_Shade", 0.095, 0.045, 0.12, (0, 0.14, 0.08), segs=18, mat=mat_glass))
    objs.append(bc.create_uv_sphere("Sconce_Bulb", 0.028, (0, 0.14, 0.06), mat=mat_emissive))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "wall_sconce_lamp.glb"), "wall", True)


def build_radio_vintage():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", metallic=0.0, normal_strength=0.8, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.72, 0.25, 1.0), strength=3.2)
    mat_steel = bc.make_pbr_material("MAT_STEEL", "steel_dark_1k", metallic=0.75, normal_strength=0.5, tex_size=512)
    objs = []
    objs.append(bc.create_box("Radio_Cabinet", (0.34, 0.18, 0.22), (0, 0, 0.11), bevel=0.018, mat=mat_primary))
    objs.append(bc.create_box("Radio_Speaker", (0.16, 0.02, 0.14), (-0.06, 0.09, 0.12), bevel=0.005, mat=mat_accent))
    objs.append(bc.create_box("Radio_Dial", (0.11, 0.015, 0.06), (0.09, 0.092, 0.14), bevel=0.004, mat=mat_emissive))
    for kx in (0.06, 0.12):
        objs.append(bc.create_cylinder(f"Radio_Knob_{kx:.2f}", 0.018, 0.024, (kx, 0.098, 0.065), rot=(math.pi*0.5, 0, 0), segs=12, mat=mat_steel))
    ant = bc.create_cylinder("Radio_Antenna", 0.005, 0.26, (-0.12, -0.05, 0.34), rot=(0, math.radians(-12), 0), segs=8, mat=mat_steel)
    objs.append(ant)
    return bc.export_glb(objs, os.path.join(OUT_DIR, "radio_vintage.glb"), "tabletop", True)


def build_table_lamp():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_light_1k", metallic=0.0, normal_strength=0.8, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", tint=(1.35, 1.25, 1.05), metallic=0.0, normal_strength=0.7, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.78, 0.36, 1.0), strength=4.2)
    objs = []
    objs.append(bc.create_cylinder("Lamp_Foot", 0.085, 0.03, (0, 0, 0.015), segs=18, bevel=0.006, mat=mat_primary))
    objs.append(bc.create_cylinder("Lamp_Stem", 0.032, 0.16, (0, 0, 0.11), segs=14, mat=mat_primary))
    objs.append(bc.create_cone("Lamp_Shade", 0.145, 0.085, 0.17, (0, 0, 0.28), segs=22, mat=mat_accent))
    objs.append(bc.create_uv_sphere("Lamp_Bulb", 0.038, (0, 0, 0.24), mat=mat_emissive))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "table_lamp.glb"), "tabletop", True)


def build_potted_plant_small():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "concrete_1k", tint=(1.38, 0.68, 0.42), metallic=0.0, normal_strength=0.45, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "pine_needles_1k", tint=(0.95, 1.32, 0.72), metallic=0.0, normal_strength=0.8, tex_size=512)
    mat_soil = bc.make_pbr_material("MAT_SOIL", "pine_bark_1k", metallic=0.0, normal_strength=0.8, tex_size=512)
    objs = []
    objs.append(bc.create_cone("Pot_Body", 0.062, 0.088, 0.13, (0, 0, 0.065), segs=18, mat=mat_primary))
    objs.append(bc.create_cylinder("Pot_Rim", 0.092, 0.025, (0, 0, 0.13), segs=18, bevel=0.005, mat=mat_primary))
    objs.append(bc.create_cylinder("Pot_Soil", 0.082, 0.015, (0, 0, 0.125), segs=16, mat=mat_soil))
    for i in range(6):
        ang = i * math.pi / 3.0
        leaf = bc.create_uv_sphere(f"PlantLeaf_{i}", 0.055, (math.cos(ang)*0.055, math.sin(ang)*0.055, 0.19), scale=(1.2, 0.55, 0.75), mat=mat_accent)
        leaf.rotation_euler = (0, math.radians(-20), ang)
        objs.append(leaf)
    objs.append(bc.create_uv_sphere("PlantCenter", 0.052, (0, 0, 0.22), scale=(0.8, 0.8, 1.2), mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "potted_plant_small.glb"), "tabletop", True)


def build_coffee_mug():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "concrete_1k", tint=(1.42, 0.72, 0.48), metallic=0.0, normal_strength=0.12, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "wood_planks_1k", tint=(0.35, 0.24, 0.18), metallic=0.0, normal_strength=0.15, tex_size=512)
    objs = []
    objs.append(bc.create_cylinder("Mug_Body", 0.048, 0.105, (0, 0, 0.0525), segs=20, bevel=0.006, mat=mat_primary))
    objs.append(bc.create_cylinder("Mug_Coffee", 0.042, 0.01, (0, 0, 0.095), segs=18, mat=mat_accent))
    objs.append(bc.create_torus_ring("Mug_Handle", 0.032, 0.008, loc=(0.052, 0, 0.055), rot=(math.pi*0.5, 0, 0), segs=16, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "coffee_mug.glb"), "tabletop", True)


def build_candle_jar():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "concrete_1k", tint=(1.42, 1.35, 1.22), metallic=0.0, normal_strength=0.3, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.92, 0.90, 0.84, 1.0), alpha=0.38)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.65, 0.18, 1.0), strength=5.5)
    objs = []
    objs.append(bc.create_cylinder("Jar_Glass", 0.048, 0.115, (0, 0, 0.0575), segs=18, bevel=0.005, mat=mat_glass))
    objs.append(bc.create_cylinder("Jar_Wax", 0.042, 0.075, (0, 0, 0.042), segs=16, mat=mat_primary))
    objs.append(bc.create_uv_sphere("Jar_Flame", 0.012, (0, 0, 0.098), scale=(0.8, 0.8, 1.6), mat=mat_emissive))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "candle_jar.glb"), "tabletop", True)


def build_stack_of_books():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "tactical_gear_1k", tint=(0.55, 0.78, 0.68), metallic=0.0, normal_strength=0.45, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "tactical_gear_1k", tint=(1.28, 0.56, 0.42), metallic=0.0, normal_strength=0.45, tex_size=512)
    mat_pages = bc.make_pbr_material("MAT_PAGES", "concrete_1k", tint=(1.48, 1.44, 1.32), metallic=0.0, normal_strength=0.2, tex_size=512)
    objs = []
    books = [
        (0.24, 0.18, 0.045, 0.0, mat_primary),
        (0.22, 0.16, 0.040, 12.0, mat_accent),
        (0.19, 0.14, 0.036, -8.0, mat_primary),
    ]
    z = 0.0
    for idx, (w, d, h, rot_deg, mat) in enumerate(books):
        cov = bc.create_box(f"BookCover_{idx}", (w, d, h), (0, 0, z + h*0.5), bevel=0.006, mat=mat)
        cov.rotation_euler = (0, 0, math.radians(rot_deg))
        objs.append(cov)
        pg = bc.create_box(f"BookPages_{idx}", (w - 0.015, d - 0.015, h - 0.012), (0.008, 0, z + h*0.5), bevel=0.002, mat=mat_pages)
        pg.rotation_euler = (0, 0, math.radians(rot_deg))
        objs.append(pg)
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
