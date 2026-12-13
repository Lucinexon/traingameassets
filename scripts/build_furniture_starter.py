#!/usr/bin/env python3
"""
Builds all 13 Starter Car Kit models in /assets/models/furniture/starter/:
  kitchen_counter_sink, propane_stove_pot, pantry_shelf_stocked, bed_single_starter,
  living_low_table, rug_starter, bench_living_cushion, stool_wooden, lantern_hanging,
  kettle, soup_bowl_spoon, fire_extinguisher, water_barrel_blue
"""
import os
import sys
import math
import json
import bpy

sys.path.insert(0, os.path.abspath("scripts"))
import blender_common as bc

OUT_DIR = os.path.abspath("assets/models/furniture/starter")
os.makedirs(OUT_DIR, exist_ok=True)


def build_kitchen_counter_sink():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", tint=(1.35, 1.38, 1.42), metallic=0.65, normal_strength=0.6, tex_size=1024)
    mat_trim = bc.make_pbr_material("MAT_TRIM", "wood_light_1k", metallic=0.0, normal_strength=0.8, tex_size=1024)
    objs = []
    # Base cabinet (1.30m wide x 0.62m deep x 0.86m tall)
    objs.append(bc.create_box("Cabinet_Body", (1.26, 0.58, 0.80), (0, 0, 0.42), bevel=0.012, mat=mat_primary))
    # Plinth base
    objs.append(bc.create_box("Cabinet_Plinth", (1.22, 0.52, 0.08), (0, -0.02, 0.04), bevel=0.008, mat=mat_primary))
    # Drawers & cupboard doors on front (+Y)
    for sx in (-0.32, 0.32):
        objs.append(bc.create_box(f"Drawer_{sx:.2f}", (0.56, 0.03, 0.16), (sx, 0.295, 0.72), bevel=0.008, mat=mat_trim))
        objs.append(bc.create_box(f"Door_{sx:.2f}", (0.56, 0.03, 0.48), (sx, 0.295, 0.36), bevel=0.008, mat=mat_trim))
        objs.append(bc.create_cylinder(f"HandleD_{sx:.2f}", 0.010, 0.12, (sx, 0.32, 0.72), rot=(0, math.pi*0.5, 0), segs=10, mat=mat_accent))
        objs.append(bc.create_cylinder(f"HandleC_{sx:.2f}", 0.010, 0.14, (sx + (-0.18 if sx>0 else 0.18), 0.32, 0.46), segs=10, mat=mat_accent))
    # Countertop with open recessed sink bay on right (+X)
    counter_z = 0.86
    # Left solid countertop slab
    objs.append(bc.create_box("Counter_Left", (0.64, 0.64, 0.045), (-0.33, 0, counter_z), bevel=0.01, mat=mat_trim))
    # Frame strips around sink basin on right
    objs.append(bc.create_box("Counter_SinkF", (0.64, 0.10, 0.045), (0.31, 0.27, counter_z), bevel=0.008, mat=mat_trim))
    objs.append(bc.create_box("Counter_SinkB", (0.64, 0.14, 0.045), (0.31, -0.25, counter_z), bevel=0.008, mat=mat_trim))
    objs.append(bc.create_box("Counter_SinkR", (0.10, 0.42, 0.045), (0.58, 0.02, counter_z), bevel=0.008, mat=mat_trim))
    # Recessed stainless steel basin
    objs.append(bc.create_box("Sink_Bottom", (0.48, 0.38, 0.025), (0.28, 0.02, counter_z - 0.16), bevel=0.006, mat=mat_accent))
    objs.append(bc.create_box("Sink_WallF", (0.48, 0.02, 0.18), (0.28, 0.21, counter_z - 0.07), bevel=0.004, mat=mat_accent))
    objs.append(bc.create_box("Sink_WallB", (0.48, 0.02, 0.18), (0.28, -0.17, counter_z - 0.07), bevel=0.004, mat=mat_accent))
    objs.append(bc.create_box("Sink_WallL", (0.02, 0.38, 0.18), (0.04, 0.02, counter_z - 0.07), bevel=0.004, mat=mat_accent))
    objs.append(bc.create_box("Sink_WallR", (0.02, 0.38, 0.18), (0.52, 0.02, counter_z - 0.07), bevel=0.004, mat=mat_accent))
    # Steel faucet & knobs
    objs.append(bc.create_cylinder("Faucet_Post", 0.02, 0.22, (0.28, -0.24, counter_z + 0.12), segs=12, mat=mat_accent))
    objs.append(bc.create_cylinder("Faucet_Spout", 0.015, 0.16, (0.28, -0.16, counter_z + 0.22), rot=(math.pi*0.5, 0, 0), segs=12, mat=mat_accent))
    objs.append(bc.create_cylinder("Faucet_Tip", 0.015, 0.05, (0.28, -0.09, counter_z + 0.195), segs=10, mat=mat_accent))
    for kx in (0.19, 0.37):
        objs.append(bc.create_cylinder(f"Faucet_Knob_{kx:.2f}", 0.022, 0.04, (kx, -0.24, counter_z + 0.04), segs=10, mat=mat_accent))

    surface_z = counter_z + 0.0225
    return bc.export_glb(objs, os.path.join(OUT_DIR, "kitchen_counter_sink.glb"), "floor", True, surface_z=surface_z)


