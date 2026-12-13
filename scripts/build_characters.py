#!/usr/bin/env python3
"""
Builds all 9 polished, rigged & animated character and weapon/tool assets in /assets/models/characters/:
  - char_player.glb (Idle, Walk, AimRifle, HoldFlashlight, Interact; RightHandSocket bone; 6 2D Roblox expressions)
  - weapon_carbine.glb
  - tool_flashlight.glb
  - char_survivor_01/02/03.glb (Idle, Walk, Sit, Eat, Sleep, WarmHands, CookStir, LookNervous; 6 2D Roblox expressions)
  - char_zombie_01/02/03.glb (IdleLook, Shamble, Investigate, SprintLunge, PoundDoor; 4 2D glowing-eye expressions)

Features chunky stylized survivalist limbs paired with smooth rounded Roblox-inspired heads and
separate curved Face_<Expr> overlay meshes UV-mapped to supersampled 2048x2048 2D face atlases.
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
FACES_DIR = os.path.abspath("assets/textures/faces")
os.makedirs(OUT_DIR, exist_ok=True)

HUMAN_EXPR_SLOTS = [
    ("Neutral", 0, 0),
    ("Happy", 1, 0),
    ("Nervous", 2, 0),
    ("Sleep", 0, 1),
    ("Eat", 1, 1),
    ("Determined", 2, 1),
]

ZOMBIE_EXPR_SLOTS = [
    ("Neutral", 0, 0),
    ("Alert", 1, 0),
    ("Lunge", 0, 1),
    ("PoundDoor", 1, 1),
]

# Chunky stylized survivalist bone layout (Blender Z-up, +Y forward, height ~1.73m, minZ=0)
BONE_DEFS = [
    ("Root", None, (0, 0, 0.0), (0, 0, 0.25)),
    ("Hips", "Root", (0, 0, 0.82), (0, 0, 0.95)),
    ("Spine", "Hips", (0, 0, 0.95), (0, 0, 1.12)),
    ("Chest", "Spine", (0, 0, 1.12), (0, 0, 1.34)),
    ("Neck", "Chest", (0, 0, 1.34), (0, 0.01, 1.40)),
    ("Head", "Neck", (0, 0.01, 1.40), (0, 0.01, 1.68)),

    ("Shoulder.L", "Chest", (-0.08, 0, 1.29), (-0.25, 0, 1.29)),
    ("UpperArm.L", "Shoulder.L", (-0.25, 0, 1.29), (-0.29, 0, 1.03)),
    ("Forearm.L", "UpperArm.L", (-0.29, 0, 1.03), (-0.30, 0.02, 0.81)),
    ("Hand.L", "Forearm.L", (-0.30, 0.02, 0.81), (-0.30, 0.03, 0.69)),

    ("Shoulder.R", "Chest", (0.08, 0, 1.29), (0.25, 0, 1.29)),
    ("UpperArm.R", "Shoulder.R", (0.25, 0, 1.29), (0.29, 0, 1.03)),
    ("Forearm.R", "UpperArm.R", (0.29, 0, 1.03), (0.30, 0.02, 0.81)),
    ("Hand.R", "Forearm.R", (0.30, 0.02, 0.81), (0.30, 0.03, 0.69)),
    ("RightHandSocket", "Hand.R", (0.30, 0.05, 0.74), (0.30, 0.18, 0.74)),

    ("Thigh.L", "Hips", (-0.125, 0, 0.82), (-0.13, 0, 0.45)),
    ("Shin.L", "Thigh.L", (-0.13, 0, 0.45), (-0.13, -0.01, 0.12)),
    ("Foot.L", "Shin.L", (-0.13, -0.01, 0.12), (-0.13, 0.15, 0.04)),

    ("Thigh.R", "Hips", (0.125, 0, 0.82), (0.13, 0, 0.45)),
    ("Shin.R", "Thigh.R", (0.13, 0, 0.45), (0.13, -0.01, 0.12)),
    ("Foot.R", "Shin.R", (0.13, -0.01, 0.12), (0.13, 0.15, 0.04)),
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
            if bname == "Spine":
                t.y += 0.045
            elif bname == "Chest":
                h.y += 0.045
                t.y += 0.11
                t.z -= 0.035
            elif bname in ("Neck", "Head"):
                h.y += 0.11
                h.z -= 0.035
                t.y += 0.15
                t.z -= 0.055
            elif any(k in bname for k in ("Shoulder", "UpperArm", "Forearm", "Hand", "Socket")):
                h.y += 0.085
                t.y += 0.12
                h.z -= 0.025
                t.z -= 0.025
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


def create_capsule_limb(name: str, p0: tuple, p1: tuple, r0: float, r1: float, mat, segs: int = 16):
    """Creates a chunky beveled limb segment with rounded joint caps so joints never gap."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    d = v1 - v0
    length = d.length
    mid = (v0 + v1) * 0.5
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = mid
    if length > 1e-5:
        obj.rotation_euler = d.normalized().to_track_quat('Z', 'Y').to_euler()
    bc.add_bevel(obj, width=min(r0, r1) * 0.28, segments=3)
    bc.apply_modifiers(obj)
    bc.set_smooth(obj, True)
    bc.uv_box_project(obj, scale=2.0)
    bc.assign_material(obj, mat)
    return obj


