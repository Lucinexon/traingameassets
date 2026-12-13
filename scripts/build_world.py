#!/usr/bin/env python3
"""
Builds all 17 Procedural Station Kitbash & Exterior World assets in /assets/models/world/:
  Rails & Nature: track_segment_straight, pine_tree_snowy_01/02/03, telegraph_pole, snow_drift_mound
  Station & Props: station_platform_concrete, station_canopy_roof, ticket_booth_ruined,
                   freight_container_rusted, fuel_depot_tank, logging_cabin_shack,
                   station_lamp_post, wooden_pallet
  Interactive Loot Crates: loot_fuel_jerrycan, loot_supply_crate, loot_furniture_crate
"""
import os
import sys
import math
import json
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.abspath("scripts"))
import blender_common as bc

OUT_DIR = os.path.abspath("assets/models/world")
os.makedirs(OUT_DIR, exist_ok=True)


def build_track_segment_straight():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "snow_ballast_1k", metallic=0.0, normal_strength=0.95, tex_size=1024)
    mat_wood = bc.make_pbr_material("MAT_WOOD", "wood_planks_1k", tint=(0.58, 0.50, 0.44), metallic=0.0, normal_strength=0.9, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", tint=(1.2, 1.22, 1.25), metallic=0.82, normal_strength=0.8, tex_size=512)
    objs = []
    seg_len = 4.0
    # Trapezoidal snowy gravel ballast bed (minZ=0)
    bm = bmesh.new()
    verts = [
        (-1.55, -2.0, 0.0), (1.55, -2.0, 0.0), (1.20, -2.0, 0.14), (-1.20, -2.0, 0.14),
        (-1.55,  2.0, 0.0), (1.55,  2.0, 0.0), (1.20,  2.0, 0.14), (-1.20,  2.0, 0.14),
    ]
    bvs = [bm.verts.new(v) for v in verts]
    bm.faces.new((bvs[0], bvs[1], bvs[2], bvs[3]))
    bm.faces.new((bvs[5], bvs[4], bvs[7], bvs[6]))
    bm.faces.new((bvs[3], bvs[2], bvs[6], bvs[7]))
    bm.faces.new((bvs[0], bvs[3], bvs[7], bvs[4]))
    bm.faces.new((bvs[1], bvs[5], bvs[6], bvs[2]))
    bm.faces.new((bvs[0], bvs[4], bvs[5], bvs[1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("BallastBed")
    bm.to_mesh(m)
    bm.free()
    bed = bpy.data.objects.new("BallastBed", m)
    bpy.context.scene.collection.objects.link(bed)
    bc.set_smooth(bed, True)
    bc.uv_box_project(bed, scale=0.4)
    bc.assign_material(bed, mat_primary)
    objs.append(bed)

    # 8 Wooden Railway Ties (sleepers)
    for i in range(8):
        ty = -1.75 + i * 0.50
        objs.append(bc.create_box(f"Tie_{i}", (2.25, 0.22, 0.11), (0, ty, 0.16), bevel=0.012, mat=mat_wood))
        for sx in (-0.72, 0.72):
            objs.append(bc.create_box(f"TiePlate_{i}_{sx:.2f}", (0.18, 0.20, 0.02), (sx, ty, 0.22), bevel=0.004, mat=mat_accent))

    # 2 Steel I-profile Rails (standard 1.44m gauge at X=+-0.72)
    for sx in (-0.72, 0.72):
        objs.append(bc.create_box(f"RailFoot_{sx:.2f}", (0.12, seg_len, 0.025), (sx, 0, 0.24), bevel=0.004, mat=mat_accent))
        objs.append(bc.create_box(f"RailWeb_{sx:.2f}", (0.04, seg_len, 0.08), (sx, 0, 0.285), bevel=0.003, mat=mat_accent))
        objs.append(bc.create_box(f"RailHead_{sx:.2f}", (0.075, seg_len, 0.045), (sx, 0, 0.34), bevel=0.008, mat=mat_accent))

    return bc.export_glb(objs, os.path.join(OUT_DIR, "track_segment_straight.glb"), "floor", True, surface_z=0.3625)


def build_pine_tree(idx: int, height: float, lean_x: float = 0.0, tiers: int = 5):
    bc.reset_scene()
    mat_bark = bc.make_pbr_material("MAT_PRIMARY", "pine_bark_1k", metallic=0.0, normal_strength=1.0, tex_size=1024)
    mat_needles = bc.make_pbr_material("MAT_ACCENT", "pine_needles_1k", metallic=0.0, normal_strength=0.95, tex_size=1024)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.6, tex_size=512)
    objs = []
    trunk_h = height * 0.65
    trunk = bc.create_cone("Tree_Trunk", 0.22, 0.09, trunk_h, (lean_x*0.3, 0, trunk_h*0.5), segs=12, mat=mat_bark)
    trunk.rotation_euler = (0, lean_x * 0.05, 0)
    objs.append(trunk)

    base_z = height * 0.22
    step_z = (height * 0.72) / tiers
    for t in range(tiers):
        frac = t / max(1, tiers - 1)
        r = (1.35 - frac * 0.85) * (height / 5.5)
        cone_h = step_z * 1.45
        cz = base_z + t * step_z + cone_h * 0.38
        cx = lean_x * frac * 0.35
        bough = bc.create_cone(f"PineTier_{t}", r, r * 0.12, cone_h, (cx, 0, cz), segs=14, mat=mat_needles)
        bough.rotation_euler = (0, 0, t * 0.45)
        objs.append(bough)
        # Chunky snow mantle on upper slope of each bough tier
        snow_cap = bc.create_cone(f"SnowCap_{t}", r * 0.84, r * 0.08, cone_h * 0.58, (cx, 0, cz + cone_h * 0.24), segs=14, mat=mat_snow)
        snow_cap.rotation_euler = (0, 0, t * 0.45)
        objs.append(snow_cap)

    return bc.export_glb(objs, os.path.join(OUT_DIR, f"pine_tree_snowy_0{idx}.glb"), "floor", True)


def build_telegraph_pole():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "pine_bark_1k", tint=(1.1, 1.0, 0.9), metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.7, normal_strength=0.6, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.62, 0.88, 0.86, 1.0), alpha=0.65)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.5, tex_size=512)
    objs = []
    objs.append(bc.create_cylinder("Pole_Main", 0.14, 6.2, (0, 0, 3.1), segs=14, bevel=0.01, mat=mat_primary))
    for cz in (5.2, 5.75):
        objs.append(bc.create_box(f"CrossArm_{cz:.2f}", (1.55, 0.11, 0.11), (0, 0.10, cz), bevel=0.01, mat=mat_primary))
        objs.append(bc.create_box(f"CrossArmSnow_{cz:.2f}", (1.52, 0.10, 0.03), (0, 0.10, cz + 0.065), bevel=0.01, mat=mat_snow))
        for ix in (-0.64, -0.32, 0.32, 0.64):
            objs.append(bc.create_cylinder(f"Pin_{cz}_{ix}", 0.015, 0.08, (ix, 0.10, cz + 0.09), segs=8, mat=mat_accent))
            objs.append(bc.create_cylinder(f"Insulator_{cz}_{ix}", 0.032, 0.06, (ix, 0.10, cz + 0.13), segs=10, mat=mat_glass))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "telegraph_pole.glb"), "floor", True)