def build_propane_stove_pot():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.65, normal_strength=0.8, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", tint=(1.15, 0.78, 0.35), metallic=0.0, normal_strength=0.7, tex_size=512)
    mat_steel = bc.make_pbr_material("MAT_STEEL", "steel_dark_1k", tint=(1.55, 1.58, 1.62), metallic=0.8, normal_strength=0.5, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(0.22, 0.65, 1.0, 1.0), strength=4.5)
    objs = []
    # Low camp stove base
    objs.append(bc.create_box("Stove_Base", (0.42, 0.36, 0.11), (0, 0, 0.065), bevel=0.015, mat=mat_primary))
    for sx in (-0.18, 0.18):
        for sy in (-0.15, 0.15):
            objs.append(bc.create_cylinder(f"Stove_Foot_{sx}_{sy}", 0.02, 0.02, (sx, sy, 0.01), segs=10, mat=mat_primary))
    # Control knob & propane bottle on side
    objs.append(bc.create_cylinder("Stove_Knob", 0.024, 0.03, (0.0, 0.19, 0.07), rot=(math.pi*0.5, 0, 0), segs=14, mat=mat_accent))
    objs.append(bc.create_cylinder("Propane_Can", 0.052, 0.22, (0.27, 0.0, 0.11), rot=(0, 0, 0), segs=16, mat=mat_accent))
    objs.append(bc.create_cylinder("Propane_Pipe", 0.012, 0.08, (0.22, 0.0, 0.08), rot=(0, math.pi*0.5, 0), segs=10, mat=mat_steel))
    # Burner grate & glowing blue flame ring
    objs.append(bc.create_cylinder("Burner_Head", 0.08, 0.025, (0, 0, 0.13), segs=18, mat=mat_primary))
    objs.append(bc.create_torus_ring("Burner_FlameRing", 0.072, 0.011, loc=(0, 0, 0.145), segs=22, ring_segs=8, mat=mat_emissive))
    for ang in (0, 60, 120, 180, 240, 300):
        r = math.radians(ang)
        objs.append(bc.create_box(f"Grate_{ang}", (0.12, 0.014, 0.022), (math.cos(r)*0.075, math.sin(r)*0.075, 0.145), bevel=0.003, mat=mat_primary))
        objs[-1].rotation_euler = (0, 0, r)
    # Stainless Steel Pot with side handles + floating stew surface
    pot_z = 0.245
    objs.append(bc.create_cylinder("StewPot_Body", 0.135, 0.17, (0, 0, pot_z), segs=24, bevel=0.01, mat=mat_steel))
    objs.append(bc.create_cylinder("StewPot_Rim", 0.142, 0.016, (0, 0, pot_z + 0.082), segs=24, bevel=0.004, mat=mat_steel))
    for sgn in (-1, 1):
        objs.append(bc.create_box(f"PotHandle_{sgn}", (0.045, 0.075, 0.016), (sgn * 0.155, 0, pot_z + 0.04), bevel=0.005, mat=mat_primary))
    # Floating stew surface mesh (MAT_ACCENT)
    objs.append(bc.create_cylinder("Pot_StewSurface", 0.125, 0.015, (0, 0, pot_z + 0.068), segs=22, bevel=0.003, mat=mat_accent))

    return bc.export_glb(objs, os.path.join(OUT_DIR, "propane_stove_pot.glb"), "floor", True)