def build_stylized_humanoid(
    model_id: str,
    face_id: str,  # player | surv01 | surv02 | surv03 | zombie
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

    skin_path = os.path.join(FACES_DIR, f"{face_id}_skin.png")
    atlas_path = os.path.join(FACES_DIR, f"{face_id}_atlas.png")
    em_path = os.path.join(FACES_DIR, "zombie_atlas_emission.png") if role == "zombie" else None

    mat_skin = bc.make_skin_material("MAT_SKIN", skin_path)
    mat_face = bc.make_face_atlas_material(
        "MAT_FACE_ATLAS",
        atlas_path=atlas_path,
        emission_path=em_path,
        emission_strength=(3.6 if role == "zombie" else 0.0),
    )
    mat_coat = bc.make_pbr_material("MAT_PRIMARY", coat_tex, tint=coat_tint, metallic=0.0, normal_strength=0.9, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", accent_tex, tint=accent_tint, metallic=0.0, normal_strength=0.85, tex_size=1024)
    mat_pants = bc.make_pbr_material("MAT_PANTS", "tactical_gear_2k", tint=pants_tint, metallic=0.0, normal_strength=0.8, tex_size=1024)
    mat_boot = bc.make_pbr_material("MAT_BOOTS", "tactical_gear_2k", tint=(0.30, 0.21, 0.16), metallic=0.06, normal_strength=0.95, tex_size=512)
    mat_gear = bc.make_pbr_material("MAT_GEAR", "tactical_gear_2k", tint=(0.62, 0.68, 0.50), metallic=0.06, normal_strength=1.0, tex_size=512)
    mat_hair = bc.make_pbr_material(
        "MAT_HAIR", "olive_knit_2k",
        tint=((0.24, 0.18, 0.14) if variant_idx == 0 else ((0.38, 0.22, 0.14) if role == "survivor" else (0.18, 0.22, 0.25))),
        metallic=0.0, normal_strength=0.55, tex_size=512,
    )

    arm_obj = create_armature(model_id, hunch=hunch)
    parts = []
    hy = 0.11 if hunch else 0.0
    hz = -0.045 if hunch else 0.0

    # --- SMOOTH ROBLOX-INSPIRED ROUNDED HEAD (1.34 -> 1.66m, centered at 1.50m) ---
    head_center = Vector((0.0, 0.015 + hy * 1.18, 1.50 + hz))
    head = bc.create_rounded_head(f"{model_id}_Head", tuple(head_center), radius=0.166, height=0.325, mat=mat_skin)
    tag_part_weights(head, "Head")
    parts.append(head)

    # --- 2D ROBLOX FACIAL EXPRESSION OVERLAY MESHES (rigidly bone-parented to Head bone!) ---
    expr_slots = ZOMBIE_EXPR_SLOTS if role == "zombie" else HUMAN_EXPR_SLOTS
    atlas_cols = 2 if role == "zombie" else 3
    atlas_rows = 2
    cell_frac = (860.0 / 2048.0) if role == "zombie" else (576.0 / 2048.0)

    face_objs = []
    bpy.context.view_layer.update()
    pb_head = arm_obj.pose.bones['Head']
    bone_tail_mat = arm_obj.matrix_world @ pb_head.matrix @ Matrix.Translation((0.0, pb_head.bone.length, 0.0))
    bone_tail_inv = bone_tail_mat.inverted()

    for expr_name, col, row in expr_slots:
        f_obj = bc.create_face_overlay_mesh(
            f"Face_{expr_name}",
            head_obj=head,
            head_center=head_center,
            atlas_cols=atlas_cols,
            atlas_rows=atlas_rows,
            col=col,
            row=row,
            cell_frac=cell_frac,
            mat=mat_face,
            z_offset=-0.018,
            half_angle_deg=44.0,
            half_height=0.096,
            offset_normal=0.0024,
        )
        f_obj.parent = arm_obj
        f_obj.parent_type = 'BONE'
        f_obj.parent_bone = 'Head'
        f_obj.matrix_parent_inverse = bone_tail_inv
        f_obj.location = head_center
        f_obj.rotation_euler = (0, 0, 0)
        is_default = (expr_name == "Neutral")
        f_obj.scale = (1.0, 1.0, 1.0) if is_default else (0.0001, 0.0001, 0.0001)
        f_obj["expression"] = expr_name
        f_obj["defaultVisible"] = is_default
        face_objs.append(f_obj)

    # --- HEADGEAR & STYLIZED HAIR (clean clearance above/around 2D face!) ---
    if hat_style == "beanie":
        beanie = bc.create_uv_sphere(f"{model_id}_Beanie", 0.184, loc=(0, head_center.y - 0.008, head_center.z + 0.100), scale=(1.04, 1.01, 0.86), segs=26, rings=14, mat=mat_accent)
        cuff = bc.create_torus_ring(f"{model_id}_BeanieCuff", 0.172, 0.030, loc=(0, head_center.y + 0.002, head_center.z + 0.104), rot=(math.radians(-10), 0, 0), segs=26, ring_segs=10, mat=mat_accent)
        for p in (beanie, cuff):
            tag_part_weights(p, "Head")
            parts.append(p)
        if role == "player":
            # Soft subtle hair fringe peeking cleanly at top edge of cuff
            for bx, bz, rotz in [(-0.042, 0.082, 10), (0.010, 0.084, -8), (0.058, 0.080, -14)]:
                tuft = bc.create_box(f"{model_id}_Bang_{bx:.2f}", (0.052, 0.026, 0.018), (bx, head_center.y + 0.156, head_center.z + bz), bevel=0.007, mat=mat_hair)
                tuft.rotation_euler = (math.radians(14), math.radians(rotz), 0)
                tag_part_weights(tuft, "Head")
                parts.append(tuft)
        elif variant_idx == 2:
            for sx in (-1, 1):
                lock = bc.create_box(f"{model_id}_HairSide_{sx}", (0.048, 0.11, 0.18), (sx * 0.165, head_center.y - 0.005, head_center.z - 0.015), bevel=0.018, mat=mat_hair)
                tag_part_weights(lock, "Head")
                parts.append(lock)
            back_hair = bc.create_box(f"{model_id}_HairBack", (0.30, 0.08, 0.19), (0, head_center.y - 0.140, head_center.z - 0.02), bevel=0.025, mat=mat_hair)
            tag_part_weights(back_hair, "Head")
            parts.append(back_hair)
            pom = bc.create_uv_sphere(f"{model_id}_Pom", 0.044, loc=(0, head_center.y - 0.025, head_center.z + 0.255), mat=mat_accent)
            tag_part_weights(pom, "Head")
            parts.append(pom)

    elif hat_style == "earflap":
        crown = bc.create_uv_sphere(f"{model_id}_TrapperCrown", 0.185, loc=(0, head_center.y - 0.008, head_center.z + 0.090), scale=(1.04, 1.01, 0.85), segs=26, rings=14, mat=mat_coat)
        fur_brim = bc.create_box(f"{model_id}_TrapperBrim", (0.28, 0.068, 0.072), (0, head_center.y + 0.145, head_center.z + 0.118), bevel=0.024, mat=mat_accent)
        for p in (crown, fur_brim):
            tag_part_weights(p, "Head")
            parts.append(p)
        for sx in (-1, 1):
            flap = bc.create_box(f"{model_id}_EarFlap_{sx}", (0.046, 0.105, 0.150), (sx * 0.175, head_center.y - 0.01, head_center.z - 0.01), bevel=0.016, mat=mat_accent)
            tag_part_weights(flap, "Head")
            parts.append(flap)

    elif hat_style == "hood":
        # Open-front parka hood: placed behind head so front face stays 100% unobstructed, framed by fur rim!
        hood = bc.create_uv_sphere(f"{model_id}_HoodBack", 0.196, loc=(0, head_center.y - 0.078, head_center.z + 0.022), scale=(1.06, 0.88, 1.05), segs=26, rings=16, mat=mat_coat)
        fur_rim = bc.create_torus_ring(f"{model_id}_HoodFur", 0.176, 0.032, loc=(0, head_center.y + 0.038, head_center.z + 0.012), rot=(math.radians(86), 0, 0), segs=28, ring_segs=10, mat=mat_accent)
        for p in (hood, fur_rim):
            tag_part_weights(p, "Head")
            parts.append(p)
        if role == "survivor":
            # Smooth continuous curved hair crown & side-parted bangs high on forehead inside hood
            hair_top = bc.create_uv_sphere(f"{model_id}_HairCrown", 0.168, loc=(0, head_center.y + 0.008, head_center.z + 0.088), scale=(1.02, 0.98, 0.65), segs=24, rings=12, mat=mat_hair)
            hair_sweep = bc.create_box(f"{model_id}_HairSweep", (0.24, 0.055, 0.045), (0.015, head_center.y + 0.128, head_center.z + 0.118), bevel=0.020, mat=mat_hair)
            hair_sweep.rotation_euler = (math.radians(12), math.radians(-8), 0)
            for p in (hair_top, hair_sweep):
                tag_part_weights(p, "Head")
                parts.append(p)
    else:
        # Messy frostbitten zombie hair cap + jagged spikes
        scalp = bc.create_uv_sphere(f"{model_id}_Scalp", 0.172, loc=(0, head_center.y - 0.015, head_center.z + 0.092), scale=(1.03, 0.98, 0.78), segs=22, rings=12, mat=mat_hair)
        tag_part_weights(scalp, "Head")
        parts.append(scalp)
        for tx, ty, tz, r, tilt in [(-0.075, 0.02, 0.185, 0.042, -25), (0.065, 0.01, 0.195, 0.038, 22), (0.0, -0.04, 0.195, 0.048, 0), (-0.11, -0.05, 0.155, 0.034, -38)]:
            tuft = bc.create_cone(f"{model_id}_ZombieTuft_{tx:.2f}", r, r * 0.18, 0.095, (tx, head_center.y + ty, head_center.z + tz), rot=(math.radians(-16), math.radians(tilt), 0), mat=mat_hair)
            tag_part_weights(tuft, "Head")
            parts.append(tuft)

    # --- NECK & LAYERED SCARF / COLLAR ---
    neck = create_capsule_limb(f"{model_id}_Neck", (0, hy * 0.85, 1.29 + hz), (0, hy * 1.1, 1.42 + hz), 0.074, 0.070, mat_skin)
    tag_part_weights(neck, "Neck", "Head", 1.38 + hz, 0.05)
    parts.append(neck)

    if role != "zombie" or variant_idx == 1:
        scarf = bc.create_torus_ring(f"{model_id}_ScarfCollar", 0.138, 0.048, loc=(0, hy * 0.85, 1.335 + hz), rot=(math.radians(8), 0, 0), segs=24, ring_segs=10, mat=mat_accent)
        tag_part_weights(scarf, "Chest", "Neck", 1.37 + hz, 0.04)
        parts.append(scarf)
        if role == "survivor":
            tail = bc.create_box(f"{model_id}_ScarfTail", (0.095, 0.038, 0.24), (0.075, 0.165 + hy * 0.7, 1.20 + hz), bevel=0.012, mat=mat_accent)
            tail.rotation_euler = (math.radians(-8), math.radians(6), 0)
            tag_part_weights(tail, "Chest")
            parts.append(tail)
    else:
        for sx in (-1, 1):
            lapel = bc.create_box(f"{model_id}_TornLapel_{sx}", (0.09, 0.045, 0.10), (sx * 0.09, 0.11 + hy * 0.8, 1.31 + hz), bevel=0.010, mat=mat_coat)
            lapel.rotation_euler = (math.radians(16), math.radians(sx * 24), 0)
            tag_part_weights(lapel, "Chest")
            parts.append(lapel)

    # --- CHUNKY TORSO / WINTER PARKA / COAT ---
    torso_w = 0.45 if role != "zombie" else 0.40
    torso_d = 0.27 if role != "zombie" else 0.24
    chest = bc.create_box(f"{model_id}_ChestCoat", (torso_w, torso_d, 0.28), (0, hy * 0.72, 1.20 + hz), bevel=0.055, mat=mat_coat, uv_scale=1.5)
    tag_part_weights(chest, "Spine", "Chest", 1.14 + hz, 0.10)
    parts.append(chest)

    hips_coat = bc.create_box(f"{model_id}_HipsCoat", (torso_w * 0.96, torso_d * 0.98, 0.23), (0, hy * 0.25, 0.95), bevel=0.048, mat=mat_coat, uv_scale=1.5)
    tag_part_weights(hips_coat, "Hips", "Spine", 0.98, 0.08)
    parts.append(hips_coat)

    placket = bc.create_box(f"{model_id}_ZipPlacket", (0.048, 0.025, 0.44), (0, torso_d * 0.50 + hy * 0.55, 1.07 + hz * 0.6), bevel=0.006, mat=mat_accent)
    tag_part_weights(placket, "Hips", "Chest", 1.08, 0.16)
    parts.append(placket)

    if role in ("survivor", "zombie"):
        skirt = bc.create_box(f"{model_id}_ParkaSkirt", (torso_w * 1.06, torso_d * 1.08, 0.22), (0, hy * 0.1, 0.78), bevel=0.040, mat=mat_coat, uv_scale=1.5)
        tag_part_weights(skirt, "Hips")
        parts.append(skirt)
        for sx in (-1, 1):
            pkt = bc.create_box(f"{model_id}_CoatPocket_{sx}", (0.10, 0.038, 0.105), (sx * 0.135, torso_d * 0.51 + hy * 0.15, 0.80), bevel=0.010, mat=mat_accent)
            tag_part_weights(pkt, "Hips")
            parts.append(pkt)
        if hat_style != "hood":
            hood_down = bc.create_box(f"{model_id}_FoldedHood", (0.28, 0.12, 0.14), (0, -0.155 + hy * 0.7, 1.30 + hz), bevel=0.036, mat=mat_accent)
            tag_part_weights(hood_down, "Chest")
            parts.append(hood_down)

    if role == "survivor" and variant_idx == 1:
        belt = bc.create_box("Surv02_WorkBelt", (torso_w * 1.04, torso_d * 1.06, 0.055), (0, 0, 0.86), bevel=0.012, mat=mat_boot)
        tag_part_weights(belt, "Hips")
        parts.append(belt)
        pouch = bc.create_box("Surv02_ToolPouch", (0.07, 0.12, 0.13), (0.235, 0.01, 0.82), bevel=0.012, mat=mat_boot)
        tag_part_weights(pouch, "Hips")
        parts.append(pouch)
    elif role == "survivor" and variant_idx == 2:
        strap = bc.create_box("Surv03_SatchelStrap", (0.045, torso_d * 1.08, 0.40), (-0.06, 0.0, 1.08), bevel=0.008, mat=mat_boot)
        strap.rotation_euler = (0, math.radians(32), 0)
        tag_part_weights(strap, "Chest")
        parts.append(strap)
        bag = bc.create_box("Surv03_SatchelBag", (0.075, 0.17, 0.17), (-0.235, 0.0, 0.80), bevel=0.018, mat=mat_boot)
        tag_part_weights(bag, "Hips")
        parts.append(bag)

    if role == "player":
        carrier_f = bc.create_box("Player_PlateCarrierF", (0.35, 0.065, 0.27), (0, 0.142, 1.19), bevel=0.018, mat=mat_gear, uv_scale=2.0)
        carrier_b = bc.create_box("Player_PlateCarrierB", (0.35, 0.070, 0.27), (0, -0.142, 1.19), bevel=0.018, mat=mat_gear, uv_scale=2.0)
        for c in (carrier_f, carrier_b):
            tag_part_weights(c, "Chest")
            parts.append(c)
        for sx in (-0.12, 0.12):
            strap = bc.create_box(f"Player_Strap_{sx:.2f}", (0.065, 0.29, 0.042), (sx, 0.0, 1.34), bevel=0.010, mat=mat_gear)
            buckle = bc.create_box(f"Player_Buckle_{sx:.2f}", (0.072, 0.032, 0.042), (sx, 0.165, 1.28), bevel=0.006, mat=mat_boot)
            for p in (strap, buckle):
                tag_part_weights(p, "Chest")
                parts.append(p)
        molle_bar = bc.create_box("Player_MolleWeb", (0.32, 0.025, 0.032), (0, 0.172, 1.22), bevel=0.006, mat=mat_accent)
        tag_part_weights(molle_bar, "Chest")
        parts.append(molle_bar)
        for px in (-0.105, 0.0, 0.105):
            pouch = bc.create_box(f"Player_MollePouch_{px:.2f}", (0.082, 0.055, 0.115), (px, 0.182, 1.12), bevel=0.010, mat=mat_gear, uv_scale=3.0)
            flap = bc.create_box(f"Player_MolleFlap_{px:.2f}", (0.085, 0.058, 0.038), (px, 0.184, 1.165), bevel=0.007, mat=mat_accent, uv_scale=3.0)
            for p in (pouch, flap):
                tag_part_weights(p, "Chest")
                parts.append(p)
        radio = bc.create_box("Player_ChestRadio", (0.052, 0.042, 0.10), (-0.135, 0.175, 1.28), bevel=0.007, mat=mat_boot)
        ant = bc.create_cylinder("Player_RadioAnt", 0.006, 0.085, (-0.145, 0.175, 1.37), segs=8, bevel=0.002, mat=mat_boot)
        for p in (radio, ant):
            tag_part_weights(p, "Chest")
            parts.append(p)
        belt = bc.create_box("Player_Belt", (0.46, 0.29, 0.058), (0, 0, 0.86), bevel=0.012, mat=mat_boot)
        tag_part_weights(belt, "Hips")
        parts.append(belt)
        hip_pouch = bc.create_box("Player_HipPouch", (0.068, 0.13, 0.13), (-0.24, 0.0, 0.84), bevel=0.012, mat=mat_gear)
        canteen = bc.create_cylinder("Player_Canteen", 0.052, 0.135, (0.24, -0.02, 0.83), segs=14, bevel=0.014, mat=mat_gear)
        for p in (hip_pouch, canteen):
            tag_part_weights(p, "Hips")
            parts.append(p)

    # --- CHUNKY ARMS, SLEEVE CUFFS & GLOVED HANDS ---
    for sx, side in [(-1, "L"), (1, "R")]:
        sh_x = sx * 0.240
        el_x = sx * 0.290
        wr_x = sx * 0.300
        ay = hy * 0.72

        sh_cap = bc.create_uv_sphere(f"{model_id}_ShoulderCap.{side}", 0.090, loc=(sh_x, ay, 1.27 + hz), scale=(1.0, 1.05, 1.05), segs=18, rings=12, mat=mat_coat)
        tag_part_weights(sh_cap, f"UpperArm.{side}", "Chest", 1.28 + hz, 0.05)
        parts.append(sh_cap)

        ua = create_capsule_limb(f"{model_id}_UpperArm.{side}", (sh_x, ay, 1.28 + hz), (el_x, ay, 1.03 + hz), 0.082, 0.070, mat_coat)
        tag_part_weights(ua, f"Forearm.{side}", f"UpperArm.{side}", 1.06 + hz, 0.06)
        parts.append(ua)

        el_cap = bc.create_uv_sphere(f"{model_id}_Elbow.{side}", 0.070, loc=(el_x, ay, 1.03 + hz), segs=16, rings=10, mat=mat_coat)
        tag_part_weights(el_cap, f"Forearm.{side}", f"UpperArm.{side}", 1.03 + hz, 0.05)
        parts.append(el_cap)

        fa = create_capsule_limb(f"{model_id}_Forearm.{side}", (el_x, ay, 1.03 + hz), (wr_x, ay + 0.02, 0.81 + hz), 0.070, 0.062, mat_coat)
        tag_part_weights(fa, f"Hand.{side}", f"Forearm.{side}", 0.84 + hz, 0.05)
        parts.append(fa)

        cuff = bc.create_cylinder(f"{model_id}_Cuff.{side}", 0.068, 0.045, (wr_x, ay + 0.02, 0.825 + hz), segs=16, bevel=0.012, mat=mat_accent)
        tag_part_weights(cuff, f"Forearm.{side}", f"Hand.{side}", 0.81 + hz, 0.04)
        parts.append(cuff)

        hand_mat = mat_skin if role == "zombie" else mat_accent
        palm = bc.create_box(f"{model_id}_HandPalm.{side}", (0.074, 0.090, 0.105), (wr_x, ay + 0.028, 0.75 + hz), bevel=0.022, mat=hand_mat)
        thumb = bc.create_box(f"{model_id}_HandThumb.{side}", (0.032, 0.042, 0.055), (wr_x - sx * 0.035, ay + 0.058, 0.755 + hz), bevel=0.010, mat=hand_mat)
        for p in (palm, thumb):
            tag_part_weights(p, f"Hand.{side}")
            parts.append(p)

    # --- CHUNKY LEGS & HEAVY LUGGED WINTER BOOTS (minZ = 0.0) ---
    for sx, side in [(-1, "L"), (1, "R")]:
        lx = sx * 0.125
        hip_cap = bc.create_uv_sphere(f"{model_id}_HipCap.{side}", 0.112, loc=(lx, 0, 0.82), scale=(1.0, 1.05, 0.95), segs=18, rings=12, mat=mat_pants)
        tag_part_weights(hip_cap, f"Thigh.{side}", "Hips", 0.84, 0.06)
        parts.append(hip_cap)

        th = create_capsule_limb(f"{model_id}_Thigh.{side}", (lx, 0, 0.83), (lx, 0, 0.45), 0.108, 0.090, mat_pants)
        tag_part_weights(th, f"Shin.{side}", f"Thigh.{side}", 0.46, 0.07)
        parts.append(th)

        knee = bc.create_uv_sphere(f"{model_id}_Knee.{side}", 0.088, loc=(lx, 0.005, 0.45), segs=16, rings=10, mat=mat_pants)
        tag_part_weights(knee, f"Shin.{side}", f"Thigh.{side}", 0.45, 0.06)
        parts.append(knee)

        if role == "player":
            kpad = bc.create_box(f"{model_id}_KneePad.{side}", (0.112, 0.045, 0.105), (lx, 0.078, 0.44), bevel=0.016, mat=mat_gear)
            tag_part_weights(kpad, f"Shin.{side}", f"Thigh.{side}", 0.45, 0.05)
            parts.append(kpad)

        sh = create_capsule_limb(f"{model_id}_Shin.{side}", (lx, 0, 0.45), (lx, -0.01, 0.14), 0.088, 0.076, mat_pants)
        tag_part_weights(sh, f"Foot.{side}", f"Shin.{side}", 0.16, 0.05)
        parts.append(sh)

        boot_cuff = bc.create_cylinder(f"{model_id}_BootCuff.{side}", 0.088, 0.048, (lx, -0.01, 0.255), segs=16, bevel=0.014, mat=mat_accent)
        boot_shaft = create_capsule_limb(f"{model_id}_BootShaft.{side}", (lx, -0.01, 0.25), (lx, -0.01, 0.07), 0.082, 0.080, mat_boot)
        for p in (boot_cuff, boot_shaft):
            tag_part_weights(p, f"Foot.{side}", f"Shin.{side}", 0.20, 0.04)
            parts.append(p)

        boot_upper = bc.create_box(f"{model_id}_BootUpper.{side}", (0.136, 0.238, 0.075), (lx, 0.045, 0.065), bevel=0.022, mat=mat_boot)
        boot_sole = bc.create_box(f"{model_id}_BootSole.{side}", (0.146, 0.252, 0.032), (lx, 0.045, 0.016), bevel=0.008, mat=mat_gear if role == "player" else mat_accent)
        for p in (boot_upper, boot_sole):
            tag_part_weights(p, f"Foot.{side}")
            parts.append(p)

    # --- JOIN ALL BODY PARTS INTO ONE UNIFIED SKINNED MESH ---
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    body_obj = bpy.context.active_object
    body_obj.name = f"{model_id}_Mesh"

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
            (1, {"Thigh.L": (86, 0, 4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, -4), "Shin.R": (-86, 0, 0), "Chest": (-4, 0, 0), "UpperArm.L": (18, -6, 0), "Forearm.L": (45, 0, 0), "UpperArm.R": (18, 6, 0), "Forearm.R": (45, 0, 0)}, {"Hips": (0, -0.08, -0.36)}),
            (24, {"Thigh.L": (86, 0, 4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, -4), "Shin.R": (-86, 0, 0), "Chest": (-2, 0, 0), "UpperArm.L": (18, -6, 0), "Forearm.L": (48, 0, 0), "UpperArm.R": (18, 6, 0), "Forearm.R": (48, 0, 0)}, {"Hips": (0, -0.08, -0.355)}),
        ], 24)
        add_clip("Eat", [
            (1, {"Thigh.L": (86, 0, 4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, -4), "Shin.R": (-86, 0, 0), "UpperArm.R": (35, 6, -12), "Forearm.R": (65, 0, 0), "UpperArm.L": (30, -6, 15), "Forearm.L": (55, 0, 0)}, {"Hips": (0, -0.08, -0.36)}),
            (15, {"Thigh.L": (86, 0, 4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, -4), "Shin.R": (-86, 0, 0), "UpperArm.R": (58, 4, -18), "Forearm.R": (105, 0, 0), "Head": (10, 0, 0)}, {"Hips": (0, -0.08, -0.36)}),
            (30, {"Thigh.L": (86, 0, 4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, -4), "Shin.R": (-86, 0, 0), "UpperArm.R": (35, 6, -12), "Forearm.R": (65, 0, 0), "UpperArm.L": (30, -6, 15), "Forearm.L": (55, 0, 0)}, {"Hips": (0, -0.08, -0.36)}),
        ], 30)
        add_clip("Sleep", [
            (1, {"Hips": (-88, 0, 0), "Chest": (4, 0, 0), "Head": (-6, 8, 0), "UpperArm.L": (12, -12, 0), "Forearm.L": (28, 0, 0), "UpperArm.R": (12, 12, 0), "Forearm.R": (28, 0, 0)}, {"Hips": (0, 0, -0.70)}),
            (30, {"Hips": (-88, 0, 0), "Chest": (2, 0, 0), "Head": (-4, 8, 0), "UpperArm.L": (12, -12, 0), "Forearm.L": (30, 0, 0), "UpperArm.R": (12, 12, 0), "Forearm.R": (30, 0, 0)}, {"Hips": (0, 0, -0.695)}),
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
    expr_list = [e[0] for e in expr_slots]
    meta = bc.export_glb([arm_obj, body_obj] + face_objs, out_path, mount_type="floor", apply_pivot=False, face_expressions=expr_list)
    return meta


def build_weapon_carbine():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.68, normal_strength=0.95, tex_size=1024)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "tactical_gear_1k", tint=(0.64, 0.70, 0.52), metallic=0.08, normal_strength=0.85, tex_size=1024)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.24, 0.16, 1.0), strength=3.0)
    mat_glass = bc.make_glass_material("MAT_GLASS", tint=(0.55, 0.78, 0.88, 1.0), roughness=0.06, alpha=0.35)
    objs = []
    objs.append(bc.create_box("Carbine_LowerRec", (0.048, 0.22, 0.056), (0, 0.03, 0.025), bevel=0.008, mat=mat_primary))
    objs.append(bc.create_box("Carbine_UpperRec", (0.052, 0.24, 0.046), (0, 0.04, 0.066), bevel=0.009, mat=mat_primary))
    objs.append(bc.create_box("Carbine_TopRail", (0.030, 0.44, 0.014), (0, 0.14, 0.094), bevel=0.003, mat=mat_primary))
    objs.append(bc.create_box("Carbine_ChargeHandle", (0.062, 0.024, 0.016), (0, -0.075, 0.078), bevel=0.004, mat=mat_primary))
    objs.append(bc.create_cylinder("Carbine_BufferTube", 0.019, 0.16, (0, -0.14, 0.062), rot=(math.pi * 0.5, 0, 0), segs=14, bevel=0.004, mat=mat_primary))
    objs.append(bc.create_box("Carbine_StockBody", (0.044, 0.17, 0.105), (0, -0.21, 0.032), bevel=0.012, mat=mat_accent))
    objs.append(bc.create_box("Carbine_Buttpad", (0.048, 0.022, 0.118), (0, -0.30, 0.028), bevel=0.008, mat=mat_primary))
    grip = bc.create_box("Carbine_Grip", (0.038, 0.052, 0.115), (0, -0.048, -0.048), bevel=0.010, mat=mat_accent)
    grip.rotation_euler = (math.radians(-20), 0, 0)
    objs.append(grip)
    objs.append(bc.create_box("Carbine_TrigGuard", (0.020, 0.062, 0.008), (0, 0.01, -0.018), bevel=0.002, mat=mat_primary))
    objs.append(bc.create_box("Carbine_Trigger", (0.008, 0.012, 0.026), (0, 0.005, -0.004), bevel=0.002, mat=mat_primary))
    mag = bc.create_box("Carbine_Mag", (0.036, 0.064, 0.155), (0, 0.095, -0.065), bevel=0.007, mat=mat_primary)
    mag.rotation_euler = (math.radians(14), 0, 0)
    objs.append(mag)
    objs.append(bc.create_box("Carbine_Handguard", (0.054, 0.24, 0.064), (0, 0.27, 0.058), bevel=0.011, mat=mat_accent))
    fgrip = bc.create_cylinder("Carbine_Foregrip", 0.018, 0.088, (0, 0.29, -0.015), segs=12, bevel=0.005, mat=mat_primary)
    objs.append(fgrip)
    objs.append(bc.create_cylinder("Carbine_Barrel", 0.014, 0.22, (0, 0.45, 0.060), rot=(math.pi * 0.5, 0, 0), segs=14, bevel=0.003, mat=mat_primary))
    objs.append(bc.create_box("Carbine_GasBlock", (0.028, 0.036, 0.038), (0, 0.39, 0.066), bevel=0.005, mat=mat_primary))
    objs.append(bc.create_cylinder("Carbine_Muzzle", 0.020, 0.052, (0, 0.57, 0.060), rot=(math.pi * 0.5, 0, 0), segs=14, bevel=0.005, mat=mat_primary))
    objs.append(bc.create_box("Carbine_OpticHood", (0.044, 0.082, 0.046), (0, 0.05, 0.122), bevel=0.008, mat=mat_primary))
    objs.append(bc.create_box("Carbine_OpticLens", (0.030, 0.008, 0.028), (0, 0.082, 0.124), bevel=0.002, mat=mat_glass))
    objs.append(bc.create_uv_sphere("Carbine_OpticDot", 0.005, (0, 0.055, 0.124), mat=mat_emissive))

    out_path = os.path.join(OUT_DIR, "weapon_carbine.glb")
    return bc.export_glb(objs, out_path, mount_type="tabletop", apply_pivot=True)