def build_snow_drift_mound():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "snow_clean_1k", metallic=0.0, normal_strength=0.8, tex_size=1024)
    objs = []
    # Layered organic snow mound
    m1 = bc.create_uv_sphere("Drift_Main", 1.2, (0, 0, 0.0), scale=(1.5, 0.95, 0.38), segs=24, rings=14, mat=mat_primary)
    m2 = bc.create_uv_sphere("Drift_Side", 0.85, (0.85, 0.15, 0.0), scale=(1.2, 0.85, 0.28), segs=20, rings=12, mat=mat_primary)
    # Flatten bottom below z=0
    for m in (m1, m2):
        for v in m.data.vertices:
            if v.co.z < 0:
                v.co.z = 0.0
    objs.extend([m1, m2])
    return bc.export_glb(objs, os.path.join(OUT_DIR, "snow_drift_mound.glb"), "floor", True)


def build_station_platform_concrete():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "concrete_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_amber_1k", tint=(1.35, 1.15, 0.35), metallic=0.0, normal_strength=0.6, tex_size=512)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.5, tex_size=512)
    objs = []
    h = 0.96
    objs.append(bc.create_box("Platform_Base", (3.2, 6.0, h - 0.08), (0, 0, (h - 0.08)*0.5), bevel=0.02, mat=mat_primary))
    objs.append(bc.create_box("Platform_TopSlab", (3.36, 6.04, 0.10), (0, 0, h - 0.05), bevel=0.015, mat=mat_primary))
    # Safety edge tactile warning strip along track side (-X)
    objs.append(bc.create_box("Platform_SafetyEdge", (0.24, 6.02, 0.018), (-1.48, 0, h + 0.005), bevel=0.005, mat=mat_accent))
    # Subtle snow patches along back edge
    objs.append(bc.create_box("Platform_SnowPatch", (0.85, 5.4, 0.03), (1.10, 0, h + 0.012), bevel=0.012, mat=mat_snow))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "station_platform_concrete.glb"), "floor", True, surface_z=h)