def build_pantry_shelf_stocked():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", metallic=0.0, normal_strength=0.7, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.82, 0.92, 0.90, 1.0), alpha=0.42)
    mat_tin = bc.make_pbr_material("MAT_TIN", "steel_dark_1k", tint=(1.45, 1.45, 1.48), metallic=0.75, normal_strength=0.5, tex_size=512)
    objs = []
    # 4 corner posts (1.05m wide x 0.42m deep x 1.55m tall)
    for sx in (-0.49, 0.49):
        for sy in (-0.18, 0.18):
            objs.append(bc.create_box(f"Post_{sx}_{sy}", (0.05, 0.05, 1.55), (sx, sy, 0.775), bevel=0.008, mat=mat_primary))
    # 4 wooden shelves
    shelf_zs = [0.12, 0.56, 1.00, 1.44]
    for idx, sz in enumerate(shelf_zs):
        objs.append(bc.create_box(f"Shelf_{idx}", (1.02, 0.40, 0.036), (0, 0, sz), bevel=0.008, mat=mat_primary))
    # Stocked Cans & Glass Jars on shelves 1 and 2
    for cx in (-0.34, -0.22, -0.10, 0.02):
        objs.append(bc.create_cylinder(f"TinCan_A_{cx:.2f}", 0.042, 0.11, (cx, 0.05, shelf_zs[1] + 0.072), segs=14, mat=mat_tin))
        objs.append(bc.create_cylinder(f"TinLabel_A_{cx:.2f}", 0.0435, 0.075, (cx, 0.05, shelf_zs[1] + 0.072), segs=14, mat=mat_accent))
    for jx in (0.18, 0.34):
        objs.append(bc.create_cylinder(f"Jar_{jx:.2f}", 0.052, 0.14, (jx, 0.03, shelf_zs[1] + 0.088), segs=14, mat=mat_glass))
        objs.append(bc.create_cylinder(f"JarFood_{jx:.2f}", 0.042, 0.10, (jx, 0.03, shelf_zs[1] + 0.072), segs=12, mat=mat_accent))
        objs.append(bc.create_cylinder(f"JarLid_{jx:.2f}", 0.048, 0.022, (jx, 0.03, shelf_zs[1] + 0.165), segs=14, mat=mat_tin))
    for jx in (-0.32, -0.16, 0.0, 0.20, 0.35):
        objs.append(bc.create_cylinder(f"UpperJar_{jx:.2f}", 0.048, 0.13, (jx, 0.02, shelf_zs[2] + 0.082), segs=14, mat=mat_glass))
        objs.append(bc.create_cylinder(f"UpperLid_{jx:.2f}", 0.044, 0.02, (jx, 0.02, shelf_zs[2] + 0.152), segs=14, mat=mat_tin))

    return bc.export_glb(objs, os.path.join(OUT_DIR, "pantry_shelf_stocked.glb"), "floor", True, surface_z=shelf_zs[-1] + 0.018)


