#!/usr/bin/env python3
"""
Builds all rigged & animated characters + player weapon/tool props in /assets/models/characters/:
  - char_player.glb (Idle, Walk, AimRifle, HoldFlashlight, Interact; RightHandSocket bone)
  - weapon_carbine.glb
  - tool_flashlight.glb
  - char_survivor_01/02/03.glb (Idle, Walk, Sit, Eat, Sleep, WarmHands, CookStir, LookNervous)
  - char_zombie_01/02/03.glb (IdleLook, Shamble, Investigate, SprintLunge, PoundDoor)
All characters ~1.75m tall, unified Armature, 2048px textures, clean joint weights.
"""
import os
import sys
import math
import json
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

sys.path.insert(0, os.path.abspath("scripts"))
import blender_common as bc

OUT_DIR = os.path.abspath("assets/models/characters")
os.makedirs(OUT_DIR, exist_ok=True)


# Bone rest layout (Blender Z-up, +Y forward, height ~1.75m, minZ=0 at sole of boots)
BONE_DEFS = [
    ("Root", None, (0, 0, 0.0), (0, 0, 0.25)),
    ("Hips", "Root", (0, 0, 0.88), (0, 0, 1.00)),
    ("Spine", "Hips", (0, 0, 1.00), (0, 0, 1.18)),
    ("Chest", "Spine", (0, 0, 1.18), (0, 0, 1.40)),
    ("Neck", "Chest", (0, 0, 1.40), (0, 0.01, 1.49)),
    ("Head", "Neck", (0, 0.01, 1.49), (0, 0.01, 1.72)),

    ("Shoulder.L", "Chest", (-0.06, 0, 1.36), (-0.21, 0, 1.36)),
    ("UpperArm.L", "Shoulder.L", (-0.21, 0, 1.36), (-0.25, 0, 1.11)),
    ("Forearm.L", "UpperArm.L", (-0.25, 0, 1.11), (-0.26, 0.02, 0.88)),
    ("Hand.L", "Forearm.L", (-0.26, 0.02, 0.88), (-0.26, 0.03, 0.77)),

    ("Shoulder.R", "Chest", (0.06, 0, 1.36), (0.21, 0, 1.36)),
    ("UpperArm.R", "Shoulder.R", (0.21, 0, 1.36), (0.25, 0, 1.11)),
    ("Forearm.R", "UpperArm.R", (0.25, 0, 1.11), (0.26, 0.02, 0.88)),
    ("Hand.R", "Forearm.R", (0.26, 0.02, 0.88), (0.26, 0.03, 0.77)),
    ("RightHandSocket", "Hand.R", (0.26, 0.05, 0.81), (0.26, 0.17, 0.81)),

    ("Thigh.L", "Hips", (-0.11, 0, 0.88), (-0.12, 0, 0.49)),
    ("Shin.L", "Thigh.L", (-0.12, 0, 0.49), (-0.12, -0.01, 0.11)),
    ("Foot.L", "Shin.L", (-0.12, -0.01, 0.11), (-0.12, 0.13, 0.04)),

    ("Thigh.R", "Hips", (0.11, 0, 0.88), (0.12, 0, 0.49)),
    ("Shin.R", "Thigh.R", (0.12, 0, 0.49), (0.12, -0.01, 0.11)),
    ("Foot.R", "Shin.R", (0.12, -0.01, 0.11), (0.12, 0.13, 0.04)),
]


