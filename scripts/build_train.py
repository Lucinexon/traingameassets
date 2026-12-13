#!/usr/bin/env python3
"""
Builds the Hero Train Car: /assets/models/train/train_car_shell.glb
Spacious ~18m long x 3.4m interior width x 2.7m interior ceiling height.
Includes bogies/wheels, sealed arched end bulkheads, accordion bellows,
properly spaced side bays with recessed rounded-corner panoramic windows,
separate MAT_GLASS meshes & thick rubber gaskets, curved ribbed ceiling,
overhead luggage racks, plank floor, Front Driver & Watch Console, and
animated Open/Close Locking Vestibule Airlock Door with porthole & boarding steps.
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


def make_rounded_window_wall_segment(
    name: str,
    y_center: float,
    length: float,
    wall_x: float,
    side: int,
    floor_z: float,
    wall_h: float,
    thickness: float,
    win_w: float,
    win_h: float,
    win_z: float,
    mat_ext,
    mat_int,
    mat_trim,
    mat_glass,
):
    """
    Creates one 2.2m wall bay centered at `y_center` with a true recessed rounded-corner
    panoramic window opening, interior wood paneling + wainscoting rail, exterior riveted steel
    cladding + seam ribs, thick beveled rubber gasket frame, and separate MAT_GLASS pane.
    """
    objs = []
    half_l = length * 0.5
    half_ww = win_w * 0.5
    pillar_w = half_l - half_ww
    bot_h = win_z - win_h * 0.5 - floor_z
    top_h = (floor_z + wall_h) - (win_z + win_h * 0.5)

    ext_x = wall_x + side * (thickness * 0.28)
    int_x = wall_x - side * (thickness * 0.28)

    # Lower wall panel (exterior riveted steel + interior wood paneling)
    objs.append(bc.create_box(f"{name}_ExtBot", (thickness * 0.54, length, bot_h), (ext_x, y_center, floor_z + bot_h * 0.5), bevel=0.008, mat=mat_ext, uv_scale=0.35))
    objs.append(bc.create_box(f"{name}_IntBot", (thickness * 0.46, length, bot_h), (int_x, y_center, floor_z + bot_h * 0.5), bevel=0.008, mat=mat_int, uv_scale=0.50))

    # Upper wall panel
    top_cz = win_z + win_h * 0.5 + top_h * 0.5
    objs.append(bc.create_box(f"{name}_ExtTop", (thickness * 0.54, length, top_h), (ext_x, y_center, top_cz), bevel=0.008, mat=mat_ext, uv_scale=0.35))
    objs.append(bc.create_box(f"{name}_IntTop", (thickness * 0.46, length, top_h), (int_x, y_center, top_cz), bevel=0.008, mat=mat_int, uv_scale=0.50))

    # Left & Right window pillars
    for sgn, tag in [(-1, "L"), (1, "R")]:
        py = y_center + sgn * (half_ww + pillar_w * 0.5)
        objs.append(bc.create_box(f"{name}_ExtPil{tag}", (thickness * 0.54, pillar_w, win_h), (ext_x, py, win_z), bevel=0.008, mat=mat_ext, uv_scale=0.35))
        objs.append(bc.create_box(f"{name}_IntPil{tag}", (thickness * 0.46, pillar_w, win_h), (int_x, py, win_z), bevel=0.008, mat=mat_int, uv_scale=0.50))

    # Exterior structural bay seam rib + belt rail strip
    objs.append(bc.create_box(f"{name}_ExtBeltRail", (0.032, length, 0.055), (wall_x + side * (thickness * 0.56), y_center, win_z - win_h * 0.5 - 0.04), bevel=0.008, mat=mat_trim, uv_scale=0.8))
    objs.append(bc.create_box(f"{name}_ExtSeamRib", (0.026, 0.055, wall_h), (wall_x + side * (thickness * 0.55), y_center - half_l + 0.028, floor_z + wall_h * 0.5), bevel=0.006, mat=mat_trim, uv_scale=0.8))

    # Thick rubber window gasket (continuous rounded-corner recessed frame)
    g_thick = 0.052
    g_depth = thickness + 0.036
    objs.append(bc.create_box(f"{name}_GasketTop", (g_depth, win_w - 0.04, g_thick), (wall_x, y_center, win_z + win_h * 0.5 - g_thick * 0.35), bevel=0.018, mat=mat_trim, uv_scale=1.5))
    objs.append(bc.create_box(f"{name}_GasketBot", (g_depth, win_w - 0.04, g_thick), (wall_x, y_center, win_z - win_h * 0.5 + g_thick * 0.35), bevel=0.018, mat=mat_trim, uv_scale=1.5))
    for sgn, tag in [(-1, "L"), (1, "R")]:
        objs.append(bc.create_box(f"{name}_Gasket{tag}", (g_depth, g_thick, win_h - 0.04), (wall_x, y_center + sgn * (half_ww - g_thick * 0.35), win_z), bevel=0.018, mat=mat_trim, uv_scale=1.5))
    # Rounded corner rubber bosses for authentic panoramic train window silhouette
    for sy_c in (-1, 1):
        for sz_c in (-1, 1):
            cy_c = y_center + sy_c * (half_ww - 0.085)
            cz_c = win_z + sz_c * (win_h * 0.5 - 0.085)
            objs.append(bc.create_cylinder(f"{name}_Corner_{sy_c}_{sz_c}", 0.085, g_depth, (wall_x, cy_c, cz_c), rot=(0, math.pi * 0.5, 0), segs=12, bevel=0.012, mat=mat_trim))

    # Interior wooden windowsill + lower baseboard
    objs.append(bc.create_box(f"{name}_Sill", (0.14, win_w + 0.08, 0.038), (wall_x - side * 0.08, y_center, win_z - win_h * 0.5 - 0.012), bevel=0.010, mat=mat_trim, uv_scale=1.2))
    objs.append(bc.create_box(f"{name}_Baseboard", (0.04, length, 0.11), (wall_x - side * (thickness * 0.52), y_center, floor_z + 0.055), bevel=0.008, mat=mat_trim, uv_scale=1.0))

    # Separate Glass Mesh (MAT_GLASS)
    glass = bc.create_box(f"{name}_Glass", (0.016, win_w - 0.06, win_h - 0.06), (wall_x, y_center, win_z), bevel=0.004, mat=mat_glass, uv_scale=1.0)
    objs.append(glass)
    return objs


def make_curved_ceiling_and_bulkheads(length: float, half_w: float, base_z: float, arch_h: float, mat_ceil, mat_ext, mat_trim):
    """Creates arched passenger-car ceiling shell + exterior roof + sealed arched gable bulkheads + ribs + rain gutters."""
    objs = []
    segs = 20
    bm = bmesh.new()
    y0, y1 = -length * 0.5, length * 0.5
    ring_verts_in = []
    ring_verts_out = []
    for y in (y0, y1):
        row_in = []
        row_out = []
        for i in range(segs + 1):
            t = i / segs
            ang = math.pi * (1.0 - t)
            x = math.cos(ang) * half_w
            z_in = base_z + math.sin(ang) * arch_h
            z_out = base_z + math.sin(ang) * (arch_h + 0.15)
            row_in.append(bm.verts.new((x, y, z_in)))
            row_out.append(bm.verts.new((x * 1.045, y, z_out)))
        ring_verts_in.append(row_in)
        ring_verts_out.append(row_out)

    for i in range(segs):
        f = bm.faces.new((ring_verts_in[0][i], ring_verts_in[1][i], ring_verts_in[1][i + 1], ring_verts_in[0][i + 1]))
        f.material_index = 0
    for i in range(segs):
        f = bm.faces.new((ring_verts_out[0][i + 1], ring_verts_out[1][i + 1], ring_verts_out[1][i], ring_verts_out[0][i]))
        f.material_index = 1
    for i in range(segs):
        f0 = bm.faces.new((ring_verts_in[0][i], ring_verts_in[0][i + 1], ring_verts_out[0][i + 1], ring_verts_out[0][i]))
        f0.material_index = 1
        f1 = bm.faces.new((ring_verts_out[1][i], ring_verts_out[1][i + 1], ring_verts_in[1][i + 1], ring_verts_in[1][i]))
        f1.material_index = 1

    mesh = bpy.data.meshes.new("TrainRoofShell")
    bm.to_mesh(mesh)
    bm.free()
    roof = bpy.data.objects.new("TrainRoofShell", mesh)
    bpy.context.scene.collection.objects.link(roof)
    roof.data.materials.append(mat_ceil)
    roof.data.materials.append(mat_ext)
    bc.set_smooth(roof, True)
    bc.uv_box_project(roof, scale=0.35)
    objs.append(roof)

    # Sealed arched Front & Rear gable bulkheads (closes the crescent gap above front/rear walls!)
    for tag, y_pos, flip in [("FrontGable", y1 - 0.04, False), ("RearGable", y0 + 0.04, True)]:
        gbm = bmesh.new()
        arc_pts = []
        for i in range(segs + 1):
            t = i / segs
            ang = math.pi * (1.0 - t)
            arc_pts.append((math.cos(ang) * (half_w + 0.04), base_z + math.sin(ang) * (arch_h + 0.08)))
        v_front = [gbm.verts.new((px, y_pos + 0.06, pz)) for px, pz in arc_pts]
        v_back = [gbm.verts.new((px, y_pos - 0.06, pz)) for px, pz in arc_pts]
        gbm.faces.new(v_front if not flip else list(reversed(v_front)))
        gbm.faces.new(list(reversed(v_back)) if not flip else v_back)
        for i in range(segs):
            gbm.faces.new((v_front[i], v_back[i], v_back[i + 1], v_front[i + 1]))
        gbm.faces.new((v_front[0], v_front[-1], v_back[-1], v_back[0]))
        gm = bpy.data.meshes.new(tag)
        gbm.to_mesh(gm)
        gbm.free()
        go = bpy.data.objects.new(tag, gm)
        bpy.context.scene.collection.objects.link(go)
        bc.assign_material(go, mat_ext)
        bc.set_smooth(go, True)
        bc.uv_box_project(go, scale=0.45)
        objs.append(go)

    # Exterior roof drip-rail / rain gutters + roof vents
    for sx in (-(half_w + 0.09), half_w + 0.09):
        objs.append(bc.create_box(f"RoofGutter_{sx:.1f}", (0.06, length + 0.06, 0.065), (sx, 0, base_z + 0.02), bevel=0.015, mat=mat_trim))
    for vy in (-4.8, 0.0, 4.8):
        objs.append(bc.create_cylinder(f"RoofVent_{vy:.1f}", 0.22, 0.14, (0, vy, base_z + arch_h + 0.18), segs=16, bevel=0.025, mat=mat_trim))

    # Interior arched ceiling ribs (every ~2.2m)
    for ry in [-7.5, -5.2, -2.9, -0.6, 1.7, 4.0, 6.3]:
        rib_bm = bmesh.new()
        r_pts = []
        for i in range(segs + 1):
            t = i / segs
            ang = math.pi * (1.0 - t)
            x = math.cos(ang) * (half_w - 0.02)
            z = base_z + math.sin(ang) * (arch_h - 0.015)
            r_pts.append(Vector((x, ry, z)))
        for i in range(segs):
            p0, p1 = r_pts[i], r_pts[i + 1]
            v0 = rib_bm.verts.new((p0.x, ry - 0.045, p0.z))
            v1 = rib_bm.verts.new((p1.x, ry - 0.045, p1.z))
            v2 = rib_bm.verts.new((p1.x, ry + 0.045, p1.z))
            v3 = rib_bm.verts.new((p0.x, ry + 0.045, p0.z))
            rib_bm.faces.new((v0, v1, v2, v3))
        bmesh.ops.solidify(rib_bm, geom=rib_bm.faces[:], thickness=0.05)
        rm = bpy.data.meshes.new(f"CeilingRib_{ry:.1f}")
        rib_bm.to_mesh(rm)
        rib_bm.free()
        ro = bpy.data.objects.new(f"CeilingRib_{ry:.1f}", rm)
        bpy.context.scene.collection.objects.link(ro)
        bc.assign_material(ro, mat_trim)
        bc.set_smooth(ro, True)
        bc.uv_box_project(ro, scale=1.5)
        objs.append(ro)

    return objs


def make_bogie(name: str, y_center: float, z_rail: float, mat_dark, mat_steel):
    """Creates realistic 2-axle railway bogie with flanged wheels, side frames, springs, and journal boxes."""
    objs = []
    for sx in (-0.90, 0.90):
        objs.append(bc.create_box(f"{name}_Frame_{sx:.1f}", (0.14, 2.45, 0.24), (sx, y_center, z_rail + 0.44), bevel=0.018, mat=mat_dark))
        for sy in (-0.38, 0.38):
            objs.append(bc.create_cylinder(f"{name}_Spring_{sx:.1f}_{sy:.1f}", 0.095, 0.25, (sx, y_center + sy, z_rail + 0.62), segs=12, bevel=0.008, mat=mat_steel))
    objs.append(bc.create_box(f"{name}_Bolster", (1.92, 0.44, 0.24), (0, y_center, z_rail + 0.56), bevel=0.018, mat=mat_dark))

    wheel_r = 0.42
    for ay in (-0.80, 0.80):
        wy = y_center + ay
        wz = z_rail + wheel_r
        objs.append(bc.create_cylinder(f"{name}_Axle_{ay:.1f}", 0.08, 1.82, (0, wy, wz), rot=(0, math.pi * 0.5, 0), segs=14, bevel=0.006, mat=mat_dark))
        for sx in (-0.72, 0.72):
            objs.append(bc.create_cylinder(f"{name}_Wheel_{ay:.1f}_{sx:.1f}", wheel_r, 0.14, (sx, wy, wz), rot=(0, math.pi * 0.5, 0), segs=24, bevel=0.012, mat=mat_steel))
            flange_x = sx - (0.070 if sx > 0 else -0.070)
            objs.append(bc.create_cylinder(f"{name}_Flange_{ay:.1f}_{sx:.1f}", wheel_r + 0.042, 0.032, (flange_x, wy, wz), rot=(0, math.pi * 0.5, 0), segs=24, bevel=0.006, mat=mat_dark))
            # Outer bearing journal cap
            cap_x = sx + (0.14 if sx > 0 else -0.14)
            objs.append(bc.create_box(f"{name}_Journal_{ay:.1f}_{sx:.1f}", (0.12, 0.20, 0.20), (cap_x, wy, wz), bevel=0.02, mat=mat_steel))
    return objs


def make_airlock_door_animated(hinge_loc: tuple, door_w: float, door_h: float, mat_primary, mat_trim, mat_glass, mat_emissive):
    """Creates hinged Locking Vestibule Airlock Door with frosted porthole, wheel lock, and Open/Close NLA clips."""
    hinge = bpy.data.objects.new("VestibuleAirlockDoor_Hinge", None)
    hinge.empty_display_type = 'PLAIN_AXES'
    hinge.location = hinge_loc
    bpy.context.scene.collection.objects.link(hinge)

    slab = bc.create_box("AirlockDoor_Slab", (0.10, door_w, door_h), (0, door_w * 0.5, door_h * 0.5), bevel=0.016, mat=mat_primary, uv_scale=0.6)
    slab.parent = hinge

    frame_top = bc.create_box("AirlockDoor_FrameTop", (0.12, door_w - 0.04, 0.08), (0, door_w * 0.5, door_h - 0.04), bevel=0.012, mat=mat_trim)
    frame_top.parent = hinge
    frame_bot = bc.create_box("AirlockDoor_Kickplate", (0.12, door_w - 0.04, 0.22), (0, door_w * 0.5, 0.11), bevel=0.010, mat=mat_trim)
    frame_bot.parent = hinge

    porthole_z = door_h * 0.66
    porthole_y = door_w * 0.5
    for sx_p in (-0.045, 0.045):
        rim = bc.create_torus_ring(f"AirlockDoor_PortholeRim_{sx_p:.2f}", 0.18, 0.028, loc=(sx_p, porthole_y, porthole_z), rot=(0, math.pi * 0.5, 0), segs=22, mat=mat_trim)
        rim.parent = hinge
    glass = bc.create_cylinder("AirlockDoor_PortholeGlass", 0.17, 0.04, loc=(0, porthole_y, porthole_z), rot=(0, math.pi * 0.5, 0), segs=22, bevel=0.003, mat=mat_glass)
    glass.parent = hinge

    # Locking wheel handles (interior + exterior)
    for sx_w in (-0.075, 0.075):
        wheel = bc.create_torus_ring(f"AirlockDoor_LockWheel_{sx_w:.2f}", 0.11, 0.018, loc=(sx_w, door_w * 0.78, door_h * 0.44), rot=(0, math.pi * 0.5, 0), segs=16, mat=mat_trim)
        wheel.parent = hinge
    hub = bc.create_cylinder("AirlockDoor_LockHub", 0.032, 0.16, loc=(0.0, door_w * 0.78, door_h * 0.44), rot=(0, math.pi * 0.5, 0), segs=12, mat=mat_trim)
    hub.parent = hinge
    led = bc.create_box("AirlockDoor_StatusLED", (0.13, 0.06, 0.035), (0.0, door_w * 0.78, door_h * 0.56), bevel=0.005, mat=mat_emissive)
    led.parent = hinge

    hinge.animation_data_create()

    def make_clip(clip_name: str, z0: float, z1: float, frames: int = 24):
        act = bpy.data.actions.new(name=clip_name)
        hinge.animation_data.action = act
        hinge.rotation_euler = (0.0, 0.0, z0)
        hinge.keyframe_insert(data_path="rotation_euler", frame=1)
        hinge.rotation_euler = (0.0, 0.0, z1)
        hinge.keyframe_insert(data_path="rotation_euler", frame=frames)
        for fc in act.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
        track = hinge.animation_data.nla_tracks.new()
        track.name = clip_name
        strip = track.strips.new(clip_name, 1, act)
        strip.action_frame_end = frames
        hinge.animation_data.action = None

    make_clip("Open", 0.0, -math.radians(95.0), 24)
    make_clip("Close", -math.radians(95.0), 0.0, 24)
    hinge.rotation_euler = (0.0, 0.0, 0.0)

    return [hinge, slab, frame_top, frame_bot, glass, hub, led] + [c for c in hinge.children if "Rim" in c.name or "Wheel" in c.name]


def build_train_car():
    bc.reset_scene()

    mat_floor = bc.make_pbr_material("MAT_FLOOR", "wood_planks_2k", metallic=0.0, normal_strength=0.95)
    mat_wall = bc.make_pbr_material("MAT_WALL", "train_wall_2k", metallic=0.0, normal_strength=0.75)
    mat_ceiling = bc.make_pbr_material("MAT_CEILING", "train_wall_2k", tint=(1.18, 1.14, 1.06), metallic=0.0, normal_strength=0.50)
    mat_trim = bc.make_pbr_material("MAT_TRIM", "steel_dark_1k", metallic=0.58, normal_strength=0.85, tex_size=1024)
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_riveted_2k", metallic=0.38, normal_strength=0.95)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.7)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.76, 0.89, 0.96, 1.0), roughness=0.12, alpha=0.42)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.72, 0.25, 1.0), strength=3.5, tex_prefix="amber_emissive_1k")

    objs = []

    z_rail = 0.0
    floor_top_z = 1.12
    floor_thick = 0.16
    int_half_w = 1.70  # 3.4m interior width
    wall_thick = 0.14
    wall_x = int_half_w + wall_thick * 0.5  # 1.77m
    wall_h = 2.05
    arch_h = 0.65  # 2.70m interior ceiling height
    body_len = 17.6

    # 1. Underframe Chassis & Bogies
    objs.append(bc.create_box("Chassis_Underframe", (3.38, body_len, 0.22), (0, 0, floor_top_z - floor_thick - 0.11), bevel=0.02, mat=mat_trim, uv_scale=0.5))
    objs.append(bc.create_box("Chassis_FuelTank", (1.35, 2.5, 0.44), (0, -0.5, floor_top_z - 0.52), bevel=0.04, mat=mat_primary, uv_scale=0.5))
    objs.append(bc.create_cylinder("Chassis_AirTankL", 0.17, 1.5, (-0.98, 1.8, floor_top_z - 0.48), rot=(math.pi * 0.5, 0, 0), segs=16, mat=mat_trim))
    objs.append(bc.create_cylinder("Chassis_AirTankR", 0.17, 1.5, (0.98, 1.8, floor_top_z - 0.48), rot=(math.pi * 0.5, 0, 0), segs=16, mat=mat_trim))
    objs.extend(make_bogie("Bogie_Front", 5.6, z_rail, mat_trim, mat_primary))
    objs.extend(make_bogie("Bogie_Rear", -5.6, z_rail, mat_trim, mat_primary))

    # 2. Weathered Plank Floor (MAT_FLOOR) + Steel Outer Skirt
    objs.append(bc.create_box("Train_FloorPlanks", (int_half_w * 2.0 + 0.16, body_len, floor_thick), (0, 0, floor_top_z - floor_thick * 0.5), bevel=0.012, mat=mat_floor, uv_scale=0.42))
    for sx in (-wall_x, wall_x):
        objs.append(bc.create_box(f"ExtSkirt_{sx:.1f}", (0.12, body_len, 0.22), (sx, 0, floor_top_z - 0.14), bevel=0.015, mat=mat_trim, uv_scale=0.5))

    # 3. Side Walls with Properly Spaced Recessed Panoramic Windows (6 bays along Y)
    bay_len = 2.2
    bay_centers = [-5.5, -3.3, -1.1, 1.1, 3.3, 5.5]
    for idx, by in enumerate(bay_centers):
        objs.extend(make_rounded_window_wall_segment(
            f"WallL_Bay{idx}", by, bay_len, -wall_x, -1, floor_top_z, wall_h, wall_thick,
            win_w=1.42, win_h=1.08, win_z=floor_top_z + 1.24,
            mat_ext=mat_primary, mat_int=mat_wall, mat_trim=mat_trim, mat_glass=mat_glass
        ))
        if idx > 0:
            objs.extend(make_rounded_window_wall_segment(
                f"WallR_Bay{idx}", by, bay_len, wall_x, 1, floor_top_z, wall_h, wall_thick,
                win_w=1.42, win_h=1.08, win_z=floor_top_z + 1.24,
                mat_ext=mat_primary, mat_int=mat_wall, mat_trim=mat_trim, mat_glass=mat_glass
            ))
        else:
            # Right wall bay 0 (by = -5.5): Locking Vestibule Airlock Door bay
            objs.append(bc.create_box("AirlockBay_HeaderExt", (wall_thick * 0.54, bay_len, 0.27), (wall_x + wall_thick * 0.28, by, floor_top_z + wall_h - 0.135), bevel=0.01, mat=mat_primary, uv_scale=0.35))
            objs.append(bc.create_box("AirlockBay_HeaderInt", (wall_thick * 0.46, bay_len, 0.27), (wall_x - wall_thick * 0.28, by, floor_top_z + wall_h - 0.135), bevel=0.01, mat=mat_wall, uv_scale=0.5))
            for sgn, tag in [(1, "F"), (-1, "B")]:
                py = by + sgn * 0.81
                objs.append(bc.create_box(f"AirlockBay_Pil{tag}Ext", (wall_thick * 0.54, 0.58, wall_h - 0.27), (wall_x + wall_thick * 0.28, py, floor_top_z + (wall_h - 0.27) * 0.5), bevel=0.01, mat=mat_primary, uv_scale=0.35))
                objs.append(bc.create_box(f"AirlockBay_Pil{tag}Int", (wall_thick * 0.46, 0.58, wall_h - 0.27), (wall_x - wall_thick * 0.28, py, floor_top_z + (wall_h - 0.27) * 0.5), bevel=0.01, mat=mat_wall, uv_scale=0.5))
                # Exterior grab rail beside airlock door
                objs.append(bc.create_cylinder(f"AirlockGrabRail_{tag}", 0.018, 1.15, (wall_x + 0.11, by + sgn * 0.62, floor_top_z + 1.05), segs=10, mat=mat_trim))
            # Door jamb frame + threshold sill plate around airlock opening
            objs.append(bc.create_box("Airlock_Threshold", (wall_thick + 0.04, 1.08, 0.03), (wall_x, by, floor_top_z + 0.015), bevel=0.008, mat=mat_trim))
            objs.append(bc.create_box("Airlock_JambTop", (wall_thick + 0.03, 1.12, 0.055), (wall_x, by, floor_top_z + 1.78), bevel=0.01, mat=mat_trim))
            for sgn_j in (-1, 1):
                objs.append(bc.create_box(f"Airlock_Jamb_{sgn_j}", (wall_thick + 0.03, 0.055, 1.78), (wall_x, by + sgn_j * 0.53, floor_top_z + 0.89), bevel=0.01, mat=mat_trim))
            # Fold-down boarding steps below airlock door
            for step_i in range(3):
                sz = floor_top_z - 0.22 * (step_i + 1)
                sx = wall_x + 0.08 + 0.075 * step_i
                objs.append(bc.create_box(f"BoardingStep_{step_i}", (0.18, 1.06, 0.045), (sx, by, sz), bevel=0.008, mat=mat_trim))
            objs.extend(make_airlock_door_animated((wall_x, by - 0.52, floor_top_z), 1.04, 1.78, mat_primary, mat_trim, mat_glass, mat_emissive))

    # End wall segments (front cab Y in [+6.6..+8.8], rear vestibule Y in [-8.8..-6.6]) with small observation side-windows
    for sy_tag, yc in [("Front", 7.7), ("Rear", -7.7)]:
        for sx, side in [(-wall_x, -1), (wall_x, 1)]:
            objs.extend(make_rounded_window_wall_segment(
                f"{sy_tag}SideBay_{side}", yc, 2.2, sx, side, floor_top_z, wall_h, wall_thick,
                win_w=0.95, win_h=0.95, win_z=floor_top_z + 1.28,
                mat_ext=mat_primary, mat_int=mat_wall, mat_trim=mat_trim, mat_glass=mat_glass
            ))

    # 4. Front Observation Cab Bulkhead (+Y = +8.8m -> glTF -Z Forward)
    front_y = body_len * 0.5
    objs.append(bc.create_box("FrontWall_LowerExt", (3.68, 0.11, 1.12), (0, front_y + 0.03, floor_top_z + 0.56), bevel=0.02, mat=mat_primary, uv_scale=0.35))
    objs.append(bc.create_box("FrontWall_LowerInt", (3.52, 0.09, 1.12), (0, front_y - 0.05, floor_top_z + 0.56), bevel=0.015, mat=mat_wall, uv_scale=0.5))
    objs.append(bc.create_box("FrontWall_Upper", (3.68, 0.18, 0.34), (0, front_y, floor_top_z + wall_h - 0.17), bevel=0.02, mat=mat_primary, uv_scale=0.35))
    # Center reinforced pier + left/right corner pillars leaving wide unobstructed observation windshields
    objs.append(bc.create_box("FrontCenterPier", (0.86, 0.20, 0.90), (0.0, front_y, floor_top_z + 1.45), bevel=0.015, mat=mat_primary, uv_scale=0.45))
    for sx in (-1.56, 1.56):
        objs.append(bc.create_box(f"FrontCornerPillar_{sx:.1f}", (0.34, 0.20, 0.90), (sx, front_y, floor_top_z + 1.45), bevel=0.015, mat=mat_trim))
    for sx in (-0.91, 0.91):
        objs.append(bc.create_box(f"FrontWindshield_{sx:.1f}", (0.96, 0.025, 0.78), (sx, front_y, floor_top_z + 1.46), bevel=0.005, mat=mat_glass))
        objs.append(bc.create_box(f"FrontWindshieldFrame_{sx:.1f}", (1.02, 0.21, 0.05), (sx, front_y, floor_top_z + 1.07), bevel=0.01, mat=mat_trim))
        objs.append(bc.create_box(f"FrontWindshieldTop_{sx:.1f}", (1.02, 0.21, 0.05), (sx, front_y, floor_top_z + 1.85), bevel=0.01, mat=mat_trim))
        # Wiper arm
        wiper = bc.create_box(f"FrontWiper_{sx:.1f}", (0.03, 0.03, 0.56), (sx - 0.18 if sx < 0 else sx + 0.18, front_y + 0.06, floor_top_z + 1.44), bevel=0.004, mat=mat_trim)
        wiper.rotation_euler = (0, 0.32 if sx < 0 else -0.32, 0)
        objs.append(wiper)
    # Locomotive Headlight housing + air horn + snow-plow pilot bumper + grab rails
    objs.append(bc.create_cylinder("Headlight_Housing", 0.24, 0.30, (0, front_y + 0.12, floor_top_z + 2.28), rot=(math.pi * 0.5, 0, 0), segs=20, bevel=0.015, mat=mat_trim))
    objs.append(bc.create_cylinder("Headlight_Lens", 0.19, 0.06, (0, front_y + 0.26, floor_top_z + 2.28), rot=(math.pi * 0.5, 0, 0), segs=20, mat=mat_emissive))
    objs.append(bc.create_cylinder("RoofAirHorn", 0.07, 0.34, (-0.52, front_y - 0.35, floor_top_z + wall_h + arch_h - 0.02), rot=(math.pi * 0.5, 0, 0), segs=12, mat=mat_trim))
    objs.append(bc.create_box("FrontPilot_Beam", (3.30, 0.24, 0.24), (0, front_y + 0.14, floor_top_z - 0.16), bevel=0.025, mat=mat_trim))
    for sx in (-1.38, 1.38):
        objs.append(bc.create_cylinder(f"FrontMarkerLight_{sx:.1f}", 0.075, 0.08, (sx, front_y + 0.12, floor_top_z + 0.85), rot=(math.pi * 0.5, 0, 0), segs=14, mat=mat_emissive))
        objs.append(bc.create_cylinder(f"FrontGrabRail_{sx:.1f}", 0.02, 1.25, (sx, front_y + 0.16, floor_top_z + 1.35), segs=10, mat=mat_trim))

    # 5. Front Driver & Watch Console (inside cab at Y=+7.95m)
    console_y = 7.95
    objs.append(bc.create_box("DriverConsole_Base", (2.40, 0.78, 0.94), (0, console_y, floor_top_z + 0.47), bevel=0.025, mat=mat_trim, uv_scale=0.8))
    objs.append(bc.create_box("DriverConsole_SlantDesk", (2.30, 0.68, 0.18), (0, console_y + 0.05, floor_top_z + 0.98), bevel=0.02, mat=mat_primary, uv_scale=1.0))
    for gx in (-0.70, -0.38, 0.0, 0.38, 0.70):
        objs.append(bc.create_cylinder(f"ConsoleGauge_Rim_{gx:.2f}", 0.082, 0.055, (gx, console_y - 0.12, floor_top_z + 1.09), rot=(math.pi * 0.35, 0, 0), segs=16, mat=mat_trim))
        objs.append(bc.create_cylinder(f"ConsoleGauge_Dial_{gx:.2f}", 0.064, 0.03, (gx, console_y - 0.145, floor_top_z + 1.10), rot=(math.pi * 0.35, 0, 0), segs=16, mat=mat_emissive))
    # Console toggle switch bank & warning lamps
    for sw_i in range(6):
        sw_x = -0.92 + sw_i * 0.09
        objs.append(bc.create_cylinder(f"ConsoleSwitch_{sw_i}", 0.012, 0.045, (sw_x, console_y + 0.04, floor_top_z + 1.08), rot=(-0.2, 0, 0), segs=8, mat=mat_trim))
    objs.append(bc.create_cylinder("ConsoleEmergencyBtn", 0.042, 0.035, (0.88, console_y + 0.04, floor_top_z + 1.08), segs=14, mat=mat_accent))
    # Throttle Quadrant & Brass Brake Handle
    objs.append(bc.create_box("Throttle_Quadrant", (0.14, 0.26, 0.10), (-0.18, console_y + 0.06, floor_top_z + 1.08), bevel=0.012, mat=mat_trim))
    objs.append(bc.create_cylinder("Throttle_Shaft", 0.02, 0.28, (-0.18, console_y + 0.05, floor_top_z + 1.20), rot=(-0.25, 0, 0), segs=10, mat=mat_trim))
    objs.append(bc.create_cylinder("Throttle_Grip", 0.034, 0.13, (-0.18, console_y + 0.09, floor_top_z + 1.33), rot=(0, math.pi * 0.5, 0), segs=12, mat=mat_accent))
    objs.append(bc.create_cylinder("Brake_Shaft", 0.02, 0.24, (0.20, console_y + 0.05, floor_top_z + 1.18), rot=(0.18, 0, 0), segs=10, mat=mat_trim))
    objs.append(bc.create_uv_sphere("Brake_Knob", 0.040, (0.20, console_y + 0.02, floor_top_z + 1.30), mat=mat_accent))
    # Driver Swivel Stool + backrest
    objs.append(bc.create_cylinder("DriverSeat_Base", 0.22, 0.04, (0.0, 7.12, floor_top_z + 0.02), segs=16, mat=mat_trim))
    objs.append(bc.create_cylinder("DriverSeat_Post", 0.05, 0.52, (0.0, 7.12, floor_top_z + 0.28), segs=12, mat=mat_trim))
    objs.append(bc.create_cylinder("DriverSeat_Cushion", 0.24, 0.09, (0.0, 7.12, floor_top_z + 0.56), segs=18, mat=mat_accent))
    objs.append(bc.create_box("DriverSeat_Back", (0.40, 0.07, 0.26), (0.0, 6.91, floor_top_z + 0.74), bevel=0.02, mat=mat_accent))

    # 6. Rear Vestibule Bulkhead & Accordion Bellows (-Y = -8.8m)
    rear_y = -body_len * 0.5
    for sx in (-1.28, 1.28):
        objs.append(bc.create_box(f"RearWall_SideExt_{sx:.1f}", (1.12, 0.11, wall_h), (sx, rear_y - 0.03, floor_top_z + wall_h * 0.5), bevel=0.02, mat=mat_primary, uv_scale=0.35))
        objs.append(bc.create_box(f"RearWall_SideInt_{sx:.1f}", (1.06, 0.08, wall_h), (sx, rear_y + 0.05, floor_top_z + wall_h * 0.5), bevel=0.015, mat=mat_wall, uv_scale=0.5))
    objs.append(bc.create_box("RearWall_Top", (1.44, 0.18, 0.35), (0, rear_y, floor_top_z + wall_h - 0.175), bevel=0.02, mat=mat_primary, uv_scale=0.35))
    objs.append(bc.create_box("RearPassDoor", (1.05, 0.08, 1.85), (0, rear_y, floor_top_z + 0.925), bevel=0.015, mat=mat_trim))
    objs.append(bc.create_box("RearPassDoor_Glass", (0.55, 0.10, 0.65), (0, rear_y, floor_top_z + 1.32), bevel=0.005, mat=mat_glass))
    for sx in (-1.38, 1.38):
        objs.append(bc.create_cylinder(f"RearMarkerLight_{sx:.1f}", 0.07, 0.08, (sx, rear_y - 0.12, floor_top_z + 0.85), rot=(math.pi * 0.5, 0, 0), segs=14, mat=mat_emissive))

    for end_y, sgn, b_w in [(front_y + 0.22, 1, 0.78), (rear_y - 0.25, -1, 1.45)]:
        for rib in range(4):
            ry = end_y + sgn * rib * 0.11
            objs.append(bc.create_box(f"Bellows_{sgn}_{rib}", (b_w, 0.075, 1.98), (0, ry, floor_top_z + 1.01), bevel=0.025, mat=mat_trim))
        objs.append(bc.create_box(f"Coupler_{sgn}", (0.38, 0.58, 0.24), (0, end_y + sgn * 0.36, floor_top_z - 0.22), bevel=0.02, mat=mat_trim))

    # 7. Curved Ribbed Ceiling, Roof & Sealed Gable Bulkheads
    objs.extend(make_curved_ceiling_and_bulkheads(body_len, int_half_w + 0.06, floor_top_z + wall_h, arch_h, mat_ceiling, mat_primary, mat_trim))

    # 8. Overhead Luggage Racks (both walls above windows)
    for sx, side in [(-1.42, -1), (1.42, 1)]:
        rack_z = floor_top_z + 1.94
        objs.append(bc.create_box(f"LuggageRail_{side}", (0.04, 12.6, 0.04), (sx - side * 0.22, 0.0, rack_z + 0.04), bevel=0.008, mat=mat_trim))
        for sy in range(-6, 7, 2):
            objs.append(bc.create_box(f"LuggageBracket_{side}_{sy}", (0.48, 0.04, 0.04), (sx, float(sy), rack_z), bevel=0.006, mat=mat_trim))
        for slat_x in (-0.16, -0.05, 0.06, 0.17):
            objs.append(bc.create_box(f"LuggageSlat_{side}_{slat_x:.2f}", (0.03, 12.5, 0.015), (sx + slat_x, 0.0, rack_z + 0.018), bevel=0.003, mat=mat_floor))

    # 9. Warm Interior Ceiling Sconce Globes (MAT_EMISSIVE)
    for ly in (-5.0, 0.0, 5.0):
        objs.append(bc.create_cylinder(f"CeilingLampBase_{ly}", 0.16, 0.045, (0, ly, floor_top_z + wall_h + arch_h - 0.03), segs=18, mat=mat_trim))
        objs.append(bc.create_uv_sphere(f"CeilingLampBulb_{ly}", 0.12, (0, ly, floor_top_z + wall_h + arch_h - 0.10), scale=(1, 1, 0.72), mat=mat_emissive))

    out_path = os.path.abspath("assets/models/train/train_car_shell.glb")
    meta = bc.export_glb(objs, out_path, mount_type="floor", apply_pivot=False, surface_z=floor_top_z)
    return meta


if __name__ == "__main__":
    meta = build_train_car()
    with open("assets/models/train/_meta.json", "w") as f:
        json.dump({"train_car_shell": meta}, f, indent=2)