def build_bed_single_starter():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.85, tex_size=1024)
    mat_sheet = bc.make_pbr_material("MAT_SHEET", "cozy_plaid_1k", tint=(1.35, 1.32, 1.24), metallic=0.0, normal_strength=0.5, tex_size=512)
    objs = []
    # Bed frame (0.98m wide x 2.02m long)
    for sx in (-0.45, 0.45):
        for sy, h in [(-0.96, 0.84), (0.96, 0.52)]:
            objs.append(bc.create_box(f"BedPost_{sx}_{sy}", (0.07, 0.07, h), (sx, sy, h*0.5), bevel=0.012, mat=mat_primary))
    objs.append(bc.create_box("Bed_Headboard", (0.90, 0.05, 0.44), (0, -0.96, 0.58), bevel=0.012, mat=mat_primary))
    objs.append(bc.create_box("Bed_Footboard", (0.90, 0.05, 0.24), (0, 0.96, 0.38), bevel=0.012, mat=mat_primary))
    objs.append(bc.create_box("Bed_BaseFrame", (0.94, 1.94, 0.14), (0, 0, 0.30), bevel=0.012, mat=mat_primary))
    # Mattress
    objs.append(bc.create_box("Bed_Mattress", (0.88, 1.86, 0.18), (0, 0, 0.45), bevel=0.04, mat=mat_sheet))
    # Draped cozy plaid blanket
    objs.append(bc.create_box("Bed_BlanketTop", (0.92, 1.28, 0.06), (0, 0.28, 0.54), bevel=0.025, mat=mat_accent))
    for sx in (-0.47, 0.47):
        objs.append(bc.create_box(f"Bed_BlanketDrop_{sx:.2f}", (0.04, 1.26, 0.20), (sx, 0.28, 0.45), bevel=0.015, mat=mat_accent))
    # Plump pillow
    objs.append(bc.create_box("Bed_Pillow", (0.58, 0.34, 0.12), (0, -0.72, 0.58), bevel=0.045, mat=mat_sheet))

    return bc.export_glb(objs, os.path.join(OUT_DIR, "bed_single_starter.glb"), "floor", True)


def build_living_low_table():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.6, normal_strength=0.7, tex_size=512)
    objs = []
    top_z = 0.48
    # Beveled plank top (1.10m x 0.62m)
    objs.append(bc.create_box("Table_Top", (1.10, 0.62, 0.045), (0, 0, top_z - 0.0225), bevel=0.012, mat=mat_primary))
    objs.append(bc.create_box("Table_Apron", (1.02, 0.54, 0.06), (0, 0, top_z - 0.06), bevel=0.008, mat=mat_primary))
    # 4 legs + lower stretcher rail
    for sx in (-0.47, 0.47):
        for sy in (-0.23, 0.23):
            objs.append(bc.create_box(f"Leg_{sx}_{sy}", (0.055, 0.055, top_z - 0.04), (sx, sy, (top_z - 0.04)*0.5), bevel=0.008, mat=mat_accent))
    objs.append(bc.create_box("Stretcher_Long", (0.94, 0.04, 0.03), (0, 0, 0.14), bevel=0.006, mat=mat_accent))
    for sx in (-0.47, 0.47):
        objs.append(bc.create_box(f"Stretcher_Side_{sx}", (0.04, 0.46, 0.03), (sx, 0, 0.14), bevel=0.006, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "living_low_table.glb"), "floor", True, surface_z=top_z)


def build_rug_starter():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "cozy_plaid_1k", metallic=0.0, normal_strength=0.95, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", metallic=0.0, normal_strength=0.8, tex_size=512)
    objs = []
    objs.append(bc.create_box("Rug_Base", (1.65, 2.30, 0.022), (0, 0, 0.011), bevel=0.008, mat=mat_primary, uv_scale=0.8))
    # Woven border trim + fringe ends
    for sy in (-1.16, 1.16):
        objs.append(bc.create_box(f"Rug_Fringe_{sy:.2f}", (1.62, 0.04, 0.014), (0, sy, 0.007), bevel=0.005, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "rug_starter.glb"), "floor", True)


def build_bench_living_cushion():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.85, tex_size=1024)
    objs = []
    objs.append(bc.create_box("Bench_SeatFrame", (1.28, 0.46, 0.05), (0, 0, 0.40), bevel=0.01, mat=mat_primary))
    for sx in (-0.56, 0.56):
        for sy in (-0.18, 0.18):
            objs.append(bc.create_box(f"Bench_Leg_{sx}_{sy}", (0.06, 0.06, 0.39), (sx, sy, 0.195), bevel=0.008, mat=mat_primary))
    objs.append(bc.create_box("Bench_Cushion", (1.24, 0.44, 0.09), (0, 0, 0.47), bevel=0.032, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "bench_living_cushion.glb"), "floor", True)