def build_station_canopy_roof():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_riveted_2k", metallic=0.4, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.75, normal_strength=0.8, tex_size=512)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.5, tex_size=512)
    objs = []
    # Two cast-iron support columns
    for sy in (-2.1, 2.1):
        objs.append(bc.create_cylinder(f"Column_Foot_{sy}", 0.16, 0.35, (0, sy, 0.175), segs=12, mat=mat_accent))
        objs.append(bc.create_cylinder(f"Column_Shaft_{sy}", 0.095, 2.85, (0, sy, 1.65), segs=14, mat=mat_accent))
        for sx in (-1, 1):
            brace = bc.create_box(f"Brace_{sy}_{sx}", (1.1, 0.07, 0.08), (sx * 0.52, sy, 2.85), bevel=0.008, mat=mat_accent)
            brace.rotation_euler = (0, sx * math.radians(-22), 0)
            objs.append(brace)
    # Butterfly/sloped canopy roof + snow blanket
    for sx in (-1, 1):
        wing = bc.create_box(f"CanopyWing_{sx}", (1.55, 6.2, 0.08), (sx * 0.76, 0, 3.16), bevel=0.012, mat=mat_primary)
        wing.rotation_euler = (0, sx * math.radians(-8), 0)
        objs.append(wing)
        snow = bc.create_box(f"CanopySnow_{sx}", (1.48, 6.1, 0.05), (sx * 0.76, 0, 3.22), bevel=0.018, mat=mat_snow)
        snow.rotation_euler = (0, sx * math.radians(-8), 0)
        objs.append(snow)
    objs.append(bc.create_box("Canopy_RidgeBeam", (0.22, 6.22, 0.16), (0, 0, 3.06), bevel=0.01, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "station_canopy_roof.glb"), "floor", True)