def create_armature(name: str, hunch: bool = False):
    arm_data = bpy.data.armatures.new(f"{name}_ArmatureData")
    arm_obj = bpy.data.objects.new(f"{name}_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    ebones = {}
    for bname, parent, head, tail in BONE_DEFS:
        eb = arm_data.edit_bones.new(bname)
        h = Vector(head)
        t = Vector(tail)
        if hunch:
            if bname in ("Spine",):
                t.y += 0.04
            elif bname in ("Chest",):
                h.y += 0.04
                t.y += 0.10
                t.z -= 0.03
            elif bname in ("Neck", "Head"):
                h.y += 0.10
                h.z -= 0.03
                t.y += 0.14
                t.z -= 0.05
            elif "Shoulder" in bname or "UpperArm" in bname or "Forearm" in bname or "Hand" in bname or "Socket" in bname:
                h.y += 0.07
                t.y += 0.10
                h.z -= 0.02
                t.z -= 0.02
        eb.head = h
        eb.tail = t
        if parent:
            eb.parent = ebones[parent]
        ebones[bname] = eb

    bpy.ops.object.mode_set(mode='OBJECT')
    return arm_obj


def tag_part_weights(obj, bone_a: str, bone_b: str = None, z_split: float = None, blend_h: float = 0.08):
    """Assigns clean vertex group weights on an individual body part before joining."""
    vg_a = obj.vertex_groups.get(bone_a) or obj.vertex_groups.new(name=bone_a)
    if bone_b is None or z_split is None:
        vg_a.add([v.index for v in obj.data.vertices], 1.0, 'REPLACE')
        return
    vg_b = obj.vertex_groups.get(bone_b) or obj.vertex_groups.new(name=bone_b)
    for v in obj.data.vertices:
        wz = (obj.matrix_world @ v.co).z
        t = (wz - (z_split - blend_h * 0.5)) / max(1e-5, blend_h)
        t = max(0.0, min(1.0, t))
        t = t * t * (3.0 - 2.0 * t)
        if 1.0 - t > 0.001:
            vg_a.add([v.index], 1.0 - t, 'REPLACE')
        if t > 0.001:
            vg_b.add([v.index], t, 'REPLACE')


def create_capsule_limb(name: str, p0: tuple, p1: tuple, r0: float, r1: float, mat, segs: int = 14):
    """Creates a tapered beveled limb segment with rounded joint caps."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    d = v1 - v0
    length = d.length
    mid = (v0 + v1) * 0.5
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length)
    # Add subtle joint bulges at ends
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = mid
    if length > 1e-5:
        obj.rotation_euler = d.normalized().to_track_quat('Z', 'Y').to_euler()
    bc.add_bevel(obj, width=min(r0, r1) * 0.22, segments=2)
    bc.apply_modifiers(obj)
    bc.set_smooth(obj, True)
    bc.uv_box_project(obj, scale=2.0)
    bc.assign_material(obj, mat)
    return obj


def build_stylized_humanoid(
    model_id: str,
    face_tex: str,
    coat_tex: str,
    coat_tint: tuple | None,
    pants_tint: tuple,
    accent_tex: str,
    accent_tint: tuple | None,
    role: str = "survivor",  # player | survivor | zombie
    hat_style: str = "beanie",  # beanie | hood | earflap | none
    hunch: bool = False,
    variant_idx: int = 0,
):
    bc.reset_scene()

    # Materials (2048px textures for characters!)
    mat_face = bc.make_pbr_material(
        "MAT_FACE", face_tex, metallic=0.0, normal_strength=0.65,
        emission_tex_prefix=(face_tex if role == "zombie" else None),
        emission_strength=(3.2 if role == "zombie" else 0.0)
    )
    mat_coat = bc.make_pbr_material("MAT_PRIMARY", coat_tex, tint=coat_tint, metallic=0.0, normal_strength=0.9)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", accent_tex, tint=accent_tint, metallic=0.0, normal_strength=0.85)
    mat_pants = bc.make_pbr_material("MAT_PANTS", "tactical_gear_2k", tint=pants_tint, metallic=0.0, normal_strength=0.8)
    mat_boot = bc.make_pbr_material("MAT_BOOTS", "tactical_gear_2k", tint=(0.35, 0.24, 0.18), metallic=0.05, normal_strength=0.9)
    mat_gear = bc.make_pbr_material("MAT_GEAR", "tactical_gear_2k", tint=(0.68, 0.72, 0.56), metallic=0.05, normal_strength=1.0)
    mat_skin = bc.make_pbr_material("MAT_SKIN", face_tex, metallic=0.0, normal_strength=0.5)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(0.25, 0.92, 1.0, 1.0), strength=4.5)

    arm_obj = create_armature(model_id, hunch=hunch)
    parts = []
    hy = 0.09 if hunch else 0.0  # forward head/chest offset for zombie hunch
    hz = -0.04 if hunch else 0.0

    # --- HEAD (1.49 -> 1.73m) ---
    head_center = Vector((0.0, 0.01 + hy * 1.15, 1.60 + hz))
    head = bc.create_uv_sphere(f"{model_id}_Head", 0.125, loc=tuple(head_center), scale=(0.94, 1.0, 1.08), segs=24, rings=16, mat=mat_face)
    bc.uv_front_hemisphere_project(head, head_center, 0.13)
    tag_part_weights(head, "Head")
    parts.append(head)

    # 3D stylized nose & ears
    nose = bc.create_uv_sphere(f"{model_id}_Nose", 0.022, loc=(0, head_center.y + 0.12, head_center.z - 0.015), scale=(0.8, 1.1, 0.85), mat=mat_skin)
    tag_part_weights(nose, "Head")
    parts.append(nose)
    for sx in (-1, 1):
        ear = bc.create_uv_sphere(f"{model_id}_Ear_{sx}", 0.026, loc=(sx * 0.118, head_center.y, head_center.z - 0.01), scale=(0.45, 0.8, 1.1), mat=mat_skin)
        tag_part_weights(ear, "Head")
        parts.append(ear)

    # Zombie 3D glowing cyan eyes!
    if role == "zombie":
        for sx in (-1, 1):
            eye = bc.create_uv_sphere(f"{model_id}_ZombieEye_{sx}", 0.015, loc=(sx * 0.042, head_center.y + 0.112, head_center.z + 0.016), scale=(1.0, 0.7, 1.0), mat=mat_emissive)
            tag_part_weights(eye, "Head")
            parts.append(eye)

    # --- HAT / BEANIE / HOOD ---
    if hat_style == "beanie":
        beanie = bc.create_uv_sphere(f"{model_id}_Beanie", 0.134, loc=(0, head_center.y - 0.006, head_center.z + 0.038), scale=(0.98, 1.04, 0.92), segs=22, rings=12, mat=mat_accent)
        # Folded ribbed cuff
        cuff = bc.create_torus_ring(f"{model_id}_BeanieCuff", 0.122, 0.024, loc=(0, head_center.y - 0.005, head_center.z + 0.048), rot=(math.radians(-8), 0, 0), segs=22, ring_segs=8, mat=mat_accent)
        for p in (beanie, cuff):
            tag_part_weights(p, "Head")
            parts.append(p)
    elif hat_style == "earflap":
        cap = bc.create_uv_sphere(f"{model_id}_Cap", 0.135, loc=(0, head_center.y - 0.005, head_center.z + 0.035), scale=(1.0, 1.05, 0.90), mat=mat_accent)
        tag_part_weights(cap, "Head")
        parts.append(cap)
        for sx in (-1, 1):
            flap = bc.create_box(f"{model_id}_EarFlap_{sx}", (0.035, 0.08, 0.11), (sx * 0.125, head_center.y - 0.01, head_center.z - 0.01), bevel=0.012, mat=mat_accent)
            tag_part_weights(flap, "Head")
            parts.append(flap)
    elif hat_style == "hood":
        hood = bc.create_uv_sphere(f"{model_id}_HoodBack", 0.148, loc=(0, head_center.y - 0.025, head_center.z + 0.02), scale=(1.02, 1.05, 1.05), mat=mat_coat)
        fur_rim = bc.create_torus_ring(f"{model_id}_HoodFur", 0.128, 0.026, loc=(0, head_center.y + 0.045, head_center.z + 0.01), rot=(math.radians(78), 0, 0), segs=20, ring_segs=8, mat=mat_accent)
        for p in (hood, fur_rim):
            tag_part_weights(p, "Head")
            parts.append(p)
    else:
        # Messy hair / frostbitten scalp tuft for zombies
        hair = bc.create_uv_sphere(f"{model_id}_Scalp", 0.129, loc=(0, head_center.y - 0.015, head_center.z + 0.04), scale=(0.98, 1.02, 0.85), mat=mat_accent)
        tag_part_weights(hair, "Head")
        parts.append(hair)

    # Neck
    neck = create_capsule_limb(f"{model_id}_Neck", (0, hy * 0.8, 1.38 + hz), (0, hy, 1.50 + hz), 0.055, 0.052, mat_skin)
    tag_part_weights(neck, "Neck", "Head", 1.46, 0.05)
    parts.append(neck)

    # Cozy winter scarf / fur collar around neck
    if role != "zombie" or variant_idx == 1:
        scarf = bc.create_torus_ring(f"{model_id}_ScarfCollar", 0.115, 0.042, loc=(0, hy * 0.85, 1.42 + hz), rot=(math.radians(10), 0, 0), segs=20, ring_segs=10, mat=mat_accent)
        tag_part_weights(scarf, "Chest", "Neck", 1.44, 0.04)
        parts.append(scarf)
        if role == "survivor":
            tail = bc.create_box(f"{model_id}_ScarfTail", (0.08, 0.03, 0.24), (0.06, 0.16 + hy * 0.7, 1.29 + hz), bevel=0.01, mat=mat_accent)
            tag_part_weights(tail, "Chest")
            parts.append(tail)

    # --- TORSO / JACKET / PARKA ---
    torso_w = 0.34 if role != "zombie" else 0.30
    torso_d = 0.22 if role != "zombie" else 0.19
    chest = bc.create_box(f"{model_id}_ChestCoat", (torso_w, torso_d, 0.28), (0, hy * 0.7, 1.26 + hz), bevel=0.045, mat=mat_coat, uv_scale=1.5)
    tag_part_weights(chest, "Spine", "Chest", 1.20, 0.10)
    parts.append(chest)

    hips_coat = bc.create_box(f"{model_id}_HipsCoat", (torso_w * 0.96, torso_d * 0.98, 0.24), (0, hy * 0.25, 1.03), bevel=0.04, mat=mat_coat, uv_scale=1.5)
    tag_part_weights(hips_coat, "Hips", "Spine", 1.04, 0.08)
    parts.append(hips_coat)

    # Parka lower skirt flare for survivors/zombies
    if role in ("survivor", "zombie"):
        skirt = bc.create_box(f"{model_id}_ParkaSkirt", (torso_w * 1.04, torso_d * 1.05, 0.22), (0, hy * 0.1, 0.86), bevel=0.035, mat=mat_coat, uv_scale=1.5)
        tag_part_weights(skirt, "Hips")
        parts.append(skirt)
        # Fur hood folded down on back if wearing beanie
        if hat_style != "hood":
            hood_down = bc.create_box(f"{model_id}_FoldedHood", (0.22, 0.10, 0.14), (0, -0.14 + hy * 0.7, 1.36 + hz), bevel=0.03, mat=mat_accent)
            tag_part_weights(hood_down, "Chest")
            parts.append(hood_down)

    # Player detailed 3D Tactical Plate Carrier + MOLLE Pouches + Buckles + Belt!
    if role == "player":
        carrier_f = bc.create_box("Player_PlateCarrierF", (0.28, 0.055, 0.26), (0, 0.115, 1.25), bevel=0.015, mat=mat_gear, uv_scale=2.0)
        carrier_b = bc.create_box("Player_PlateCarrierB", (0.28, 0.065, 0.26), (0, -0.115, 1.25), bevel=0.015, mat=mat_gear, uv_scale=2.0)
        for c in (carrier_f, carrier_b):
            tag_part_weights(c, "Chest")
            parts.append(c)
        # Shoulder straps & buckles
        for sx in (-0.10, 0.10):
            strap = bc.create_box(f"Player_Strap_{sx:.2f}", (0.055, 0.24, 0.035), (sx, 0.0, 1.39), bevel=0.008, mat=mat_gear)
            buckle = bc.create_box(f"Player_Buckle_{sx:.2f}", (0.06, 0.025, 0.035), (sx, 0.135, 1.33), bevel=0.005, mat=mat_boot)
            for p in (strap, buckle):
                tag_part_weights(p, "Chest")
                parts.append(p)
        # Individual 3D MOLLE Mag Pouches across front
        for px in (-0.085, 0.0, 0.085):
            pouch = bc.create_box(f"Player_MollePouch_{px:.2f}", (0.068, 0.045, 0.11), (px, 0.148, 1.18), bevel=0.008, mat=mat_gear, uv_scale=3.0)
            flap = bc.create_box(f"Player_MolleFlap_{px:.2f}", (0.070, 0.048, 0.035), (px, 0.150, 1.22), bevel=0.006, mat=mat_accent, uv_scale=3.0)
            for p in (pouch, flap):
                tag_part_weights(p, "Chest")
                parts.append(p)
        # Utility belt + side hip pouch + radio
        belt = bc.create_box("Player_Belt", (0.35, 0.23, 0.05), (0, 0, 0.94), bevel=0.01, mat=mat_boot)
        tag_part_weights(belt, "Hips")
        parts.append(belt)
        hip_pouch = bc.create_box("Player_HipPouch", (0.055, 0.11, 0.12), (-0.19, 0.0, 0.92), bevel=0.01, mat=mat_gear)
        tag_part_weights(hip_pouch, "Hips")
        parts.append(hip_pouch)
        radio = bc.create_box("Player_ChestRadio", (0.045, 0.035, 0.09), (-0.11, 0.145, 1.33), bevel=0.006, mat=mat_boot)
        tag_part_weights(radio, "Chest")
        parts.append(radio)

    # --- ARMS & HANDS ---
    for sx, side in [(-1, "L"), (1, "R")]:
        sh_x = sx * 0.21
        el_x = sx * 0.25
        wr_x = sx * 0.26
        ay = hy * 0.7

        ua = create_capsule_limb(f"{model_id}_UpperArm.{side}", (sh_x, ay, 1.36 + hz), (el_x, ay, 1.11 + hz), 0.062, 0.052, mat_coat)
        tag_part_weights(ua, f"Forearm.{side}", f"UpperArm.{side}", 1.13 + hz, 0.05)
        parts.append(ua)

        fa = create_capsule_limb(f"{model_id}_Forearm.{side}", (el_x, ay, 1.11 + hz), (wr_x, ay + 0.02, 0.88 + hz), 0.052, 0.044, mat_coat)
        tag_part_weights(fa, f"Hand.{side}", f"Forearm.{side}", 0.90 + hz, 0.04)
        parts.append(fa)

        # Cuff / Glove / Hand
        hand_mat = mat_skin if role == "zombie" else mat_accent
        hand = bc.create_box(f"{model_id}_Hand.{side}", (0.062, 0.075, 0.10), (wr_x, ay + 0.025, 0.82 + hz), bevel=0.018, mat=hand_mat)
        tag_part_weights(hand, f"Hand.{side}")
        parts.append(hand)

    # --- LEGS & WINTER BOOTS (minZ = 0.0) ---
    for sx, side in [(-1, "L"), (1, "R")]:
        lx = sx * 0.115
        th = create_capsule_limb(f"{model_id}_Thigh.{side}", (lx, 0, 0.89), (lx, 0, 0.49), 0.088, 0.072, mat_pants)
        tag_part_weights(th, f"Shin.{side}", f"Thigh.{side}", 0.50, 0.06)
        parts.append(th)

        sh = create_capsule_limb(f"{model_id}_Shin.{side}", (lx, 0, 0.49), (lx, -0.01, 0.14), 0.070, 0.058, mat_pants)
        tag_part_weights(sh, f"Foot.{side}", f"Shin.{side}", 0.16, 0.05)
        parts.append(sh)

        # Chunky winter boot shaft + sole touching Z=0.0
        boot_shaft = create_capsule_limb(f"{model_id}_BootShaft.{side}", (lx, -0.01, 0.24), (lx, -0.01, 0.06), 0.066, 0.064, mat_boot)
        tag_part_weights(boot_shaft, f"Foot.{side}", f"Shin.{side}", 0.20, 0.04)
        parts.append(boot_shaft)

        boot_foot = bc.create_box(f"{model_id}_BootFoot.{side}", (0.11, 0.22, 0.085), (lx, 0.045, 0.0425), bevel=0.022, mat=mat_boot)
        tag_part_weights(boot_foot, f"Foot.{side}")
        parts.append(boot_foot)

    # --- JOIN ALL BODY PARTS INTO ONE UNIFIED SKINNED MESH ---
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    body_obj = bpy.context.active_object
    body_obj.name = f"{model_id}_Mesh"

    # Parent unified mesh to Armature
    body_obj.parent = arm_obj
    mod = body_obj.modifiers.new(name="Armature", type='ARMATURE')
    mod.object = arm_obj

    # --- CREATE PROCEDURAL KEYFRAMED NLA ANIMATIONS ---
    arm_obj.animation_data_create()
    p_bones = arm_obj.pose.bones
    for pb in p_bones:
        pb.rotation_mode = 'XYZ'

    def reset_pose():
        for pb in p_bones:
            pb.location = (0, 0, 0)
            pb.rotation_euler = (0, 0, 0)

    def key_pose(frame: int, bone_rots: dict, bone_locs: dict = None):
        reset_pose()
        for bname, rot_deg in bone_rots.items():
            if bname in p_bones:
                p_bones[bname].rotation_euler = tuple(math.radians(a) for a in rot_deg)
        if bone_locs:
            for bname, loc in bone_locs.items():
                if bname in p_bones:
                    p_bones[bname].location = loc
        for pb in p_bones:
            pb.keyframe_insert(data_path="rotation_euler", frame=frame)
            pb.keyframe_insert(data_path="location", frame=frame)

    def add_clip(clip_name: str, keyframes: list, end_frame: int):
        act = bpy.data.actions.new(name=clip_name)
        arm_obj.animation_data.action = act
        for fr, rots, locs in keyframes:
            key_pose(fr, rots, locs)
        for fc in act.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = clip_name
        strip = track.strips.new(clip_name, 1, act)
        strip.action_frame_end = end_frame
        arm_obj.animation_data.action = None
        reset_pose()

    # Common Idle & Walk clips
    if role in ("player", "survivor"):
        add_clip("Idle", [
            (1, {"Chest": (1, 0, 0), "Head": (-1, 0, 2), "UpperArm.L": (4, -6, 0), "UpperArm.R": (4, 6, 0)}, {"Hips": (0, 0, 0)}),
            (25, {"Chest": (-2, 0, 0), "Head": (1, 0, -3), "UpperArm.L": (2, -7, 0), "UpperArm.R": (2, 7, 0)}, {"Hips": (0, 0, 0.012)}),
            (48, {"Chest": (1, 0, 0), "Head": (-1, 0, 2), "UpperArm.L": (4, -6, 0), "UpperArm.R": (4, 6, 0)}, {"Hips": (0, 0, 0)}),
        ], 48)

        add_clip("Walk", [
            (1, {"Thigh.L": (28, 0, 0), "Shin.L": (-18, 0, 0), "Thigh.R": (-24, 0, 0), "Shin.R": (-22, 0, 0), "UpperArm.L": (-22, -5, 0), "UpperArm.R": (22, 5, 0), "Forearm.L": (15, 0, 0), "Forearm.R": (15, 0, 0), "Chest": (4, 0, 4)}, {"Hips": (0, 0, -0.02)}),
            (13, {"Thigh.L": (0, 0, 0), "Shin.L": (-4, 0, 0), "Thigh.R": (10, 0, 0), "Shin.R": (-32, 0, 0), "UpperArm.L": (0, -5, 0), "UpperArm.R": (0, 5, 0), "Chest": (2, 0, 0)}, {"Hips": (0, 0, 0.025)}),
            (25, {"Thigh.L": (-24, 0, 0), "Shin.L": (-22, 0, 0), "Thigh.R": (28, 0, 0), "Shin.R": (-18, 0, 0), "UpperArm.L": (22, -5, 0), "UpperArm.R": (-22, 5, 0), "Forearm.L": (15, 0, 0), "Forearm.R": (15, 0, 0), "Chest": (4, 0, -4)}, {"Hips": (0, 0, -0.02)}),
            (37, {"Thigh.L": (10, 0, 0), "Shin.L": (-32, 0, 0), "Thigh.R": (0, 0, 0), "Shin.R": (-4, 0, 0), "UpperArm.L": (0, -5, 0), "UpperArm.R": (0, 5, 0), "Chest": (2, 0, 0)}, {"Hips": (0, 0, 0.025)}),
            (48, {"Thigh.L": (28, 0, 0), "Shin.L": (-18, 0, 0), "Thigh.R": (-24, 0, 0), "Shin.R": (-22, 0, 0), "UpperArm.L": (-22, -5, 0), "UpperArm.R": (22, 5, 0), "Forearm.L": (15, 0, 0), "Forearm.R": (15, 0, 0), "Chest": (4, 0, 4)}, {"Hips": (0, 0, -0.02)}),
        ], 48)

    if role == "player":
        add_clip("AimRifle", [
            (1, {"Chest": (5, 0, -18), "Head": (-4, 0, 16), "UpperArm.R": (62, 12, -20), "Forearm.R": (72, 0, 15), "UpperArm.L": (58, -18, 28), "Forearm.L": (62, 0, -10)}, {"Hips": (0, 0, -0.03)}),
            (24, {"Chest": (4, 0, -18), "Head": (-3, 0, 16), "UpperArm.R": (63, 12, -20), "Forearm.R": (72, 0, 15), "UpperArm.L": (59, -18, 28), "Forearm.L": (62, 0, -10)}, {"Hips": (0, 0, -0.02)}),
        ], 24)
        add_clip("HoldFlashlight", [
            (1, {"UpperArm.R": (48, 6, 0), "Forearm.R": (46, 0, 0), "UpperArm.L": (4, -6, 0)}, {}),
            (24, {"UpperArm.R": (50, 6, 4), "Forearm.R": (48, 0, 0), "UpperArm.L": (2, -6, 0)}, {}),
        ], 24)
        add_clip("Interact", [
            (1, {"Chest": (10, 0, 0), "UpperArm.R": (25, 5, 0), "Forearm.R": (30, 0, 0)}, {}),
            (12, {"Chest": (26, 0, -6), "UpperArm.R": (68, 8, -10), "Forearm.R": (36, 0, 0)}, {"Hips": (0, 0, -0.04)}),
            (24, {"Chest": (10, 0, 0), "UpperArm.R": (25, 5, 0), "Forearm.R": (30, 0, 0)}, {}),
        ], 24)

    elif role == "survivor":
        add_clip("Sit", [
            (1, {"Thigh.L": (86, 0, 4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, -4), "Shin.R": (-86, 0, 0), "Chest": (-4, 0, 0), "UpperArm.L": (18, -6, 0), "Forearm.L": (45, 0, 0), "UpperArm.R": (18, 6, 0), "Forearm.R": (45, 0, 0)}, {"Hips": (0, -0.08, -0.40)}),
            (24, {"Thigh.L": (86, 0, 4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, -4), "Shin.R": (-86, 0, 0), "Chest": (-2, 0, 0), "UpperArm.L": (18, -6, 0), "Forearm.L": (48, 0, 0), "UpperArm.R": (18, 6, 0), "Forearm.R": (48, 0, 0)}, {"Hips": (0, -0.08, -0.395)}),
        ], 24)
        add_clip("Eat", [
            (1, {"Thigh.L": (86, 0, 4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, -4), "Shin.R": (-86, 0, 0), "UpperArm.R": (35, 6, -12), "Forearm.R": (65, 0, 0), "UpperArm.L": (30, -6, 15), "Forearm.L": (55, 0, 0)}, {"Hips": (0, -0.08, -0.40)}),
            (15, {"Thigh.L": (86, 0, 4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, -4), "Shin.R": (-86, 0, 0), "UpperArm.R": (58, 4, -18), "Forearm.R": (105, 0, 0), "Head": (10, 0, 0)}, {"Hips": (0, -0.08, -0.40)}),
            (30, {"Thigh.L": (86, 0, 4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, -4), "Shin.R": (-86, 0, 0), "UpperArm.R": (35, 6, -12), "Forearm.R": (65, 0, 0), "UpperArm.L": (30, -6, 15), "Forearm.L": (55, 0, 0)}, {"Hips": (0, -0.08, -0.40)}),
        ], 30)
        add_clip("Sleep", [
            (1, {"Hips": (-88, 0, 0), "Chest": (4, 0, 0), "Head": (-6, 8, 0), "UpperArm.L": (12, -12, 0), "Forearm.L": (28, 0, 0), "UpperArm.R": (12, 12, 0), "Forearm.R": (28, 0, 0)}, {"Hips": (0, 0, -0.74)}),
            (30, {"Hips": (-88, 0, 0), "Chest": (2, 0, 0), "Head": (-4, 8, 0), "UpperArm.L": (12, -12, 0), "Forearm.L": (30, 0, 0), "UpperArm.R": (12, 12, 0), "Forearm.R": (30, 0, 0)}, {"Hips": (0, 0, -0.735)}),
        ], 30)
        add_clip("WarmHands", [
            (1, {"Chest": (12, 0, 0), "UpperArm.L": (55, -8, 18), "Forearm.L": (55, 0, -10), "UpperArm.R": (55, 8, -18), "Forearm.R": (55, 0, 10)}, {}),
            (15, {"Chest": (12, 0, 0), "UpperArm.L": (58, -6, 20), "Forearm.L": (58, 0, -12), "UpperArm.R": (52, 6, -20), "Forearm.R": (52, 0, 12)}, {}),
            (30, {"Chest": (12, 0, 0), "UpperArm.L": (55, -8, 18), "Forearm.L": (55, 0, -10), "UpperArm.R": (55, 8, -18), "Forearm.R": (55, 0, 10)}, {}),
        ], 30)
        add_clip("CookStir", [
            (1, {"Chest": (14, 0, 0), "UpperArm.R": (48, 8, 0), "Forearm.R": (46, 0, 12), "UpperArm.L": (24, -6, 10), "Forearm.L": (35, 0, 0)}, {}),
            (12, {"Chest": (14, 0, -6), "UpperArm.R": (54, 14, -14), "Forearm.R": (52, 0, 0), "UpperArm.L": (24, -6, 10), "Forearm.L": (35, 0, 0)}, {}),
            (24, {"Chest": (14, 0, 4), "UpperArm.R": (46, 2, 12), "Forearm.R": (44, 0, -10), "UpperArm.L": (24, -6, 10), "Forearm.L": (35, 0, 0)}, {}),
            (36, {"Chest": (14, 0, 0), "UpperArm.R": (48, 8, 0), "Forearm.R": (46, 0, 12), "UpperArm.L": (24, -6, 10), "Forearm.L": (35, 0, 0)}, {}),
        ], 36)
        add_clip("LookNervous", [
            (1, {"Chest": (6, 0, 0), "Head": (-4, 0, -28), "UpperArm.L": (18, -8, 12), "Forearm.L": (68, 0, 0), "UpperArm.R": (18, 8, -12), "Forearm.R": (68, 0, 0)}, {}),
            (18, {"Chest": (6, 0, 5), "Head": (-2, 0, 30), "UpperArm.L": (18, -8, 12), "Forearm.L": (72, 0, 0), "UpperArm.R": (18, 8, -12), "Forearm.R": (72, 0, 0)}, {}),
            (36, {"Chest": (6, 0, 0), "Head": (-4, 0, -28), "UpperArm.L": (18, -8, 12), "Forearm.L": (68, 0, 0), "UpperArm.R": (18, 8, -12), "Forearm.R": (68, 0, 0)}, {}),
        ], 36)

    elif role == "zombie":
        add_clip("IdleLook", [
            (1, {"Spine": (12, 0, 0), "Chest": (16, 4, 0), "Head": (-14, -6, -18), "UpperArm.L": (32, -8, 0), "Forearm.L": (28, 0, 0), "UpperArm.R": (26, 8, 0), "Forearm.R": (22, 0, 0)}, {"Hips": (0, 0, -0.04)}),
            (24, {"Spine": (14, 0, 0), "Chest": (18, -5, 0), "Head": (-12, 8, 20), "UpperArm.L": (28, -10, 0), "Forearm.L": (32, 0, 0), "UpperArm.R": (34, 10, 0), "Forearm.R": (28, 0, 0)}, {"Hips": (0, 0, -0.05)}),
            (48, {"Spine": (12, 0, 0), "Chest": (16, 4, 0), "Head": (-14, -6, -18), "UpperArm.L": (32, -8, 0), "Forearm.L": (28, 0, 0), "UpperArm.R": (26, 8, 0), "Forearm.R": (22, 0, 0)}, {"Hips": (0, 0, -0.04)}),
        ], 48)
        add_clip("Shamble", [
            (1, {"Spine": (16, 0, 0), "Chest": (18, 8, 6), "Head": (-18, -6, 0), "Thigh.L": (24, 0, 0), "Shin.L": (-24, 0, 0), "Thigh.R": (-16, 0, 0), "Shin.R": (-15, 0, 0), "UpperArm.L": (54, -8, 0), "UpperArm.R": (38, 10, 0)}, {"Hips": (0, 0, -0.06)}),
            (20, {"Spine": (16, 0, 0), "Chest": (18, -8, -6), "Head": (-16, 6, 0), "Thigh.L": (-14, 0, 0), "Shin.L": (-18, 0, 0), "Thigh.R": (22, 0, 0), "Shin.R": (-28, 0, 0), "UpperArm.L": (38, -8, 0), "UpperArm.R": (54, 10, 0)}, {"Hips": (0, 0, -0.02)}),
            (40, {"Spine": (16, 0, 0), "Chest": (18, 8, 6), "Head": (-18, -6, 0), "Thigh.L": (24, 0, 0), "Shin.L": (-24, 0, 0), "Thigh.R": (-16, 0, 0), "Shin.R": (-15, 0, 0), "UpperArm.L": (54, -8, 0), "UpperArm.R": (38, 10, 0)}, {"Hips": (0, 0, -0.06)}),
        ], 40)
        add_clip("Investigate", [
            (1, {"Spine": (18, 0, 0), "Chest": (22, 0, 0), "Head": (-10, 12, -16), "UpperArm.L": (42, -6, 0), "UpperArm.R": (42, 6, 0)}, {"Hips": (0, 0, -0.05)}),
            (20, {"Spine": (18, 0, 0), "Chest": (22, 0, 0), "Head": (-8, -14, 16), "UpperArm.L": (48, -6, 0), "UpperArm.R": (48, 6, 0)}, {"Hips": (0, 0, -0.05)}),
            (40, {"Spine": (18, 0, 0), "Chest": (22, 0, 0), "Head": (-10, 12, -16), "UpperArm.L": (42, -6, 0), "UpperArm.R": (42, 6, 0)}, {"Hips": (0, 0, -0.05)}),
        ], 40)
        add_clip("SprintLunge", [
            (1, {"Spine": (24, 0, 0), "Chest": (26, 0, 8), "Head": (-26, 0, 0), "Thigh.L": (42, 0, 0), "Shin.L": (-34, 0, 0), "Thigh.R": (-32, 0, 0), "Shin.R": (-28, 0, 0), "UpperArm.L": (78, -10, 0), "UpperArm.R": (78, 10, 0)}, {"Hips": (0, 0, -0.10)}),
            (12, {"Spine": (24, 0, 0), "Chest": (26, 0, -8), "Head": (-26, 0, 0), "Thigh.L": (-32, 0, 0), "Shin.L": (-28, 0, 0), "Thigh.R": (42, 0, 0), "Shin.R": (-34, 0, 0), "UpperArm.L": (88, -8, 0), "UpperArm.R": (88, 8, 0)}, {"Hips": (0, 0, -0.05)}),
            (24, {"Spine": (24, 0, 0), "Chest": (26, 0, 8), "Head": (-26, 0, 0), "Thigh.L": (42, 0, 0), "Shin.L": (-34, 0, 0), "Thigh.R": (-32, 0, 0), "Shin.R": (-28, 0, 0), "UpperArm.L": (78, -10, 0), "UpperArm.R": (78, 10, 0)}, {"Hips": (0, 0, -0.10)}),
        ], 24)
        add_clip("PoundDoor", [
            (1, {"Spine": (16, 0, 0), "Chest": (18, 0, -8), "UpperArm.L": (95, -6, 0), "Forearm.L": (28, 0, 0), "UpperArm.R": (45, 6, 0), "Forearm.R": (65, 0, 0)}, {"Hips": (0, 0, -0.04)}),
            (10, {"Spine": (18, 0, 0), "Chest": (22, 0, 8), "UpperArm.L": (45, -6, 0), "Forearm.L": (65, 0, 0), "UpperArm.R": (95, 6, 0), "Forearm.R": (28, 0, 0)}, {"Hips": (0, 0, -0.04)}),
            (20, {"Spine": (16, 0, 0), "Chest": (18, 0, -8), "UpperArm.L": (95, -6, 0), "Forearm.L": (28, 0, 0), "UpperArm.R": (45, 6, 0), "Forearm.R": (65, 0, 0)}, {"Hips": (0, 0, -0.04)}),
        ], 20)

    out_path = os.path.join(OUT_DIR, f"{model_id}.glb")
    meta = bc.export_glb([arm_obj, body_obj], out_path, mount_type="floor", apply_pivot=False)
    return meta


def build_weapon_carbine():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.65, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "tactical_gear_1k", tint=(0.65, 0.70, 0.55), metallic=0.1, normal_strength=0.8, tex_size=1024)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.22, 0.15, 1.0), strength=2.5)
    objs = []
    # Forward is +Y in Blender (-Z in glTF)
    # Receiver
    objs.append(bc.create_box("Carbine_Receiver", (0.048, 0.24, 0.08), (0, 0.04, 0.04), bevel=0.008, mat=mat_primary))
    # Buttstock
    objs.append(bc.create_box("Carbine_Stock", (0.042, 0.22, 0.10), (0, -0.18, 0.025), bevel=0.012, mat=mat_accent))
    # Pistol grip
    grip = bc.create_box("Carbine_Grip", (0.036, 0.048, 0.11), (0, -0.04, -0.045), bevel=0.008, mat=mat_accent)
    grip.rotation_euler = (math.radians(-18), 0, 0)
    objs.append(grip)
    # Curved magazine
    mag = bc.create_box("Carbine_Mag", (0.034, 0.058, 0.14), (0, 0.08, -0.06), bevel=0.006, mat=mat_primary)
    mag.rotation_euler = (math.radians(14), 0, 0)
    objs.append(mag)
    # Handguard & Rails
    objs.append(bc.create_box("Carbine_Handguard", (0.052, 0.22, 0.062), (0, 0.26, 0.048), bevel=0.010, mat=mat_accent))
    # Barrel & Muzzle brake
    objs.append(bc.create_cylinder("Carbine_Barrel", 0.013, 0.24, (0, 0.44, 0.050), rot=(math.pi*0.5, 0, 0), segs=12, bevel=0.003, mat=mat_primary))
    objs.append(bc.create_cylinder("Carbine_Muzzle", 0.018, 0.045, (0, 0.56, 0.050), rot=(math.pi*0.5, 0, 0), segs=12, bevel=0.004, mat=mat_primary))
    # Red-dot Optic sight
    objs.append(bc.create_box("Carbine_OpticBody", (0.042, 0.085, 0.048), (0, 0.04, 0.105), bevel=0.007, mat=mat_primary))
    objs.append(bc.create_uv_sphere("Carbine_OpticDot", 0.008, (0, 0.04, 0.105), mat=mat_emissive))

    out_path = os.path.join(OUT_DIR, "weapon_carbine.glb")
    return bc.export_glb(objs, out_path, mount_type="tabletop", apply_pivot=True)


def build_tool_flashlight():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.75, normal_strength=0.9, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "tactical_gear_1k", tint=(0.95, 0.65, 0.25), metallic=0.1, normal_strength=0.8, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.94, 0.78, 1.0), strength=5.0)
    objs = []
    # Handle barrel along +Y
    objs.append(bc.create_cylinder("Flashlight_Body", 0.022, 0.18, (0, 0.0, 0.03), rot=(math.pi*0.5, 0, 0), segs=16, bevel=0.004, mat=mat_primary))
    objs.append(bc.create_cylinder("Flashlight_Head", 0.036, 0.065, (0, 0.115, 0.03), rot=(math.pi*0.5, 0, 0), segs=18, bevel=0.006, mat=mat_primary))
    objs.append(bc.create_cylinder("Flashlight_BezelRing", 0.038, 0.015, (0, 0.145, 0.03), rot=(math.pi*0.5, 0, 0), segs=18, bevel=0.003, mat=mat_accent))
    objs.append(bc.create_cylinder("Flashlight_Lens", 0.030, 0.01, (0, 0.150, 0.03), rot=(math.pi*0.5, 0, 0), segs=16, bevel=0.002, mat=mat_emissive))
    objs.append(bc.create_box("Flashlight_Switch", (0.016, 0.028, 0.014), (0, 0.055, 0.054), bevel=0.004, mat=mat_accent))

    out_path = os.path.join(OUT_DIR, "tool_flashlight.glb")
    return bc.export_glb(objs, out_path, mount_type="tabletop", apply_pivot=True)


def main():
    meta_all = {}
    meta_all["char_player"] = build_stylized_humanoid(
        "char_player", "face_player_2k", "tactical_gear_2k", (0.82, 0.90, 0.72),
        (0.48, 0.50, 0.44), "olive_knit_2k", None, role="player", hat_style="beanie", hunch=False
    )
    meta_all["weapon_carbine"] = build_weapon_carbine()
    meta_all["tool_flashlight"] = build_tool_flashlight()

    meta_all["char_survivor_01"] = build_stylized_humanoid(
        "char_survivor_01", "face_surv01_2k", "tactical_gear_2k", (1.25, 0.65, 0.45),
        (0.38, 0.42, 0.50), "cozy_plaid_1k", None, role="survivor", hat_style="hood", hunch=False, variant_idx=0
    )
    meta_all["char_survivor_02"] = build_stylized_humanoid(
        "char_survivor_02", "face_surv02_2k", "tactical_gear_2k", (1.15, 0.95, 0.55),
        (0.45, 0.36, 0.30), "cozy_plaid_1k", (0.85, 0.42, 0.36), role="survivor", hat_style="earflap", hunch=False, variant_idx=1
    )
    meta_all["char_survivor_03"] = build_stylized_humanoid(
        "char_survivor_03", "face_surv03_2k", "tactical_gear_2k", (0.58, 0.85, 0.92),
        (0.42, 0.42, 0.44), "olive_knit_2k", (1.15, 0.90, 0.72), role="survivor", hat_style="beanie", hunch=False, variant_idx=2
    )

    meta_all["char_zombie_01"] = build_stylized_humanoid(
        "char_zombie_01", "face_zombie_2k", "tactical_gear_2k", (0.48, 0.54, 0.58),
        (0.32, 0.35, 0.38), "steel_dark_1k", (0.55, 0.60, 0.65), role="zombie", hat_style="none", hunch=True, variant_idx=0
    )
    meta_all["char_zombie_02"] = build_stylized_humanoid(
        "char_zombie_02", "face_zombie_2k", "tactical_gear_2k", (0.65, 0.55, 0.48),
        (0.35, 0.34, 0.32), "cozy_plaid_1k", (0.55, 0.55, 0.58), role="zombie", hat_style="hood", hunch=True, variant_idx=1
    )
    meta_all["char_zombie_03"] = build_stylized_humanoid(
        "char_zombie_03", "face_zombie_2k", "tactical_gear_2k", (0.45, 0.60, 0.52),
        (0.30, 0.32, 0.36), "olive_knit_2k", (0.52, 0.58, 0.62), role="zombie", hat_style="none", hunch=True, variant_idx=2
    )

    with open(os.path.join(OUT_DIR, "_meta.json"), "w") as f:
        json.dump(meta_all, f, indent=2)


if __name__ == "__main__":
    main()
