#!/usr/bin/env python3
"""
Builds and deeply polishes all 13 Starter Car Kit models in /assets/models/furniture/starter/:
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
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", tint=(1.42, 1.45, 1.50), metallic=0.72, normal_strength=0.55, tex_size=1024)
    mat_trim = bc.make_pbr_material("MAT_TRIM", "wood_light_1k", metallic=0.0, normal_strength=0.8, tex_size=1024)
    objs = []
    # Plinth base resting cleanly at z=0
    objs.append(bc.create_box("Cabinet_Plinth", (1.22, 0.52, 0.08), (0, -0.02, 0.04), bevel=0.008, mat=mat_primary))
    # Main cabinet carcass (1.26m x 0.58m x 0.76m)
    objs.append(bc.create_box("Cabinet_Body", (1.26, 0.58, 0.76), (0, 0, 0.46), bevel=0.012, mat=mat_primary))
    # Recessed Shaker cupboard doors & drawers on front (+Y) with side rail molding
    for sx in (-0.31, 0.31):
        objs.append(bc.create_box(f"DrawerFront_{sx:.2f}", (0.56, 0.028, 0.16), (sx, 0.295, 0.73), bevel=0.008, mat=mat_trim))
        objs.append(bc.create_box(f"DoorFrame_{sx:.2f}", (0.56, 0.024, 0.48), (sx, 0.292, 0.36), bevel=0.008, mat=mat_trim))
        objs.append(bc.create_box(f"DoorInset_{sx:.2f}", (0.44, 0.018, 0.36), (sx, 0.299, 0.36), bevel=0.006, mat=mat_primary))
        # Brushed steel bar pulls
        objs.append(bc.create_cylinder(f"HandleD_{sx:.2f}", 0.010, 0.13, (sx, 0.322, 0.73), rot=(0, math.pi * 0.5, 0), segs=10, mat=mat_accent))
        hx = sx + (-0.18 if sx > 0 else 0.18)
        objs.append(bc.create_cylinder(f"HandleC_{sx:.2f}", 0.010, 0.15, (hx, 0.322, 0.46), segs=10, mat=mat_accent))

    # Butcher-block countertop + backsplash lip (surface top at z=0.8825)
    counter_z = 0.86
    objs.append(bc.create_box("Counter_Left", (0.64, 0.64, 0.045), (-0.33, 0, counter_z), bevel=0.01, mat=mat_trim))
    objs.append(bc.create_box("Counter_SinkF", (0.64, 0.10, 0.045), (0.31, 0.27, counter_z), bevel=0.008, mat=mat_trim))
    objs.append(bc.create_box("Counter_SinkB", (0.64, 0.14, 0.045), (0.31, -0.25, counter_z), bevel=0.008, mat=mat_trim))
    objs.append(bc.create_box("Counter_SinkR", (0.10, 0.42, 0.045), (0.58, 0.02, counter_z), bevel=0.008, mat=mat_trim))
    objs.append(bc.create_box("Counter_Backsplash", (1.30, 0.035, 0.08), (0.0, -0.30, counter_z + 0.06), bevel=0.006, mat=mat_trim))

    # Recessed stainless steel basin + rolled lip + drain strainer
    objs.append(bc.create_box("Sink_Bottom", (0.48, 0.38, 0.022), (0.28, 0.02, counter_z - 0.16), bevel=0.006, mat=mat_accent))
    objs.append(bc.create_box("Sink_WallF", (0.48, 0.02, 0.18), (0.28, 0.21, counter_z - 0.07), bevel=0.004, mat=mat_accent))
    objs.append(bc.create_box("Sink_WallB", (0.48, 0.02, 0.18), (0.28, -0.17, counter_z - 0.07), bevel=0.004, mat=mat_accent))
    objs.append(bc.create_box("Sink_WallL", (0.02, 0.38, 0.18), (0.04, 0.02, counter_z - 0.07), bevel=0.004, mat=mat_accent))
    objs.append(bc.create_box("Sink_WallR", (0.02, 0.38, 0.18), (0.52, 0.02, counter_z - 0.07), bevel=0.004, mat=mat_accent))
    objs.append(bc.create_cylinder("Sink_DrainRim", 0.040, 0.008, (0.28, 0.02, counter_z - 0.147), segs=16, mat=mat_primary))

    # Smooth curved gooseneck faucet + escutcheon plate + twin cross handles
    objs.append(bc.create_box("Faucet_Plate", (0.24, 0.065, 0.014), (0.28, -0.24, counter_z + 0.028), bevel=0.005, mat=mat_accent))
    objs.append(bc.create_tube_path("Faucet_Gooseneck", [
        (0.28, -0.24, counter_z + 0.030, 0.017),
        (0.28, -0.24, counter_z + 0.165, 0.014),
        (0.28, -0.22, counter_z + 0.235, 0.013),
        (0.28, -0.15, counter_z + 0.265, 0.013),
        (0.28, -0.09, counter_z + 0.240, 0.013),
        (0.28, -0.07, counter_z + 0.190, 0.015),
    ], segs=12, mat=mat_accent))
    for kx in (0.19, 0.37):
        objs.append(bc.create_cylinder(f"Faucet_Stem_{kx:.2f}", 0.014, 0.045, (kx, -0.24, counter_z + 0.05), segs=10, mat=mat_accent))
        objs.append(bc.create_box(f"Faucet_Cross_{kx:.2f}", (0.052, 0.014, 0.014), (kx, -0.24, counter_z + 0.072), bevel=0.004, mat=mat_accent))

    surface_z = counter_z + 0.0225
    return bc.export_glb(objs, os.path.join(OUT_DIR, "kitchen_counter_sink.glb"), "floor", True, surface_z=surface_z)


def build_propane_stove_pot():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.65, normal_strength=0.8, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_rusted_1k", tint=(1.35, 0.78, 0.22), metallic=0.2, normal_strength=0.5, tex_size=512)
    mat_can = bc.make_pbr_material("MAT_CANISTER", "steel_dark_1k", tint=(0.38, 0.85, 0.42), metallic=0.35, normal_strength=0.45, tex_size=512)
    mat_steel = bc.make_pbr_material("MAT_STEEL", "steel_dark_1k", tint=(1.55, 1.58, 1.62), metallic=0.82, normal_strength=0.45, tex_size=512)
    mat_stew = bc.make_pbr_material("MAT_STEW", "cozy_amber_1k", tint=(1.32, 0.66, 0.22), metallic=0.0, normal_strength=0.4, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(0.24, 0.68, 1.0, 1.0), strength=4.8)
    objs = []

    # Camp stove base with rubber feet and recessed drip well
    for sx in (-0.18, 0.18):
        for sy in (-0.15, 0.15):
            objs.append(bc.create_cylinder(f"Stove_Foot_{sx}_{sy}", 0.020, 0.020, (sx, sy, 0.01), segs=10, mat=mat_primary))
    objs.append(bc.create_box("Stove_Base", (0.42, 0.36, 0.095), (0, 0, 0.068), bevel=0.016, mat=mat_primary))
    objs.append(bc.create_cylinder("Stove_DripPan", 0.115, 0.012, (0, 0, 0.118), segs=22, bevel=0.004, mat=mat_steel))
    # Front control dial & piezo igniter button
    objs.append(bc.create_cylinder("Stove_Knob", 0.024, 0.028, (-0.05, 0.19, 0.070), rot=(math.pi * 0.5, 0, 0), segs=14, mat=mat_accent))
    objs.append(bc.create_cylinder("Stove_Igniter", 0.012, 0.022, (0.06, 0.188, 0.070), rot=(math.pi * 0.5, 0, 0), segs=10, mat=mat_accent))

    # Green steel camping propane bottle + brass regulator + curved braided fuel hose
    can_prof = [
        (0.0, 0.0), (0.054, 0.0), (0.056, 0.015), (0.056, 0.16),
        (0.048, 0.19), (0.026, 0.21), (0.024, 0.23), (0.0, 0.23),
    ]
    objs.append(bc.create_lathe_profile("Propane_Canister", can_prof, loc=(0.29, 0.0, 0.0), segs=20, mat=mat_can))
    objs.append(bc.create_cylinder("Propane_Regulator", 0.022, 0.036, (0.29, 0.0, 0.245), segs=14, mat=mat_accent))
    objs.append(bc.create_tube_path("Propane_Hose", [
        (0.29, 0.0, 0.24, 0.009),
        (0.28, -0.05, 0.16, 0.009),
        (0.25, -0.06, 0.09, 0.009),
        (0.20, 0.0, 0.075, 0.009),
    ], segs=10, mat=mat_primary))

    # Burner ring, glowing blue gas jets, and 4 serrated pot supports
    objs.append(bc.create_cylinder("Burner_Head", 0.074, 0.024, (0, 0, 0.132), segs=18, mat=mat_primary))
    objs.append(bc.create_torus_ring("Burner_FlameRing", 0.070, 0.011, loc=(0, 0, 0.146), segs=22, ring_segs=8, mat=mat_emissive))
    for ang in (45, 135, 225, 315):
        r = math.radians(ang)
        c, s = math.cos(r), math.sin(r)
        g = bc.create_tube_path(f"Grate_{ang}", [
            (c * 0.125, s * 0.125, 0.120, 0.007),
            (c * 0.125, s * 0.125, 0.156, 0.007),
            (c * 0.055, s * 0.055, 0.156, 0.007),
        ], segs=8, mat=mat_steel)
        objs.append(g)

    # Hollow lathe stainless steel cooking pot + rolled rim + loop handles + chunky stew inside
    pot_z0 = 0.158
    pot_prof = [
        (0.0, pot_z0),
        (0.130, pot_z0),
        (0.136, pot_z0 + 0.015),
        (0.138, pot_z0 + 0.165),
        (0.148, pot_z0 + 0.172),
        (0.138, pot_z0 + 0.178),
        (0.128, pot_z0 + 0.168),
        (0.126, pot_z0 + 0.015),
        (0.0, pot_z0 + 0.015),
    ]
    objs.append(bc.create_lathe_profile("StewPot_Hollow", pot_prof, segs=26, mat=mat_steel))
    for sgn in (-1, 1):
        objs.append(bc.create_tube_path(f"PotHandle_{sgn}", [
            (sgn * 0.134, -0.042, pot_z0 + 0.125, 0.008),
            (sgn * 0.172, -0.036, pot_z0 + 0.132, 0.008),
            (sgn * 0.176, 0.0, pot_z0 + 0.135, 0.008),
            (sgn * 0.172, 0.036, pot_z0 + 0.132, 0.008),
            (sgn * 0.134, 0.042, pot_z0 + 0.125, 0.008),
        ], segs=8, mat=mat_primary))
    # Rich stew surface + visible hearty vegetable chunks + ladle handle resting on rim
    objs.append(bc.create_cylinder("Pot_StewLiquid", 0.124, 0.018, (0, 0, pot_z0 + 0.130), segs=22, mat=mat_stew))
    for idx, (cx, cy) in enumerate([(-0.04, 0.03), (0.045, -0.025), (-0.015, -0.05), (0.02, 0.055)]):
        chunk = bc.create_box(f"StewChunk_{idx}", (0.024, 0.020, 0.018), (cx, cy, pot_z0 + 0.139), bevel=0.005, mat=mat_accent)
        chunk.rotation_euler = (0.2 * idx, 0.3, 0.7 * idx)
        objs.append(chunk)
    objs.append(bc.create_tube_path("StewLadle", [
        (0.02, -0.02, pot_z0 + 0.11, 0.006),
        (0.08, 0.09, pot_z0 + 0.21, 0.006),
        (0.11, 0.14, pot_z0 + 0.25, 0.007),
    ], segs=8, mat=mat_steel))

    return bc.export_glb(objs, os.path.join(OUT_DIR, "propane_stove_pot.glb"), "floor", True)


def build_pantry_shelf_stocked():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.75, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.80, 0.92, 0.88, 1.0), alpha=0.40)
    mat_tin = bc.make_pbr_material("MAT_TIN", "steel_dark_1k", tint=(1.48, 1.48, 1.52), metallic=0.78, normal_strength=0.45, tex_size=512)
    mat_sack = bc.make_pbr_material("MAT_SACK", "wood_light_1k", tint=(1.22, 1.16, 1.02), metallic=0.0, normal_strength=0.8, tex_size=512)
    mat_preserve = bc.make_pbr_material("MAT_PRESERVE", "cozy_amber_1k", tint=(1.25, 0.65, 0.25), metallic=0.0, normal_strength=0.5, tex_size=512)
    objs = []

    # 4 sturdy posts (1.05m wide x 0.42m deep x 1.55m tall) + rear guard rails
    for sx in (-0.49, 0.49):
        for sy in (-0.18, 0.18):
            objs.append(bc.create_box(f"Post_{sx}_{sy}", (0.052, 0.052, 1.55), (sx, sy, 0.775), bevel=0.008, mat=mat_primary))
    shelf_zs = [0.12, 0.56, 1.00, 1.44]
    for idx, sz in enumerate(shelf_zs):
        objs.append(bc.create_box(f"Shelf_{idx}", (1.02, 0.40, 0.036), (0, 0, sz), bevel=0.008, mat=mat_primary))
        if idx in (1, 2):
            objs.append(bc.create_box(f"BackRail_{idx}", (0.96, 0.022, 0.045), (0, -0.18, sz + 0.08), bevel=0.004, mat=mat_primary))

    # Bottom shelf (shelf_zs[0]): plump flour sack + wooden supply crate
    objs.append(bc.create_cushion_mesh("FlourSack", (0.34, 0.26, 0.16), loc=(-0.22, 0.01, shelf_zs[0] + 0.095), crown=0.022, mat=mat_sack))
    objs.append(bc.create_box("FlourSack_Knot", (0.08, 0.08, 0.04), (-0.22, 0.01, shelf_zs[0] + 0.185), bevel=0.012, mat=mat_accent))
    objs.append(bc.create_box("BottomCrate", (0.36, 0.28, 0.18), (0.24, 0.0, shelf_zs[0] + 0.108), bevel=0.008, mat=mat_sack))

    # Middle shelf (shelf_zs[1]): ribbed soup cans + tall green glass bottles
    for i, cx in enumerate((-0.36, -0.25, -0.14)):
        objs.append(bc.create_cylinder(f"TinCan_{i}", 0.042, 0.115, (cx, 0.04, shelf_zs[1] + 0.076), segs=14, mat=mat_tin))
        objs.append(bc.create_cylinder(f"TinLbl_{i}", 0.0435, 0.075, (cx, 0.04, shelf_zs[1] + 0.076), segs=14, mat=mat_accent))
    # Stacked can on top
    objs.append(bc.create_cylinder("TinCan_Top", 0.042, 0.115, (-0.30, 0.02, shelf_zs[1] + 0.191), segs=14, mat=mat_tin))
    objs.append(bc.create_cylinder("TinLbl_Top", 0.0435, 0.075, (-0.30, 0.02, shelf_zs[1] + 0.191), segs=14, mat=mat_preserve))

    bottle_prof = [(0.0, 0.0), (0.040, 0.0), (0.040, 0.15), (0.018, 0.20), (0.018, 0.25), (0.022, 0.255), (0.015, 0.255), (0.0, 0.255)]
    for i, bx in enumerate((0.06, 0.19, 0.34)):
        objs.append(bc.create_lathe_profile(f"Bottle_{i}", bottle_prof, loc=(bx, -0.01 + 0.03 * (i % 2), shelf_zs[1] + 0.018), segs=16, mat=mat_glass))
        objs.append(bc.create_cylinder(f"Cork_{i}", 0.013, 0.025, (bx, -0.01 + 0.03 * (i % 2), shelf_zs[1] + 0.278), segs=10, mat=mat_sack))

    # Upper shelf (shelf_zs[2]): assorted mason jars + spice tins
    for i, jx in enumerate((-0.34, -0.18, 0.0, 0.20, 0.35)):
        h = 0.12 + 0.03 * (i % 2)
        jy = 0.02 - 0.02 * (i % 2)
        objs.append(bc.create_cylinder(f"MasonJar_{i}", 0.048, h, (jx, jy, shelf_zs[2] + 0.018 + h * 0.5), segs=16, bevel=0.008, mat=mat_glass))
        objs.append(bc.create_cylinder(f"MasonFill_{i}", 0.040, h * 0.72, (jx, jy, shelf_zs[2] + 0.022 + h * 0.36), segs=14, mat=mat_preserve if i % 2 == 0 else mat_accent))
        objs.append(bc.create_cylinder(f"MasonLid_{i}", 0.045, 0.020, (jx, jy, shelf_zs[2] + 0.022 + h), segs=16, bevel=0.003, mat=mat_tin))

    return bc.export_glb(objs, os.path.join(OUT_DIR, "pantry_shelf_stocked.glb"), "floor", True, surface_z=shelf_zs[-1] + 0.018)


def build_bed_single_starter():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.85, tex_size=1024)
    mat_sheet = bc.make_pbr_material("MAT_SHEET", "cozy_plaid_1k", tint=(1.42, 1.38, 1.28), metallic=0.0, normal_strength=0.45, tex_size=512)
    objs = []

    # Bed posts with beveled cap finials (0.98m wide x 2.02m long)
    for sx in (-0.45, 0.45):
        for sy, h in [(-0.96, 0.88), (0.96, 0.54)]:
            objs.append(bc.create_box(f"BedPost_{sx}_{sy}", (0.072, 0.072, h), (sx, sy, h * 0.5), bevel=0.014, mat=mat_primary))
            objs.append(bc.create_uv_sphere(f"BedFinial_{sx}_{sy}", 0.044, (sx, sy, h + 0.015), scale=(1, 1, 0.85), segs=14, rings=10, mat=mat_primary))
    # Slatted headboard & footboard
    objs.append(bc.create_box("Headboard_TopRail", (0.90, 0.055, 0.08), (0, -0.96, 0.78), bevel=0.012, mat=mat_primary))
    objs.append(bc.create_box("Headboard_BotRail", (0.90, 0.055, 0.07), (0, -0.96, 0.36), bevel=0.010, mat=mat_primary))
    for rx in (-0.30, -0.10, 0.10, 0.30):
        objs.append(bc.create_box(f"Headboard_Slat_{rx:.2f}", (0.12, 0.035, 0.36), (rx, -0.96, 0.57), bevel=0.006, mat=mat_primary))
    objs.append(bc.create_box("Bed_Footboard", (0.90, 0.05, 0.24), (0, 0.96, 0.38), bevel=0.012, mat=mat_primary))
    objs.append(bc.create_box("Bed_BaseFrame", (0.94, 1.94, 0.14), (0, 0, 0.30), bevel=0.012, mat=mat_primary))

    # Soft rounded mattress
    objs.append(bc.create_cushion_mesh("Bed_Mattress", (0.88, 1.86, 0.18), loc=(0, 0, 0.45), crown=0.012, mat=mat_sheet))
    # Plump duvet blanket with soft crown + turned-back cream top cuff + natural side overhangs
    objs.append(bc.create_cushion_mesh("Bed_DuvetTop", (0.92, 1.24, 0.068), loc=(0, 0.29, 0.542), crown=0.024, mat=mat_accent))
    objs.append(bc.create_cushion_mesh("Bed_CuffFold", (0.92, 0.20, 0.062), loc=(0, -0.34, 0.556), crown=0.015, mat=mat_sheet))
    for sx in (-0.465, 0.465):
        objs.append(bc.create_cushion_mesh(f"Bed_DuvetDrop_{sx:.2f}", (0.048, 1.22, 0.20), loc=(sx, 0.29, 0.445), crown=0.005, mat=mat_accent))
    # Soft pillow with center dip
    pillow = bc.create_cushion_mesh("Bed_Pillow", (0.60, 0.36, 0.13), loc=(0, -0.70, 0.585), crown=0.025, mat=mat_sheet)
    pillow.rotation_euler = (math.radians(8), 0, 0)
    objs.append(pillow)

    return bc.export_glb(objs, os.path.join(OUT_DIR, "bed_single_starter.glb"), "floor", True)


def build_living_low_table():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.65, normal_strength=0.7, tex_size=512)
    objs = []
    top_z = 0.48
    # Multi-plank beveled tabletop (4 crisp timber planks, top flush at top_z=0.48)
    plank_w = 0.148
    for i, py in enumerate((-0.232, -0.077, 0.077, 0.232)):
        objs.append(bc.create_box(f"Table_Plank_{i}", (1.10, plank_w, 0.045), (0, py, top_z - 0.0225), bevel=0.008, mat=mat_primary))
    objs.append(bc.create_box("Table_Apron", (1.02, 0.54, 0.055), (0, 0, top_z - 0.062), bevel=0.008, mat=mat_primary))
    # 4 steel legs + corner gussets + lower slatted magazine rack
    for sx in (-0.47, 0.47):
        for sy in (-0.23, 0.23):
            objs.append(bc.create_box(f"Leg_{sx}_{sy}", (0.055, 0.055, top_z - 0.04), (sx, sy, (top_z - 0.04) * 0.5), bevel=0.008, mat=mat_accent))
        objs.append(bc.create_box(f"Stretcher_Side_{sx}", (0.04, 0.46, 0.032), (sx, 0, 0.14), bevel=0.006, mat=mat_accent))
    for sy in (-0.14, 0.0, 0.14):
        objs.append(bc.create_box(f"MagazineSlat_{sy:.2f}", (0.94, 0.075, 0.024), (0, sy, 0.145), bevel=0.005, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "living_low_table.glb"), "floor", True, surface_z=top_z)


def build_rug_starter():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "cozy_plaid_1k", metallic=0.0, normal_strength=0.95, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", metallic=0.0, normal_strength=0.8, tex_size=512)
    objs = []
    # Main woven rug + raised bound border strips
    objs.append(bc.create_box("Rug_Base", (1.65, 2.26, 0.020), (0, 0, 0.010), bevel=0.008, mat=mat_primary, uv_scale=0.8))
    for sy in (-1.10, 1.10):
        objs.append(bc.create_box(f"Rug_EdgeBand_{sy:.2f}", (1.65, 0.055, 0.024), (0, sy, 0.012), bevel=0.006, mat=mat_accent))
    # Individual knotted fringe tassels along both short ends
    for sy in (-1.175, 1.175):
        for i in range(19):
            tx = -0.76 + i * (1.52 / 18.0)
            objs.append(bc.create_cylinder(f"Rug_Tassel_{sy:.1f}_{i}", 0.009, 0.09, (tx, sy, 0.009), rot=(math.pi * 0.5, 0, 0), segs=6, bevel=0.002, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "rug_starter.glb"), "floor", True)


def build_bench_living_cushion():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.85, tex_size=1024)
    mat_trim = bc.make_pbr_material("MAT_TRIM", "steel_dark_1k", metallic=0.6, normal_strength=0.6, tex_size=512)
    objs = []
    # Timber bench frame + lower mortise stretcher bar
    objs.append(bc.create_box("Bench_SeatFrame", (1.28, 0.46, 0.05), (0, 0, 0.395), bevel=0.010, mat=mat_primary))
    for sx in (-0.55, 0.55):
        for sy in (-0.18, 0.18):
            objs.append(bc.create_box(f"Bench_Leg_{sx}_{sy}", (0.06, 0.06, 0.385), (sx, sy, 0.1925), bevel=0.008, mat=mat_primary))
        objs.append(bc.create_box(f"Bench_EndRail_{sx}", (0.045, 0.36, 0.045), (sx, 0, 0.15), bevel=0.006, mat=mat_primary))
    objs.append(bc.create_box("Bench_Stretcher", (1.10, 0.045, 0.045), (0, 0, 0.15), bevel=0.006, mat=mat_primary))
    # Plump tufted plaid cushion + stitched buttons
    objs.append(bc.create_cushion_mesh("Bench_Cushion", (1.24, 0.44, 0.095), loc=(0, 0, 0.465), crown=0.016, mat=mat_accent))
    for bx in (-0.40, -0.13, 0.13, 0.40):
        objs.append(bc.create_uv_sphere(f"Bench_Tuft_{bx:.2f}", 0.013, (bx, 0, 0.520), scale=(1, 1, 0.55), segs=10, rings=8, mat=mat_trim))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "bench_living_cushion.glb"), "floor", True)


def build_stool_wooden():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.9, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "wood_light_1k", metallic=0.0, normal_strength=0.8, tex_size=512)
    mat_trim = bc.make_pbr_material("MAT_TRIM", "steel_dark_1k", metallic=0.7, normal_strength=0.5, tex_size=512)
    objs = []
    top_z = 0.48
    # Turned dished circular seat (outer edge flush at top_z=0.48, slight center comfort dish)
    seat_prof = [
        (0.0, top_z - 0.050),
        (0.165, top_z - 0.050),
        (0.195, top_z - 0.032),
        (0.198, top_z - 0.010),
        (0.180, top_z),
        (0.080, top_z - 0.006),
        (0.0, top_z - 0.008),
    ]
    objs.append(bc.create_lathe_profile("Stool_TurnedSeat", seat_prof, segs=28, mat=mat_accent))
    # 4 splayed tapered legs grounded at z=0
    for ang in (45, 135, 225, 315):
        r = math.radians(ang)
        c, s = math.cos(r), math.sin(r)
        leg = bc.create_tube_path(f"Stool_Leg_{ang}", [
            (c * 0.165, s * 0.165, 0.0, 0.019),
            (c * 0.135, s * 0.135, 0.22, 0.022),
            (c * 0.105, s * 0.105, top_z - 0.04, 0.025),
        ], segs=12, mat=mat_primary)
        objs.append(leg)
    # Brushed steel footrest ring
    objs.append(bc.create_torus_ring("Stool_FootRing", 0.145, 0.013, loc=(0, 0, 0.155), segs=24, mat=mat_trim))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "stool_wooden.glb"), "floor", True, surface_z=top_z)


def build_lantern_hanging():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.78, normal_strength=0.85, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "amber_emissive_1k", tint=(0.88, 0.62, 0.26), metallic=0.78, normal_strength=0.6, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.90, 0.94, 0.96, 1.0), alpha=0.35)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.68, 0.22, 1.0), strength=5.0)
    objs = []
    # Top hook at Z=0 -> hangs down into -Z (ceiling mount Y=0 in glTF!)
    objs.append(bc.create_torus_ring("Lantern_Hook", 0.026, 0.007, loc=(0, 0, -0.026), rot=(math.pi * 0.5, 0, 0), segs=16, mat=mat_accent))
    # 3 chain links
    for i, cz in enumerate((-0.056, -0.082, -0.108)):
        objs.append(bc.create_torus_ring(f"Lantern_Link_{i}", 0.016, 0.005, loc=(0, 0, cz), rot=(math.pi * 0.5, 0, (math.pi * 0.5) if (i % 2) else 0), segs=12, mat=mat_primary))
    # Lathe chimney vent & hood cap
    hood_prof = [
        (0.0, -0.118), (0.042, -0.122), (0.045, -0.145),
        (0.128, -0.195), (0.128, -0.205), (0.088, -0.205), (0.0, -0.185),
    ]
    objs.append(bc.create_lathe_profile("Lantern_ChimneyHood", hood_prof, segs=22, mat=mat_primary))
    # Ribbed bulged glass hurricane globe + glowing filament/flame inside
    globe_prof = [
        (0.068, -0.195), (0.092, -0.240), (0.095, -0.275), (0.072, -0.335), (0.0, -0.335)
    ]
    objs.append(bc.create_lathe_profile("Lantern_GlassGlobe", globe_prof, segs=22, mat=mat_glass))
    objs.append(bc.create_uv_sphere("Lantern_Flame", 0.027, (0, 0, -0.268), scale=(0.8, 0.8, 1.5), mat=mat_emissive))
    # Turned brass fuel reservoir + filler cap + wick knob
    tank_prof = [
        (0.0, -0.330), (0.080, -0.332), (0.112, -0.355),
        (0.114, -0.402), (0.098, -0.416), (0.0, -0.416),
    ]
    objs.append(bc.create_lathe_profile("Lantern_Tank", tank_prof, segs=22, mat=mat_accent))
    objs.append(bc.create_cylinder("Lantern_FillerCap", 0.016, 0.018, (0.078, 0.0, -0.332), segs=10, mat=mat_primary))
    objs.append(bc.create_cylinder("Lantern_WickKnob", 0.012, 0.032, (0.0, 0.092, -0.338), rot=(math.pi * 0.5, 0, 0), segs=10, mat=mat_primary))
    # 4 contoured wire guard cages from hood to tank
    for ang in (0, 90, 180, 270):
        r = math.radians(ang)
        c, s = math.cos(r), math.sin(r)
        objs.append(bc.create_tube_path(f"Lantern_Guard_{ang}", [
            (c * 0.088, s * 0.088, -0.200, 0.0055),
            (c * 0.110, s * 0.110, -0.265, 0.0055),
            (c * 0.100, s * 0.100, -0.355, 0.0055),
        ], segs=8, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "lantern_hanging.glb"), "ceiling", True)


def build_kettle():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", tint=(1.48, 1.50, 1.54), metallic=0.82, normal_strength=0.45, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", tint=(1.48, 0.36, 0.24), metallic=0.25, normal_strength=0.35, tex_size=512)
    mat_wood = bc.make_pbr_material("MAT_WOOD", "wood_planks_1k", metallic=0.0, normal_strength=0.7, tex_size=512)
    objs = []
    # Smooth curved bellied stove-top kettle lathe profile (resting at z=0)
    kettle_prof = [
        (0.0, 0.0), (0.102, 0.0), (0.108, 0.012), (0.104, 0.045),
        (0.092, 0.105), (0.072, 0.145), (0.064, 0.152), (0.0, 0.152),
    ]
    objs.append(bc.create_lathe_profile("Kettle_Body", kettle_prof, segs=28, mat=mat_primary))
    objs.append(bc.create_torus_ring("Kettle_Collar", 0.070, 0.008, loc=(0, 0, 0.150), segs=24, mat=mat_accent))
    # Domed lid + knob
    lid_prof = [(0.066, 0.152), (0.056, 0.168), (0.025, 0.174), (0.0, 0.175)]
    objs.append(bc.create_lathe_profile("Kettle_Lid", lid_prof, segs=24, mat=mat_accent))
    objs.append(bc.create_uv_sphere("Kettle_Knob", 0.017, (0, 0, 0.190), scale=(1, 1, 0.8), mat=mat_wood))
    # Curved tapered gooseneck spout on +Y side
    objs.append(bc.create_tube_path("Kettle_Spout", [
        (0.0, 0.088, 0.058, 0.022),
        (0.0, 0.125, 0.092, 0.018),
        (0.0, 0.145, 0.145, 0.014),
        (0.0, 0.164, 0.174, 0.012),
    ], segs=14, mat=mat_primary))
    objs.append(bc.create_cylinder("Kettle_WhistleTip", 0.016, 0.016, (0.0, 0.166, 0.178), rot=(math.radians(35), 0, 0), segs=12, mat=mat_accent))
    # Clean arched overhead bail handle attached to side lugs (never cuts through the lid!)
    for sx in (-0.084, 0.084):
        objs.append(bc.create_box(f"Kettle_Lug_{sx:.2f}", (0.018, 0.026, 0.028), (sx, 0.0, 0.132), bevel=0.004, mat=mat_accent))
    objs.append(bc.create_tube_path("Kettle_BailHandle", [
        (-0.084, 0.0, 0.138, 0.008),
        (-0.092, 0.0, 0.215, 0.008),
        (-0.055, 0.0, 0.258, 0.009),
        (0.0, 0.0, 0.266, 0.013),
        (0.055, 0.0, 0.258, 0.009),
        (0.092, 0.0, 0.215, 0.008),
        (0.084, 0.0, 0.138, 0.008),
    ], segs=10, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "kettle.glb"), "tabletop", True)


def build_soup_bowl_spoon():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "snow_clean_1k", tint=(0.98, 0.94, 0.85), metallic=0.0, normal_strength=0.08, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", tint=(1.35, 0.68, 0.20), metallic=0.0, normal_strength=0.35, tex_size=512)
    mat_wood = bc.make_pbr_material("MAT_WOOD", "wood_light_1k", metallic=0.0, normal_strength=0.65, tex_size=512)
    mat_herb = bc.make_pbr_material("MAT_HERB", "snow_clean_1k", tint=(0.35, 0.82, 0.30), metallic=0.0, normal_strength=0.15, tex_size=512)
    objs = []
    # True hollow ceramic bowl with foot ring & rounded lip
    bowl_prof = [
        (0.0, 0.0), (0.048, 0.0), (0.050, 0.010), (0.072, 0.025),
        (0.094, 0.058), (0.099, 0.078), (0.094, 0.082), (0.088, 0.078),
        (0.082, 0.055), (0.062, 0.025), (0.036, 0.014), (0.0, 0.014),
    ]
    objs.append(bc.create_lathe_profile("Bowl_HollowCeramic", bowl_prof, segs=28, mat=mat_primary))
    # Warm recessed soup surface + garnishes inside bowl
    objs.append(bc.create_cylinder("Bowl_Soup", 0.084, 0.010, (0, 0, 0.056), segs=24, mat=mat_accent))
    for i, (cx, cy, m) in enumerate([(-0.025, 0.02, mat_herb), (0.028, -0.018, mat_wood), (0.01, 0.035, mat_herb)]):
        objs.append(bc.create_cylinder(f"SoupGarnish_{i}", 0.010, 0.005, (cx, cy, 0.062), segs=8, mat=m))
    # Contoured wooden spoon resting naturally inside bowl against rim
    objs.append(bc.create_tube_path("Spoon_Stem", [
        (-0.018, -0.022, 0.048, 0.0045),
        (0.025, 0.028, 0.072, 0.0045),
        (0.065, 0.078, 0.096, 0.006),
        (0.085, 0.104, 0.108, 0.007),
    ], segs=8, mat=mat_wood))
    spoon_head = bc.create_uv_sphere("Spoon_Bowl", 0.018, (-0.026, -0.030, 0.046), scale=(0.82, 1.25, 0.42), segs=12, rings=8, mat=mat_wood)
    spoon_head.rotation_euler = (math.radians(-20), 0, math.radians(-38))
    objs.append(spoon_head)
    return bc.export_glb(objs, os.path.join(OUT_DIR, "soup_bowl_spoon.glb"), "tabletop", True)


def build_fire_extinguisher():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", tint=(1.65, 0.26, 0.20), metallic=0.35, normal_strength=0.45, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.78, normal_strength=0.65, tex_size=512)
    mat_label = bc.make_pbr_material("MAT_LABEL", "train_wall_2k", tint=(1.35, 1.32, 1.18), metallic=0.0, normal_strength=0.2, tex_size=512)
    mat_brass = bc.make_pbr_material("MAT_BRASS", "amber_emissive_1k", tint=(0.95, 0.72, 0.25), metallic=0.82, normal_strength=0.4, tex_size=512)
    objs = []
    # Smooth lathe domed pressure cylinder resting on base skirt at z=0
    tank_prof = [
        (0.0, 0.0), (0.084, 0.0), (0.084, 0.025), (0.082, 0.34),
        (0.074, 0.39), (0.052, 0.425), (0.026, 0.440), (0.026, 0.455), (0.0, 0.455),
    ]
    objs.append(bc.create_lathe_profile("Ext_Tank", tank_prof, segs=24, mat=mat_primary))
    # Printed instruction collar band
    objs.append(bc.create_cylinder("Ext_LabelBand", 0.0835, 0.14, (0, 0, 0.22), segs=24, mat=mat_label))
    # Valve assembly, twin squeeze handles, pull pin ring, mini pressure gauge
    objs.append(bc.create_cylinder("Ext_Valve", 0.024, 0.06, (0, 0, 0.48), segs=12, mat=mat_brass))
    objs.append(bc.create_box("Ext_CarryHandle", (0.020, 0.10, 0.018), (0, -0.032, 0.495), bevel=0.004, mat=mat_accent))
    trigger = bc.create_box("Ext_SqueezeLever", (0.022, 0.11, 0.018), (0, -0.036, 0.532), bevel=0.004, mat=mat_accent)
    trigger.rotation_euler = (math.radians(-16), 0, 0)
    objs.append(trigger)
    objs.append(bc.create_torus_ring("Ext_SafetyPin", 0.016, 0.0035, loc=(0.025, 0.0, 0.505), rot=(0, math.pi * 0.5, 0), segs=12, mat=mat_brass))
    objs.append(bc.create_cylinder("Ext_GaugeBezel", 0.020, 0.016, (0, 0.026, 0.485), rot=(math.pi * 0.5, 0, 0), segs=14, mat=mat_brass))
    objs.append(bc.create_cylinder("Ext_GaugeFace", 0.015, 0.006, (0, 0.034, 0.485), rot=(math.pi * 0.5, 0, 0), segs=14, mat=mat_label))
    # Curved rubber hose sweeping neatly down side + flared horn nozzle clipped to tank belt
    objs.append(bc.create_cylinder("Ext_HoseClip", 0.086, 0.020, (0, 0, 0.17), segs=24, mat=mat_accent))
    objs.append(bc.create_tube_path("Ext_Hose", [
        (0.020, 0.022, 0.475, 0.012),
        (0.088, 0.030, 0.440, 0.012),
        (0.104, 0.025, 0.340, 0.012),
        (0.098, 0.020, 0.220, 0.012),
        (0.092, 0.018, 0.150, 0.012),
    ], segs=10, mat=mat_accent))
    objs.append(bc.create_cone("Ext_Horn", 0.014, 0.034, 0.095, (0.092, 0.018, 0.105), rot=(math.pi, 0, 0), segs=14, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "fire_extinguisher.glb"), "floor", True)


def build_water_barrel_blue():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", tint=(0.45, 0.92, 1.78), metallic=0.12, normal_strength=0.6, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.72, normal_strength=0.6, tex_size=512)
    mat_brass = bc.make_pbr_material("MAT_BRASS", "amber_emissive_1k", tint=(0.95, 0.72, 0.25), metallic=0.82, normal_strength=0.4, tex_size=512)
    objs = []
    # Molded HDPE water barrel with recessed ribs and top clamping ring
    barrel_prof = [
        (0.0, 0.0), (0.268, 0.0), (0.280, 0.025), (0.282, 0.24),
        (0.292, 0.255), (0.282, 0.270), (0.282, 0.59),
        (0.292, 0.605), (0.282, 0.620), (0.280, 0.835),
        (0.268, 0.860), (0.255, 0.862), (0.255, 0.848), (0.0, 0.848),
    ]
    objs.append(bc.create_lathe_profile("Barrel_Body", barrel_prof, segs=28, mat=mat_primary))
    objs.append(bc.create_torus_ring("Barrel_ClampRing", 0.278, 0.014, loc=(0, 0, 0.842), segs=28, mat=mat_accent))
    for bx in (-0.12, 0.12):
        objs.append(bc.create_cylinder(f"Barrel_Bung_{bx:.2f}", 0.032, 0.028, (bx, 0.12, 0.858), segs=12, mat=mat_accent))
    # Brass ball-valve spigot with red/steel handle near base
    objs.append(bc.create_cylinder("Spigot_Neck", 0.018, 0.075, (0, 0.30, 0.12), rot=(math.pi * 0.5, 0, 0), segs=10, mat=mat_brass))
    objs.append(bc.create_cylinder("Spigot_Nozzle", 0.014, 0.040, (0, 0.335, 0.105), segs=10, mat=mat_brass))
    objs.append(bc.create_box("Spigot_Lever", (0.014, 0.055, 0.014), (0, 0.315, 0.145), bevel=0.003, mat=mat_accent))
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