def build_ticket_booth_ruined():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.95, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_rusted_1k", metallic=0.35, normal_strength=0.9, tex_size=1024)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.72, 0.84, 0.90, 1.0), alpha=0.45)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.6, tex_size=512)
    objs = []
    # Base floor + lower walls (2.2m x 1.8m)
    objs.append(bc.create_box("Booth_Base", (2.25, 1.85, 0.16), (0, 0, 0.08), bevel=0.015, mat=mat_primary))
    objs.append(bc.create_box("Booth_WallB", (2.15, 0.12, 2.25), (0, -0.84, 1.28), bevel=0.01, mat=mat_primary))
    for sx in (-1.02, 1.02):
        objs.append(bc.create_box(f"Booth_WallS_{sx}", (0.12, 1.76, 2.25), (sx, 0, 1.28), bevel=0.01, mat=mat_primary))
    # Front ticket counter + window frame + broken planks
    objs.append(bc.create_box("Booth_FrontLow", (2.15, 0.12, 1.05), (0, 0.84, 0.68), bevel=0.01, mat=mat_primary))
    objs.append(bc.create_box("Booth_CounterLedge", (1.45, 0.36, 0.05), (0, 0.88, 1.22), bevel=0.01, mat=mat_primary))
    for sx in (-0.75, 0.75):
        objs.append(bc.create_box(f"Booth_FrontPil_{sx}", (0.55, 0.12, 1.20), (sx, 0.84, 1.80), bevel=0.01, mat=mat_primary))
    objs.append(bc.create_box("Booth_FrontHeader", (2.15, 0.12, 0.36), (0, 0.84, 2.22), bevel=0.01, mat=mat_primary))
    # Ticket grille bars & broken glass
    objs.append(bc.create_box("Booth_Glass", (0.95, 0.02, 0.82), (0, 0.84, 1.66), bevel=0.004, mat=mat_glass))
    for bx in (-0.30, -0.15, 0.0, 0.15, 0.30):
        objs.append(bc.create_cylinder(f"Booth_Bar_{bx:.2f}", 0.010, 0.84, (bx, 0.86, 1.66), segs=8, mat=mat_accent))
    # Boarded-up weathered plank across window
    plank = bc.create_box("Booth_BoardedPlank", (1.28, 0.035, 0.16), (0.04, 0.92, 1.56), bevel=0.008, mat=mat_primary)
    plank.rotation_euler = (0, math.radians(-11), 0)
    objs.append(plank)
    # Sloped rusted roof + snow drift
    roof = bc.create_box("Booth_Roof", (2.55, 2.25, 0.10), (0, 0.05, 2.46), bevel=0.015, mat=mat_accent)
    roof.rotation_euler = (math.radians(8), 0, 0)
    objs.append(roof)
    snow = bc.create_box("Booth_RoofSnow", (2.48, 2.15, 0.08), (0, 0.05, 2.54), bevel=0.025, mat=mat_snow)
    snow.rotation_euler = (math.radians(8), 0, 0)
    objs.append(snow)
    return bc.export_glb(objs, os.path.join(OUT_DIR, "ticket_booth_ruined.glb"), "floor", True)


def build_freight_container_rusted():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_rusted_1k", metallic=0.45, normal_strength=1.0, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.75, normal_strength=0.8, tex_size=512)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.5, tex_size=512)
    objs = []
    w, l, h = 2.44, 6.06, 2.59
    objs.append(bc.create_box("Container_Core", (w - 0.06, l - 0.06, h - 0.06), (0, 0, h*0.5), bevel=0.015, mat=mat_primary, uv_scale=0.5))
    # Corner frame beams & castings
    for sx in (-w*0.5 + 0.07, w*0.5 - 0.07):
        for sy in (-l*0.5 + 0.07, l*0.5 - 0.07):
            objs.append(bc.create_box(f"CornerPost_{sx:.2f}_{sy:.2f}", (0.14, 0.14, h), (sx, sy, h*0.5), bevel=0.012, mat=mat_accent))
    # Corrugated side ribs
    for ri in range(-9, 10):
        ry = ri * 0.28
        for sx in (-w*0.5 + 0.02, w*0.5 - 0.02):
            objs.append(bc.create_box(f"SideRib_{sx:.2f}_{ri}", (0.05, 0.12, h - 0.24), (sx, ry, h*0.5), bevel=0.008, mat=mat_primary))
    # Locking door bars on front (+Y)
    for bx in (-0.75, -0.35, 0.35, 0.75):
        objs.append(bc.create_cylinder(f"LockBar_{bx:.2f}", 0.022, h - 0.28, (bx, l*0.5 + 0.01, h*0.5), segs=8, mat=mat_accent))
    # Top snow dusting
    objs.append(bc.create_box("Container_RoofSnow", (w - 0.18, l - 0.18, 0.06), (0, 0, h + 0.01), bevel=0.02, mat=mat_snow))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "freight_container_rusted.glb"), "floor", True)


