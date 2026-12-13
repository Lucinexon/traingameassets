#!/usr/bin/env python3
"""
Builds the Hero Train Car: /assets/models/train/train_car_shell.glb
Spacious ~18m long x 3.4m interior width x 2.7m interior ceiling height.
Includes bogies/wheels, accordion bellows, recessed rounded panoramic windows
with separate MAT_GLASS meshes & thick rubber gaskets, curved ribbed ceiling,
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


def make_rounded_window_wall_segment(name: str, length: float, wall_x: float, side: int, floor_z: float, wall_h: float, thickness: float, win_w: float, win_h: float, win_z: float, mat_ext, mat_int, mat_trim, mat_glass):
    """
    Creates one 2.3m wall bay with a true recessed rounded-rectangle panoramic window opening,
    interior wall paneling, exterior riveted steel cladding, thick rubber gasket frame, and separate glass pane.
    """
    objs = []
    # Build frame strips around the window opening (top, bottom, left pillar, right pillar)
    # Center of window opening in local Y is 0.
    half_l = length * 0.5
    half_ww = win_w * 0.5
    pillar_w = half_l - half_ww
    bot_h = win_z - win_h * 0.5 - floor_z
    top_h = (floor_z + wall_h) - (win_z + win_h * 0.5)

    ext_x = wall_x + side * (thickness * 0.35)
    int_x = wall_x - side * (thickness * 0.35)

    # Lower wall panel (exterior + interior)
    objs.append(bc.create_box(f"{name}_ExtBot", (thickness * 0.55, length, bot_h), (ext_x, 0, floor_z + bot_h * 0.5), bevel=0.008, mat=mat_ext, uv_scale=0.5))
    objs.append(bc.create_box(f"{name}_IntBot", (thickness * 0.45, length, bot_h), (int_x, 0, floor_z + bot_h * 0.5), bevel=0.008, mat=mat_int, uv_scale=0.5))

    # Upper wall panel
    top_cz = win_z + win_h * 0.5 + top_h * 0.5
    objs.append(bc.create_box(f"{name}_ExtTop", (thickness * 0.55, length, top_h), (ext_x, 0, top_cz), bevel=0.008, mat=mat_ext, uv_scale=0.5))
    objs.append(bc.create_box(f"{name}_IntTop", (thickness * 0.45, length, top_h), (int_x, 0, top_cz), bevel=0.008, mat=mat_int, uv_scale=0.5))

    # Left & Right window pillars
    for sgn, tag in [(-1, "L"), (1, "R")]:
        py = sgn * (half_ww + pillar_w * 0.5)
        objs.append(bc.create_box(f"{name}_ExtPil{tag}", (thickness * 0.55, pillar_w, win_h), (ext_x, py, win_z), bevel=0.008, mat=mat_ext, uv_scale=0.5))
        objs.append(bc.create_box(f"{name}_IntPil{tag}", (thickness * 0.45, pillar_w, win_h), (int_x, py, win_z), bevel=0.008, mat=mat_int, uv_scale=0.5))

    # Thick rubber window gasket (beveled recessed frame + rounded corner bosses)
    g_thick = 0.045
    g_depth = thickness + 0.03
    # Top & bottom gasket rails
    objs.append(bc.create_box(f"{name}_GasketTop", (g_depth, win_w + 0.02, g_thick), (wall_x, 0, win_z + win_h * 0.5 - g_thick * 0.3), bevel=0.014, mat=mat_trim, uv_scale=1.5))
    objs.append(bc.create_box(f"{name}_GasketBot", (g_depth, win_w + 0.02, g_thick), (wall_x, 0, win_z - win_h * 0.5 + g_thick * 0.3), bevel=0.014, mat=mat_trim, uv_scale=1.5))
    # Left & right gasket rails + sill ledge
    for sgn, tag in [(-1, "L"), (1, "R")]:
        objs.append(bc.create_box(f"{name}_Gasket{tag}", (g_depth, g_thick, win_h), (wall_x, sgn * (half_ww - g_thick * 0.3), win_z), bevel=0.014, mat=mat_trim, uv_scale=1.5))
    # Interior wooden windowsill
    objs.append(bc.create_box(f"{name}_Sill", (0.14, win_w + 0.06, 0.035), (wall_x - side * 0.08, 0, win_z - win_h * 0.5 - 0.01), bevel=0.008, mat=mat_trim, uv_scale=1.2))

    # Separate Glass Mesh (MAT_GLASS)
    glass = bc.create_box(f"{name}_Glass", (0.018, win_w - 0.04, win_h - 0.04), (wall_x, 0, win_z), bevel=0.004, mat=mat_glass, uv_scale=1.0)
    objs.append(glass)
    return objs


def make_curved_ceiling(length: float, half_w: float, base_z: float, arch_h: float, mat_ceil, mat_ext, mat_trim):
    """Creates arched passenger-car ceiling shell + exterior roof + structural ribs."""
    objs = []
    segs = 18
    bm = bmesh.new()
    y0, y1 = -length * 0.5, length * 0.5
    # Create double-walled curved roof arc
    ring_verts_in = []
    ring_verts_out = []
    for y in (y0, y1):
        row_in = []
        row_out = []
        for i in range(segs + 1):
            t = i / segs
            ang = math.pi * (1.0 - t)  # pi -> 0
            x = math.cos(ang) * half_w
            z_in = base_z + math.sin(ang) * arch_h
            z_out = base_z + math.sin(ang) * (arch_h + 0.14)
            row_in.append(bm.verts.new((x, y, z_in)))
            row_out.append(bm.verts.new((x * 1.04, y, z_out)))
        ring_verts_in.append(row_in)
        ring_verts_out.append(row_out)

    # Interior ceiling faces (normal pointing down)
    for i in range(segs):
        f = bm.faces.new((ring_verts_in[0][i], ring_verts_in[1][i], ring_verts_in[1][i+1], ring_verts_in[0][i+1]))
        f.material_index = 0
    # Exterior roof faces (normal pointing up)
    for i in range(segs):
        f = bm.faces.new((ring_verts_out[0][i+1], ring_verts_out[1][i+1], ring_verts_out[1][i], ring_verts_out[0][i]))
        f.material_index = 1
    # Front/Back caps
    for i in range(segs):
        f0 = bm.faces.new((ring_verts_in[0][i], ring_verts_in[0][i+1], ring_verts_out[0][i+1], ring_verts_out[0][i]))
        f0.material_index = 1
        f1 = bm.faces.new((ring_verts_out[1][i], ring_verts_out[1][i+1], ring_verts_in[1][i+1], ring_verts_in[1][i]))
        f1.material_index = 1

    mesh = bpy.data.meshes.new("TrainRoofShell")
    bm.to_mesh(mesh)
    bm.free()
    roof = bpy.data.objects.new("TrainRoofShell", mesh)
    bpy.context.scene.collection.objects.link(roof)
    roof.data.materials.append(mat_ceil)
    roof.data.materials.append(mat_ext)
    bc.set_smooth(roof, True)
    bc.uv_box_project(roof, scale=0.45)
    objs.append(roof)

    # Interior arched ceiling ribs (every ~2.2m)
    for ry in [-7.5, -5.2, -2.9, -0.6, 1.7, 4.0, 6.3]:
        rib_bm = bmesh.new()
        r_pts = []
        for i in range(segs + 1):
            t = i / segs
            ang = math.pi * (1.0 - t)
            x = math.cos(ang) * (half_w - 0.02)
            z = base_z + math.sin(ang) * (arch_h - 0.02)
            r_pts.append(Vector((x, ry, z)))
        # Extrude thin arch rib
        for i in range(segs):
            p0, p1 = r_pts[i], r_pts[i+1]
            v0 = rib_bm.verts.new((p0.x, ry - 0.04, p0.z))
            v1 = rib_bm.verts.new((p1.x, ry - 0.04, p1.z))
            v2 = rib_bm.verts.new((p1.x, ry + 0.04, p1.z))
            v3 = rib_bm.verts.new((p0.x, ry + 0.04, p0.z))
            rib_bm.faces.new((v0, v1, v2, v3))
        bmesh.ops.solidify(rib_bm, geom=rib_bm.faces[:], thickness=0.045)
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
    """Creates realistic 2-axle railway bogie with flanged wheels, side frames, springs & axle boxes."""
    objs = []
    # Side beams
    for sx in (-0.86, 0.86):
        objs.append(bc.create_box(f"{name}_Frame_{sx:.1f}", (0.12, 2.35, 0.22), (sx, y_center, z_rail + 0.44), bevel=0.015, mat=mat_dark))
        # Coil springs
        for sy in (-0.38, 0.38):
            objs.append(bc.create_cylinder(f"{name}_Spring_{sx:.1f}_{sy:.1f}", 0.09, 0.24, (sx, y_center + sy, z_rail + 0.62), segs=12, bevel=0.005, mat=mat_steel))
    # Cross bolster
    objs.append(bc.create_box(f"{name}_Bolster", (1.85, 0.42, 0.24), (0, y_center, z_rail + 0.56), bevel=0.015, mat=mat_dark))

    # 2 Axles + 4 Flanged Steel Wheels (standard gauge ~1.435m)
    wheel_r = 0.42
    for ay in (-0.78, 0.78):
        wy = y_center + ay
        wz = z_rail + wheel_r
        # Axle shaft
        objs.append(bc.create_cylinder(f"{name}_Axle_{ay:.1f}", 0.075, 1.76, (0, wy, wz), rot=(0, math.pi*0.5, 0), segs=14, bevel=0.005, mat=mat_dark))
        for sx in (-0.72, 0.72):
            # Wheel tread
            objs.append(bc.create_cylinder(f"{name}_Wheel_{ay:.1f}_{sx:.1f}", wheel_r, 0.13, (sx, wy, wz), rot=(0, math.pi*0.5, 0), segs=24, bevel=0.01, mat=mat_steel))
            # Inner wheel flange
            flange_x = sx - (0.065 if sx > 0 else -0.065)
            objs.append(bc.create_cylinder(f"{name}_Flange_{ay:.1f}_{sx:.1f}", wheel_r + 0.04, 0.03, (flange_x, wy, wz), rot=(0, math.pi*0.5, 0), segs=24, bevel=0.005, mat=mat_dark))
    return objs


def make_airlock_door_animated(hinge_loc: tuple, door_w: float, door_h: float, mat_primary, mat_trim, mat_glass, mat_emissive):
    """Creates hinged Locking Vestibule Airlock Door with frosted porthole, wheel lock, and Open/Close NLA clips."""
    hinge = bpy.data.objects.new("VestibuleAirlockDoor_Hinge", None)
    hinge.empty_display_type = 'PLAIN_AXES'
    hinge.location = hinge_loc
    bpy.context.scene.collection.objects.link(hinge)

    # Door slab extends along +Y from hinge_loc? Wait: side wall door sits at X=1.74, swings outward!
    # Or rear vestibule bulkhead door sits at Y=-8.1, swings along X. Let's make a side airlock door at X=+1.76!
    # When closed, door slab lies along Y (width = door_w along Y, thickness along X).
    slab = bc.create_box("AirlockDoor_Slab", (0.09, door_w, door_h), (0, door_w * 0.5, door_h * 0.5), bevel=0.015, mat=mat_primary, uv_scale=0.8)
    slab.parent = hinge

    # Heavy locking frame around door
    frame_top = bc.create_box("AirlockDoor_FrameTop", (0.11, door_w - 0.04, 0.08), (0, door_w * 0.5, door_h - 0.04), bevel=0.01, mat=mat_trim)
    frame_top.parent = hinge

    # Porthole rim + frosted glass
    porthole_z = door_h * 0.66
    porthole_y = door_w * 0.5
    rim = bc.create_torus_ring("AirlockDoor_PortholeRim", 0.17, 0.028, loc=(0.04, porthole_y, porthole_z), rot=(0, math.pi*0.5, 0), segs=20, mat=mat_trim)
    rim.parent = hinge
    glass = bc.create_cylinder("AirlockDoor_PortholeGlass", 0.16, 0.04, loc=(0, porthole_y, porthole_z), rot=(0, math.pi*0.5, 0), segs=20, bevel=0.003, mat=mat_glass)
    glass.parent = hinge

    # Locking wheel handle
    wheel = bc.create_torus_ring("AirlockDoor_LockWheel", 0.11, 0.018, loc=(-0.065, door_w * 0.78, door_h * 0.45), rot=(0, math.pi*0.5, 0), segs=16, mat=mat_trim)
    wheel.parent = hinge
    hub = bc.create_cylinder("AirlockDoor_LockHub", 0.03, 0.06, loc=(-0.045, door_w * 0.78, door_h * 0.45), rot=(0, math.pi*0.5, 0), segs=12, mat=mat_trim)
    hub.parent = hinge
    # Status indicator LED
    led = bc.create_box("AirlockDoor_StatusLED", (0.03, 0.05, 0.03), (-0.055, door_w * 0.78, door_h * 0.56), bevel=0.004, mat=mat_emissive)
    led.parent = hinge

    # Create Open and Close animation clips on hinge.rotation_euler (Z-axis swing)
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

    return [hinge, slab, frame_top, rim, glass, wheel, hub, led]


def build_train_car():
    bc.reset_scene()

    # Materials using 2048px generated textures + hyper-customization slot names
    mat_floor = bc.make_pbr_material("MAT_FLOOR", "wood_planks_2k", metallic=0.0, normal_strength=0.95)
    mat_wall = bc.make_pbr_material("MAT_WALL", "train_wall_2k", metallic=0.0, normal_strength=0.75)
    mat_ceiling = bc.make_pbr_material("MAT_CEILING", "train_wall_2k", tint=(1.04, 1.02, 0.96), metallic=0.0, normal_strength=0.55)
    mat_trim = bc.make_pbr_material("MAT_TRIM", "steel_dark_1k", metallic=0.55, normal_strength=0.85)
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_riveted_2k", metallic=0.35, normal_strength=1.0)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "cozy_plaid_1k", metallic=0.0, normal_strength=0.7)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.76, 0.89, 0.96, 1.0), roughness=0.14, alpha=0.45)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.72, 0.25, 1.0), strength=3.5, tex_prefix="amber_emissive_1k")

    objs = []

    # Dimensions: 18.0m total body length, 3.4m interior width, 2.7m interior ceiling height
    # Z=0 is rail bottom of wheels; chassis floor bottom at Z=0.96, interior floor surface at Z=1.12
    z_rail = 0.0
    floor_top_z = 1.12
    floor_thick = 0.16
    int_half_w = 1.70  # 3.4m interior width
    wall_thick = 0.14
    wall_x = int_half_w + wall_thick * 0.5  # 1.77m
    wall_h = 2.05
    arch_h = 0.65  # 2.05 + 0.65 = 2.70m interior ceiling height!
    body_len = 17.6

    # 1. Underframe Chassis & Bogies
    objs.append(bc.create_box("Chassis_Underframe", (3.35, body_len, 0.22), (0, 0, floor_top_z - floor_thick - 0.11), bevel=0.02, mat=mat_trim, uv_scale=0.5))
    objs.append(bc.create_box("Chassis_FuelTank", (1.3, 2.4, 0.42), (0, -0.5, floor_top_z - 0.52), bevel=0.04, mat=mat_primary, uv_scale=0.6))
    objs.append(bc.create_cylinder("Chassis_AirTankL", 0.16, 1.4, (-0.95, 1.8, floor_top_z - 0.48), rot=(math.pi*0.5, 0, 0), segs=16, mat=mat_trim))
    objs.append(bc.create_cylinder("Chassis_AirTankR", 0.16, 1.4, (0.95, 1.8, floor_top_z - 0.48), rot=(math.pi*0.5, 0, 0), segs=16, mat=mat_trim))
    objs.extend(make_bogie("Bogie_Front", 5.6, z_rail, mat_trim, mat_primary))
    objs.extend(make_bogie("Bogie_Rear", -5.6, z_rail, mat_trim, mat_primary))

    # 2. Weathered Plank Floor (MAT_FLOOR) + Steel Outer Skirt
    objs.append(bc.create_box("Train_FloorPlanks", (int_half_w * 2.0 + 0.16, body_len, floor_thick), (0, 0, floor_top_z - floor_thick * 0.5), bevel=0.012, mat=mat_floor, uv_scale=0.45))
    # Exterior bottom trim skirt
    for sx in (-wall_x, wall_x):
        objs.append(bc.create_box(f"ExtSkirt_{sx:.1f}", (0.12, body_len, 0.20), (sx, 0, floor_top_z - 0.14), bevel=0.015, mat=mat_trim, uv_scale=0.5))

    # 3. Side Walls with Recessed Panoramic Windows (6 bays along Y from -6.6 to +6.6)
    bay_len = 2.2
    bay_centers = [-5.5, -3.3, -1.1, 1.1, 3.3, 5.5]
    for idx, by in enumerate(bay_centers):
        # Left wall (-X): all 6 bays are panoramic windows
        objs.extend(make_rounded_window_wall_segment(
            f"WallL_Bay{idx}", bay_len, -wall_x, -1, floor_top_z, wall_h, wall_thick,
            win_w=1.42, win_h=1.08, win_z=floor_top_z + 1.24,
            mat_ext=mat_primary, mat_int=mat_wall, mat_trim=mat_trim, mat_glass=mat_glass
        ))
        # Right wall (+X): bay 0 is the Locking Vestibule Airlock Door bay; bays 1..5 are panoramic windows
        if idx > 0:
            objs.extend(make_rounded_window_wall_segment(
                f"WallR_Bay{idx}", bay_len, wall_x, 1, floor_top_z, wall_h, wall_thick,
                win_w=1.42, win_h=1.08, win_z=floor_top_z + 1.24,
                mat_ext=mat_primary, mat_int=mat_wall, mat_trim=mat_trim, mat_glass=mat_glass
            ))
        else:
            # Airlock door jamb pillars & header
            objs.append(bc.create_box("AirlockBay_Header", (wall_thick, bay_len, 0.25), (wall_x, by, floor_top_z + wall_h - 0.125), bevel=0.01, mat=mat_primary))
            objs.append(bc.create_box("AirlockBay_PilF", (wall_thick, 0.55, wall_h - 0.25), (wall_x, by + 0.825, floor_top_z + (wall_h - 0.25)*0.5), bevel=0.01, mat=mat_primary))
            objs.append(bc.create_box("AirlockBay_PilB", (wall_thick, 0.55, wall_h - 0.25), (wall_x, by - 0.825, floor_top_z + (wall_h - 0.25)*0.5), bevel=0.01, mat=mat_primary))
            # Fold-down boarding steps below airlock door (tucked within loading gauge)
            for step_i in range(3):
                sz = floor_top_z - 0.22 * (step_i + 1)
                sx = wall_x + 0.08 + 0.07 * step_i
                objs.append(bc.create_box(f"BoardingStep_{step_i}", (0.18, 1.02, 0.045), (sx, by, sz), bevel=0.008, mat=mat_trim))
            # Animated Locking Airlock Door
            objs.extend(make_airlock_door_animated((wall_x, by - 0.52, floor_top_z), 1.04, 1.78, mat_primary, mat_trim, mat_glass, mat_emissive))

    # End wall segments (front cab Y in [+6.6..+8.8], rear vestibule Y in [-8.8..-6.6])
    for sy_tag, yc in [("Front", 7.7), ("Rear", -7.7)]:
        for sx in (-wall_x, wall_x):
            objs.append(bc.create_box(f"{sy_tag}SideExt_{sx:.1f}", (wall_thick*0.55, 2.2, wall_h), (sx + (0.03 if sx>0 else -0.03), yc, floor_top_z + wall_h*0.5), bevel=0.01, mat=mat_primary, uv_scale=0.5))
            objs.append(bc.create_box(f"{sy_tag}SideInt_{sx:.1f}", (wall_thick*0.45, 2.2, wall_h), (sx - (0.03 if sx>0 else -0.03), yc, floor_top_z + wall_h*0.5), bevel=0.01, mat=mat_wall, uv_scale=0.5))

    # 4. Front Observation Cab Bulkhead (+Y = +8.8m -> glTF -Z Forward)
    front_y = body_len * 0.5
    objs.append(bc.create_box("FrontWall_Lower", (3.68, 0.18, 1.15), (0, front_y, floor_top_z + 0.575), bevel=0.02, mat=mat_primary, uv_scale=0.5))
    objs.append(bc.create_box("FrontWall_Upper", (3.68, 0.18, 0.35), (0, front_y, floor_top_z + wall_h - 0.175), bevel=0.02, mat=mat_primary, uv_scale=0.5))
    for sx in (-1.45, 0.0, 1.45):
        objs.append(bc.create_box(f"FrontPillar_{sx:.1f}", (0.24, 0.18, 0.92), (sx, front_y, floor_top_z + 1.46), bevel=0.015, mat=mat_trim))
    # Front Windshields (MAT_GLASS)
    for sx in (-0.72, 0.72):
        objs.append(bc.create_box(f"FrontWindshield_{sx:.1f}", (1.16, 0.025, 0.78), (sx, front_y, floor_top_z + 1.46), bevel=0.005, mat=mat_glass))
    # Locomotive Headlight housing
    objs.append(bc.create_cylinder("Headlight_Housing", 0.22, 0.26, (0, front_y + 0.10, floor_top_z + 2.22), rot=(math.pi*0.5, 0, 0), segs=18, mat=mat_trim))
    objs.append(bc.create_cylinder("Headlight_Lens", 0.18, 0.06, (0, front_y + 0.22, floor_top_z + 2.22), rot=(math.pi*0.5, 0, 0), segs=18, mat=mat_emissive))

    # 5. Front Driver & Watch Console (inside cab at Y=+7.8m)
    console_y = 7.95
    objs.append(bc.create_box("DriverConsole_Base", (2.35, 0.78, 0.94), (0, console_y, floor_top_z + 0.47), bevel=0.025, mat=mat_trim, uv_scale=0.8))
    objs.append(bc.create_box("DriverConsole_SlantDesk", (2.25, 0.65, 0.18), (0, console_y + 0.05, floor_top_z + 0.98), bevel=0.02, mat=mat_primary, uv_scale=1.0))
    # Analog glowing gauges
    for gx in (-0.65, -0.35, 0.0, 0.35, 0.65):
        objs.append(bc.create_cylinder(f"ConsoleGauge_Rim_{gx:.2f}", 0.075, 0.05, (gx, console_y - 0.12, floor_top_z + 1.09), rot=(math.pi*0.35, 0, 0), segs=16, mat=mat_trim))
        objs.append(bc.create_cylinder(f"ConsoleGauge_Dial_{gx:.2f}", 0.06, 0.03, (gx, console_y - 0.14, floor_top_z + 1.10), rot=(math.pi*0.35, 0, 0), segs=16, mat=mat_emissive))
    # Throttle & Brake Levers
    objs.append(bc.create_cylinder("Throttle_Shaft", 0.02, 0.28, (-0.18, console_y + 0.05, floor_top_z + 1.18), rot=(-0.25, 0, 0), segs=10, mat=mat_trim))
    objs.append(bc.create_cylinder("Throttle_Grip", 0.032, 0.12, (-0.18, console_y + 0.09, floor_top_z + 1.31), rot=(0, math.pi*0.5, 0), segs=12, mat=mat_accent))
    objs.append(bc.create_cylinder("Brake_Shaft", 0.02, 0.24, (0.20, console_y + 0.05, floor_top_z + 1.16), rot=(0.18, 0, 0), segs=10, mat=mat_trim))
    objs.append(bc.create_uv_sphere("Brake_Knob", 0.038, (0.20, console_y + 0.02, floor_top_z + 1.28), mat=mat_accent))
    # Driver Swivel Stool
    objs.append(bc.create_cylinder("DriverSeat_Post", 0.05, 0.54, (0.0, 7.12, floor_top_z + 0.27), segs=12, mat=mat_trim))
    objs.append(bc.create_cylinder("DriverSeat_Cushion", 0.24, 0.09, (0.0, 7.12, floor_top_z + 0.56), segs=18, mat=mat_accent))

    # 6. Rear Vestibule Bulkhead & Accordion Bellows (-Y = -8.8m)
    rear_y = -body_len * 0.5
    for sx in (-1.28, 1.28):
        objs.append(bc.create_box(f"RearWall_Side_{sx:.1f}", (1.12, 0.18, wall_h), (sx, rear_y, floor_top_z + wall_h*0.5), bevel=0.02, mat=mat_primary, uv_scale=0.5))
    objs.append(bc.create_box("RearWall_Top", (1.44, 0.18, 0.35), (0, rear_y, floor_top_z + wall_h - 0.175), bevel=0.02, mat=mat_primary))
    objs.append(bc.create_box("RearPassDoor", (1.05, 0.08, 1.85), (0, rear_y, floor_top_z + 0.925), bevel=0.015, mat=mat_trim))
    objs.append(bc.create_box("RearPassDoor_Glass", (0.55, 0.10, 0.65), (0, rear_y, floor_top_z + 1.32), bevel=0.005, mat=mat_glass))
    # Front & Rear Ribbed Accordion Bellows + Couplers
    for end_y, sgn in [(front_y + 0.25, 1), (rear_y - 0.25, -1)]:
        for rib in range(4):
            ry = end_y + sgn * rib * 0.11
            objs.append(bc.create_box(f"Bellows_{sgn}_{rib}", (1.45, 0.07, 2.05), (0, ry, floor_top_z + 1.05), bevel=0.025, mat=mat_trim))
        # Coupler buffer
        objs.append(bc.create_box(f"Coupler_{sgn}", (0.36, 0.55, 0.22), (0, end_y + sgn * 0.35, floor_top_z - 0.22), bevel=0.02, mat=mat_trim))

    # 7. Curved Ribbed Ceiling & Roof
    objs.extend(make_curved_ceiling(body_len, int_half_w + 0.06, floor_top_z + wall_h, arch_h, mat_ceiling, mat_primary, mat_trim))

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
        objs.append(bc.create_cylinder(f"CeilingLampBase_{ly}", 0.14, 0.04, (0, ly, floor_top_z + wall_h + arch_h - 0.03), segs=16, mat=mat_trim))
        objs.append(bc.create_uv_sphere(f"CeilingLampBulb_{ly}", 0.11, (0, ly, floor_top_z + wall_h + arch_h - 0.10), scale=(1, 1, 0.7), mat=mat_emissive))

    out_path = os.path.abspath("assets/models/train/train_car_shell.glb")
    meta = bc.export_glb(objs, out_path, mount_type="floor", apply_pivot=False, surface_z=floor_top_z)
    return meta


if __name__ == "__main__":
    meta = build_train_car()
    with open("assets/models/train/_meta.json", "w") as f:
        json.dump({"train_car_shell": meta}, f, indent=2)