def build_tool_flashlight():
    bc.reset_scene()
    mat_primary = bc.make_pbr_material("MAT_PRIMARY", "steel_dark_1k", metallic=0.78, normal_strength=0.95, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", "tactical_gear_1k", tint=(0.98, 0.62, 0.18), metallic=0.12, normal_strength=0.85, tex_size=512)
    mat_emissive = bc.make_emissive_material("MAT_EMISSIVE", color=(1.0, 0.94, 0.78, 1.0), strength=5.0)
    objs = []
    objs.append(bc.create_cylinder("Flashlight_Tail", 0.025, 0.032, (0, -0.095, 0.035), rot=(math.pi * 0.5, 0, 0), segs=18, bevel=0.005, mat=mat_primary))
    objs.append(bc.create_cylinder("Flashlight_Body", 0.023, 0.165, (0, 0.0, 0.035), rot=(math.pi * 0.5, 0, 0), segs=18, bevel=0.004, mat=mat_primary))
    objs.append(bc.create_cylinder("Flashlight_GripBand", 0.0245, 0.085, (0, -0.01, 0.035), rot=(math.pi * 0.5, 0, 0), segs=18, bevel=0.004, mat=mat_accent))
    objs.append(bc.create_cylinder("Flashlight_Neck", 0.030, 0.032, (0, 0.095, 0.035), rot=(math.pi * 0.5, 0, 0), segs=18, bevel=0.005, mat=mat_primary))
    objs.append(bc.create_cylinder("Flashlight_Head", 0.040, 0.058, (0, 0.135, 0.035), rot=(math.pi * 0.5, 0, 0), segs=22, bevel=0.006, mat=mat_primary))
    objs.append(bc.create_cylinder("Flashlight_BezelRing", 0.042, 0.016, (0, 0.162, 0.035), rot=(math.pi * 0.5, 0, 0), segs=22, bevel=0.004, mat=mat_accent))
    objs.append(bc.create_cylinder("Flashlight_Lens", 0.033, 0.008, (0, 0.168, 0.035), rot=(math.pi * 0.5, 0, 0), segs=20, bevel=0.002, mat=mat_emissive))
    objs.append(bc.create_box("Flashlight_Switch", (0.018, 0.030, 0.016), (0, 0.068, 0.062), bevel=0.005, mat=mat_accent))
    objs.append(bc.create_box("Flashlight_Clip", (0.010, 0.095, 0.008), (0, 0.01, 0.062), bevel=0.002, mat=mat_primary))

    out_path = os.path.join(OUT_DIR, "tool_flashlight.glb")
    return bc.export_glb(objs, out_path, mount_type="tabletop", apply_pivot=True)


def main():
    meta_all = {}
    meta_all["char_player"] = build_stylized_humanoid(
        "char_player", "player", "tactical_gear_2k", (0.78, 0.88, 0.68),
        (0.45, 0.48, 0.42), "olive_knit_2k", None, role="player", hat_style="beanie", hunch=False, variant_idx=0
    )
    meta_all["weapon_carbine"] = build_weapon_carbine()
    meta_all["tool_flashlight"] = build_tool_flashlight()

    meta_all["char_survivor_01"] = build_stylized_humanoid(
        "char_survivor_01", "surv01", "tactical_gear_2k", (1.28, 0.62, 0.42),
        (0.38, 0.42, 0.50), "cozy_plaid_1k", None, role="survivor", hat_style="hood", hunch=False, variant_idx=0
    )
    meta_all["char_survivor_02"] = build_stylized_humanoid(
        "char_survivor_02", "surv02", "tactical_gear_2k", (1.20, 0.96, 0.48),
        (0.44, 0.35, 0.28), "cozy_plaid_1k", (0.85, 0.42, 0.36), role="survivor", hat_style="earflap", hunch=False, variant_idx=1
    )
    meta_all["char_survivor_03"] = build_stylized_humanoid(
        "char_survivor_03", "surv03", "tactical_gear_2k", (0.52, 0.86, 0.94),
        (0.40, 0.42, 0.46), "olive_knit_2k", (1.22, 0.96, 0.64), role="survivor", hat_style="beanie", hunch=False, variant_idx=2
    )

    meta_all["char_zombie_01"] = build_stylized_humanoid(
        "char_zombie_01", "zombie", "tactical_gear_2k", (0.46, 0.52, 0.58),
        (0.30, 0.34, 0.38), "steel_dark_1k", (0.55, 0.62, 0.68), role="zombie", hat_style="none", hunch=True, variant_idx=0
    )
    meta_all["char_zombie_02"] = build_stylized_humanoid(
        "char_zombie_02", "zombie", "tactical_gear_2k", (0.68, 0.56, 0.46),
        (0.35, 0.34, 0.32), "cozy_plaid_1k", (0.55, 0.55, 0.58), role="zombie", hat_style="hood", hunch=True, variant_idx=1
    )
    meta_all["char_zombie_03"] = build_stylized_humanoid(
        "char_zombie_03", "zombie", "tactical_gear_2k", (0.42, 0.62, 0.52),
        (0.28, 0.32, 0.36), "olive_knit_2k", (0.52, 0.58, 0.64), role="zombie", hat_style="none", hunch=True, variant_idx=2
    )

    with open(os.path.join(OUT_DIR, "_meta.json"), "w") as f:
        json.dump(meta_all, f, indent=2)


if __name__ == "__main__":
    main()