def build_fuel_depot_tank():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_riveted_2k", metallic=0.45, normal_strength=0.95, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "concrete_1k", metallic=0.0, normal_strength=0.85, tex_size=512)
    mat_dark = bc.make_pbr_material("MAT_DARK", "steel_dark_1k", metallic=0.75, normal_strength=0.7, tex_size=512)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.5, tex_size=512)
    objs = []
    # Concrete cradle piers
    for sy in (-1.2, 1.2):
        objs.append(bc.create_box(f"Cradle_{sy:.1f}", (1.6, 0.42, 0.75), (0, sy, 0.375), bevel=0.02, mat=mat_accent))
    # Horizontal cylindrical fuel tank
    objs.append(bc.create_cylinder("FuelTank_Body", 0.92, 3.6, (0, 0, 1.48), rot=(math.pi*0.5, 0, 0), segs=28, bevel=0.04, mat=mat_primary))
    # Top fill hatch & snow cap
    objs.append(bc.create_cylinder("FuelTank_Hatch", 0.26, 0.18, (0, 0.4, 2.44), segs=16, mat=mat_dark))
    objs.append(bc.create_box("FuelTank_SnowCap", (0.95, 3.2, 0.07), (0, 0, 2.40), bevel=0.03, mat=mat_snow))
    # Side steel ladder & valve pipe
    for lx in (0.98,):
        for ly in (-0.22, 0.22):
            objs.append(bc.create_cylinder(f"TankLadder_{ly:.2f}", 0.02, 2.2, (lx, ly, 1.1), segs=8, mat=mat_dark))
        for rz in range(1, 7):
            objs.append(bc.create_cylinder(f"TankRung_{rz}", 0.015, 0.44, (lx, 0, rz * 0.32), rot=(math.pi*0.5, 0, 0), segs=8, mat=mat_dark))
    objs.append(bc.create_cylinder("FuelTank_Pipe", 0.055, 0.95, (0, 1.95, 1.05), segs=12, mat=mat_dark))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "fuel_depot_tank.glb"), "floor", True)


