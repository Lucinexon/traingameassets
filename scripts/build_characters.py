#!/usr/bin/env python3
"""
Builds all 9 sleek, uniformly proportioned, rigged & animated character and weapon/tool assets
in /assets/models/characters/:
  - char_player.glb (Idle, Walk, AimRifle, HoldFlashlight, Interact; RightHandSocket bone; 6 2D Roblox expressions)
  - weapon_carbine.glb
  - tool_flashlight.glb
  - char_survivor_01/02/03.glb (Idle, Walk, Sit, Eat, Sleep, WarmHands, CookStir, LookNervous; 6 2D Roblox expressions)
  - char_zombie_01/02/03.glb (IdleLook, Shamble, Investigate, SprintLunge, PoundDoor; 4 2D glowing-eye expressions)

Features:
  - Uniform, well-proportioned continuous lofted torso, sleeves, trousers & tailored boots (zero protruding ball-joints)
  - Smooth rounded Roblox heads with lively hand-inked 2D expression overlay meshes (Face_<Expr>)
  - Sculpted layered stylized hair locks & tailored winter headgear
  - Deterministic bone rolls across every bone so every animation clip bends cleanly
"""
import os
import sys
import math
import json
import bpy
import bmesh
from mathutils import Vector, Matrix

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

# Sleek uniform bone layout (Blender Z-up, +Y forward, +X right, height ~1.72m, minZ=0)
# align_axis defines deterministic local +Z for eb.align_roll()!
BONE_DEFS = [
    # (name, parent, head, tail, align_axis)
    ("Root", None, (0, 0, 0.0), (0, 0, 0.24), (0, -1, 0)),
    ("Hips", "Root", (0, 0, 0.82), (0, 0, 0.94), (0, -1, 0)),
    ("Spine", "Hips", (0, 0, 0.94), (0, 0, 1.12), (0, -1, 0)),
    ("Chest", "Spine", (0, 0, 1.12), (0, 0, 1.34), (0, -1, 0)),
    ("Neck", "Chest", (0, 0, 1.34), (0, 0.005, 1.41), (0, -1, 0)),
    ("Head", "Neck", (0, 0.005, 1.41), (0, 0.005, 1.64), (0, -1, 0)),

    ("Shoulder.L", "Chest", (-0.04, 0, 1.28), (-0.172, 0, 1.27), (0, 0, 1)),
    ("UpperArm.L", "Shoulder.L", (-0.172, 0, 1.27), (-0.206, 0, 1.03), (0, 1, 0)),
    ("Forearm.L", "UpperArm.L", (-0.206, 0, 1.03), (-0.215, 0.015, 0.81), (0, 1, 0)),
    ("Hand.L", "Forearm.L", (-0.215, 0.015, 0.81), (-0.215, 0.025, 0.71), (0, 1, 0)),

    ("Shoulder.R", "Chest", (0.04, 0, 1.28), (0.172, 0, 1.27), (0, 0, 1)),
    ("UpperArm.R", "Shoulder.R", (0.172, 0, 1.27), (0.206, 0, 1.03), (0, 1, 0)),
    ("Forearm.R", "UpperArm.R", (0.206, 0, 1.03), (0.215, 0.015, 0.81), (0, 1, 0)),
    ("Hand.R", "Forearm.R", (0.215, 0.015, 0.81), (0.215, 0.025, 0.71), (0, 1, 0)),
    ("RightHandSocket", "Hand.R", (0.215, 0.045, 0.745), (0.215, 0.175, 0.745), (0, 0, 1)),

    ("Thigh.L", "Hips", (-0.088, 0, 0.82), (-0.090, 0, 0.45), (0, 1, 0)),
    ("Shin.L", "Thigh.L", (-0.090, 0, 0.45), (-0.090, -0.008, 0.11), (0, 1, 0)),
    ("Foot.L", "Shin.L", (-0.090, -0.008, 0.11), (-0.090, 0.14, 0.03), (0, 0, 1)),

    ("Thigh.R", "Hips", (0.088, 0, 0.82), (0.090, 0, 0.45), (0, 1, 0)),
    ("Shin.R", "Thigh.R", (0.090, 0, 0.45), (0.090, -0.008, 0.11), (0, 1, 0)),
    ("Foot.R", "Shin.R", (0.090, -0.008, 0.11), (0.090, 0.14, 0.03), (0, 0, 1)),
]


