#!/usr/bin/env python3
"""
Builds all 9 proportionally balanced, sleek, rigged & animated character and weapon/tool assets
in /assets/models/characters/:
  - char_player.glb (Idle, Walk, AimRifle, HoldFlashlight, Interact; RightHandSocket bone; 6 2D Roblox expressions)
  - weapon_carbine.glb
  - tool_flashlight.glb
  - char_survivor_01/02/03.glb (Idle, Walk, Sit, Eat, Sleep, WarmHands, CookStir, LookNervous; 6 2D Roblox expressions)
  - char_zombie_01/02/03.glb (IdleLook, Shamble, Investigate, SprintLunge, PoundDoor; 4 2D glowing-eye expressions)

Features:
  - Balanced ~1.74m heroic survivalist proportions (broad shoulders ~0.49m, trim waist, sculpted pelvis/thighs/calves, natural vertical arm hang)
  - Sculpted stylized head (~0.184m W x 0.212m H, tapered jaw & domed cranium) with crisp 2D expression overlays (Face_<Expr>)
  - Full sculpted matte hair (covering forehead, temples, back of skull & nape — zero bald spots) & smooth tailored winter headgear
  - Deterministic bone rolls & clean NLA animation clips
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

# Balanced athletic survivalist rig (Blender Z-up, +Y forward, +X right, height ~1.73m, minZ=0)
# align_axis defines deterministic local +Z for eb.align_roll()!
BONE_DEFS = [
    # (name, parent, head, tail, align_axis)
    ("Root", None, (0, 0, 0.0), (0, 0, 0.22), (0, -1, 0)),
    ("Hips", "Root", (0, 0, 0.86), (0, 0, 0.98), (0, -1, 0)),
    ("Spine", "Hips", (0, 0, 0.98), (0, 0, 1.15), (0, -1, 0)),
    ("Chest", "Spine", (0, 0, 1.15), (0, 0, 1.38), (0, -1, 0)),
    ("Neck", "Chest", (0, 0, 1.38), (0, 0.008, 1.46), (0, -1, 0)),
    ("Head", "Neck", (0, 0.008, 1.46), (0, 0.008, 1.665), (0, -1, 0)),

    ("Shoulder.L", "Chest", (-0.055, 0, 1.32), (-0.198, 0, 1.31), (0, 0, 1)),
    ("UpperArm.L", "Shoulder.L", (-0.198, 0, 1.31), (-0.212, 0.0, 1.07), (0, 1, 0)),
    ("Forearm.L", "UpperArm.L", (-0.212, 0.0, 1.07), (-0.210, 0.018, 0.83), (0, 1, 0)),
    ("Hand.L", "Forearm.L", (-0.210, 0.018, 0.83), (-0.210, 0.026, 0.72), (0, 1, 0)),

    ("Shoulder.R", "Chest", (0.055, 0, 1.32), (0.198, 0, 1.31), (0, 0, 1)),
    ("UpperArm.R", "Shoulder.R", (0.198, 0, 1.31), (0.212, 0.0, 1.07), (0, 1, 0)),
    ("Forearm.R", "UpperArm.R", (0.212, 0.0, 1.07), (0.210, 0.018, 0.83), (0, 1, 0)),
    ("Hand.R", "Forearm.R", (0.210, 0.018, 0.83), (0.210, 0.026, 0.72), (0, 1, 0)),
    ("RightHandSocket", "Hand.R", (0.210, 0.048, 0.765), (0.210, 0.180, 0.765), (0, 0, 1)),

    ("Thigh.L", "Hips", (-0.095, 0, 0.86), (-0.092, 0, 0.48), (0, 1, 0)),
    ("Shin.L", "Thigh.L", (-0.092, 0, 0.48), (-0.092, -0.010, 0.12), (0, 1, 0)),
    ("Foot.L", "Shin.L", (-0.092, -0.010, 0.12), (-0.092, 0.15, 0.03), (0, 0, 1)),

    ("Thigh.R", "Hips", (0.095, 0, 0.86), (0.092, 0, 0.48), (0, 1, 0)),
    ("Shin.R", "Thigh.R", (0.092, 0, 0.48), (0.092, -0.010, 0.12), (0, 1, 0)),
    ("Foot.R", "Shin.R", (0.092, -0.010, 0.12), (0.092, 0.15, 0.03), (0, 0, 1)),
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
                t.y += 0.032
            elif bname == "Chest":
                h.y += 0.032
                t.y += 0.080
                t.z -= 0.025
            elif bname in ("Neck", "Head"):
                h.y += 0.080
                h.z -= 0.025
                t.y += 0.108
                t.z -= 0.038
            elif any(k in bname for k in ("Shoulder", "UpperArm", "Forearm", "Hand", "Socket")):
                h.y += 0.066
                t.y += 0.088
                h.z -= 0.018
                t.z -= 0.018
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
    At or below bands[0][0] -> 100% bands[0][1]; smoothstep blended between bands.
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


def assign_pelvis_weights(obj, z_hip_split: float = 0.87):
    """Weights pelvis/groin mesh smoothly to Thigh.L/R at lower sides and Hips at center/upper."""
    vg_hips = obj.vertex_groups.get("Hips") or obj.vertex_groups.new(name="Hips")
    vg_l = obj.vertex_groups.get("Thigh.L") or obj.vertex_groups.new(name="Thigh.L")
    vg_r = obj.vertex_groups.get("Thigh.R") or obj.vertex_groups.new(name="Thigh.R")
    for v in obj.data.vertices:
        wp = obj.matrix_world @ v.co
        if wp.z >= z_hip_split:
            vg_hips.add([v.index], 1.0, 'REPLACE')
        else:
            t_leg = max(0.0, min(1.0, (z_hip_split - wp.z) / 0.11))
            t_side = max(0.0, min(1.0, (abs(wp.x) - 0.025) / 0.055))
            w_leg = 0.72 * t_leg * t_side
            w_hips = 1.0 - w_leg
            if w_hips > 0.001:
                vg_hips.add([v.index], w_hips, 'REPLACE')
            if w_leg > 0.001:
                if wp.x < 0:
                    vg_l.add([v.index], w_leg, 'REPLACE')
                else:
                    vg_r.add([v.index], w_leg, 'REPLACE')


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


def create_sculpted_limb_tube(name: str, sections: list[tuple[float, float, float, float, float]], mat, segs: int = 20):
    """Creates a smooth continuous elliptical tube [(cx, cy, z, rx, ry), ...] with clean joint loops."""
    return bc.create_loft_profiles(
        name,
        [(cx, cy, z, rx, ry, 2.05) for (cx, cy, z, rx, ry) in sections],
        segs=segs,
        cap_bottom=True,
        cap_top=True,
        mat=mat,
        uv_scale=1.8,
    )


def build_hair_and_headgear(model_id: str, role: str, hat_style: str, variant_idx: int, head_center: Vector, mat_coat, mat_beanie, mat_hair, mat_fur):
    """
    Builds natively proportioned sculpted hair (full back/sides/nape coverage — zero bald patches)
    and smooth winter headgear fitted cleanly to the sculpted head (w=0.184m, d=0.196m, h=0.212m).
    """
    hair_parts = []
    hc = head_center

    if hat_style == "beanie":
        # Smooth tailored knit beanie sitting low enough on the crown & back of skull
        beanie = bc.create_loft_profiles(
            f"{model_id}_Beanie",
            [
                (0, hc.y - 0.012, hc.z + 0.032, 0.097, 0.102, 2.15),
                (0, hc.y - 0.015, hc.z + 0.068, 0.097, 0.102, 2.15),
                (0, hc.y - 0.019, hc.z + 0.104, 0.084, 0.088, 2.10),
                (0, hc.y - 0.023, hc.z + 0.128, 0.052, 0.055, 2.0),
                (0, hc.y - 0.026, hc.z + 0.138, 0.016, 0.016, 2.0),
            ],
            segs=36, mat=mat_beanie, uv_scale=3.8,
        )
        cuff = bc.create_torus_ring(
            f"{model_id}_BeanieCuff", 0.095, 0.015,
            loc=(0, hc.y - 0.010, hc.z + 0.044),
            rot=(math.radians(-10), 0, 0), segs=36, ring_segs=18, mat=mat_beanie
        )
        bc.uv_box_project(cuff, scale=3.8)
        hair_parts.extend([beanie, cuff])

        if role == "player":
            # Full cropped back-and-sides hair shell covering occipital back & nape cleanly (zero bald back-of-head!)
            back_hair = bc.create_loft_profiles(
                f"{model_id}_BackHairShell",
                [
                    (0, hc.y - 0.042, hc.z - 0.078, 0.056, 0.048, 2.0),
                    (0, hc.y - 0.032, hc.z - 0.042, 0.082, 0.072, 2.1),
                    (0, hc.y - 0.018, hc.z - 0.002, 0.094, 0.086, 2.15),
                    (0, hc.y - 0.012, hc.z + 0.046, 0.094, 0.094, 2.15),
                    (0, hc.y - 0.012, hc.z + 0.078, 0.078, 0.080, 2.0),
                ],
                segs=28, mat=mat_hair, uv_scale=2.0,
            )
            hair_parts.append(back_hair)
            # Clean tapered sideburns hugging temples cleanly
            for sx in (-1, 1):
                hair_parts.append(bc.create_hair_strand(f"{model_id}_Sideburn_{sx}", [
                    (sx * 0.086, hc.y + 0.028, hc.z + 0.048, 0.018, 0.007),
                    (sx * 0.089, hc.y + 0.020, hc.z + 0.006, 0.015, 0.006),
                    (sx * 0.084, hc.y + 0.014, hc.z - 0.034, 0.003, 0.003),
                ], segs=10, mat=mat_hair))
            # Sleek sweeping bangs tucked cleanly beneath the beanie cuff
            bangs_spec = [
                [(-0.056, hc.y + 0.068, hc.z + 0.044, 0.022, 0.005), (-0.070, hc.y + 0.068, hc.z + 0.028, 0.015, 0.004), (-0.080, hc.y + 0.058, hc.z + 0.014, 0.002, 0.002)],
                [(-0.026, hc.y + 0.084, hc.z + 0.046, 0.026, 0.005), (0.002, hc.y + 0.089, hc.z + 0.032, 0.018, 0.004), (0.028, hc.y + 0.083, hc.z + 0.018, 0.002, 0.002)],
                [(0.036, hc.y + 0.080, hc.z + 0.045, 0.022, 0.005), (0.060, hc.y + 0.074, hc.z + 0.028, 0.015, 0.004), (0.076, hc.y + 0.062, hc.z + 0.014, 0.002, 0.002)],
            ]
            for idx, sp in enumerate(bangs_spec):
                hair_parts.append(bc.create_hair_strand(f"{model_id}_Bang_{idx}", sp, segs=10, mat=mat_hair))

        elif variant_idx == 2:
            # Survivor 03: cozy pom-pom beanie + full flowing shoulder-length layered hair
            pom = bc.create_uv_sphere(f"{model_id}_Pom", 0.026, loc=(0, hc.y - 0.028, hc.z + 0.146), segs=18, rings=12, mat=mat_beanie)
            hair_parts.append(pom)
            back_shell = bc.create_loft_profiles(
                f"{model_id}_BackHairShell",
                [
                    (0, hc.y - 0.046, hc.z - 0.088, 0.078, 0.058, 2.05),
                    (0, hc.y - 0.038, hc.z - 0.042, 0.094, 0.076, 2.1),
                    (0, hc.y - 0.022, hc.z + 0.006, 0.098, 0.088, 2.15),
                    (0, hc.y - 0.014, hc.z + 0.048, 0.095, 0.094, 2.15),
                ],
                segs=28, mat=mat_hair, uv_scale=2.0,
            )
            hair_parts.append(back_shell)
            for idx, sp in enumerate([
                [(-0.050, hc.y + 0.078, hc.z + 0.058, 0.024, 0.007), (-0.066, hc.y + 0.078, hc.z + 0.036, 0.018, 0.006), (-0.078, hc.y + 0.068, hc.z + 0.014, 0.002, 0.002)],
                [(-0.010, hc.y + 0.092, hc.z + 0.060, 0.028, 0.007), (0.010, hc.y + 0.094, hc.z + 0.040, 0.020, 0.006), (0.034, hc.y + 0.086, hc.z + 0.022, 0.002, 0.002)],
                [(0.042, hc.y + 0.082, hc.z + 0.059, 0.024, 0.007), (0.064, hc.y + 0.078, hc.z + 0.036, 0.018, 0.006), (0.078, hc.y + 0.066, hc.z + 0.014, 0.002, 0.002)],
            ]):
                hair_parts.append(bc.create_hair_strand(f"{model_id}_Bang_{idx}", sp, segs=10, mat=mat_hair))
            for sx in (-1, 1):
                hair_parts.append(bc.create_hair_strand(f"{model_id}_SideLock_{sx}", [
                    (sx * 0.086, hc.y + 0.024, hc.z + 0.044, 0.023, 0.010),
                    (sx * 0.094, hc.y + 0.026, hc.z - 0.024, 0.021, 0.009),
                    (sx * 0.091, hc.y + 0.032, hc.z - 0.090, 0.016, 0.008),
                    (sx * 0.085, hc.y + 0.036, hc.z - 0.128, 0.003, 0.003),
                ], segs=10, mat=mat_hair))
            for bx in (-0.066, -0.034, 0.0, 0.034, 0.066):
                hair_parts.append(bc.create_hair_strand(f"{model_id}_BackLock_{bx:.3f}", [
                    (bx, hc.y - 0.082, hc.z + 0.032, 0.028, 0.012),
                    (bx * 1.05, hc.y - 0.094, hc.z - 0.038, 0.025, 0.011),
                    (bx * 1.10, hc.y - 0.090, hc.z - 0.105, 0.019, 0.009),
                    (bx * 1.06, hc.y - 0.084, hc.z - 0.142, 0.004, 0.004),
                ], segs=10, mat=mat_hair))

    elif hat_style == "hood":
        # Open winter parka hood resting snugly around collar/back of head + matte layered swept hair
        hood = bc.create_loft_profiles(
            f"{model_id}_HoodBack",
            [
                (0, hc.y - 0.060, hc.z - 0.110, 0.118, 0.082, 2.2),
                (0, hc.y - 0.056, hc.z - 0.045, 0.112, 0.084, 2.15),
                (0, hc.y - 0.048, hc.z + 0.025, 0.110, 0.086, 2.1),
                (0, hc.y - 0.042, hc.z + 0.085, 0.096, 0.074, 2.05),
                (0, hc.y - 0.038, hc.z + 0.116, 0.058, 0.044, 2.0),
            ],
            segs=28, mat=mat_coat, uv_scale=1.8,
        )
        fur_rim = bc.create_torus_ring(
            f"{model_id}_HoodFur", 0.106, 0.019,
            loc=(0, hc.y - 0.002, hc.z + 0.005),
            rot=(math.radians(82), 0, 0), segs=32, ring_segs=14, mat=mat_fur
        )
        hair_crown = bc.create_loft_profiles(
            f"{model_id}_HairCrown",
            [
                (0, hc.y - 0.028, hc.z - 0.055, 0.084, 0.072, 2.1),
                (0, hc.y - 0.016, hc.z + 0.008, 0.095, 0.092, 2.15),
                (0, hc.y - 0.008, hc.z + 0.058, 0.094, 0.097, 2.15),
                (0, hc.y - 0.008, hc.z + 0.092, 0.074, 0.078, 2.05),
                (0, hc.y - 0.010, hc.z + 0.112, 0.026, 0.030, 2.0),
            ],
            segs=28, mat=mat_hair, uv_scale=2.0,
        )
        hair_parts.extend([hood, fur_rim, hair_crown])
        for idx, sp in enumerate([
            [(-0.052, hc.y + 0.072, hc.z + 0.084, 0.032, 0.013), (-0.008, hc.y + 0.094, hc.z + 0.068, 0.030, 0.012), (0.042, hc.y + 0.092, hc.z + 0.050, 0.022, 0.009), (0.074, hc.y + 0.078, hc.z + 0.034, 0.003, 0.003)],
            [(-0.042, hc.y + 0.078, hc.z + 0.080, 0.028, 0.012), (-0.066, hc.y + 0.080, hc.z + 0.054, 0.022, 0.009), (-0.082, hc.y + 0.070, hc.z + 0.026, 0.003, 0.003)],
            [(0.024, hc.y + 0.086, hc.z + 0.080, 0.028, 0.012), (0.058, hc.y + 0.084, hc.z + 0.056, 0.022, 0.009), (0.080, hc.y + 0.070, hc.z + 0.028, 0.003, 0.003)],
            [(-0.088, hc.y + 0.026, hc.z + 0.052, 0.024, 0.011), (-0.094, hc.y + 0.030, hc.z - 0.006, 0.020, 0.009), (-0.088, hc.y + 0.035, hc.z - 0.056, 0.004, 0.004)],
            [(0.088, hc.y + 0.026, hc.z + 0.052, 0.024, 0.011), (0.094, hc.y + 0.030, hc.z - 0.006, 0.020, 0.009), (0.088, hc.y + 0.035, hc.z - 0.056, 0.004, 0.004)],
        ]):
            hair_parts.append(bc.create_hair_strand(f"{model_id}_HairLock_{idx}", sp, segs=10, mat=mat_hair))

    elif hat_style == "earflap":
        crown = bc.create_loft_profiles(
            f"{model_id}_TrapperCrown",
            [
                (0, hc.y - 0.010, hc.z + 0.030, 0.100, 0.104, 2.2),
                (0, hc.y - 0.012, hc.z + 0.075, 0.098, 0.102, 2.15),
                (0, hc.y - 0.015, hc.z + 0.112, 0.080, 0.084, 2.1),
                (0, hc.y - 0.018, hc.z + 0.132, 0.040, 0.044, 2.0),
            ],
            segs=32, mat=mat_coat, uv_scale=1.8,
        )
        # Curved plush front fur brow band hugging forehead
        fur_brim = bc.create_loft_profiles(
            f"{model_id}_TrapperBrim",
            [
                (0, hc.y + 0.036, hc.z + 0.044, 0.096, 0.072, 2.2),
                (0, hc.y + 0.038, hc.z + 0.068, 0.098, 0.074, 2.2),
                (0, hc.y + 0.036, hc.z + 0.092, 0.092, 0.070, 2.15),
            ],
            segs=28, mat=mat_fur, uv_scale=2.2,
        )
        back_nape = bc.create_loft_profiles(
            f"{model_id}_NapeHair",
            [
                (0, hc.y - 0.040, hc.z - 0.076, 0.058, 0.048, 2.0),
                (0, hc.y - 0.028, hc.z - 0.028, 0.086, 0.074, 2.1),
                (0, hc.y - 0.016, hc.z + 0.036, 0.093, 0.090, 2.15),
            ],
            segs=26, mat=mat_hair, uv_scale=2.0,
        )
        hair_parts.extend([crown, fur_brim, back_nape])
        for sx in (-1, 1):
            flap = bc.create_loft_profiles(
                f"{model_id}_EarFlap_{sx}",
                [
                    (sx * 0.094, hc.y - 0.008, hc.z - 0.068, 0.014, 0.036, 2.2),
                    (sx * 0.098, hc.y - 0.006, hc.z - 0.016, 0.016, 0.044, 2.2),
                    (sx * 0.096, hc.y - 0.006, hc.z + 0.038, 0.016, 0.044, 2.2),
                ],
                segs=18, mat=mat_fur, uv_scale=2.2,
            )
            hair_parts.append(flap)
        for idx, sp in enumerate([
            [(-0.052, hc.y + 0.080, hc.z + 0.058, 0.024, 0.010), (-0.064, hc.y + 0.084, hc.z + 0.036, 0.017, 0.008), (-0.072, hc.y + 0.078, hc.z + 0.016, 0.003, 0.003)],
            [(-0.012, hc.y + 0.094, hc.z + 0.060, 0.028, 0.010), (0.006, hc.y + 0.098, hc.z + 0.040, 0.019, 0.008), (0.024, hc.y + 0.094, hc.z + 0.022, 0.003, 0.003)],
            [(0.040, hc.y + 0.088, hc.z + 0.058, 0.024, 0.010), (0.058, hc.y + 0.086, hc.z + 0.036, 0.017, 0.008), (0.070, hc.y + 0.078, hc.z + 0.018, 0.003, 0.003)],
        ]):
            hair_parts.append(bc.create_hair_strand(f"{model_id}_TrapperBang_{idx}", sp, segs=10, mat=mat_hair))

    else:
        # Full tousled matte zombie hair mass covering entire cranium + nape cleanly
        scalp = bc.create_loft_profiles(
            f"{model_id}_Scalp",
            [
                (0, hc.y - 0.042, hc.z - 0.076, 0.060, 0.048, 2.0),
                (0, hc.y - 0.030, hc.z - 0.030, 0.088, 0.078, 2.1),
                (0, hc.y - 0.018, hc.z + 0.018, 0.095, 0.092, 2.15),
                (0, hc.y - 0.010, hc.z + 0.062, 0.093, 0.096, 2.15),
                (0, hc.y - 0.010, hc.z + 0.096, 0.072, 0.076, 2.05),
                (0, hc.y - 0.012, hc.z + 0.114, 0.024, 0.028, 2.0),
            ],
            segs=28, mat=mat_hair, uv_scale=2.0,
        )
        hair_parts.append(scalp)
        for idx, sp in enumerate([
            [(-0.052, hc.y + 0.072, hc.z + 0.076, 0.023, 0.008), (-0.065, hc.y + 0.080, hc.z + 0.050, 0.017, 0.006), (-0.072, hc.y + 0.074, hc.z + 0.026, 0.002, 0.002)],
            [(-0.010, hc.y + 0.088, hc.z + 0.080, 0.027, 0.008), (-0.002, hc.y + 0.095, hc.z + 0.054, 0.019, 0.006), (0.008, hc.y + 0.090, hc.z + 0.032, 0.002, 0.002)],
            [(0.036, hc.y + 0.080, hc.z + 0.076, 0.023, 0.008), (0.056, hc.y + 0.082, hc.z + 0.052, 0.017, 0.006), (0.068, hc.y + 0.074, hc.z + 0.028, 0.002, 0.002)],
            [(-0.084, hc.y + 0.018, hc.z + 0.054, 0.018, 0.007), (-0.089, hc.y + 0.018, hc.z + 0.012, 0.015, 0.006), (-0.083, hc.y + 0.020, hc.z - 0.026, 0.002, 0.002)],
            [(0.084, hc.y + 0.018, hc.z + 0.054, 0.018, 0.007), (0.089, hc.y + 0.018, hc.z + 0.012, 0.015, 0.006), (0.083, hc.y + 0.020, hc.z - 0.026, 0.002, 0.002)],
        ]):
            hair_parts.append(bc.create_hair_strand(f"{model_id}_ZombieStrand_{idx}", sp, segs=10, mat=mat_hair))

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
    mat_coat = bc.make_pbr_material("MAT_PRIMARY", "tactical_gear_1k", tint=coat_tint, metallic=0.0, normal_strength=0.22, tex_size=512)
    mat_accent = bc.make_pbr_material("MAT_ACCENT", accent_tex, tint=accent_tint, metallic=0.0, normal_strength=0.22, tex_size=512)
    # Smooth clean knit for beanies using light snow_clean_1k base (clean matte yarn hue without coarse dark blocks)
    beanie_tint = (0.36, 0.44, 0.28) if role == "player" else (0.86, 0.62, 0.22)
    mat_beanie = bc.make_pbr_material("MAT_BEANIE", "snow_clean_1k", tint=beanie_tint, metallic=0.0, normal_strength=0.14, tex_size=512)
    mat_pants = bc.make_pbr_material("MAT_PANTS", "tactical_gear_1k", tint=pants_tint, metallic=0.0, normal_strength=0.20, tex_size=512)
    mat_boot = bc.make_pbr_material("MAT_BOOTS", "tactical_gear_1k", tint=(0.28, 0.20, 0.16), metallic=0.06, normal_strength=0.30, tex_size=512)
    mat_gear = bc.make_pbr_material("MAT_GEAR", "tactical_gear_1k", tint=(0.56, 0.62, 0.44), metallic=0.08, normal_strength=0.32, tex_size=512)
    mat_hair = bc.make_hair_material("MAT_HAIR", color=hair_color, roughness=0.72)
    mat_fur = bc.make_pbr_material(
        "MAT_FUR", "snow_clean_1k",
        tint=((0.82, 0.78, 0.72) if role != "zombie" else (0.50, 0.54, 0.58)),
        metallic=0.0, normal_strength=0.20, tex_size=512
    )

    arm_obj = create_armature(model_id, hunch=hunch)
    parts = []
    hy = 0.080 if hunch else 0.0
    hz = -0.032 if hunch else 0.0

    # --- PROPORTIONAL SCULPTED STYLIZED HEAD (chin ~1.445 -> crown ~1.66, w=0.184m, h=0.214m) ---
    head_center = Vector((0.0, 0.012 + hy * 1.15, 1.552 + hz))
    head = bc.create_rounded_head(f"{model_id}_Head", tuple(head_center), radius=0.092, height=0.214, scale=(1.0, 1.0, 1.0), mat=mat_skin)
    tag_part_weights(head, "Head")
    parts.append(head)

    # --- 2D ROBLOX/COMIC FACIAL EXPRESSION OVERLAY MESHES ---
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
            z_offset=-0.010,
            half_angle_deg=44.0,
            half_height=0.064,
            offset_normal=0.0018,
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

    # --- FULL SCULPTED HAIR & HEADGEAR ---
    for hp in build_hair_and_headgear(model_id, role, hat_style, variant_idx, head_center, mat_coat, mat_beanie, mat_hair, mat_fur):
        tag_part_weights(hp, "Head")
        parts.append(hp)

    # --- STURDY PROPORTIONAL NECK & SNUG COLLAR / SCARF ---
    neck = create_sculpted_limb_tube(
        f"{model_id}_Neck",
        [(0, hy * 0.85, 1.36 + hz, 0.054, 0.052), (0, hy * 1.06, 1.472 + hz, 0.048, 0.046)],
        mat_skin, segs=20
    )
    tag_part_weights(neck, "Neck", "Head", 1.42 + hz, 0.04)
    parts.append(neck)

    if role != "zombie" or variant_idx == 1:
        scarf = bc.create_torus_ring(
            f"{model_id}_ScarfCollar", 0.090, 0.026,
            loc=(0, hy * 0.88, 1.402 + hz),
            rot=(math.radians(8), 0, 0), segs=28, ring_segs=12, mat=mat_accent
        )
        tag_part_weights(scarf, "Chest", "Neck", 1.41 + hz, 0.04)
        parts.append(scarf)
        if role == "survivor":
            tail = bc.create_box(f"{model_id}_ScarfTail", (0.068, 0.024, 0.19), (0.060, 0.114 + hy * 0.7, 1.25 + hz), bevel=0.010, mat=mat_accent)
            tail.rotation_euler = (math.radians(-6), math.radians(6), 0)
            tag_part_weights(tail, "Chest")
            parts.append(tail)
    else:
        for sx in (-1, 1):
            lapel = bc.create_box(f"{model_id}_TornLapel_{sx}", (0.066, 0.032, 0.084), (sx * 0.068, 0.098 + hy * 0.8, 1.34 + hz), bevel=0.008, mat=mat_coat)
            lapel.rotation_euler = (math.radians(14), math.radians(sx * 24), 0)
            tag_part_weights(lapel, "Chest")
            parts.append(lapel)

    # --- PELVIS / HIP SADDLE (bridges thighs seamlessly into torso, zero floating box gap!) ---
    pelvis = bc.create_loft_profiles(
        f"{model_id}_PelvisBase",
        [
            (0, hy * 0.04, 0.755, 0.095, 0.068, 2.2),
            (0, hy * 0.08, 0.805, 0.158, 0.098, 2.5),
            (0, hy * 0.14, 0.865, 0.168, 0.104, 2.6),
            (0, hy * 0.20, 0.915, 0.156, 0.098, 2.6),
        ],
        segs=26, mat=mat_pants, uv_scale=1.6,
    )
    assign_pelvis_weights(pelvis, z_hip_split=0.87)
    parts.append(pelvis)

    # --- BROAD ATHLETIC TAILORED TORSO / COAT (z=0.77..1.39m) ---
    w_scale = 0.95 if role == "zombie" else 1.0
    z_hem = 0.75 if role == "survivor" else 0.80
    torso_sections = [
        (0, hy * 0.10, z_hem, 0.172 * w_scale, 0.108 * w_scale, 2.6),
        (0, hy * 0.20, 0.88, 0.162 * w_scale, 0.102 * w_scale, 2.6),
        (0, hy * 0.40, 0.99, 0.148 * w_scale, 0.095 * w_scale, 2.5),  # trim athletic waist
        (0, hy * 0.62, 1.15 + hz * 0.4, 0.174 * w_scale, 0.109 * w_scale, 2.6),
        (0, hy * 0.84, 1.28 + hz * 0.8, 0.192 * w_scale, 0.115 * w_scale, 2.65),  # broad shoulders/chest
        (0, hy * 0.92, 1.35 + hz, 0.168 * w_scale, 0.098 * w_scale, 2.45),
        (0, hy * 0.95, 1.39 + hz, 0.068, 0.064, 2.0),
    ]
    torso = bc.create_loft_profiles(f"{model_id}_TorsoCoat", torso_sections, segs=28, mat=mat_coat, uv_scale=1.6)
    assign_z_chain_weights(torso, [
        (0.86, "Hips"),
        (0.99, "Spine"),
        (1.16 + hz * 0.5, "Chest"),
        (1.39 + hz, "Chest"),
    ])
    parts.append(torso)

    placket = bc.create_box(f"{model_id}_ZipPlacket", (0.034, 0.018, 0.46), (0, 0.108 * w_scale + hy * 0.52, 1.10 + hz * 0.5), bevel=0.005, mat=mat_accent)
    assign_z_chain_weights(placket, [(0.88, "Hips"), (1.04, "Spine"), (1.24, "Chest")])
    parts.append(placket)

    if role == "survivor":
        for sx in (-1, 1):
            pkt = bc.create_box(f"{model_id}_CoatPocket_{sx}", (0.074, 0.020, 0.076), (sx * 0.106, 0.108 + hy * 0.18, 0.875), bevel=0.006, mat=mat_accent)
            tag_part_weights(pkt, "Hips")
            parts.append(pkt)
        if variant_idx == 1:
            belt = bc.create_loft_profiles("Surv02_WorkBelt", [
                (0, 0, 0.875, 0.166, 0.107, 2.6),
                (0, 0, 0.915, 0.166, 0.107, 2.6),
            ], segs=24, mat=mat_boot)
            tag_part_weights(belt, "Hips")
            parts.append(belt)
            pouch = bc.create_box("Surv02_ToolPouch", (0.046, 0.090, 0.108), (0.178, 0.01, 0.865), bevel=0.010, mat=mat_boot)
            tag_part_weights(pouch, "Hips")
            parts.append(pouch)
        elif variant_idx == 2:
            strap = bc.create_box("Surv03_SatchelStrap", (0.036, 0.23, 0.38), (-0.04, 0.0, 1.13), bevel=0.006, mat=mat_boot)
            strap.rotation_euler = (0, math.radians(30), 0)
            tag_part_weights(strap, "Chest")
            parts.append(strap)
            bag = bc.create_box("Surv03_SatchelBag", (0.054, 0.145, 0.145), (-0.184, 0.0, 0.84), bevel=0.014, mat=mat_boot)
            tag_part_weights(bag, "Hips")
            parts.append(bag)

    if role == "player":
        carrier = bc.create_loft_profiles("Player_PlateCarrier", [
            (0, 0, 1.07, 0.174, 0.118, 2.8),
            (0, 0, 1.29, 0.188, 0.124, 2.8),
        ], segs=24, mat=mat_gear, uv_scale=2.0)
        tag_part_weights(carrier, "Chest")
        parts.append(carrier)
        for sx in (-0.108, 0.108):
            strap = bc.create_box(f"Player_Strap_{sx:.2f}", (0.050, 0.21, 0.028), (sx, 0.0, 1.365), bevel=0.008, mat=mat_gear)
            buckle = bc.create_box(f"Player_Buckle_{sx:.2f}", (0.054, 0.024, 0.032), (sx, 0.120, 1.29), bevel=0.005, mat=mat_boot)
            for p in (strap, buckle):
                tag_part_weights(p, "Chest")
                parts.append(p)
        for px in (-0.082, 0.0, 0.082):
            pouch = bc.create_box(f"Player_MollePouch_{px:.2f}", (0.062, 0.038, 0.090), (px, 0.128, 1.13), bevel=0.008, mat=mat_gear, uv_scale=3.0)
            flap = bc.create_box(f"Player_MolleFlap_{px:.2f}", (0.064, 0.040, 0.028), (px, 0.130, 1.165), bevel=0.005, mat=mat_accent, uv_scale=3.0)
            for p in (pouch, flap):
                tag_part_weights(p, "Chest")
                parts.append(p)
        radio = bc.create_box("Player_ChestRadio", (0.038, 0.032, 0.078), (-0.118, 0.124, 1.29), bevel=0.005, mat=mat_boot)
        ant = bc.create_cylinder("Player_RadioAnt", 0.005, 0.072, (-0.125, 0.124, 1.36), segs=8, bevel=0.002, mat=mat_boot)
        belt = bc.create_loft_profiles("Player_Belt", [
            (0, 0, 0.87, 0.168, 0.109, 2.7),
            (0, 0, 0.915, 0.168, 0.109, 2.7),
        ], segs=24, mat=mat_boot)
        hip_pouch = bc.create_box("Player_HipPouch", (0.048, 0.10, 0.10), (-0.184, 0.0, 0.88), bevel=0.010, mat=mat_gear)
        canteen = bc.create_cylinder("Player_Canteen", 0.040, 0.110, (0.184, -0.015, 0.87), segs=14, bevel=0.010, mat=mat_gear)
        for p in (radio, ant):
            tag_part_weights(p, "Chest")
            parts.append(p)
        for p in (belt, hip_pouch, canteen):
            tag_part_weights(p, "Hips")
            parts.append(p)

    # --- NATURAL VERTICAL ARMS & TAILORED GLOVED HANDS ---
    for sx, side in [(-1, "L"), (1, "R")]:
        ay = hy * 0.74
        sh_x = sx * 0.198
        el_x = sx * 0.212
        wr_x = sx * 0.210
        arm_tube = create_sculpted_limb_tube(
            f"{model_id}_ArmSleeve.{side}",
            [
                (sh_x * 0.78, ay, 1.340 + hz, 0.056, 0.060),
                (sh_x, ay, 1.305 + hz, 0.062, 0.065),
                (sx * 0.208, ay, 1.185 + hz, 0.055, 0.057),
                (el_x, ay, 1.095 + hz, 0.050, 0.052),
                (el_x, ay, 1.070 + hz, 0.049, 0.051),  # elbow loop
                (el_x, ay, 1.045 + hz, 0.049, 0.051),
                (sx * 0.211, ay + 0.008, 0.940 + hz, 0.046, 0.048),
                (wr_x, ay + 0.018, 0.835 + hz, 0.042, 0.044),
            ],
            mat_coat, segs=20
        )
        assign_z_chain_weights(arm_tube, [
            (0.85 + hz, f"Forearm.{side}"),
            (1.03 + hz, f"Forearm.{side}"),
            (1.11 + hz, f"UpperArm.{side}"),
            (1.29 + hz, f"UpperArm.{side}"),
            (1.34 + hz, "Chest"),
        ])
        parts.append(arm_tube)

        cuff = bc.create_cylinder(f"{model_id}_Cuff.{side}", 0.046, 0.036, (wr_x, ay + 0.018, 0.840 + hz), segs=20, bevel=0.009, mat=mat_accent)
        tag_part_weights(cuff, f"Forearm.{side}", f"Hand.{side}", 0.830 + hz, 0.03)
        parts.append(cuff)

        hand_mat = mat_skin if role == "zombie" else mat_accent
        palm = bc.create_box(f"{model_id}_HandPalm.{side}", (0.044, 0.064, 0.088), (wr_x, ay + 0.024, 0.775 + hz), bevel=0.016, mat=hand_mat)
        thumb = bc.create_box(f"{model_id}_HandThumb.{side}", (0.024, 0.030, 0.046), (wr_x - sx * 0.020, ay + 0.048, 0.785 + hz), bevel=0.008, mat=hand_mat)
        for p in (palm, thumb):
            tag_part_weights(p, f"Hand.{side}")
            parts.append(p)

    # --- FULL ANATOMICAL LEGS (THIGH -> KNEE -> CALF -> ANKLE) & SCULPTED WINTER BOOTS ---
    for sx, side in [(-1, "L"), (1, "R")]:
        lx = sx * 0.095
        leg_tube = create_sculpted_limb_tube(
            f"{model_id}_LegTube.{side}",
            [
                (lx, -0.010, 0.16, 0.052, 0.056),
                (lx, -0.006, 0.31, 0.061, 0.066),  # calf swell
                (lx, 0.0, 0.455, 0.061, 0.063),
                (lx, 0.0, 0.480, 0.062, 0.064),    # knee loop
                (lx, 0.0, 0.505, 0.064, 0.066),
                (lx, 0.0, 0.675, 0.076, 0.080),
                (lx, 0.0, 0.840, 0.084, 0.088),    # full upper thigh
                (lx, 0.0, 0.895, 0.078, 0.082),
            ],
            mat_pants, segs=20
        )
        assign_z_chain_weights(leg_tube, [
            (0.16, f"Shin.{side}"),
            (0.44, f"Shin.{side}"),
            (0.52, f"Thigh.{side}"),
            (0.83, f"Thigh.{side}"),
            (0.90, "Hips"),
        ])
        parts.append(leg_tube)

        if role == "player":
            kpad = bc.create_box(f"{model_id}_KneePad.{side}", (0.086, 0.034, 0.088), (lx, 0.060, 0.475), bevel=0.012, mat=mat_gear)
            tag_part_weights(kpad, f"Shin.{side}", f"Thigh.{side}", 0.48, 0.04)
            parts.append(kpad)

        boot_cuff = bc.create_cylinder(f"{model_id}_BootCuff.{side}", 0.066, 0.038, (lx, -0.010, 0.225), segs=20, bevel=0.010, mat=mat_accent)
        boot_shaft = create_sculpted_limb_tube(
            f"{model_id}_BootShaft.{side}",
            [
                (lx, -0.010, 0.058, 0.058, 0.064),
                (lx, -0.010, 0.140, 0.060, 0.062),
                (lx, -0.010, 0.215, 0.063, 0.065),
            ],
            mat_boot, segs=20
        )
        for p in (boot_cuff, boot_shaft):
            tag_part_weights(p, f"Foot.{side}", f"Shin.{side}", 0.18, 0.04)
            parts.append(p)

        # Contoured rounded-toe boot foot & lug sole (minZ=0.0)
        boot_upper = bc.create_loft_profiles(
            f"{model_id}_BootUpper.{side}",
            [
                (lx, 0.046, 0.024, 0.054, 0.108, 2.3),
                (lx, 0.046, 0.052, 0.052, 0.104, 2.2),
                (lx, 0.032, 0.078, 0.048, 0.086, 2.1),
            ],
            segs=22, mat=mat_boot, uv_scale=2.0,
        )
        boot_sole = bc.create_loft_profiles(
            f"{model_id}_BootSole.{side}",
            [
                (lx, 0.046, 0.000, 0.056, 0.114, 2.4),
                (lx, 0.046, 0.025, 0.058, 0.116, 2.4),
            ],
            segs=22, mat=mat_gear if role == "player" else mat_accent, uv_scale=2.0,
        )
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
            (1, {"Chest": (-2, 0, 0), "Head": (2, 0, 2), "UpperArm.L": (4, 0, -4), "Forearm.L": (10, 0, 0), "UpperArm.R": (4, 0, 4), "Forearm.R": (10, 0, 0)}, {"Hips": (0, 0, 0)}),
            (25, {"Chest": (1, 0, 0), "Head": (-1, 0, -2), "UpperArm.L": (2, 0, -5), "Forearm.L": (12, 0, 0), "UpperArm.R": (2, 0, 5), "Forearm.R": (12, 0, 0)}, {"Hips": (0, 0, 0.008)}),
            (48, {"Chest": (-2, 0, 0), "Head": (2, 0, 2), "UpperArm.L": (4, 0, -4), "Forearm.L": (10, 0, 0), "UpperArm.R": (4, 0, 4), "Forearm.R": (10, 0, 0)}, {"Hips": (0, 0, 0)}),
        ], 48)

        add_clip("Walk", [
            (1, {"Spine": (-4, 0, 0), "Chest": (-4, 0, -5), "Head": (6, 0, 4), "Thigh.L": (28, 0, 0), "Shin.L": (-14, 0, 0), "Foot.L": (6, 0, 0), "Thigh.R": (-24, 0, 0), "Shin.R": (-24, 0, 0), "Foot.R": (-16, 0, 0), "UpperArm.L": (-22, 0, -7), "Forearm.L": (16, 0, 0), "UpperArm.R": (24, 0, 7), "Forearm.R": (24, 0, 0)}, {"Hips": (0, 0, -0.022)}),
            (13, {"Spine": (-2, 0, 0), "Chest": (-2, 0, 0), "Head": (3, 0, 0), "Thigh.L": (2, 0, 0), "Shin.L": (-6, 0, 0), "Foot.L": (4, 0, 0), "Thigh.R": (10, 0, 0), "Shin.R": (-34, 0, 0), "Foot.R": (-8, 0, 0), "UpperArm.L": (0, 0, -6), "Forearm.L": (14, 0, 0), "UpperArm.R": (0, 0, 6), "Forearm.R": (14, 0, 0)}, {"Hips": (0, 0, 0.022)}),
            (25, {"Spine": (-4, 0, 0), "Chest": (-4, 0, 5), "Head": (6, 0, -4), "Thigh.L": (-24, 0, 0), "Shin.L": (-24, 0, 0), "Foot.L": (-16, 0, 0), "Thigh.R": (28, 0, 0), "Shin.R": (-14, 0, 0), "Foot.R": (6, 0, 0), "UpperArm.L": (24, 0, -7), "Forearm.L": (24, 0, 0), "UpperArm.R": (-22, 0, 7), "Forearm.R": (16, 0, 0)}, {"Hips": (0, 0, -0.022)}),
            (37, {"Spine": (-2, 0, 0), "Chest": (-2, 0, 0), "Head": (3, 0, 0), "Thigh.L": (10, 0, 0), "Shin.L": (-34, 0, 0), "Foot.L": (-8, 0, 0), "Thigh.R": (2, 0, 0), "Shin.R": (-6, 0, 0), "Foot.R": (4, 0, 0), "UpperArm.L": (0, 0, -6), "Forearm.L": (14, 0, 0), "UpperArm.R": (0, 0, 6), "Forearm.R": (14, 0, 0)}, {"Hips": (0, 0, 0.022)}),
            (48, {"Spine": (-4, 0, 0), "Chest": (-4, 0, -5), "Head": (6, 0, 4), "Thigh.L": (28, 0, 0), "Shin.L": (-14, 0, 0), "Foot.L": (6, 0, 0), "Thigh.R": (-24, 0, 0), "Shin.R": (-24, 0, 0), "Foot.R": (-16, 0, 0), "UpperArm.L": (-22, 0, -7), "Forearm.L": (16, 0, 0), "UpperArm.R": (24, 0, 7), "Forearm.R": (24, 0, 0)}, {"Hips": (0, 0, -0.022)}),
        ], 48)

    if role == "player":
        add_clip("AimRifle", [
            (1, {"Spine": (-4, 0, 0), "Chest": (-5, 0, -18), "Head": (6, 0, 16), "Thigh.L": (12, 0, -4), "Shin.L": (-14, 0, 0), "Thigh.R": (-10, 0, 6), "Shin.R": (-10, 0, 0), "UpperArm.R": (58, 0, -14), "Forearm.R": (68, 0, -18), "UpperArm.L": (54, 0, 22), "Forearm.L": (38, 0, 16)}, {"Hips": (0, 0, -0.025)}),
            (24, {"Spine": (-4, 0, 0), "Chest": (-4, 0, -18), "Head": (5, 0, 16), "Thigh.L": (12, 0, -4), "Shin.L": (-14, 0, 0), "Thigh.R": (-10, 0, 6), "Shin.R": (-10, 0, 0), "UpperArm.R": (59, 0, -14), "Forearm.R": (69, 0, -18), "UpperArm.L": (55, 0, 22), "Forearm.L": (39, 0, 16)}, {"Hips": (0, 0, -0.018)}),
        ], 24)
        add_clip("HoldFlashlight", [
            (1, {"Chest": (-3, 0, 0), "UpperArm.R": (52, 0, -6), "Forearm.R": (42, 0, 0), "UpperArm.L": (6, 0, -6), "Forearm.L": (12, 0, 0)}, {}),
            (24, {"Chest": (-2, 0, 2), "UpperArm.R": (54, 0, -4), "Forearm.R": (44, 0, 0), "UpperArm.L": (4, 0, -6), "Forearm.L": (12, 0, 0)}, {}),
        ], 24)
        add_clip("Interact", [
            (1, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "UpperArm.R": (28, 0, -4), "Forearm.R": (32, 0, 0)}, {}),
            (12, {"Spine": (-12, 0, 0), "Chest": (-16, 0, -6), "Head": (12, 0, 4), "UpperArm.R": (66, 0, -10), "Forearm.R": (32, 0, 0)}, {"Hips": (0, 0, -0.03)}),
            (24, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "UpperArm.R": (28, 0, -4), "Forearm.R": (32, 0, 0)}, {}),
        ], 24)

    elif role == "survivor":
        add_clip("Sit", [
            (1, {"Thigh.L": (86, 0, -4), "Shin.L": (-86, 0, 0), "Foot.L": (-4, 0, 0), "Thigh.R": (86, 0, 4), "Shin.R": (-86, 0, 0), "Foot.R": (-4, 0, 0), "Chest": (3, 0, 0), "Head": (-2, 0, 0), "UpperArm.L": (26, 0, 4), "Forearm.L": (48, 0, 14), "UpperArm.R": (26, 0, -4), "Forearm.R": (48, 0, -14)}, {"Hips": (0, -0.05, -0.37)}),
            (24, {"Thigh.L": (86, 0, -4), "Shin.L": (-86, 0, 0), "Foot.L": (-4, 0, 0), "Thigh.R": (86, 0, 4), "Shin.R": (-86, 0, 0), "Foot.R": (-4, 0, 0), "Chest": (1, 0, 0), "Head": (0, 0, 0), "UpperArm.L": (26, 0, 4), "Forearm.L": (50, 0, 14), "UpperArm.R": (26, 0, -4), "Forearm.R": (50, 0, -14)}, {"Hips": (0, -0.05, -0.365)}),
        ], 24)
        add_clip("Eat", [
            (1, {"Thigh.L": (86, 0, -4), "Shin.L": (-86, 0, 0), "Foot.L": (-4, 0, 0), "Thigh.R": (86, 0, 4), "Shin.R": (-86, 0, 0), "Foot.R": (-4, 0, 0), "UpperArm.R": (34, 0, -6), "Forearm.R": (62, 0, -10), "UpperArm.L": (28, 0, 6), "Forearm.L": (54, 0, 12)}, {"Hips": (0, -0.05, -0.37)}),
            (15, {"Thigh.L": (86, 0, -4), "Shin.L": (-86, 0, 0), "Foot.L": (-4, 0, 0), "Thigh.R": (86, 0, 4), "Shin.R": (-86, 0, 0), "Foot.R": (-4, 0, 0), "UpperArm.R": (60, 0, -14), "Forearm.R": (98, 0, -12), "Head": (-8, 0, 0)}, {"Hips": (0, -0.05, -0.37)}),
            (30, {"Thigh.L": (86, 0, -4), "Shin.L": (-86, 0, 0), "Foot.L": (-4, 0, 0), "Thigh.R": (86, 0, 4), "Shin.R": (-86, 0, 0), "Foot.R": (-4, 0, 0), "UpperArm.R": (34, 0, -6), "Forearm.R": (62, 0, -10), "UpperArm.L": (28, 0, 6), "Forearm.L": (54, 0, 12)}, {"Hips": (0, -0.05, -0.37)}),
        ], 30)
        add_clip("Sleep", [
            (1, {"Hips": (88, 0, 0), "Chest": (-4, 0, 0), "Head": (6, 8, 0), "UpperArm.L": (14, 0, -10), "Forearm.L": (28, 0, 8), "UpperArm.R": (14, 0, 10), "Forearm.R": (28, 0, -8)}, {"Hips": (0, -0.25, -0.73)}),
            (30, {"Hips": (88, 0, 0), "Chest": (-2, 0, 0), "Head": (4, 8, 0), "UpperArm.L": (14, 0, -10), "Forearm.L": (30, 0, 8), "UpperArm.R": (14, 0, 10), "Forearm.R": (30, 0, -8)}, {"Hips": (0, -0.25, -0.725)}),
        ], 30)
        add_clip("WarmHands", [
            (1, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "Head": (10, 0, 0), "UpperArm.L": (52, 0, 14), "Forearm.L": (50, 0, 12), "UpperArm.R": (52, 0, -14), "Forearm.R": (50, 0, -12)}, {}),
            (15, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "Head": (10, 0, 0), "UpperArm.L": (56, 0, 16), "Forearm.L": (54, 0, 14), "UpperArm.R": (48, 0, -16), "Forearm.R": (46, 0, -14)}, {}),
            (30, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "Head": (10, 0, 0), "UpperArm.L": (52, 0, 14), "Forearm.L": (50, 0, 12), "UpperArm.R": (52, 0, -14), "Forearm.R": (50, 0, -12)}, {}),
        ], 30)
        add_clip("CookStir", [
            (1, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "UpperArm.R": (48, 0, -6), "Forearm.R": (44, 0, -12), "UpperArm.L": (24, 0, 8), "Forearm.L": (32, 0, 8)}, {}),
            (12, {"Spine": (-6, 0, 0), "Chest": (-8, 0, -6), "UpperArm.R": (54, 0, -14), "Forearm.R": (48, 0, 0), "UpperArm.L": (24, 0, 8), "Forearm.L": (32, 0, 8)}, {}),
            (24, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 4), "UpperArm.R": (46, 0, 6), "Forearm.R": (42, 0, -14), "UpperArm.L": (24, 0, 8), "Forearm.L": (32, 0, 8)}, {}),
            (36, {"Spine": (-6, 0, 0), "Chest": (-8, 0, 0), "UpperArm.R": (48, 0, -6), "Forearm.R": (44, 0, -12), "UpperArm.L": (24, 0, 8), "Forearm.L": (32, 0, 8)}, {}),
        ], 36)
        add_clip("LookNervous", [
            (1, {"Chest": (-4, 0, -4), "Head": (4, 0, -28), "UpperArm.L": (20, 0, 10), "Forearm.L": (62, 0, 12), "UpperArm.R": (20, 0, -10), "Forearm.R": (62, 0, -12)}, {}),
            (18, {"Chest": (-4, 0, 4), "Head": (2, 0, 28), "UpperArm.L": (20, 0, 10), "Forearm.L": (66, 0, 12), "UpperArm.R": (20, 0, -10), "Forearm.R": (66, 0, -12)}, {}),
            (36, {"Chest": (-4, 0, -4), "Head": (4, 0, -28), "UpperArm.L": (20, 0, 10), "Forearm.L": (62, 0, 12), "UpperArm.R": (20, 0, -10), "Forearm.R": (62, 0, -12)}, {}),
        ], 36)

    elif role == "zombie":
        add_clip("IdleLook", [
            (1, {"Spine": (-10, 0, 0), "Chest": (-12, 4, 0), "Head": (14, -6, -18), "UpperArm.L": (30, 0, -6), "Forearm.L": (28, 0, 0), "UpperArm.R": (24, 0, 6), "Forearm.R": (22, 0, 0)}, {"Hips": (0, 0, -0.03)}),
            (24, {"Spine": (-12, 0, 0), "Chest": (-14, -5, 0), "Head": (12, 8, 20), "UpperArm.L": (26, 0, -8), "Forearm.L": (32, 0, 0), "UpperArm.R": (32, 0, 8), "Forearm.R": (28, 0, 0)}, {"Hips": (0, 0, -0.04)}),
            (48, {"Spine": (-10, 0, 0), "Chest": (-12, 4, 0), "Head": (14, -6, -18), "UpperArm.L": (30, 0, -6), "Forearm.L": (28, 0, 0), "UpperArm.R": (24, 0, 6), "Forearm.R": (22, 0, 0)}, {"Hips": (0, 0, -0.03)}),
        ], 48)
        add_clip("Shamble", [
            (1, {"Spine": (-14, 0, 0), "Chest": (-16, 6, 6), "Head": (18, -6, 0), "Thigh.L": (24, 0, 0), "Shin.L": (-24, 0, 0), "Thigh.R": (-16, 0, 0), "Shin.R": (-15, 0, 0), "UpperArm.L": (52, 0, -6), "Forearm.L": (22, 0, 0), "UpperArm.R": (36, 0, 8), "Forearm.R": (20, 0, 0)}, {"Hips": (0, 0, -0.05)}),
            (20, {"Spine": (-14, 0, 0), "Chest": (-16, -6, -6), "Head": (16, 6, 0), "Thigh.L": (-14, 0, 0), "Shin.L": (-18, 0, 0), "Thigh.R": (22, 0, 0), "Shin.R": (-28, 0, 0), "UpperArm.L": (36, 0, -6), "Forearm.L": (20, 0, 0), "UpperArm.R": (52, 0, 8), "Forearm.R": (22, 0, 0)}, {"Hips": (0, 0, -0.02)}),
            (40, {"Spine": (-14, 0, 0), "Chest": (-16, 6, 6), "Head": (18, -6, 0), "Thigh.L": (24, 0, 0), "Shin.L": (-24, 0, 0), "Thigh.R": (-16, 0, 0), "Shin.R": (-15, 0, 0), "UpperArm.L": (52, 0, -6), "Forearm.L": (22, 0, 0), "UpperArm.R": (36, 0, 8), "Forearm.R": (20, 0, 0)}, {"Hips": (0, 0, -0.05)}),
        ], 40)
        add_clip("Investigate", [
            (1, {"Spine": (-16, 0, 0), "Chest": (-18, 0, 0), "Head": (12, 12, -16), "UpperArm.L": (42, 0, -6), "Forearm.L": (26, 0, 0), "UpperArm.R": (42, 0, 6), "Forearm.R": (26, 0, 0)}, {"Hips": (0, 0, -0.04)}),
            (20, {"Spine": (-16, 0, 0), "Chest": (-18, 0, 0), "Head": (10, -14, 16), "UpperArm.L": (48, 0, -6), "Forearm.L": (26, 0, 0), "UpperArm.R": (48, 0, 6), "Forearm.R": (26, 0, 0)}, {"Hips": (0, 0, -0.04)}),
            (40, {"Spine": (-16, 0, 0), "Chest": (-18, 0, 0), "Head": (12, 12, -16), "UpperArm.L": (42, 0, -6), "Forearm.L": (26, 0, 0), "UpperArm.R": (42, 0, 6), "Forearm.R": (26, 0, 0)}, {"Hips": (0, 0, -0.04)}),
        ], 40)
        add_clip("SprintLunge", [
            (1, {"Spine": (-18, 0, 0), "Chest": (-20, 0, 8), "Head": (24, 0, -4), "Thigh.L": (40, 0, 0), "Shin.L": (-32, 0, 0), "Foot.L": (8, 0, 0), "Thigh.R": (-28, 0, 0), "Shin.R": (-24, 0, 0), "Foot.R": (-18, 0, 0), "UpperArm.L": (72, 0, -6), "Forearm.L": (22, 0, 6), "UpperArm.R": (72, 0, 6), "Forearm.R": (22, 0, -6)}, {"Hips": (0, 0, -0.08)}),
            (12, {"Spine": (-18, 0, 0), "Chest": (-20, 0, -8), "Head": (24, 0, 4), "Thigh.L": (-28, 0, 0), "Shin.L": (-24, 0, 0), "Foot.L": (-18, 0, 0), "Thigh.R": (40, 0, 0), "Shin.R": (-32, 0, 0), "Foot.R": (8, 0, 0), "UpperArm.L": (80, 0, -6), "Forearm.L": (20, 0, 6), "UpperArm.R": (80, 0, 6), "Forearm.R": (20, 0, -6)}, {"Hips": (0, 0, -0.04)}),
            (24, {"Spine": (-18, 0, 0), "Chest": (-20, 0, 8), "Head": (24, 0, -4), "Thigh.L": (40, 0, 0), "Shin.L": (-32, 0, 0), "Foot.L": (8, 0, 0), "Thigh.R": (-28, 0, 0), "Shin.R": (-24, 0, 0), "Foot.R": (-18, 0, 0), "UpperArm.L": (72, 0, -6), "Forearm.L": (22, 0, 6), "UpperArm.R": (72, 0, 6), "Forearm.R": (22, 0, -6)}, {"Hips": (0, 0, -0.08)}),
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