def build_logging_cabin_shack():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.95, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_rusted_1k", metallic=0.3, normal_strength=0.85, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.86, 0.90, 0.94, 1.0), alpha=0.45)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.72, 0.28, 1.0), strength=2.4)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.6, tex_size=512)
    objs = []
    # Cabin shell (4.2m wide x 3.8m deep x 2.4m eaves)
    objs.append(bc.create_box("Cabin_Deck", (4.4, 4.6, 0.18), (0, 0.25, 0.09), bevel=0.015, mat=mat_primary))
    objs.append(bc.create_box("Cabin_Body", (4.0, 3.4, 2.30), (0, -0.20, 1.33), bevel=0.02, mat=mat_primary, uv_scale=0.5))
    # Front wooden door + glowing window
    objs.append(bc.create_box("Cabin_Door", (0.92, 0.08, 1.92), (-0.75, 1.52, 1.14), bevel=0.012, mat=mat_accent))
    objs.append(bc.create_box("Cabin_WinFrame", (0.98, 0.10, 0.88), (0.82, 1.52, 1.48), bevel=0.012, mat=mat_primary))
    objs.append(bc.create_box("Cabin_WinGlass", (0.84, 0.04, 0.74), (0.82, 1.54, 1.48), bevel=0.004, mat=mat_emissive))
    # Porch posts
    for px in (-1.95, 1.95):
        objs.append(bc.create_cylinder(f"PorchPost_{px:.2f}", 0.075, 2.25, (px, 2.35, 1.30), segs=10, mat=mat_primary))
    # Pitched roof + snow mantle
    for sgn in (-1, 1):
        sl = bc.create_box(f"RoofSlope_{sgn}", (2.55, 4.9, 0.12), (sgn * 1.12, 0.22, 2.92), bevel=0.015, mat=mat_accent)
        sl.rotation_euler = (0, sgn * math.radians(26), 0)
        objs.append(sl)
        sn = bc.create_box(f"RoofSnow_{sgn}", (2.48, 4.82, 0.10), (sgn * 1.12, 0.22, 3.01), bevel=0.025, mat=mat_snow)
        sn.rotation_euler = (0, sgn * math.radians(26), 0)
        objs.append(sn)
    # Chimney pipe
    objs.append(bc.create_cylinder("Cabin_Chimney", 0.12, 1.25, (-1.1, -0.8, 3.4), segs=14, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "logging_cabin_shack.glb"), "floor", True)


def build_station_lamp_post():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.8, normal_strength=0.8, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.94, 0.96, 0.98, 1.0), alpha=0.40)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.78, 0.34, 1.0), strength=5.5)
    objs = []
    objs.append(bc.create_cylinder("Lamp_Plinth", 0.20, 0.48, (0, 0, 0.24), segs=16, bevel=0.015, mat=mat_primary))
    objs.append(bc.create_cylinder("Lamp_Pole", 0.065, 3.4, (0, 0, 2.15), segs=14, mat=mat_primary))
    objs.append(bc.create_cylinder("Lamp_Arm", 0.035, 0.65, (0, 0.28, 3.92), rot=(math.radians(70), 0, 0), segs=10, mat=mat_primary))
    objs.append(bc.create_cone("Lamp_Hood", 0.24, 0.08, 0.12, (0, 0.56, 3.94), segs=18, mat=mat_primary))
    objs.append(bc.create_cylinder("Lamp_Globe", 0.14, 0.24, (0, 0.56, 3.76), segs=16, bevel=0.01, mat=mat_glass))
    objs.append(bc.create_uv_sphere("Lamp_Bulb", 0.06, (0, 0.56, 3.78), mat=mat_emissive))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "station_lamp_post.glb"), "floor", True)


def build_wooden_pallet():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.95, tex_size=512)
    objs = []
    h = 0.14
    for sx in (-0.48, 0.0, 0.48):
        objs.append(bc.create_box(f"Stringer_{sx:.2f}", (0.08, 1.00, 0.09), (sx, 0, 0.07), bevel=0.006, mat=mat_primary))
        objs.append(bc.create_box(f"BotSlat_{sx:.2f}", (0.12, 1.00, 0.025), (sx, 0, 0.0125), bevel=0.004, mat=mat_primary))
    for i in range(5):
        sy = -0.42 + i * 0.21
        objs.append(bc.create_box(f"TopDeck_{i}", (1.20, 0.14, 0.025), (0, sy, h - 0.0125), bevel=0.005, mat=mat_primary))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "wooden_pallet.glb"), "floor", True, surface_z=h)


def build_loot_fuel_jerrycan():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_rusted_1k", tint=(1.32, 0.32, 0.24), metallic=0.45, normal_strength=0.75, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.7, normal_strength=0.6, tex_size=512)
    objs = []
    objs.append(bc.create_box("Jerrycan_Body", (0.18, 0.34, 0.42), (0, 0, 0.21), bevel=0.025, mat=mat_primary))
    # Carry handles on top
    for hx in (-0.055, 0.0, 0.055):
        objs.append(bc.create_box(f"HandleBar_{hx:.3f}", (0.022, 0.18, 0.045), (hx, -0.04, 0.44), bevel=0.006, mat=mat_primary))
    # Cap + angled pour spout
    spout = bc.create_cylinder("Jerrycan_Spout", 0.024, 0.09, (0, 0.12, 0.44), rot=(math.radians(28), 0, 0), segs=12, mat=mat_accent)
    objs.append(spout)
    return bc.export_glb(objs, os.path.join(OUT_DIR, "loot_fuel_jerrycan.glb"), "floor", True)