def build_stool_wooden():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "wood_light_1k", metallic=0.0, normal_strength=0.8, tex_size=512)
    objs = []
    top_z = 0.48
    objs.append(bc.create_cylinder("Stool_Seat", 0.19, 0.045, (0, 0, top_z - 0.0225), segs=20, bevel=0.012, mat=mat_accent))
    for ang in (45, 135, 225, 315):
        r = math.radians(ang)
        leg = bc.create_cylinder(f"Stool_Leg_{ang}", 0.022, 0.46, (math.cos(r)*0.13, math.sin(r)*0.13, 0.23), segs=10, bevel=0.004, mat=mat_primary)
        leg.rotation_euler = (math.sin(r)*0.14, -math.cos(r)*0.14, 0)
        objs.append(leg)
    objs.append(bc.create_torus_ring("Stool_FootRing", 0.135, 0.014, loc=(0, 0, 0.16), segs=20, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "stool_wooden.glb"), "floor", True, surface_z=top_z)


def build_lantern_hanging():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.75, normal_strength=0.85, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "amber_emissive_1k", tint=(0.85, 0.58, 0.25), metallic=0.75, normal_strength=0.6, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.90, 0.94, 0.96, 1.0), alpha=0.35)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.68, 0.22, 1.0), strength=5.0)
    objs = []
    # Top hook at Z=0 -> hangs down into -Z (ceiling mount Y=0 in glTF!)
    objs.append(bc.create_torus_ring("Lantern_Hook", 0.026, 0.007, loc=(0, 0, -0.026), rot=(math.pi*0.5, 0, 0), segs=16, mat=mat_accent))
    objs.append(bc.create_cylinder("Lantern_Chain", 0.008, 0.08, (0, 0, -0.08), segs=8, mat=mat_primary))
    objs.append(bc.create_cone("Lantern_Cap", 0.12, 0.04, 0.07, (0, 0, -0.155), segs=18, mat=mat_primary))
    objs.append(bc.create_cylinder("Lantern_GlassGlobe", 0.082, 0.15, (0, 0, -0.265), segs=18, bevel=0.004, mat=mat_glass))
    objs.append(bc.create_uv_sphere("Lantern_Flame", 0.026, (0, 0, -0.265), scale=(0.8, 0.8, 1.5), mat=mat_emissive))
    objs.append(bc.create_cylinder("Lantern_Tank", 0.105, 0.075, (0, 0, -0.375), segs=18, bevel=0.012, mat=mat_accent))
    for ang in (0, 90, 180, 270):
        r = math.radians(ang)
        objs.append(bc.create_cylinder(f"Lantern_Guard_{ang}", 0.006, 0.17, (math.cos(r)*0.095, math.sin(r)*0.095, -0.265), segs=8, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "lantern_hanging.glb"), "ceiling", True)


def build_kettle():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", tint=(1.45, 1.48, 1.52), metallic=0.8, normal_strength=0.5, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", tint=(1.45, 0.34, 0.24), metallic=0.25, normal_strength=0.35, tex_size=512)
    objs = []
    objs.append(bc.create_cone("Kettle_Body", 0.105, 0.075, 0.15, (0, 0, 0.075), segs=22, mat=mat_primary))
    objs.append(bc.create_cylinder("Kettle_Lid", 0.068, 0.018, (0, 0, 0.155), segs=20, bevel=0.005, mat=mat_accent))
    objs.append(bc.create_uv_sphere("Kettle_Knob", 0.016, (0, 0, 0.178), mat=mat_accent))
    spout = bc.create_cylinder("Kettle_Spout", 0.016, 0.11, (0, 0.10, 0.11), rot=(math.radians(52), 0, 0), segs=12, bevel=0.003, mat=mat_primary)
    objs.append(spout)
    objs.append(bc.create_torus_ring("Kettle_Handle", 0.085, 0.012, loc=(0, 0, 0.18), rot=(0, math.pi*0.5, 0), segs=20, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "kettle.glb"), "tabletop", True)