def create_armature(name: str, hunch: bool = False):
    arm_data = bpy.data.armatures.new(f"{name}_ArmatureData")
    arm_obj = bpy.data.objects.new(f"{name}_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    ebones = {}
    for bname, parent, head, tail, align_axis in BONE_DEFS:
        eb = arm_data.edit_bones.new(bname)
        h = Vector(head)
        t = Vector(tail)
        if hunch:
            if bname == "Spine":
                t.y += 0.035
            elif bname == "Chest":
                h.y += 0.035
                t.y += 0.085
                t.z -= 0.028
            elif bname in ("Neck", "Head"):
                h.y += 0.085
                h.z -= 0.028
                t.y += 0.115
                t.z -= 0.042
            elif any(k in bname for k in ("Shoulder", "UpperArm", "Forearm", "Hand", "Socket")):
                h.y += 0.070
                t.y += 0.095
                h.z -= 0.020
                t.z -= 0.020
        eb.head = h
        eb.tail = t
        eb.align_roll(Vector(align_axis))
        if parent:
            eb.parent = ebones[parent]
        ebones[bname] = eb

    bpy.ops.object.mode_set(mode='OBJECT')
    return arm_obj


def assign_z_chain_weights(obj, bands: list[tuple[float, str]]):
    """
    Smoothly assigns vertex group weights along Z using ordered [(z_val, bone_name), ...].
    At or below bands[0][0] -> 100% bands[0][1]; linearly/smoothstep blended between bands.
    """
    vgs = {}
    for _, bname in bands:
        if bname not in vgs:
            vgs[bname] = obj.vertex_groups.get(bname) or obj.vertex_groups.new(name=bname)

    for v in obj.data.vertices:
        wz = (obj.matrix_world @ v.co).z
        if wz <= bands[0][0]:
            vgs[bands[0][1]].add([v.index], 1.0, 'ADD')
            continue
        if wz >= bands[-1][0]:
            vgs[bands[-1][1]].add([v.index], 1.0, 'ADD')
            continue
        for i in range(len(bands) - 1):
            z0, b0 = bands[i]
            z1, b1 = bands[i + 1]
            if z0 <= wz <= z1:
                t = (wz - z0) / max(1e-5, z1 - z0)
                t = t * t * (3.0 - 2.0 * t)
                if b0 == b1:
                    vgs[b0].add([v.index], 1.0, 'ADD')
                else:
                    if 1.0 - t > 0.001:
                        vgs[b0].add([v.index], 1.0 - t, 'ADD')
                    if t > 0.001:
                        vgs[b1].add([v.index], t, 'ADD')
                break


def tag_part_weights(obj, bone_a: str, bone_b: str = None, z_split: float = None, blend_h: float = 0.07):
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


def create_sculpted_limb_tube(name: str, sections: list[tuple[float, float, float, float, float]], mat, segs: int = 18):
    """Creates a smooth continuous elliptical tube [(cx, cy, z, rx, ry), ...] with clean joint loops."""
    return bc.create_loft_profiles(
        name,
        [(cx, cy, z, rx, ry, 2.15) for (cx, cy, z, rx, ry) in sections],
        segs=segs,
        cap_bottom=True,
        cap_top=True,
        mat=mat,
        uv_scale=1.8,
    )


def build_hair_and_headgear(model_id: str, role: str, hat_style: str, variant_idx: int, head_center: Vector, mat_coat, mat_accent, mat_hair, mat_fur):
    """Builds layered sculpted stylized hair locks + tailored winter hats with zero floating gaps."""
    hair_parts = []
    hc = head_center

    if hat_style == "beanie":
        # Loft beanie directly around head center (zero unapplied object rotation!)
        beanie = bc.create_loft_profiles(
            f"{model_id}_Beanie",
            [
                (0, hc.y - 0.008, hc.z + 0.072, 0.166, 0.160, 2.2),
                (0, hc.y - 0.014, hc.z + 0.118, 0.168, 0.162, 2.2),
                (0, hc.y - 0.020, hc.z + 0.166, 0.146, 0.142, 2.1),
                (0, hc.y - 0.026, hc.z + 0.202, 0.092, 0.090, 2.0),
                (0, hc.y - 0.030, hc.z + 0.218, 0.030, 0.030, 2.0),
            ],
            segs=32, mat=mat_accent, uv_scale=2.2,
        )
        cuff = bc.create_torus_ring(
            f"{model_id}_BeanieCuff", 0.160, 0.022,
            loc=(0, hc.y - 0.004, hc.z + 0.088),
            rot=(math.radians(-6), 0, 0), segs=32, ring_segs=10, mat=mat_accent
        )
        hair_parts.extend([beanie, cuff])

        if role == "player":
            # Solid hair cap inside/under beanie + overlapping tapered bangs hugging forehead cleanly
            cap = bc.create_uv_sphere(f"{model_id}_HairCap", 0.158, loc=(0, hc.y - 0.005, hc.z + 0.078), scale=(1.03, 0.96, 0.60), segs=24, rings=12, mat=mat_hair)
            hair_parts.append(cap)
            bangs_spec = [
                [(-0.112, hc.y + 0.096, hc.z + 0.105, 0.038, 0.015), (-0.128, hc.y + 0.106, hc.z + 0.068, 0.028, 0.012), (-0.132, hc.y + 0.105, hc.z + 0.028, 0.004, 0.004)],
                [(-0.068, hc.y + 0.132, hc.z + 0.108, 0.044, 0.016), (-0.082, hc.y + 0.138, hc.z + 0.078, 0.030, 0.012), (-0.096, hc.y + 0.134, hc.z + 0.052, 0.004, 0.004)],
                [(-0.012, hc.y + 0.144, hc.z + 0.110, 0.048, 0.016), (0.004, hc.y + 0.150, hc.z + 0.082, 0.032, 0.012), (0.024, hc.y + 0.146, hc.z + 0.058, 0.004, 0.004)],
                [(0.052, hc.y + 0.138, hc.z + 0.108, 0.044, 0.016), (0.072, hc.y + 0.140, hc.z + 0.078, 0.030, 0.012), (0.090, hc.y + 0.132, hc.z + 0.054, 0.004, 0.004)],
                [(0.110, hc.y + 0.098, hc.z + 0.104, 0.038, 0.015), (0.126, hc.y + 0.106, hc.z + 0.068, 0.028, 0.012), (0.132, hc.y + 0.104, hc.z + 0.028, 0.004, 0.004)],
            ]
            for idx, sp in enumerate(bangs_spec):
                hair_parts.append(bc.create_hair_strand(f"{model_id}_Bang_{idx}", sp, segs=10, mat=mat_hair))
        elif variant_idx == 2:
            pom = bc.create_uv_sphere(f"{model_id}_Pom", 0.038, loc=(0, hc.y - 0.036, hc.z + 0.228), segs=18, rings=12, mat=mat_accent)
            hair_parts.append(pom)
            back_cap = bc.create_uv_sphere(f"{model_id}_BackHairCap", 0.166, loc=(0, hc.y - 0.032, hc.z + 0.022), scale=(1.04, 0.94, 0.90), segs=26, rings=14, mat=mat_hair)
            hair_parts.append(back_cap)
            for idx, sp in enumerate([
                [(-0.088, hc.y + 0.120, hc.z + 0.105, 0.042, 0.015), (-0.112, hc.y + 0.122, hc.z + 0.068, 0.030, 0.012), (-0.128, hc.y + 0.114, hc.z + 0.030, 0.004, 0.004)],
                [(-0.016, hc.y + 0.142, hc.z + 0.110, 0.050, 0.016), (0.018, hc.y + 0.146, hc.z + 0.084, 0.034, 0.012), (0.058, hc.y + 0.138, hc.z + 0.060, 0.004, 0.004)],
                [(0.072, hc.y + 0.128, hc.z + 0.106, 0.042, 0.015), (0.108, hc.y + 0.122, hc.z + 0.070, 0.030, 0.012), (0.126, hc.y + 0.112, hc.z + 0.030, 0.004, 0.004)],
            ]):
                hair_parts.append(bc.create_hair_strand(f"{model_id}_Bang_{idx}", sp, segs=10, mat=mat_hair))
            for sx in (-1, 1):
                hair_parts.append(bc.create_hair_strand(f"{model_id}_SideLock_{sx}", [
                    (sx * 0.148, hc.y + 0.040, hc.z + 0.075, 0.040, 0.018),
                    (sx * 0.160, hc.y + 0.045, hc.z - 0.025, 0.036, 0.016),
                    (sx * 0.154, hc.y + 0.055, hc.z - 0.115, 0.026, 0.012),
                    (sx * 0.142, hc.y + 0.064, hc.z - 0.165, 0.004, 0.004),
                ], segs=10, mat=mat_hair))
            for bx in (-0.11, -0.055, 0.0, 0.055, 0.11):
                hair_parts.append(bc.create_hair_strand(f"{model_id}_BackLock_{bx:.2f}", [
                    (bx, hc.y - 0.132, hc.z + 0.055, 0.046, 0.019),
                    (bx * 1.04, hc.y - 0.148, hc.z - 0.045, 0.042, 0.018),
                    (bx * 1.08, hc.y - 0.144, hc.z - 0.135, 0.030, 0.013),
                    (bx * 1.05, hc.y - 0.134, hc.z - 0.175, 0.005, 0.005),
                ], segs=10, mat=mat_hair))

    elif hat_style == "hood":
        # Open winter parka hood with creamy faux-fur trim + sculpted full bangs (no gaps!)
        hood = bc.create_uv_sphere(f"{model_id}_HoodBack", 0.184, loc=(0, hc.y - 0.075, hc.z + 0.016), scale=(1.04, 0.86, 1.02), segs=28, rings=16, mat=mat_coat)
        fur_rim = bc.create_torus_ring(f"{model_id}_HoodFur", 0.168, 0.026, loc=(0, hc.y + 0.018, hc.z + 0.012), rot=(math.radians(86), 0, 0), segs=30, ring_segs=10, mat=mat_fur)
        hair_cap = bc.create_uv_sphere(f"{model_id}_HairCrown", 0.162, loc=(0, hc.y - 0.004, hc.z + 0.088), scale=(1.03, 0.96, 0.62), segs=28, rings=14, mat=mat_hair)
        hair_parts.extend([hood, fur_rim, hair_cap])

        # Overlapping thick curved bangs rooted cleanly inside HairCrown (zero bare gaps!)
        for idx, sp in enumerate([
            [(-0.088, hc.y + 0.110, hc.z + 0.126, 0.052, 0.020), (-0.018, hc.y + 0.138, hc.z + 0.106, 0.048, 0.018), (0.062, hc.y + 0.134, hc.z + 0.080, 0.034, 0.014), (0.112, hc.y + 0.118, hc.z + 0.058, 0.005, 0.005)],
            [(-0.065, hc.y + 0.118, hc.z + 0.122, 0.048, 0.018), (-0.102, hc.y + 0.120, hc.z + 0.088, 0.036, 0.014), (-0.130, hc.y + 0.108, hc.z + 0.045, 0.005, 0.005)],
            [(0.035, hc.y + 0.128, hc.z + 0.122, 0.046, 0.018), (0.088, hc.y + 0.124, hc.z + 0.090, 0.036, 0.014), (0.125, hc.y + 0.108, hc.z + 0.048, 0.005, 0.005)],
            [(-0.140, hc.y + 0.045, hc.z + 0.085, 0.038, 0.017), (-0.152, hc.y + 0.052, hc.z - 0.005, 0.032, 0.014), (-0.146, hc.y + 0.062, hc.z - 0.082, 0.005, 0.005)],
            [(0.140, hc.y + 0.045, hc.z + 0.085, 0.038, 0.017), (0.152, hc.y + 0.052, hc.z - 0.005, 0.032, 0.014), (0.146, hc.y + 0.062, hc.z - 0.082, 0.005, 0.005)],
        ]):
            hair_parts.append(bc.create_hair_strand(f"{model_id}_HairLock_{idx}", sp, segs=10, mat=mat_hair))

    elif hat_style == "earflap":
        crown = bc.create_loft_profiles(
            f"{model_id}_TrapperCrown",
            [
                (0, hc.y - 0.010, hc.z + 0.068, 0.168, 0.160, 2.3),
                (0, hc.y - 0.012, hc.z + 0.125, 0.165, 0.158, 2.2),
                (0, hc.y - 0.015, hc.z + 0.175, 0.138, 0.134, 2.1),
                (0, hc.y - 0.018, hc.z + 0.205, 0.078, 0.078, 2.0),
            ],
            segs=28, mat=mat_coat, uv_scale=1.8,
        )
        fur_brim = bc.create_box(f"{model_id}_TrapperBrim", (0.27, 0.062, 0.068), (0, hc.y + 0.136, hc.z + 0.108), bevel=0.024, mat=mat_fur)
        hair_parts.extend([crown, fur_brim])
        for sx in (-1, 1):
            flap = bc.create_box(f"{model_id}_EarFlap_{sx}", (0.038, 0.092, 0.138), (sx * 0.164, hc.y - 0.008, hc.z - 0.005), bevel=0.016, mat=mat_fur)
            hair_parts.append(flap)
        for idx, sp in enumerate([
            [(-0.085, hc.y + 0.122, hc.z + 0.098, 0.036, 0.014), (-0.102, hc.y + 0.128, hc.z + 0.066, 0.026, 0.011), (-0.112, hc.y + 0.122, hc.z + 0.038, 0.004, 0.004)],
            [(-0.020, hc.y + 0.142, hc.z + 0.100, 0.044, 0.015), (0.008, hc.y + 0.148, hc.z + 0.072, 0.030, 0.012), (0.034, hc.y + 0.144, hc.z + 0.048, 0.004, 0.004)],
            [(0.062, hc.y + 0.134, hc.z + 0.098, 0.038, 0.014), (0.088, hc.y + 0.132, hc.z + 0.066, 0.026, 0.011), (0.106, hc.y + 0.122, hc.z + 0.040, 0.004, 0.004)],
        ]):
            hair_parts.append(bc.create_hair_strand(f"{model_id}_TrapperBang_{idx}", sp, segs=10, mat=mat_hair))

    else:
        # Full tousled frostbitten zombie hair mass + uneven overlapping curved locks
        scalp = bc.create_uv_sphere(f"{model_id}_Scalp", 0.162, loc=(0, hc.y - 0.008, hc.z + 0.082), scale=(1.03, 0.96, 0.66), segs=28, rings=14, mat=mat_hair)
        back_scalp = bc.create_uv_sphere(f"{model_id}_ScalpBack", 0.160, loc=(0, hc.y - 0.032, hc.z + 0.022), scale=(1.02, 0.90, 0.78), segs=24, rings=12, mat=mat_hair)
        hair_parts.extend([scalp, back_scalp])
        for idx, sp in enumerate([
            [(-0.092, hc.y + 0.104, hc.z + 0.118, 0.042, 0.017), (-0.108, hc.y + 0.120, hc.z + 0.078, 0.030, 0.012), (-0.118, hc.y + 0.118, hc.z + 0.038, 0.004, 0.004)],
            [(-0.022, hc.y + 0.128, hc.z + 0.122, 0.048, 0.018), (-0.008, hc.y + 0.144, hc.z + 0.084, 0.034, 0.013), (0.006, hc.y + 0.140, hc.z + 0.048, 0.004, 0.004)],
            [(0.062, hc.y + 0.118, hc.z + 0.118, 0.042, 0.017), (0.090, hc.y + 0.126, hc.z + 0.080, 0.030, 0.012), (0.108, hc.y + 0.118, hc.z + 0.040, 0.004, 0.004)],
            [(-0.140, hc.y + 0.022, hc.z + 0.088, 0.036, 0.015), (-0.154, hc.y + 0.024, hc.z + 0.020, 0.028, 0.012), (-0.150, hc.y + 0.028, hc.z - 0.038, 0.004, 0.004)],
            [(0.140, hc.y + 0.022, hc.z + 0.088, 0.036, 0.015), (0.154, hc.y + 0.024, hc.z + 0.020, 0.028, 0.012), (0.150, hc.y + 0.028, hc.z - 0.038, 0.004, 0.004)],
        ]):
            hair_parts.append(bc.create_hair_strand(f"{model_id}_ZombieStrand_{idx}", sp, segs=10, mat=mat_hair))

    # Proportionally refit all hair and headgear tightly around the smaller head_center
    bpy.context.view_layer.update()
    sx_h = (0.106 * 0.98) / (0.155 * 1.03)
    sy_h = (0.106 * 0.94) / (0.155 * 0.96)
    sz_h = (0.228 * 1.02) / (0.290 * 1.00)
    for hp in hair_parts:
        bm = bmesh.new()
        bm.from_mesh(hp.data)
        mw = hp.matrix_world.copy()
        mw_inv = mw.inverted()
        for v in bm.verts:
            wp = mw @ v.co
            d = wp - hc
            wp_scaled = Vector((hc.x + d.x * sx_h, hc.y + d.y * sy_h, hc.z + d.z * sz_h))
            v.co = mw_inv @ wp_scaled
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(hp.data)
        bm.free()
        bc.uv_box_project(hp, scale=2.0)

    return hair_parts


def build_stylized_humanoid(
    model_id: str,
    face_id: str,
    coat_tint: tuple,
    pants_tint: tuple,
    accent_tex: str,
    accent_tint: tuple | None,
    hair_color: tuple,
    role: str = "survivor",
    hat_style: str = "beanie",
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
    # Clean, uniform stylized cloth shaders (gentle micro-weave instead of coarse noisy plaid/brick!)
    mat_coat = bc.make_pbr_material("MAT_PRIMARY", "tactical_gear_1k", tint=coat_tint, metallic=0.0, normal_strength=0.22, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", accent_tex, tint=accent_tint, metallic=0.0, normal_strength=0.35, tex_size=512)
    mat_pants = bc.make_pbr_material("MAT_PANTS", "tactical_gear_1k", tint=pants_tint, metallic=0.0, normal_strength=0.20, tex_size=512)
    mat_boot = bc.make_pbr_material("MAT_BOOTS", "tactical_gear_1k", tint=(0.28, 0.20, 0.16), metallic=0.06, normal_strength=0.32, tex_size=512)
    mat_gear = bc.make_pbr_material("MAT_GEAR", "tactical_gear_1k", tint=(0.56, 0.62, 0.44), metallic=0.08, normal_strength=0.35, tex_size=512)
    mat_hair = bc.make_hair_material("MAT_HAIR", color=hair_color, roughness=0.42)
    mat_fur = bc.make_pbr_material(
        "MAT_FUR", "snow_clean_1k",
        tint=((0.76, 0.72, 0.66) if role != "zombie" else (0.50, 0.54, 0.58)),
        metallic=0.0, normal_strength=0.22, tex_size=512
    )

    arm_obj = create_armature(model_id, hunch=hunch)
    parts = []
    hy = 0.085 if hunch else 0.0
    hz = -0.036 if hunch else 0.0

    # --- PROPORTIONAL ROUNDED ROBLOX HEAD (1.39 -> 1.63m, centered at 1.508m) ---
    head_center = Vector((0.0, 0.010 + hy * 1.15, 1.508 + hz))
    head = bc.create_rounded_head(f"{model_id}_Head", tuple(head_center), radius=0.106, height=0.228, scale=(0.98, 0.94, 1.02), mat=mat_skin)
    tag_part_weights(head, "Head")
    parts.append(head)

    # --- 2D ROBLOX FACIAL EXPRESSION OVERLAY MESHES ---
    expr_slots = ZOMBIE_EXPR_SLOTS if role == "zombie" else HUMAN_EXPR_SLOTS
    atlas_cols = 2 if role == "zombie" else 3
    atlas_rows = 2
    cell_frac = (900.0 / 2048.0) if role == "zombie" else (620.0 / 2048.0)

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
            z_offset=-0.006,
            half_angle_deg=48.0,
            half_height=0.082,
            offset_normal=0.0020,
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

    # --- SCULPTED LAYERED HAIR & HEADGEAR ---
    for hp in build_hair_and_headgear(model_id, role, hat_style, variant_idx, head_center, mat_coat, mat_accent, mat_hair, mat_fur):
        tag_part_weights(hp, "Head")
        parts.append(hp)

    # --- SLIM PROPORTIONAL NECK & TAILORED COLLAR / SCARF ---
    neck = create_sculpted_limb_tube(
        f"{model_id}_Neck",
        [(0, hy * 0.85, 1.31 + hz, 0.046, 0.044), (0, hy * 1.06, 1.425 + hz, 0.042, 0.040)],
        mat_skin, segs=18
    )
    tag_part_weights(neck, "Neck", "Head", 1.38 + hz, 0.04)
    parts.append(neck)

    if role != "zombie" or variant_idx == 1:
        scarf = bc.create_torus_ring(
            f"{model_id}_ScarfCollar", 0.084, 0.025,
            loc=(0, hy * 0.88, 1.348 + hz),
            rot=(math.radians(8), 0, 0), segs=26, ring_segs=10, mat=mat_accent
        )
        tag_part_weights(scarf, "Chest", "Neck", 1.37 + hz, 0.04)
        parts.append(scarf)
        if role == "survivor":
            tail = bc.create_box(f"{model_id}_ScarfTail", (0.068, 0.024, 0.20), (0.056, 0.112 + hy * 0.7, 1.21 + hz), bevel=0.010, mat=mat_accent)
            tail.rotation_euler = (math.radians(-6), math.radians(6), 0)
            tag_part_weights(tail, "Chest")
            parts.append(tail)
    else:
        for sx in (-1, 1):
            lapel = bc.create_box(f"{model_id}_TornLapel_{sx}", (0.062, 0.030, 0.082), (sx * 0.064, 0.092 + hy * 0.8, 1.31 + hz), bevel=0.008, mat=mat_coat)
            lapel.rotation_euler = (math.radians(14), math.radians(sx * 24), 0)
            tag_part_weights(lapel, "Chest")
            parts.append(lapel)

    # --- UNIFORM SLEEK TAILORED TORSO (SINGLE CONTINUOUS LOFTED COAT, z=0.74..1.36) ---
    w_scale = 0.94 if role == "zombie" else 1.0
    torso_sections = [
        (0, hy * 0.10, 0.74 if role == "survivor" else 0.79, 0.156 * w_scale, 0.098 * w_scale, 2.8),
        (0, hy * 0.22, 0.84, 0.150 * w_scale, 0.095 * w_scale, 2.7),
        (0, hy * 0.42, 0.96, 0.136 * w_scale, 0.086 * w_scale, 2.5),  # clean waist taper!
        (0, hy * 0.64, 1.12 + hz * 0.4, 0.150 * w_scale, 0.094 * w_scale, 2.6),
        (0, hy * 0.84, 1.25 + hz * 0.8, 0.165 * w_scale, 0.098 * w_scale, 2.7),
        (0, hy * 0.92, 1.33 + hz, 0.134 * w_scale, 0.082 * w_scale, 2.4),
        (0, hy * 0.95, 1.36 + hz, 0.060, 0.056, 2.0),
    ]
    torso = bc.create_loft_profiles(f"{model_id}_TorsoCoat", torso_sections, segs=28, mat=mat_coat, uv_scale=1.6)
    assign_z_chain_weights(torso, [
        (0.84, "Hips"),
        (0.96, "Spine"),
        (1.14 + hz * 0.5, "Chest"),
        (1.36 + hz, "Chest"),
    ])
    parts.append(torso)

    # Subtle front zipper placket hugging torso cleanly
    placket = bc.create_box(f"{model_id}_ZipPlacket", (0.032, 0.018, 0.44), (0, 0.092 * w_scale + hy * 0.52, 1.07 + hz * 0.5), bevel=0.005, mat=mat_accent)
    assign_z_chain_weights(placket, [(0.86, "Hips"), (1.02, "Spine"), (1.22, "Chest")])
    parts.append(placket)

    if role == "survivor":
        for sx in (-1, 1):
            pkt = bc.create_box(f"{model_id}_CoatPocket_{sx}", (0.070, 0.018, 0.074), (sx * 0.098, 0.096 + hy * 0.18, 0.855), bevel=0.006, mat=mat_accent)
            tag_part_weights(pkt, "Hips")
            parts.append(pkt)
        if variant_idx == 1:
            belt = bc.create_loft_profiles("Surv02_WorkBelt", [
                (0, 0, 0.845, 0.156, 0.100, 2.7),
                (0, 0, 0.885, 0.156, 0.100, 2.7),
            ], segs=24, mat=mat_boot)
            tag_part_weights(belt, "Hips")
            parts.append(belt)
            pouch = bc.create_box("Surv02_ToolPouch", (0.045, 0.088, 0.105), (0.168, 0.01, 0.84), bevel=0.010, mat=mat_boot)
            tag_part_weights(pouch, "Hips")
            parts.append(pouch)
        elif variant_idx == 2:
            strap = bc.create_box("Surv03_SatchelStrap", (0.034, 0.21, 0.36), (-0.04, 0.0, 1.10), bevel=0.006, mat=mat_boot)
            strap.rotation_euler = (0, math.radians(30), 0)
            tag_part_weights(strap, "Chest")
            parts.append(strap)
            bag = bc.create_box("Surv03_SatchelBag", (0.052, 0.14, 0.14), (-0.172, 0.0, 0.81), bevel=0.014, mat=mat_boot)
            tag_part_weights(bag, "Hips")
            parts.append(bag)

    if role == "player":
        # Sleek low-profile tactical plate carrier hugging torso smoothly
        carrier = bc.create_loft_profiles("Player_PlateCarrier", [
            (0, 0, 1.04, 0.158, 0.108, 3.0),
            (0, 0, 1.26, 0.164, 0.112, 3.0),
        ], segs=24, mat=mat_gear, uv_scale=2.0)
        tag_part_weights(carrier, "Chest")
        parts.append(carrier)
        for sx in (-0.095, 0.095):
            strap = bc.create_box(f"Player_Strap_{sx:.2f}", (0.048, 0.20, 0.028), (sx, 0.0, 1.335), bevel=0.008, mat=mat_gear)
            buckle = bc.create_box(f"Player_Buckle_{sx:.2f}", (0.052, 0.022, 0.032), (sx, 0.108, 1.26), bevel=0.005, mat=mat_boot)
            for p in (strap, buckle):
                tag_part_weights(p, "Chest")
                parts.append(p)
        for px in (-0.075, 0.0, 0.075):
            pouch = bc.create_box(f"Player_MollePouch_{px:.2f}", (0.058, 0.036, 0.088), (px, 0.118, 1.10), bevel=0.008, mat=mat_gear, uv_scale=3.0)
            flap = bc.create_box(f"Player_MolleFlap_{px:.2f}", (0.060, 0.038, 0.028), (px, 0.120, 1.135), bevel=0.005, mat=mat_accent, uv_scale=3.0)
            for p in (pouch, flap):
                tag_part_weights(p, "Chest")
                parts.append(p)
        radio = bc.create_box("Player_ChestRadio", (0.038, 0.030, 0.078), (-0.105, 0.114, 1.26), bevel=0.005, mat=mat_boot)
        ant = bc.create_cylinder("Player_RadioAnt", 0.005, 0.072, (-0.112, 0.114, 1.33), segs=8, bevel=0.002, mat=mat_boot)
        belt = bc.create_loft_profiles("Player_Belt", [
            (0, 0, 0.84, 0.158, 0.102, 2.8),
            (0, 0, 0.885, 0.158, 0.102, 2.8),
        ], segs=24, mat=mat_boot)
        hip_pouch = bc.create_box("Player_HipPouch", (0.048, 0.10, 0.10), (-0.174, 0.0, 0.85), bevel=0.010, mat=mat_gear)
        canteen = bc.create_cylinder("Player_Canteen", 0.040, 0.110, (0.175, -0.015, 0.84), segs=14, bevel=0.010, mat=mat_gear)
        for p in (radio, ant):
            tag_part_weights(p, "Chest")
            parts.append(p)
        for p in (belt, hip_pouch, canteen):
            tag_part_weights(p, "Hips")
            parts.append(p)

    # --- CONTINUOUS SLEEK ARMS (NO STICKING-OUT SHOULDER BALLS!) & TAILORED GLOVED HANDS ---
    for sx, side in [(-1, "L"), (1, "R")]:
        ay = hy * 0.78
        sh_x = sx * 0.168
        el_x = sx * 0.205
        wr_x = sx * 0.215
        # Single continuous sleeve tube from tucked shoulder socket -> 3 elbow loops -> wrist cuff
        arm_tube = create_sculpted_limb_tube(
            f"{model_id}_ArmSleeve.{side}",
            [
                (sh_x * 0.78, ay, 1.305 + hz, 0.052, 0.056),
                (sh_x, ay, 1.270 + hz, 0.056, 0.058),
                (sx * 0.190, ay, 1.150 + hz, 0.050, 0.052),
                (el_x, ay, 1.055 + hz, 0.047, 0.048),
                (el_x, ay, 1.030 + hz, 0.046, 0.047),  # elbow loop
                (el_x, ay, 1.005 + hz, 0.046, 0.047),
                (sx * 0.211, ay + 0.008, 0.910 + hz, 0.044, 0.045),
                (wr_x, ay + 0.015, 0.815 + hz, 0.041, 0.042),
            ],
            mat_coat, segs=18
        )
        assign_z_chain_weights(arm_tube, [
            (0.83 + hz, f"Forearm.{side}"),
            (0.99 + hz, f"Forearm.{side}"),
            (1.07 + hz, f"UpperArm.{side}"),
            (1.25 + hz, f"UpperArm.{side}"),
            (1.31 + hz, "Chest"),
        ])
        parts.append(arm_tube)

        cuff = bc.create_cylinder(f"{model_id}_Cuff.{side}", 0.045, 0.036, (wr_x, ay + 0.015, 0.820 + hz), segs=18, bevel=0.009, mat=mat_accent)
        tag_part_weights(cuff, f"Forearm.{side}", f"Hand.{side}", 0.810 + hz, 0.03)
        parts.append(cuff)

        hand_mat = mat_skin if role == "zombie" else mat_accent
        palm = bc.create_box(f"{model_id}_HandPalm.{side}", (0.046, 0.062, 0.088), (wr_x, ay + 0.022, 0.758 + hz), bevel=0.016, mat=hand_mat)
        thumb = bc.create_box(f"{model_id}_HandThumb.{side}", (0.024, 0.030, 0.046), (wr_x - sx * 0.022, ay + 0.046, 0.768 + hz), bevel=0.008, mat=hand_mat)
        for p in (palm, thumb):
            tag_part_weights(p, f"Hand.{side}")
            parts.append(p)

    # --- CONTINUOUS SLEEK LEGS (NO BALL JOINTS!) & TAILORED WINTER BOOTS (minZ=0.0) ---
    for sx, side in [(-1, "L"), (1, "R")]:
        lx = sx * 0.088
        leg_tube = create_sculpted_limb_tube(
            f"{model_id}_LegTube.{side}",
            [
                (lx, -0.008, 0.16, 0.052, 0.054),
                (lx, -0.004, 0.31, 0.056, 0.058),
                (lx, 0.0, 0.425, 0.058, 0.060),
                (lx, 0.0, 0.450, 0.059, 0.061),  # knee loop
                (lx, 0.0, 0.475, 0.060, 0.062),
                (lx, 0.0, 0.640, 0.068, 0.070),
                (lx, 0.0, 0.815, 0.073, 0.076),
                (lx, 0.0, 0.855, 0.070, 0.072),
            ],
            mat_pants, segs=18
        )
        assign_z_chain_weights(leg_tube, [
            (0.16, f"Shin.{side}"),
            (0.41, f"Shin.{side}"),
            (0.49, f"Thigh.{side}"),
            (0.79, f"Thigh.{side}"),
            (0.86, "Hips"),
        ])
        parts.append(leg_tube)

        if role == "player":
            kpad = bc.create_box(f"{model_id}_KneePad.{side}", (0.082, 0.032, 0.086), (lx, 0.056, 0.445), bevel=0.012, mat=mat_gear)
            tag_part_weights(kpad, f"Shin.{side}", f"Thigh.{side}", 0.45, 0.04)
            parts.append(kpad)

        boot_cuff = bc.create_cylinder(f"{model_id}_BootCuff.{side}", 0.062, 0.038, (lx, -0.008, 0.220), segs=18, bevel=0.010, mat=mat_accent)
        boot_shaft = create_sculpted_limb_tube(
            f"{model_id}_BootShaft.{side}",
            [
                (lx, -0.008, 0.055, 0.056, 0.060),
                (lx, -0.008, 0.135, 0.057, 0.059),
                (lx, -0.008, 0.210, 0.059, 0.061),
            ],
            mat_boot, segs=18
        )
        for p in (boot_cuff, boot_shaft):
            tag_part_weights(p, f"Foot.{side}", f"Shin.{side}", 0.17, 0.04)
            parts.append(p)

        boot_upper = bc.create_box(f"{model_id}_BootUpper.{side}", (0.104, 0.195, 0.060), (lx, 0.038, 0.054), bevel=0.020, mat=mat_boot)
        boot_sole = bc.create_box(f"{model_id}_BootSole.{side}", (0.112, 0.205, 0.026), (lx, 0.038, 0.013), bevel=0.007, mat=mat_gear if role == "player" else mat_accent)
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

    # --- DETERMINISTIC VERIFIED NLA ANIMATIONS ---
    # Verified axis convention (with eb.align_roll above):
    #   Spine/Chest/Neck/Head: -X leans FORWARD (+Y), +X leans BACKWARD (-Y), +Z twists LEFT, -Z twists RIGHT
    #   UpperArm/Forearm/Hand/Thigh/Shin: +X swings FORWARD (+Y), -X swings BACKWARD (-Y)
    #   UpperArm.L / Forearm.L: -Z abducts OUTWARD (-X), +Z adducts INWARD (+X)
    #   UpperArm.R / Forearm.R: +Z abducts OUTWARD (+X), -Z adducts INWARD (-X)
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
            (1, {"Chest": (-2, 0, 0), "Head": (2, 0, 2), "UpperArm.L": (4, 0, -5), "Forearm.L": (10, 0, 0), "UpperArm.R": (4, 0, 5), "Forearm.R": (10, 0, 0)}, {"Hips": (0, 0, 0)}),
            (25, {"Chest": (1, 0, 0), "Head": (-1, 0, -2), "UpperArm.L": (2, 0, -6), "Forearm.L": (12, 0, 0), "UpperArm.R": (2, 0, 6), "Forearm.R": (12, 0, 0)}, {"Hips": (0, 0, 0.010)}),
            (48, {"Chest": (-2, 0, 0), "Head": (2, 0, 2), "UpperArm.L": (4, 0, -5), "Forearm.L": (10, 0, 0), "UpperArm.R": (4, 0, 5), "Forearm.R": (10, 0, 0)}, {"Hips": (0, 0, 0)}),
        ], 48)

        add_clip("Walk", [
            (1, {"Spine": (-4, 0, 0), "Chest": (-4, 0, -5), "Head": (6, 0, 4), "Thigh.L": (28, 0, 0), "Shin.L": (-16, 0, 0), "Foot.L": (-8, 0, 0), "Thigh.R": (-24, 0, 0), "Shin.R": (-24, 0, 0), "UpperArm.L": (-22, 0, -4), "Forearm.L": (18, 0, 0), "UpperArm.R": (24, 0, 4), "Forearm.R": (24, 0, 0)}, {"Hips": (0, 0, -0.022)}),
            (13, {"Spine": (-2, 0, 0), "Chest": (-2, 0, 0), "Head": (3, 0, 0), "Thigh.L": (2, 0, 0), "Shin.L": (-6, 0, 0), "Thigh.R": (10, 0, 0), "Shin.R": (-34, 0, 0), "UpperArm.L": (0, 0, -4), "Forearm.L": (14, 0, 0), "UpperArm.R": (0, 0, 4), "Forearm.R": (14, 0, 0)}, {"Hips": (0, 0, 0.022)}),
            (25, {"Spine": (-4, 0, 0), "Chest": (-4, 0, 5), "Head": (6, 0, -4), "Thigh.L": (-24, 0, 0), "Shin.L": (-24, 0, 0), "Thigh.R": (28, 0, 0), "Shin.R": (-16, 0, 0), "Foot.R": (-8, 0, 0), "UpperArm.L": (24, 0, -4), "Forearm.L": (24, 0, 0), "UpperArm.R": (-22, 0, 4), "Forearm.R": (18, 0, 0)}, {"Hips": (0, 0, -0.022)}),
            (37, {"Spine": (-2, 0, 0), "Chest": (-2, 0, 0), "Head": (3, 0, 0), "Thigh.L": (10, 0, 0), "Shin.L": (-34, 0, 0), "Thigh.R": (2, 0, 0), "Shin.R": (-6, 0, 0), "UpperArm.L": (0, 0, -4), "Forearm.L": (14, 0, 0), "UpperArm.R": (0, 0, 4), "Forearm.R": (14, 0, 0)}, {"Hips": (0, 0, 0.022)}),
            (48, {"Spine": (-4, 0, 0), "Chest": (-4, 0, -5), "Head": (6, 0, 4), "Thigh.L": (28, 0, 0), "Shin.L": (-16, 0, 0), "Foot.L": (-8, 0, 0), "Thigh.R": (-24, 0, 0), "Shin.R": (-24, 0, 0), "UpperArm.L": (-22, 0, -4), "Forearm.L": (18, 0, 0), "UpperArm.R": (24, 0, 4), "Forearm.R": (24, 0, 0)}, {"Hips": (0, 0, -0.022)}),
        ], 48)

    if role == "player":
        add_clip("AimRifle", [
            (1, {"Spine": (-4, 0, 0), "Chest": (-5, 0, -18), "Head": (6, 0, 16), "Thigh.L": (12, 0, -4), "Shin.L": (-14, 0, 0), "Thigh.R": (-10, 0, 6), "Shin.R": (-10, 0, 0), "UpperArm.R": (60, 0, -12), "Forearm.R": (68, 0, -18), "UpperArm.L": (56, 0, 24), "Forearm.L": (38, 0, 16)}, {"Hips": (0, 0, -0.025)}),
            (24, {"Spine": (-4, 0, 0), "Chest": (-4, 0, -18), "Head": (5, 0, 16), "Thigh.L": (12, 0, -4), "Shin.L": (-14, 0, 0), "Thigh.R": (-10, 0, 6), "Shin.R": (-10, 0, 0), "UpperArm.R": (61, 0, -12), "Forearm.R": (69, 0, -18), "UpperArm.L": (57, 0, 24), "Forearm.L": (39, 0, 16)}, {"Hips": (0, 0, -0.018)}),
        ], 24)
        add_clip("HoldFlashlight", [
            (1, {"Chest": (-3, 0, 0), "UpperArm.R": (54, 0, -6), "Forearm.R": (44, 0, 0), "UpperArm.L": (6, 0, -6), "Forearm.L": (12, 0, 0)}, {}),
            (24, {"Chest": (-2, 0, 2), "UpperArm.R": (56, 0, -4), "Forearm.R": (46, 0, 0), "UpperArm.L": (4, 0, -6), "Forearm.L": (12, 0, 0)}, {}),
        ], 24)
        add_clip("Interact", [
            (1, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "UpperArm.R": (28, 0, -4), "Forearm.R": (32, 0, 0)}, {}),
            (12, {"Spine": (-12, 0, 0), "Chest": (-16, 0, -6), "Head": (12, 0, 4), "UpperArm.R": (68, 0, -10), "Forearm.R": (34, 0, 0)}, {"Hips": (0, 0, -0.03)}),
            (24, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "UpperArm.R": (28, 0, -4), "Forearm.R": (32, 0, 0)}, {}),
        ], 24)

    elif role == "survivor":
        add_clip("Sit", [
            (1, {"Thigh.L": (86, 0, -4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, 4), "Shin.R": (-86, 0, 0), "Chest": (4, 0, 0), "Head": (-2, 0, 0), "UpperArm.L": (22, 0, -6), "Forearm.L": (46, 0, 10), "UpperArm.R": (22, 0, 6), "Forearm.R": (46, 0, -10)}, {"Hips": (0, -0.04, -0.35)}),
            (24, {"Thigh.L": (86, 0, -4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, 4), "Shin.R": (-86, 0, 0), "Chest": (2, 0, 0), "Head": (0, 0, 0), "UpperArm.L": (22, 0, -6), "Forearm.L": (48, 0, 10), "UpperArm.R": (22, 0, 6), "Forearm.R": (48, 0, -10)}, {"Hips": (0, -0.04, -0.345)}),
        ], 24)
        add_clip("Eat", [
            (1, {"Thigh.L": (86, 0, -4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, 4), "Shin.R": (-86, 0, 0), "UpperArm.R": (36, 0, -8), "Forearm.R": (64, 0, -10), "UpperArm.L": (30, 0, 8), "Forearm.L": (56, 0, 12)}, {"Hips": (0, -0.04, -0.35)}),
            (15, {"Thigh.L": (86, 0, -4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, 4), "Shin.R": (-86, 0, 0), "UpperArm.R": (62, 0, -16), "Forearm.R": (102, 0, -12), "Head": (-8, 0, 0)}, {"Hips": (0, -0.04, -0.35)}),
            (30, {"Thigh.L": (86, 0, -4), "Shin.L": (-86, 0, 0), "Thigh.R": (86, 0, 4), "Shin.R": (-86, 0, 0), "UpperArm.R": (36, 0, -8), "Forearm.R": (64, 0, -10), "UpperArm.L": (30, 0, 8), "Forearm.L": (56, 0, 12)}, {"Hips": (0, -0.04, -0.35)}),
        ], 30)
        add_clip("Sleep", [
            (1, {"Hips": (88, 0, 0), "Chest": (-4, 0, 0), "Head": (6, 8, 0), "UpperArm.L": (14, 0, -10), "Forearm.L": (28, 0, 8), "UpperArm.R": (14, 0, 10), "Forearm.R": (28, 0, -8)}, {"Hips": (0, -0.25, -0.70)}),
            (30, {"Hips": (88, 0, 0), "Chest": (-2, 0, 0), "Head": (4, 8, 0), "UpperArm.L": (14, 0, -10), "Forearm.L": (30, 0, 8), "UpperArm.R": (14, 0, 10), "Forearm.R": (30, 0, -8)}, {"Hips": (0, -0.25, -0.695)}),
        ], 30)
        add_clip("WarmHands", [
            (1, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "Head": (10, 0, 0), "UpperArm.L": (54, 0, 14), "Forearm.L": (52, 0, 12), "UpperArm.R": (54, 0, -14), "Forearm.R": (52, 0, -12)}, {}),
            (15, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "Head": (10, 0, 0), "UpperArm.L": (58, 0, 16), "Forearm.L": (56, 0, 14), "UpperArm.R": (50, 0, -16), "Forearm.R": (48, 0, -14)}, {}),
            (30, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "Head": (10, 0, 0), "UpperArm.L": (54, 0, 14), "Forearm.L": (52, 0, 12), "UpperArm.R": (54, 0, -14), "Forearm.R": (52, 0, -12)}, {}),
        ], 30)
        add_clip("CookStir", [
            (1, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "UpperArm.R": (50, 0, -6), "Forearm.R": (46, 0, -12), "UpperArm.L": (24, 0, 8), "Forearm.L": (34, 0, 8)}, {}),
            (12, {"Spine": (-6, 0, 0), "Chest": (-8, 0, -6), "UpperArm.R": (56, 0, -14), "Forearm.R": (50, 0, 0), "UpperArm.L": (24, 0, 8), "Forearm.L": (34, 0, 8)}, {}),
            (24, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 4), "UpperArm.R": (48, 0, 6), "Forearm.R": (44, 0, -14), "UpperArm.L": (24, 0, 8), "Forearm.L": (34, 0, 8)}, {}),
            (36, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "UpperArm.R": (50, 0, -6), "Forearm.R": (46, 0, -12), "UpperArm.L": (24, 0, 8), "Forearm.L": (34, 0, 8)}, {}),
        ], 36)
        add_clip("LookNervous", [
            (1, {"Chest": (-4, 0, -4), "Head": (4, 0, -28), "UpperArm.L": (20, 0, 10), "Forearm.L": (64, 0, 12), "UpperArm.R": (20, 0, -10), "Forearm.R": (64, 0, -12)}, {}),
            (18, {"Chest": (-4, 0, 4), "Head": (2, 0, 28), "UpperArm.L": (20, 0, 10), "Forearm.L": (68, 0, 12), "UpperArm.R": (20, 0, -10), "Forearm.R": (68, 0, -12)}, {}),
            (36, {"Chest": (-4, 0, -4), "Head": (4, 0, -28), "UpperArm.L": (20, 0, 10), "Forearm.L": (64, 0, 12), "UpperArm.R": (20, 0, -10), "Forearm.R": (64, 0, -12)}, {}),
        ], 36)

    elif role == "zombie":
        add_clip("IdleLook", [
            (1, {"Spine": (-10, 0, 0), "Chest": (-12, 4, 0), "Head": (14, -6, -18), "UpperArm.L": (32, 0, -6), "Forearm.L": (28, 0, 0), "UpperArm.R": (26, 0, 6), "Forearm.R": (22, 0, 0)}, {"Hips": (0, 0, -0.03)}),
            (24, {"Spine": (-12, 0, 0), "Chest": (-14, -5, 0), "Head": (12, 8, 20), "UpperArm.L": (28, 0, -8), "Forearm.L": (32, 0, 0), "UpperArm.R": (34, 0, 8), "Forearm.R": (28, 0, 0)}, {"Hips": (0, 0, -0.04)}),
            (48, {"Spine": (-10, 0, 0), "Chest": (-12, 4, 0), "Head": (14, -6, -18), "UpperArm.L": (32, 0, -6), "Forearm.L": (28, 0, 0), "UpperArm.R": (26, 0, 6), "Forearm.R": (22, 0, 0)}, {"Hips": (0, 0, -0.03)}),
        ], 48)
        add_clip("Shamble", [
            (1, {"Spine": (-14, 0, 0), "Chest": (-16, 6, 6), "Head": (18, -6, 0), "Thigh.L": (24, 0, 0), "Shin.L": (-24, 0, 0), "Thigh.R": (-16, 0, 0), "Shin.R": (-15, 0, 0), "UpperArm.L": (54, 0, -6), "Forearm.L": (22, 0, 0), "UpperArm.R": (38, 0, 8), "Forearm.R": (20, 0, 0)}, {"Hips": (0, 0, -0.05)}),
            (20, {"Spine": (-14, 0, 0), "Chest": (-16, -6, -6), "Head": (16, 6, 0), "Thigh.L": (-14, 0, 0), "Shin.L": (-18, 0, 0), "Thigh.R": (22, 0, 0), "Shin.R": (-28, 0, 0), "UpperArm.L": (38, 0, -6), "Forearm.L": (20, 0, 0), "UpperArm.R": (54, 0, 8), "Forearm.R": (22, 0, 0)}, {"Hips": (0, 0, -0.02)}),
            (40, {"Spine": (-14, 0, 0), "Chest": (-16, 6, 6), "Head": (18, -6, 0), "Thigh.L": (24, 0, 0), "Shin.L": (-24, 0, 0), "Thigh.R": (-16, 0, 0), "Shin.R": (-15, 0, 0), "UpperArm.L": (54, 0, -6), "Forearm.L": (22, 0, 0), "UpperArm.R": (38, 0, 8), "Forearm.R": (20, 0, 0)}, {"Hips": (0, 0, -0.05)}),
        ], 40)
        add_clip("Investigate", [
            (1, {"Spine": (-16, 0, 0), "Chest": (-18, 0, 0), "Head": (12, 12, -16), "UpperArm.L": (42, 0, -6), "Forearm.L": (26, 0, 0), "UpperArm.R": (42, 0, 6), "Forearm.R": (26, 0, 0)}, {"Hips": (0, 0, -0.04)}),
            (20, {"Spine": (-16, 0, 0), "Chest": (-18, 0, 0), "Head": (10, -14, 16), "UpperArm.L": (48, 0, -6), "Forearm.L": (26, 0, 0), "UpperArm.R": (48, 0, 6), "Forearm.R": (26, 0, 0)}, {"Hips": (0, 0, -0.04)}),
            (40, {"Spine": (-16, 0, 0), "Chest": (-18, 0, 0), "Head": (12, 12, -16), "UpperArm.L": (42, 0, -6), "Forearm.L": (26, 0, 0), "UpperArm.R": (42, 0, 6), "Forearm.R": (26, 0, 0)}, {"Hips": (0, 0, -0.04)}),
        ], 40)
        add_clip("SprintLunge", [
            (1, {"Spine": (-18, 0, 0), "Chest": (-20, 0, 8), "Head": (24, 0, -4), "Thigh.L": (40, 0, 0), "Shin.L": (-32, 0, 0), "Thigh.R": (-28, 0, 0), "Shin.R": (-24, 0, 0), "UpperArm.L": (72, 0, -8), "Forearm.L": (22, 0, 6), "UpperArm.R": (72, 0, 8), "Forearm.R": (22, 0, -6)}, {"Hips": (0, 0, -0.08)}),
            (12, {"Spine": (-18, 0, 0), "Chest": (-20, 0, -8), "Head": (24, 0, 4), "Thigh.L": (-28, 0, 0), "Shin.L": (-24, 0, 0), "Thigh.R": (40, 0, 0), "Shin.R": (-32, 0, 0), "UpperArm.L": (80, 0, -6), "Forearm.L": (20, 0, 6), "UpperArm.R": (80, 0, 6), "Forearm.R": (20, 0, -6)}, {"Hips": (0, 0, -0.04)}),
            (24, {"Spine": (-18, 0, 0), "Chest": (-20, 0, 8), "Head": (24, 0, -4), "Thigh.L": (40, 0, 0), "Shin.L": (-32, 0, 0), "Thigh.R": (-28, 0, 0), "Shin.R": (-24, 0, 0), "UpperArm.L": (72, 0, -8), "Forearm.L": (22, 0, 6), "UpperArm.R": (72, 0, 8), "Forearm.R": (22, 0, -6)}, {"Hips": (0, 0, -0.08)}),
        ], 24)
        add_clip("PoundDoor", [
            (1, {"Spine": (-14, 0, 0), "Chest": (-16, 0, -8), "Head": (18, 0, 4), "UpperArm.L": (88, 0, -6), "Forearm.L": (28, 0, 0), "UpperArm.R": (44, 0, 6), "Forearm.R": (64, 0, 0)}, {"Hips": (0, 0, -0.03)}),
            (10, {"Spine": (-16, 0, 0), "Chest": (-18, 0, 8), "Head": (18, 0, -4), "UpperArm.L": (44, 0, -6), "Forearm.L": (64, 0, 0), "UpperArm.R": (88, 0, 6), "Forearm.R": (28, 0, 0)}, {"Hips": (0, 0, -0.03)}),
            (20, {"Spine": (-14, 0, 0), "Chest": (-16, 0, -8), "Head": (18, 0, 4), "UpperArm.L": (88, 0, -6), "Forearm.L": (28, 0, 0), "UpperArm.R": (44, 0, 6), "Forearm.R": (64, 0, 0)}, {"Hips": (0, 0, -0.03)}),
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
        "char_player", "player", coat_tint=(0.76, 0.86, 0.66),
        pants_tint=(0.44, 0.47, 0.41), accent_tex="olive_knit_2k", accent_tint=None,
        hair_color=(0.14, 0.10, 0.08), role="player", hat_style="beanie", hunch=False, variant_idx=0
    )
    meta_all["weapon_carbine"] = build_weapon_carbine()
    meta_all["tool_flashlight"] = build_tool_flashlight()

    meta_all["char_survivor_01"] = build_stylized_humanoid(
        "char_survivor_01", "surv01", coat_tint=(1.22, 0.60, 0.42),
        pants_tint=(0.36, 0.40, 0.48), accent_tex="cozy_plaid_1k", accent_tint=None,
        hair_color=(0.12, 0.09, 0.08), role="survivor", hat_style="hood", hunch=False, variant_idx=0
    )
    meta_all["char_survivor_02"] = build_stylized_humanoid(
        "char_survivor_02", "surv02", coat_tint=(1.16, 0.92, 0.48),
        pants_tint=(0.42, 0.34, 0.27), accent_tex="cozy_plaid_1k", accent_tint=(0.86, 0.44, 0.36),
        hair_color=(0.24, 0.14, 0.09), role="survivor", hat_style="earflap", hunch=False, variant_idx=1
    )
    meta_all["char_survivor_03"] = build_stylized_humanoid(
        "char_survivor_03", "surv03", coat_tint=(0.54, 0.84, 0.92),
        pants_tint=(0.38, 0.40, 0.44), accent_tex="olive_knit_2k", accent_tint=(1.20, 0.94, 0.64),
        hair_color=(0.36, 0.21, 0.12), role="survivor", hat_style="beanie", hunch=False, variant_idx=2
    )

    meta_all["char_zombie_01"] = build_stylized_humanoid(
        "char_zombie_01", "zombie", coat_tint=(0.46, 0.52, 0.58),
        pants_tint=(0.30, 0.34, 0.38), accent_tex="steel_dark_1k", accent_tint=(0.55, 0.62, 0.68),
        hair_color=(0.16, 0.20, 0.24), role="zombie", hat_style="none", hunch=True, variant_idx=0
    )
    meta_all["char_zombie_02"] = build_stylized_humanoid(
        "char_zombie_02", "zombie", coat_tint=(0.66, 0.54, 0.46),
        pants_tint=(0.35, 0.34, 0.32), accent_tex="cozy_plaid_1k", accent_tint=(0.55, 0.55, 0.58),
        hair_color=(0.18, 0.21, 0.24), role="zombie", hat_style="hood", hunch=True, variant_idx=1
    )
    meta_all["char_zombie_03"] = build_stylized_humanoid(
        "char_zombie_03", "zombie", coat_tint=(0.42, 0.60, 0.52),
        pants_tint=(0.28, 0.32, 0.36), accent_tex="olive_knit_2k", accent_tint=(0.52, 0.58, 0.64),
        hair_color=(0.14, 0.18, 0.21), role="zombie", hat_style="none", hunch=True, variant_idx=2
    )

    with open(os.path.join(OUT_DIR, "_meta.json"), "w") as f:
        json.dump(meta_all, f, indent=2)


if __name__ == "__main__":
    main()