def build_loot_crate(model_id: str, size: tuple, tint: tuple, has_straps: bool):
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", tint=tint, metallic=0.0, normal_strength=0.95, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.7, normal_strength=0.7, tex_size=512)
    w, d, h = size
    objs = []
    objs.append(bc.create_box(f"{model_id}_Core", (w - 0.04, d - 0.04, h - 0.04), (0, 0, h*0.5), bevel=0.01, mat=mat_primary))
    # Corner frame cleats
    for sx in (-w*0.5 + 0.035, w*0.5 - 0.035):
        for sy in (-d*0.5 + 0.035, d*0.5 - 0.035):
            objs.append(bc.create_box(f"{model_id}_Corner_{sx:.2f}_{sy:.2f}", (0.07, 0.07, h), (sx, sy, h*0.5), bevel=0.008, mat=mat_primary))
    # Top & bottom horizontal rim cleats
    for rz in (0.04, h - 0.04):
        objs.append(bc.create_box(f"{model_id}_RimX_{rz:.2f}", (w, d, 0.075), (0, 0, rz), bevel=0.008, mat=mat_primary))
    # Metal corner brackets & front latch
    objs.append(bc.create_box(f"{model_id}_Latch", (0.10, 0.03, 0.12), (0, d*0.5 + 0.005, h - 0.08), bevel=0.005, mat=mat_accent))
    if has_straps:
        for sx in (-w*0.28, w*0.28):
            objs.append(bc.create_box(f"{model_id}_Strap_{sx:.2f}", (0.04, d + 0.015, h + 0.01), (sx, 0, h*0.5), bevel=0.004, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, f"{model_id}.glb"), "floor", True, surface_z=h)


def main():
    meta = {}
    meta["track_segment_straight"] = build_track_segment_straight()
    meta["pine_tree_snowy_01"] = build_pine_tree(1, 5.8, lean_x=0.0, tiers=5)
    meta["pine_tree_snowy_02"] = build_pine_tree(2, 4.3, lean_x=0.55, tiers=3)
    meta["pine_tree_snowy_03"] = build_pine_tree(3, 7.2, lean_x=-0.15, tiers=7)
    meta["telegraph_pole"] = build_telegraph_pole()
    meta["snow_drift_mound"] = build_snow_drift_mound()

    meta["station_platform_concrete"] = build_station_platform_concrete()
    meta["station_canopy_roof"] = build_station_canopy_roof()
    meta["ticket_booth_ruined"] = build_ticket_booth_ruined()
    meta["freight_container_rusted"] = build_freight_container_rusted()
    meta["fuel_depot_tank"] = build_fuel_depot_tank()
    meta["logging_cabin_shack"] = build_logging_cabin_shack()
    meta["station_lamp_post"] = build_station_lamp_post()
    meta["wooden_pallet"] = build_wooden_pallet()

    meta["loot_fuel_jerrycan"] = build_loot_fuel_jerrycan()
    meta["loot_supply_crate"] = build_loot_crate("loot_supply_crate", (0.68, 0.52, 0.48), (1.05, 1.0, 0.92), has_straps=False)
    meta["loot_furniture_crate"] = build_loot_crate("loot_furniture_crate", (1.12, 0.84, 0.78), (0.92, 0.98, 0.88), has_straps=True)

    with open(os.path.join(OUT_DIR, "_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)


if __name__ == "__main__":
    main()