def build_soup_bowl_spoon():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "concrete_1k", tint=(1.35, 1.32, 1.24), metallic=0.0, normal_strength=0.4, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", tint=(1.25, 0.72, 0.28), metallic=0.0, normal_strength=0.6, tex_size=512)
    mat_wood = bc.make_pbr_material("MAT_WOOD", "wood_light_1k", metallic=0.0, normal_strength=0.7, tex_size=512)
    objs = []
    objs.append(bc.create_cone("Bowl_Body", 0.06, 0.095, 0.075, (0, 0, 0.038), segs=22, mat=mat_primary))
    objs.append(bc.create_cylinder("Bowl_Soup", 0.082, 0.012, (0, 0, 0.062), segs=20, mat=mat_accent))
    spoon = bc.create_box("Spoon_Handle", (0.018, 0.14, 0.008), (0.02, 0.04, 0.078), bevel=0.003, mat=mat_wood)
    spoon.rotation_euler = (math.radians(-22), 0, math.radians(-18))
    objs.append(spoon)
    return bc.export_glb(objs, os.path.join(OUT_DIR, "soup_bowl_spoon.glb"), "tabletop", True)


def build_fire_extinguisher():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_rusted_1k", tint=(1.35, 0.28, 0.22), metallic=0.45, normal_strength=0.6, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.75, normal_strength=0.7, tex_size=512)
    objs = []
    objs.append(bc.create_cylinder("Ext_Tank", 0.082, 0.42, (0, 0, 0.21), segs=20, bevel=0.018, mat=mat_primary))
    objs.append(bc.create_cylinder("Ext_Valve", 0.024, 0.07, (0, 0, 0.45), segs=12, mat=mat_accent))
    objs.append(bc.create_box("Ext_Lever", (0.02, 0.10, 0.025), (0, -0.03, 0.49), bevel=0.005, mat=mat_accent))
    objs.append(bc.create_cylinder("Ext_Hose", 0.012, 0.26, (0.07, 0.03, 0.34), rot=(0.25, 0.15, 0), segs=10, mat=mat_accent))
    objs.append(bc.create_cone("Ext_Nozzle", 0.012, 0.028, 0.08, (0.09, 0.06, 0.20), segs=12, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "fire_extinguisher.glb"), "floor", True)


def build_water_barrel_blue():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", tint=(0.35, 0.72, 1.35), metallic=0.1, normal_strength=0.7, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.7, normal_strength=0.6, tex_size=512)
    objs = []
    objs.append(bc.create_cylinder("Barrel_Body", 0.28, 0.86, (0, 0, 0.43), segs=24, bevel=0.02, mat=mat_primary))
    for rz in (0.25, 0.61):
        objs.append(bc.create_torus_ring(f"Barrel_Rib_{rz:.2f}", 0.282, 0.016, loc=(0, 0, rz), segs=24, mat=mat_primary))
    for bx in (-0.12, 0.12):
        objs.append(bc.create_cylinder(f"Barrel_Bung_{bx:.2f}", 0.032, 0.03, (bx, 0.12, 0.87), segs=12, mat=mat_accent))
    # Brass spigot near base
    objs.append(bc.create_cylinder("Barrel_Spigot", 0.018, 0.08, (0, 0.30, 0.12), rot=(math.pi*0.5, 0, 0), segs=10, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "water_barrel_blue.glb"), "floor", True)


def main():
    meta = {}
    meta["kitchen_counter_sink"] = build_kitchen_counter_sink()
    meta["propane_stove_pot"] = build_propane_stove_pot()
    meta["pantry_shelf_stocked"] = build_pantry_shelf_stocked()
    meta["bed_single_starter"] = build_bed_single_starter()
    meta["living_low_table"] = build_living_low_table()
    meta["rug_starter"] = build_rug_starter()
    meta["bench_living_cushion"] = build_bench_living_cushion()
    meta["stool_wooden"] = build_stool_wooden()
    meta["lantern_hanging"] = build_lantern_hanging()
    meta["kettle"] = build_kettle()
    meta["soup_bowl_spoon"] = build_soup_bowl_spoon()
    meta["fire_extinguisher"] = build_fire_extinguisher()
    meta["water_barrel_blue"] = build_water_barrel_blue()

    with open(os.path.join(OUT_DIR, "_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)


if __name__ == "__main__":
    main()
