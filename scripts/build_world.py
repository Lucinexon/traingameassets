#!/usr/bin/env python3
"""
Builds and deeply polishes all 17 Procedural Station Kitbash & Exterior World assets in /assets/models/world/:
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
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", tint=(1.25, 1.28, 1.32), metallic=0.82, normal_strength=0.75, tex_size=512)
    objs = []
    seg_len = 4.0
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

    for i in range(8):
        ty = -1.75 + i * 0.50
        objs.append(bc.create_box(f"Tie_{i}", (2.25, 0.22, 0.11), (0, ty, 0.16), bevel=0.012, mat=mat_wood))
        for sx in (-0.72, 0.72):
            objs.append(bc.create_box(f"TiePlate_{i}_{sx:.2f}", (0.18, 0.20, 0.02), (sx, ty, 0.22), bevel=0.004, mat=mat_accent))
            for sp_x in (-0.065, 0.065):
                objs.append(bc.create_box(f"Spike_{i}_{sx:.2f}_{sp_x:.2f}", (0.02, 0.02, 0.022), (sx + sp_x, ty, 0.238), bevel=0.003, mat=mat_accent))

    for sx in (-0.72, 0.72):
        objs.append(bc.create_box(f"RailFoot_{sx:.2f}", (0.12, seg_len, 0.025), (sx, 0, 0.24), bevel=0.004, mat=mat_accent))
        objs.append(bc.create_box(f"RailWeb_{sx:.2f}", (0.04, seg_len, 0.08), (sx, 0, 0.285), bevel=0.003, mat=mat_accent))
        objs.append(bc.create_box(f"RailHead_{sx:.2f}", (0.075, seg_len, 0.045), (sx, 0, 0.34), bevel=0.008, mat=mat_accent))
        # Splice fishplates at rail joints
        for jy in (-1.88, 1.88):
            objs.append(bc.create_box(f"Fishplate_{sx:.2f}_{jy:.2f}", (0.068, 0.22, 0.055), (sx, jy, 0.285), bevel=0.004, mat=mat_accent))

    return bc.export_glb(objs, os.path.join(OUT_DIR, "track_segment_straight.glb"), "floor", True, surface_z=0.3625)


def _create_jagged_pine_bough(name: str, r_outer: float, height: float, loc: tuple, n_lobes: int, rot_z: float, seed_off: float, mat_needles, mat_snow):
    """Creates a sculpted drooping star-lobed evergreen pine tier with clinging top snow cap."""
    objs = []
    segs = n_lobes * 2
    bm = bmesh.new()
    top_v = bm.verts.new((0.0, 0.0, height))
    ring_mid = []
    ring_bot = []
    for i in range(segs):
        a = (2.0 * math.pi * i / segs) + rot_z
        is_tip = (i % 2 == 0)
        jitter = 1.0 + 0.10 * math.sin(i * 2.3 + seed_off)
        rr = (r_outer if is_tip else r_outer * 0.56) * jitter
        z_droop = (-height * 0.14 if is_tip else 0.04 * height)
        ring_bot.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, z_droop)))
        ring_mid.append(bm.verts.new((math.cos(a) * rr * 0.54, math.sin(a) * rr * 0.54, height * 0.50)))
    center_bot = bm.verts.new((0.0, 0.0, height * 0.08))
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((top_v, ring_mid[i], ring_mid[ni]))
        bm.faces.new((ring_mid[i], ring_bot[i], ring_bot[ni], ring_mid[ni]))
        bm.faces.new((ring_bot[ni], ring_bot[i], center_bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    bough = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(bough)
    bough.location = loc
    bc.set_smooth(bough, False)  # crisp faceted stylized pine boughs!
    bc.uv_box_project(bough, scale=1.2)
    bc.assign_material(bough, mat_needles)
    objs.append(bough)

    # Irregular top-mantle snow blanket with rounded shoulder conforming to the star lobes
    sbm = bmesh.new()
    s_top = sbm.verts.new((0.0, 0.0, height * 0.96))
    s_mid = []
    s_bot = []
    for i in range(segs):
        a = (2.0 * math.pi * i / segs) + rot_z
        is_tip = (i % 2 == 0)
        jitter = 1.0 + 0.08 * math.sin(i * 2.3 + seed_off)
        rr = (r_outer * 0.88 if is_tip else r_outer * 0.48) * jitter
        zz = (height * 0.14 if is_tip else height * 0.30)
        s_mid.append(sbm.verts.new((math.cos(a) * rr * 0.40, math.sin(a) * rr * 0.40, height * 0.72)))
        s_bot.append(sbm.verts.new((math.cos(a) * rr, math.sin(a) * rr, zz)))
    s_ctr = sbm.verts.new((0.0, 0.0, height * 0.25))
    for i in range(segs):
        ni = (i + 1) % segs
        sbm.faces.new((s_top, s_mid[i], s_mid[ni]))
        sbm.faces.new((s_mid[i], s_bot[i], s_bot[ni], s_mid[ni]))
        sbm.faces.new((s_bot[ni], s_bot[i], s_ctr))
    bmesh.ops.recalc_face_normals(sbm, faces=sbm.faces)
    sm = bpy.data.meshes.new(f"{name}_Snow")
    sbm.to_mesh(sm)
    sbm.free()
    snow = bpy.data.objects.new(f"{name}_Snow", sm)
    bpy.context.scene.collection.objects.link(snow)
    snow.location = (loc[0], loc[1], loc[2] + 0.02)
    bc.set_smooth(snow, True)
    bc.uv_box_project(snow, scale=1.2)
    bc.assign_material(snow, mat_snow)
    objs.append(snow)
    return objs


def build_pine_tree(idx: int, height: float, lean_x: float = 0.0, tiers: int = 6):
    bc.reset_scene()
    mat_bark = bc.make_pbr_material("MAT_PRIMARY", "pine_bark_1k", metallic=0.0, normal_strength=1.0, tex_size=1024)
    mat_needles = bc.make_pbr_material("MAT_ACCENT", "pine_needles_1k", metallic=0.0, normal_strength=0.95, tex_size=1024)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.45, tex_size=512)
    objs = []
    # Flared trunk & exposed roots at base z=0
    trunk_prof = [
        (0.0, 0.0), (0.34, 0.0), (0.24, 0.35),
        (0.18, height * 0.35), (0.11, height * 0.70), (0.04, height * 0.92), (0.0, height * 0.95),
    ]
    trunk = bc.create_lathe_profile("Tree_Trunk", trunk_prof, segs=12, mat=mat_bark, uv_scale=0.8)
    trunk.rotation_euler = (0, lean_x * 0.05, 0)
    objs.append(trunk)

    base_z = height * 0.18
    span_z = height * 0.78
    for t in range(tiers):
        frac = t / max(1, tiers - 1)
        r = (1.52 - frac * 1.05) * (height / 5.8)
        b_h = (span_z / tiers) * 1.55
        cz = base_z + frac * span_z * 0.85
        cx = lean_x * frac * 0.32
        objs.extend(_create_jagged_pine_bough(
            f"PineTier_{t}", r, b_h, (cx, 0, cz),
            n_lobes=7 if t < 3 else 6,
            rot_z=t * 0.55 + idx * 0.7,
            seed_off=idx * 3.1 + t,
            mat_needles=mat_needles, mat_snow=mat_snow,
        ))
    return bc.export_glb(objs, os.path.join(OUT_DIR, f"pine_tree_snowy_0{idx}.glb"), "floor", True)


def build_telegraph_pole():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "pine_bark_1k", tint=(1.1, 1.0, 0.9), metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.72, normal_strength=0.6, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.62, 0.88, 0.86, 1.0), alpha=0.65)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.4, tex_size=512)
    objs = []
    objs.append(bc.create_cylinder("Pole_Main", 0.14, 6.2, (0, 0, 3.1), segs=14, bevel=0.01, mat=mat_primary))
    # Climbing step pegs
    for i, pz in enumerate([1.8, 2.3, 2.8, 3.3, 3.8, 4.3, 4.8]):
        sgn = -1 if i % 2 == 0 else 1
        objs.append(bc.create_cylinder(f"StepPeg_{i}", 0.012, 0.16, (sgn * 0.18, 0, pz), rot=(0, math.pi * 0.5, 0), segs=8, mat=mat_accent))
    for cz in (5.2, 5.75):
        objs.append(bc.create_box(f"CrossArm_{cz:.2f}", (1.60, 0.11, 0.11), (0, 0.10, cz), bevel=0.01, mat=mat_primary))
        objs.append(bc.create_box(f"CrossArmSnow_{cz:.2f}", (1.56, 0.10, 0.032), (0, 0.10, cz + 0.068), bevel=0.012, mat=mat_snow))
        for sgn in (-1, 1):
            brace = bc.create_box(f"ArmBrace_{cz:.2f}_{sgn}", (0.48, 0.03, 0.035), (sgn * 0.26, 0.06, cz - 0.18), bevel=0.004, mat=mat_accent)
            brace.rotation_euler = (0, sgn * math.radians(-38), 0)
            objs.append(brace)
        for ix in (-0.66, -0.33, 0.33, 0.66):
            objs.append(bc.create_cylinder(f"Pin_{cz}_{ix}", 0.015, 0.08, (ix, 0.10, cz + 0.09), segs=8, mat=mat_accent))
            objs.append(bc.create_cylinder(f"Insulator_{cz}_{ix}", 0.032, 0.065, (ix, 0.10, cz + 0.135), segs=10, mat=mat_glass))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "telegraph_pole.glb"), "floor", True)


def build_snow_drift_mound():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "snow_clean_1k", metallic=0.0, normal_strength=0.65, tex_size=1024)
    objs = []
    # Organic polar-grid wind-swept sastrugi snow drift (zero rectangular corners!)
    bm = bmesh.new()
    n_rings, n_segs = 10, 28
    rx, ry = 1.55, 0.92
    center_v = bm.verts.new((0.0, 0.0, 0.44))
    rings = []
    for ir in range(1, n_rings + 1):
        u = ir / float(n_rings)
        row = []
        for iseg in range(n_segs):
            a = 2.0 * math.pi * iseg / n_segs
            lobe = 1.0 + 0.12 * math.sin(2.0 * a + 0.6) + 0.06 * math.cos(3.0 * a)
            px = math.cos(a) * u * rx * lobe
            py = math.sin(a) * u * ry * lobe
            if ir == n_rings:
                pz = 0.0
            else:
                falloff = math.cos(u * math.pi * 0.5) ** 1.35
                crest = 1.0 + 0.18 * math.sin(u * math.pi) * math.cos(a - 0.35)
                pz = 0.44 * falloff * crest
            row.append(bm.verts.new((px, py, pz)))
        rings.append(row)
    for iseg in range(n_segs):
        ns = (iseg + 1) % n_segs
        bm.faces.new((center_v, rings[0][iseg], rings[0][ns]))
    for ir in range(len(rings) - 1):
        for iseg in range(n_segs):
            ns = (iseg + 1) % n_segs
            bm.faces.new((rings[ir][iseg], rings[ir + 1][iseg], rings[ir + 1][ns], rings[ir][ns]))
    # Cap bottom cleanly at z=0
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("SnowDrift_WindSculpted")
    bm.to_mesh(m)
    bm.free()
    drift = bpy.data.objects.new("SnowDrift_WindSculpted", m)
    bpy.context.scene.collection.objects.link(drift)
    bc.set_smooth(drift, True)
    bc.uv_box_project(drift, scale=0.45)
    bc.assign_material(drift, mat_primary)
    objs.append(drift)
    return bc.export_glb(objs, os.path.join(OUT_DIR, "snow_drift_mound.glb"), "floor", True)


def build_station_platform_concrete():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "concrete_1k", metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "snow_clean_1k", tint=(1.05, 0.82, 0.18), metallic=0.0, normal_strength=0.25, tex_size=512)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.45, tex_size=512)
    objs = []
    h = 0.96
    objs.append(bc.create_box("Platform_Base", (3.2, 6.0, h - 0.10), (0, 0, (h - 0.10) * 0.5), bevel=0.02, mat=mat_primary))
    # 3 concrete coping deck slabs with clean expansion joints
    for sy in (-2.0, 0.0, 2.0):
        objs.append(bc.create_box(f"Platform_Slab_{sy:.1f}", (3.36, 1.97, 0.11), (0, sy, h - 0.055), bevel=0.015, mat=mat_primary))
    # Yellow tactile safety curb + raised warning studs along track side (-X)
    objs.append(bc.create_box("Platform_SafetyEdge", (0.24, 5.96, 0.016), (-1.48, 0, h + 0.005), bevel=0.005, mat=mat_accent))
    for i in range(18):
        sy = -2.7 + i * (5.4 / 17.0)
        objs.append(bc.create_cylinder(f"TactileDome_{i}", 0.032, 0.010, (-1.48, sy, h + 0.015), segs=8, mat=mat_accent))
    # Soft organic snow drift bank along rear edge (+X)
    objs.append(bc.create_cushion_mesh("Platform_SnowBank", (0.78, 5.4, 0.08), loc=(1.15, 0, h + 0.025), crown=0.035, mat=mat_snow))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "station_platform_concrete.glb"), "floor", True, surface_z=h)


def build_station_canopy_roof():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_riveted_2k", metallic=0.42, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.78, normal_strength=0.75, tex_size=512)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.45, tex_size=512)
    objs = []
    for sy in (-2.1, 2.1):
        objs.append(bc.create_cylinder(f"Column_Foot_{sy}", 0.17, 0.36, (0, sy, 0.18), segs=14, bevel=0.015, mat=mat_accent))
        objs.append(bc.create_cylinder(f"Column_Collar_{sy}", 0.14, 0.10, (0, sy, 0.38), segs=14, mat=mat_accent))
        objs.append(bc.create_cylinder(f"Column_Shaft_{sy}", 0.095, 2.85, (0, sy, 1.65), segs=14, mat=mat_accent))
        for sx in (-1, 1):
            brace = bc.create_box(f"Brace_{sy}_{sx}", (1.15, 0.075, 0.085), (sx * 0.54, sy, 2.85), bevel=0.008, mat=mat_accent)
            brace.rotation_euler = (0, sx * math.radians(-22), 0)
            objs.append(brace)
    for sx in (-1, 1):
        wing = bc.create_box(f"CanopyWing_{sx}", (1.58, 6.2, 0.08), (sx * 0.77, 0, 3.16), bevel=0.012, mat=mat_primary)
        wing.rotation_euler = (0, sx * math.radians(-8), 0)
        objs.append(wing)
        # Rolled steel edge gutter beam
        gutter = bc.create_box(f"CanopyFascia_{sx}", (0.06, 6.22, 0.12), (sx * 1.54, 0, 3.24), bevel=0.01, mat=mat_accent)
        objs.append(gutter)
        snow = bc.create_cushion_mesh(f"CanopySnow_{sx}", (1.44, 6.06, 0.065), loc=(sx * 0.76, 0, 3.225), crown=0.025, mat=mat_snow)
        snow.rotation_euler = (0, sx * math.radians(-8), 0)
        objs.append(snow)
    for ry in (-2.7, -1.35, 0.0, 1.35, 2.7):
        objs.append(bc.create_box(f"Rafter_{ry:.2f}", (2.95, 0.06, 0.09), (0, ry, 3.06), bevel=0.008, mat=mat_accent))
    objs.append(bc.create_box("Canopy_RidgeBeam", (0.22, 6.22, 0.16), (0, 0, 3.06), bevel=0.01, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "station_canopy_roof.glb"), "floor", True)


def build_ticket_booth_ruined():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.95, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_rusted_1k", metallic=0.35, normal_strength=0.9, tex_size=1024)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.72, 0.84, 0.90, 1.0), alpha=0.42)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.5, tex_size=512)
    objs = []
    objs.append(bc.create_box("Booth_Base", (2.25, 1.85, 0.16), (0, 0, 0.08), bevel=0.015, mat=mat_primary))
    objs.append(bc.create_box("Booth_WallB", (2.15, 0.12, 2.25), (0, -0.84, 1.28), bevel=0.01, mat=mat_primary))
    for sx in (-1.02, 1.02):
        objs.append(bc.create_box(f"Booth_WallS_{sx}", (0.12, 1.76, 2.25), (sx, 0, 1.28), bevel=0.01, mat=mat_primary))
        for sy in (-0.86, 0.86):
            objs.append(bc.create_box(f"Booth_CornerPost_{sx}_{sy}", (0.15, 0.15, 2.34), (sx, sy, 1.28), bevel=0.012, mat=mat_primary))
    objs.append(bc.create_box("Booth_FrontLow", (2.15, 0.12, 1.05), (0, 0.84, 0.68), bevel=0.01, mat=mat_primary))
    objs.append(bc.create_box("Booth_CounterLedge", (1.45, 0.36, 0.055), (0, 0.90, 1.22), bevel=0.01, mat=mat_primary))
    for sx in (-0.75, 0.75):
        objs.append(bc.create_box(f"Booth_FrontPil_{sx}", (0.55, 0.12, 1.20), (sx, 0.84, 1.80), bevel=0.01, mat=mat_primary))
    objs.append(bc.create_box("Booth_FrontHeader", (2.15, 0.12, 0.36), (0, 0.84, 2.22), bevel=0.01, mat=mat_primary))
    objs.append(bc.create_box("Booth_Glass", (0.95, 0.02, 0.82), (0, 0.84, 1.66), bevel=0.004, mat=mat_glass))
    for bx in (-0.30, -0.15, 0.0, 0.15, 0.30):
        objs.append(bc.create_cylinder(f"Booth_Bar_{bx:.2f}", 0.011, 0.84, (bx, 0.86, 1.66), segs=8, mat=mat_accent))
    plank = bc.create_box("Booth_BoardedPlank", (1.32, 0.035, 0.16), (0.04, 0.92, 1.58), bevel=0.008, mat=mat_primary)
    plank.rotation_euler = (0, math.radians(-11), 0)
    objs.append(plank)
    # Crooked rusted hanging signboard above window
    sign = bc.create_box("Booth_Signboard", (1.28, 0.04, 0.24), (-0.06, 0.94, 2.24), bevel=0.008, mat=mat_accent)
    sign.rotation_euler = (0, math.radians(5.5), 0)
    objs.append(sign)
    roof = bc.create_box("Booth_Roof", (2.58, 2.28, 0.10), (0, 0.05, 2.46), bevel=0.015, mat=mat_accent)
    roof.rotation_euler = (math.radians(8), 0, 0)
    objs.append(roof)
    snow = bc.create_cushion_mesh("Booth_RoofSnow", (2.46, 2.12, 0.10), loc=(0, 0.05, 2.54), crown=0.03, mat=mat_snow)
    snow.rotation_euler = (math.radians(8), 0, 0)
    objs.append(snow)
    return bc.export_glb(objs, os.path.join(OUT_DIR, "ticket_booth_ruined.glb"), "floor", True)


def build_freight_container_rusted():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_rusted_1k", metallic=0.45, normal_strength=1.0, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.75, normal_strength=0.8, tex_size=512)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.45, tex_size=512)
    objs = []
    w, l, h = 2.44, 6.06, 2.59
    objs.append(bc.create_box("Container_Core", (w - 0.06, l - 0.06, h - 0.06), (0, 0, h * 0.5), bevel=0.015, mat=mat_primary, uv_scale=0.5))
    for sx in (-w * 0.5 + 0.07, w * 0.5 - 0.07):
        for sy in (-l * 0.5 + 0.07, l * 0.5 - 0.07):
            objs.append(bc.create_box(f"CornerPost_{sx:.2f}_{sy:.2f}", (0.14, 0.14, h), (sx, sy, h * 0.5), bevel=0.012, mat=mat_accent))
        objs.append(bc.create_box(f"TopRail_{sx:.2f}", (0.12, l, 0.12), (sx, 0, h - 0.06), bevel=0.01, mat=mat_accent))
        objs.append(bc.create_box(f"BotRail_{sx:.2f}", (0.12, l, 0.12), (sx, 0, 0.06), bevel=0.01, mat=mat_accent))
    for ri in range(-9, 10):
        ry = ri * 0.28
        for sx in (-w * 0.5 + 0.02, w * 0.5 - 0.02):
            objs.append(bc.create_box(f"SideRib_{sx:.2f}_{ri}", (0.05, 0.12, h - 0.24), (sx, ry, h * 0.5), bevel=0.008, mat=mat_primary))
    # Rear/front cargo door seam & locking bars
    objs.append(bc.create_box("DoorSeamCenter", (0.03, 0.04, h - 0.20), (0, l * 0.5 - 0.01, h * 0.5), bevel=0.004, mat=mat_accent))
    for bx in (-0.75, -0.35, 0.35, 0.75):
        objs.append(bc.create_cylinder(f"LockBar_{bx:.2f}", 0.022, h - 0.28, (bx, l * 0.5 + 0.015, h * 0.5), segs=8, mat=mat_accent))
    objs.append(bc.create_cushion_mesh("Container_RoofSnow", (w - 0.24, l - 0.24, 0.07), loc=(0, 0, h + 0.01), crown=0.028, mat=mat_snow))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "freight_container_rusted.glb"), "floor", True)


def build_fuel_depot_tank():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_riveted_2k", metallic=0.45, normal_strength=0.95, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "concrete_1k", metallic=0.0, normal_strength=0.85, tex_size=512)
    mat_dark = bc.make_pbr_material("MAT_DARK", "steel_dark_1k", metallic=0.75, normal_strength=0.7, tex_size=512)
    mat_brass = bc.make_pbr_material("MAT_BRASS", "amber_emissive_1k", tint=(1.0, 0.72, 0.26), metallic=0.8, normal_strength=0.4, tex_size=512)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.45, tex_size=512)
    objs = []
    # Concrete cradle piers grounded at z=0
    for sy in (-1.2, 1.2):
        objs.append(bc.create_box(f"Cradle_{sy:.1f}", (1.6, 0.42, 0.76), (0, sy, 0.38), bevel=0.02, mat=mat_accent))
    # Domed-end horizontal cylindrical fuel tank
    tank_prof = [
        (0.0, -1.92), (0.62, -1.88), (0.86, -1.78), (0.92, -1.68),
        (0.92, 1.68), (0.86, 1.78), (0.62, 1.88), (0.0, 1.92),
    ]
    objs.append(bc.create_lathe_profile("FuelTank_Body", tank_prof, loc=(0, 0, 1.48), rot=(math.pi * 0.5, 0, 0), segs=28, mat=mat_primary, uv_scale=0.45))
    # Steel cradle bands wrapping tank
    for sy in (-1.2, 1.2):
        objs.append(bc.create_torus_ring(f"TankBand_{sy:.1f}", 0.93, 0.022, loc=(0, sy, 1.48), rot=(math.pi * 0.5, 0, 0), segs=28, mat=mat_dark))
    objs.append(bc.create_cylinder("FuelTank_Hatch", 0.26, 0.18, (0, 0.4, 2.44), segs=16, mat=mat_dark))
    # Curved cylindrical snow drift hugging the top arc of the tank!
    sbm = bmesh.new()
    s_segs, y_segs = 12, 10
    s_grid = []
    for iy in range(y_segs + 1):
        vy = -1.55 + (iy / float(y_segs)) * 3.10
        row = []
        for ia in range(s_segs + 1):
            ang = math.radians(-38.0 + (ia / float(s_segs)) * 76.0)
            edge_fade = math.sin((ia / float(s_segs)) * math.pi) * math.sin((iy / float(y_segs)) * math.pi)
            r = 0.925 + 0.065 * (edge_fade ** 0.7)
            row.append(sbm.verts.new((math.sin(ang) * r, vy, 1.48 + math.cos(ang) * r)))
        s_grid.append(row)
    for iy in range(y_segs):
        for ia in range(s_segs):
            sbm.faces.new((s_grid[iy][ia], s_grid[iy][ia + 1], s_grid[iy + 1][ia + 1], s_grid[iy + 1][ia]))
    bmesh.ops.recalc_face_normals(sbm, faces=sbm.faces)
    sm = bpy.data.meshes.new("FuelTank_CurvedSnow")
    sbm.to_mesh(sm)
    sbm.free()
    so = bpy.data.objects.new("FuelTank_CurvedSnow", sm)
    bpy.context.scene.collection.objects.link(so)
    bc.set_smooth(so, True)
    bc.uv_box_project(so, scale=0.6)
    bc.assign_material(so, mat_snow)
    objs.append(so)

    # Side ladder + front discharge pipe & brass shutoff handwheel
    for ly in (-0.22, 0.22):
        objs.append(bc.create_cylinder(f"TankLadder_{ly:.2f}", 0.02, 2.2, (1.00, ly, 1.1), segs=8, mat=mat_dark))
    for rz in range(1, 7):
        objs.append(bc.create_cylinder(f"TankRung_{rz}", 0.015, 0.44, (1.00, 0, rz * 0.32), rot=(math.pi * 0.5, 0, 0), segs=8, mat=mat_dark))
    objs.append(bc.create_tube_path("FuelTank_Pipe", [
        (0, 1.88, 1.25, 0.055),
        (0, 2.12, 1.25, 0.055),
        (0, 2.12, 0.65, 0.055),
    ], segs=12, mat=mat_dark))
    objs.append(bc.create_torus_ring("FuelTank_ValveWheel", 0.11, 0.014, loc=(0.10, 2.12, 1.05), rot=(0, math.pi * 0.5, 0), segs=16, mat=mat_brass))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "fuel_depot_tank.glb"), "floor", True)


def build_logging_cabin_shack():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", metallic=0.0, normal_strength=0.95, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_rusted_1k", metallic=0.3, normal_strength=0.85, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.72, 0.28, 1.0), strength=2.6)
    mat_snow = bc.make_pbr_material("MAT_SNOW", "snow_clean_1k", metallic=0.0, normal_strength=0.45, tex_size=512)
    objs = []
    objs.append(bc.create_box("Cabin_Deck", (4.4, 4.6, 0.18), (0, 0.25, 0.09), bevel=0.015, mat=mat_primary))
    objs.append(bc.create_box("Cabin_Body", (4.0, 3.4, 2.30), (0, -0.20, 1.33), bevel=0.02, mat=mat_primary, uv_scale=0.5))
    # Corner log-end protruding tails for authentic cabin silhouette
    for sx in (-2.04, 2.04):
        for sy in (-1.94, 1.54):
            for sz in range(5):
                objs.append(bc.create_cylinder(f"LogCorner_{sx:.1f}_{sy:.1f}_{sz}", 0.065, 0.22, (sx, sy, 0.42 + sz * 0.44), rot=(math.pi * 0.5, 0, 0), segs=10, mat=mat_primary))
    # Front plank door + glowing 4-pane window with crisp mullions
    objs.append(bc.create_box("Cabin_Door", (0.92, 0.08, 1.92), (-0.75, 1.52, 1.14), bevel=0.012, mat=mat_accent))
    objs.append(bc.create_box("Cabin_WinFrame", (0.98, 0.10, 0.88), (0.82, 1.52, 1.48), bevel=0.012, mat=mat_primary))
    objs.append(bc.create_box("Cabin_WinGlass", (0.84, 0.04, 0.74), (0.82, 1.54, 1.48), bevel=0.004, mat=mat_emissive))
    objs.append(bc.create_box("Cabin_MullionV", (0.04, 0.06, 0.76), (0.82, 1.56, 1.48), bevel=0.004, mat=mat_primary))
    objs.append(bc.create_box("Cabin_MullionH", (0.86, 0.06, 0.04), (0.82, 1.56, 1.48), bevel=0.004, mat=mat_primary))
    for px in (-1.95, 1.95):
        objs.append(bc.create_cylinder(f"PorchPost_{px:.2f}", 0.075, 2.25, (px, 2.35, 1.30), segs=10, mat=mat_primary))
    for sgn in (-1, 1):
        sl = bc.create_box(f"RoofSlope_{sgn}", (2.55, 4.9, 0.12), (sgn * 1.12, 0.22, 2.92), bevel=0.015, mat=mat_accent)
        sl.rotation_euler = (0, sgn * math.radians(26), 0)
        objs.append(sl)
        sn = bc.create_cushion_mesh(f"RoofSnow_{sgn}", (2.42, 4.78, 0.11), loc=(sgn * 1.12, 0.22, 3.01), crown=0.03, mat=mat_snow)
        sn.rotation_euler = (0, sgn * math.radians(26), 0)
        objs.append(sn)
    objs.append(bc.create_cylinder("Cabin_Chimney", 0.12, 1.25, (-1.1, -0.8, 3.4), segs=14, mat=mat_accent))
    objs.append(bc.create_cone("Cabin_ChimneyCap", 0.20, 0.04, 0.12, (-1.1, -0.8, 4.10), segs=14, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "logging_cabin_shack.glb"), "floor", True)


def build_station_lamp_post():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.8, normal_strength=0.75, tex_size=512)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.94, 0.96, 0.98, 1.0), alpha=0.40)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.78, 0.34, 1.0), strength=5.5)
    objs = []
    # Fluted octagonal plinth + curved shepherd-crook gooseneck arm + Victorian lantern head
    plinth_prof = [
        (0.0, 0.0), (0.22, 0.0), (0.22, 0.14), (0.16, 0.26), (0.14, 0.52), (0.08, 0.62), (0.0, 0.62),
    ]
    objs.append(bc.create_lathe_profile("Lamp_Plinth", plinth_prof, segs=8, mat=mat_primary))
    objs.append(bc.create_cylinder("Lamp_Pole", 0.062, 3.05, (0, 0, 2.12), segs=14, mat=mat_primary))
    objs.append(bc.create_tube_path("Lamp_CrookArm", [
        (0.0, 0.0, 3.60, 0.045),
        (0.0, 0.05, 3.98, 0.036),
        (0.0, 0.28, 4.18, 0.032),
        (0.0, 0.52, 4.10, 0.030),
        (0.0, 0.58, 3.94, 0.028),
    ], segs=12, mat=mat_primary))
    objs.append(bc.create_cone("Lamp_Hood", 0.24, 0.07, 0.13, (0, 0.58, 3.90), segs=12, mat=mat_primary))
    objs.append(bc.create_cylinder("Lamp_Globe", 0.14, 0.25, (0, 0.58, 3.72), segs=12, bevel=0.01, mat=mat_glass))
    objs.append(bc.create_uv_sphere("Lamp_Bulb", 0.062, (0, 0.58, 3.74), mat=mat_emissive))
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
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_rusted_1k", tint=(1.42, 0.30, 0.22), metallic=0.45, normal_strength=0.65, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.75, normal_strength=0.6, tex_size=512)
    objs = []
    # Main pressed-steel tank resting at z=0 + center weld seam flange
    objs.append(bc.create_box("Jerrycan_Body", (0.175, 0.34, 0.40), (0, 0, 0.20), bevel=0.028, mat=mat_primary))
    # Stamped X-ribs on both side faces!
    for sx in (-0.088, 0.088):
        for ang in (-38, 38):
            rib = bc.create_box(f"Jerrycan_XRib_{sx:.3f}_{ang}", (0.016, 0.24, 0.024), (sx, 0, 0.20), bevel=0.004, mat=mat_primary)
            rib.rotation_euler = (math.radians(ang), 0, 0)
            objs.append(rib)
    # Authentic open triple-bar carry handle!
    for hx in (-0.048, 0.0, 0.048):
        objs.append(bc.create_tube_path(f"Jerrycan_Handle_{hx:.3f}", [
            (hx, -0.13, 0.39, 0.011),
            (hx, -0.13, 0.455, 0.011),
            (hx, 0.04, 0.455, 0.011),
            (hx, 0.04, 0.39, 0.011),
        ], segs=8, mat=mat_primary))
    # Cam-lock cap + angled spout neck
    objs.append(bc.create_cylinder("Jerrycan_Collar", 0.028, 0.04, (0, 0.115, 0.41), rot=(math.radians(22), 0, 0), segs=12, mat=mat_accent))
    objs.append(bc.create_cylinder("Jerrycan_Cap", 0.032, 0.025, (0, 0.130, 0.438), rot=(math.radians(22), 0, 0), segs=12, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, "loot_fuel_jerrycan.glb"), "floor", True)


def build_loot_crate(model_id: str, size: tuple, tint: tuple, has_straps: bool):
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "wood_planks_1k", tint=tint, metallic=0.0, normal_strength=0.95, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "steel_dark_1k", metallic=0.7, normal_strength=0.7, tex_size=512)
    w, d, h = size
    objs = []
    objs.append(bc.create_box(f"{model_id}_Core", (w - 0.04, d - 0.04, h - 0.04), (0, 0, h * 0.5), bevel=0.01, mat=mat_primary))
    for sx in (-w * 0.5 + 0.035, w * 0.5 - 0.035):
        for sy in (-d * 0.5 + 0.035, d * 0.5 - 0.035):
            objs.append(bc.create_box(f"{model_id}_Corner_{sx:.2f}_{sy:.2f}", (0.07, 0.07, h), (sx, sy, h * 0.5), bevel=0.008, mat=mat_primary))
    for rz in (0.04, h - 0.04):
        objs.append(bc.create_box(f"{model_id}_RimX_{rz:.2f}", (w, d, 0.075), (0, 0, rz), bevel=0.008, mat=mat_primary))
    objs.append(bc.create_box(f"{model_id}_Latch", (0.10, 0.03, 0.12), (0, d * 0.5 + 0.005, h - 0.08), bevel=0.005, mat=mat_accent))
    if has_straps:
        for sx in (-w * 0.28, w * 0.28):
            objs.append(bc.create_box(f"{model_id}_Strap_{sx:.2f}", (0.04, d + 0.015, h + 0.01), (sx, 0, h * 0.5), bevel=0.004, mat=mat_accent))
    return bc.export_glb(objs, os.path.join(OUT_DIR, f"{model_id}.glb"), "floor", True, surface_z=h)


def main():
    meta = {}
    meta["track_segment_straight"] = build_track_segment_straight()
    meta["pine_tree_snowy_01"] = build_pine_tree(1, 5.8, lean_x=0.0, tiers=6)
    meta["pine_tree_snowy_02"] = build_pine_tree(2, 4.3, lean_x=0.55, tiers=4)
    meta["pine_tree_snowy_03"] = build_pine_tree(3, 7.2, lean_x=-0.15, tiers=8)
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
