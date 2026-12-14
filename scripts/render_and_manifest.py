#!/usr/bin/env python3
"""
1. Verifies exported .glb models' bounds, pivots, materials, animations, and swappable face expressions
   by importing each .glb into a clean Blender scene, and writes /assets/manifest.json.
2. Renders 3/4 Cycles verification shots (plus Front/3-4/Back/Interior/Posed/Expressions)
   under neutral warm+cool studio lighting into /_renders/tiles/ so stitch_sheets.py
   can compose labeled contact sheets (_renders/contact_sheet_*.png).

Supports optional `-- --only <sheet_group>` (e.g. `characters`, `train`, `starter`, `decor`, `world`)
for fast focused category passes without re-rendering untouched categories.
"""
import os
import sys
import math
import json
import struct
import bpy
from mathutils import Vector

ASSETS_SPEC = [
    # Hero Train
    ("train_car_shell", "/assets/models/train/train_car_shell.glb", "train", "floor", "train"),
    # Characters & Weapon/Tool
    ("char_player", "/assets/models/characters/char_player.glb", "characters", "floor", "characters"),
    ("weapon_carbine", "/assets/models/characters/weapon_carbine.glb", "characters", "tabletop", "characters"),
    ("tool_flashlight", "/assets/models/characters/tool_flashlight.glb", "characters", "tabletop", "characters"),
    ("char_survivor_01", "/assets/models/characters/char_survivor_01.glb", "characters", "floor", "characters"),
    ("char_survivor_02", "/assets/models/characters/char_survivor_02.glb", "characters", "floor", "characters"),
    ("char_survivor_03", "/assets/models/characters/char_survivor_03.glb", "characters", "floor", "characters"),
    ("char_zombie_01", "/assets/models/characters/char_zombie_01.glb", "characters", "floor", "characters"),
    ("char_zombie_02", "/assets/models/characters/char_zombie_02.glb", "characters", "floor", "characters"),
    ("char_zombie_03", "/assets/models/characters/char_zombie_03.glb", "characters", "floor", "characters"),
    # Starter Furniture
    ("kitchen_counter_sink", "/assets/models/furniture/starter/kitchen_counter_sink.glb", "furniture/starter", "floor", "starter"),
    ("propane_stove_pot", "/assets/models/furniture/starter/propane_stove_pot.glb", "furniture/starter", "floor", "starter"),
    ("pantry_shelf_stocked", "/assets/models/furniture/starter/pantry_shelf_stocked.glb", "furniture/starter", "floor", "starter"),
    ("bed_single_starter", "/assets/models/furniture/starter/bed_single_starter.glb", "furniture/starter", "floor", "starter"),
    ("living_low_table", "/assets/models/furniture/starter/living_low_table.glb", "furniture/starter", "floor", "starter"),
    ("rug_starter", "/assets/models/furniture/starter/rug_starter.glb", "furniture/starter", "floor", "starter"),
    ("bench_living_cushion", "/assets/models/furniture/starter/bench_living_cushion.glb", "furniture/starter", "floor", "starter"),
    ("stool_wooden", "/assets/models/furniture/starter/stool_wooden.glb", "furniture/starter", "floor", "starter"),
    ("lantern_hanging", "/assets/models/furniture/starter/lantern_hanging.glb", "furniture/starter", "ceiling", "starter"),
    ("kettle", "/assets/models/furniture/starter/kettle.glb", "furniture/starter", "tabletop", "starter"),
    ("soup_bowl_spoon", "/assets/models/furniture/starter/soup_bowl_spoon.glb", "furniture/starter", "tabletop", "starter"),
    ("fire_extinguisher", "/assets/models/furniture/starter/fire_extinguisher.glb", "furniture/starter", "floor", "starter"),
    ("water_barrel_blue", "/assets/models/furniture/starter/water_barrel_blue.glb", "furniture/starter", "floor", "starter"),
    # Decor Furniture
    ("armchair_plush", "/assets/models/furniture/decor/armchair_plush.glb", "furniture/decor", "floor", "decor"),
    ("sofa_cozy", "/assets/models/furniture/decor/sofa_cozy.glb", "furniture/decor", "floor", "decor"),
    ("bunk_bed_double", "/assets/models/furniture/decor/bunk_bed_double.glb", "furniture/decor", "floor", "decor"),
    ("bookshelf_tall", "/assets/models/furniture/decor/bookshelf_tall.glb", "furniture/decor", "floor", "decor"),
    ("wood_stove_heater", "/assets/models/furniture/decor/wood_stove_heater.glb", "furniture/decor", "floor", "decor"),
    ("hydroponic_grow_rack", "/assets/models/furniture/decor/hydroponic_grow_rack.glb", "furniture/decor", "floor", "decor"),
    ("storage_trunk", "/assets/models/furniture/decor/storage_trunk.glb", "furniture/decor", "floor", "decor"),
    ("rug_round_knit", "/assets/models/furniture/decor/rug_round_knit.glb", "furniture/decor", "floor", "decor"),
    ("curtain_window", "/assets/models/furniture/decor/curtain_window.glb", "furniture/decor", "wall", "decor"),
    ("string_fairy_lights", "/assets/models/furniture/decor/string_fairy_lights.glb", "furniture/decor", "wall", "decor"),
    ("wall_poster_frame", "/assets/models/furniture/decor/wall_poster_frame.glb", "furniture/decor", "wall", "decor"),
    ("wall_spice_rack", "/assets/models/furniture/decor/wall_spice_rack.glb", "furniture/decor", "wall", "decor"),
    ("wall_sconce_lamp", "/assets/models/furniture/decor/wall_sconce_lamp.glb", "furniture/decor", "wall", "decor"),
    ("radio_vintage", "/assets/models/furniture/decor/radio_vintage.glb", "furniture/decor", "tabletop", "decor"),
    ("table_lamp", "/assets/models/furniture/decor/table_lamp.glb", "furniture/decor", "tabletop", "decor"),
    ("potted_plant_small", "/assets/models/furniture/decor/potted_plant_small.glb", "furniture/decor", "tabletop", "decor"),
    ("coffee_mug", "/assets/models/furniture/decor/coffee_mug.glb", "furniture/decor", "tabletop", "decor"),
    ("candle_jar", "/assets/models/furniture/decor/candle_jar.glb", "furniture/decor", "tabletop", "decor"),
    ("stack_of_books", "/assets/models/furniture/decor/stack_of_books.glb", "furniture/decor", "tabletop", "decor"),
    # World Props
    ("track_segment_straight", "/assets/models/world/track_segment_straight.glb", "world", "floor", "world"),
    ("pine_tree_snowy_01", "/assets/models/world/pine_tree_snowy_01.glb", "world", "floor", "world"),
    ("pine_tree_snowy_02", "/assets/models/world/pine_tree_snowy_02.glb", "world", "floor", "world"),
    ("pine_tree_snowy_03", "/assets/models/world/pine_tree_snowy_03.glb", "world", "floor", "world"),
    ("telegraph_pole", "/assets/models/world/telegraph_pole.glb", "world", "floor", "world"),
    ("snow_drift_mound", "/assets/models/world/snow_drift_mound.glb", "world", "floor", "world"),
    ("station_platform_concrete", "/assets/models/world/station_platform_concrete.glb", "world", "floor", "world"),
    ("station_canopy_roof", "/assets/models/world/station_canopy_roof.glb", "world", "floor", "world"),
    ("ticket_booth_ruined", "/assets/models/world/ticket_booth_ruined.glb", "world", "floor", "world"),
    ("freight_container_rusted", "/assets/models/world/freight_container_rusted.glb", "world", "floor", "world"),
    ("fuel_depot_tank", "/assets/models/world/fuel_depot_tank.glb", "world", "floor", "world"),
    ("logging_cabin_shack", "/assets/models/world/logging_cabin_shack.glb", "world", "floor", "world"),
    ("station_lamp_post", "/assets/models/world/station_lamp_post.glb", "world", "floor", "world"),
    ("wooden_pallet", "/assets/models/world/wooden_pallet.glb", "world", "floor", "world"),
    ("loot_fuel_jerrycan", "/assets/models/world/loot_fuel_jerrycan.glb", "world", "floor", "world"),
    ("loot_supply_crate", "/assets/models/world/loot_supply_crate.glb", "world", "floor", "world"),
    ("loot_furniture_crate", "/assets/models/world/loot_furniture_crate.glb", "world", "floor", "world"),
]


def read_glb_animations_and_materials(glb_path: str):
    with open(glb_path, "rb") as f:
        data = f.read()
    chunk_len = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + chunk_len])
    anims = [a["name"] for a in j.get("animations", []) if "name" in a]
    mats = [m["name"] for m in j.get("materials", []) if "name" in m]
    return mats, anims


def load_sidecar_meta():
    merged = {}
    for p in [
        "assets/models/train/_meta.json",
        "assets/models/characters/_meta.json",
        "assets/models/furniture/starter/_meta.json",
        "assets/models/furniture/decor/_meta.json",
        "assets/models/world/_meta.json",
    ]:
        if os.path.exists(p):
            with open(p) as f:
                merged.update(json.load(f))
    return merged


def setup_studio_scene(res_x=400, res_y=400, samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.06
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.transparent_max_bounces = 4
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Standard'

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.14, 0.17, 0.21, 1.0)
    bg.inputs["Strength"].default_value = 0.78

    key_data = bpy.data.lights.new("WarmKey", type='SUN')
    key_data.energy = 2.8
    key_data.color = (1.0, 0.93, 0.84)
    key_obj = bpy.data.objects.new("WarmKey", key_data)
    scene.collection.objects.link(key_obj)
    key_obj.rotation_euler = (math.radians(48), math.radians(15), math.radians(38))

    fill_data = bpy.data.lights.new("CoolFill", type='SUN')
    fill_data.energy = 1.45
    fill_data.color = (0.76, 0.88, 1.0)
    fill_data.use_shadow = False
    fill_obj = bpy.data.objects.new("CoolFill", fill_data)
    scene.collection.objects.link(fill_obj)
    fill_obj.rotation_euler = (math.radians(60), math.radians(-20), math.radians(-125))

    rim_data = bpy.data.lights.new("Rim", type='SUN')
    rim_data.energy = 1.15
    rim_data.color = (0.90, 0.95, 1.0)
    rim_data.use_shadow = False
    rim_obj = bpy.data.objects.new("Rim", rim_data)
    scene.collection.objects.link(rim_obj)
    rim_obj.rotation_euler = (math.radians(35), 0, math.radians(165))

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 48.0
    cam_data.clip_end = 200.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return scene, cam_obj


def frame_camera(cam_obj, mn: Vector, mx: Vector, view_dir: Vector, zoom_factor: float = 0.84):
    center = (mn + mx) * 0.5
    size = mx - mn
    radius = max(0.08, size.length * 0.50)
    fov_rad = math.radians(36.0)
    dist = (radius / math.sin(fov_rad * 0.5)) * zoom_factor
    cam_pos = center + view_dir.normalized() * dist
    cam_obj.location = cam_pos
    cam_obj.rotation_euler = (center - cam_pos).to_track_quat('-Z', 'Y').to_euler()


def compute_imported_bounds(objs):
    deps = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != 'MESH':
            continue
        # Skip tiny hidden expression decals scaled to 0.0001
        if max(o.scale) < 0.01:
            continue
        oe = o.evaluated_get(deps)
        mw = oe.matrix_world
        for v in oe.data.vertices:
            wv = mw @ v.co
            mn.x = min(mn.x, wv.x)
            mn.y = min(mn.y, wv.y)
            mn.z = min(mn.z, wv.z)
            mx.x = max(mx.x, wv.x)
            mx.y = max(mx.y, wv.y)
            mx.z = max(mx.z, wv.z)
    return mn, mx


def set_face_expression(imported_objs, target_expr: str):
    """Activates one Face_<Expr> mesh on an imported character GLB and shrinks all others."""
    for o in imported_objs:
        if o.name.startswith("Face_"):
            expr = o.name.split("Face_", 1)[1].split(".")[0]
            if expr == target_expr:
                o.scale = (1.0, 1.0, 1.0)
            else:
                o.scale = (0.0001, 0.0001, 0.0001)
    bpy.context.view_layer.update()


def activate_nla_pose(imported_objs, clip_name: str, frame: int = 12):
    for o in imported_objs:
        if o.animation_data:
            for t in o.animation_data.nla_tracks:
                t.mute = (t.name != clip_name)
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()


def main():
    only_group = None
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1:]
        if "--only" in extra:
            idx = extra.index("--only")
            if idx + 1 < len(extra):
                only_group = extra[idx + 1]

    tiles_dir = os.path.abspath("_renders/tiles")
    os.makedirs(tiles_dir, exist_ok=True)
    sidecar = load_sidecar_meta()
    manifest_assets = []

    for model_id, rel_path, category, mount_type, sheet_group in ASSETS_SPEC:
        abs_glb = os.path.abspath(rel_path.lstrip("/"))
        if not os.path.exists(abs_glb):
            if only_group is not None and sheet_group != only_group:
                continue
            raise FileNotFoundError(f"Missing GLB: {abs_glb}")

        mats_glb, anims_glb = read_glb_animations_and_materials(abs_glb)

        # If --only filter is set, skip full Blender render for other groups (only update manifest when no filter)
        if only_group is not None and sheet_group != only_group:
            continue

        is_hero = model_id in ("train_car_shell", "char_player", "char_survivor_01", "char_zombie_01")
        is_char = sheet_group == "characters"
        res = 512 if model_id == "train_car_shell" else (384 if is_hero else 320)
        scene, cam = setup_studio_scene(res_x=res, res_y=res, samples=(14 if is_hero else 10))

        before_objs = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=abs_glb)
        imported = [o for o in bpy.context.scene.objects if o not in before_objs and not o.name.startswith("Icosphere")]

        # Clear active animations for clean rest-pose inspection
        for o in imported:
            if o.animation_data:
                o.animation_data.action = None
                for t in o.animation_data.nla_tracks:
                    t.mute = True
                if o.type != 'ARMATURE':
                    o.rotation_euler = (0.0, 0.0, 0.0)
                    o.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            if o.type == 'ARMATURE' and o.pose:
                for pb in o.pose.bones:
                    pb.location = (0, 0, 0)
                    pb.rotation_quaternion = (1, 0, 0, 0)
                    pb.rotation_euler = (0, 0, 0)
        if model_id == "curtain_window":
            activate_nla_pose(imported, "Closed", frame=20)
        bpy.context.view_layer.update()

        mn, mx = compute_imported_bounds(imported)
        size = mx - mn
        bounds_gltf = [round(size.x, 4), round(size.z, 4), round(size.y, 4)]

        # Subtle ground shadow plane for floor/tabletop items
        if mount_type in ("floor", "tabletop"):
            bpy.ops.mesh.primitive_plane_add(size=max(2.0, size.length * 3.0), location=(0, 0, mn.z - 0.002))
            gp = bpy.context.active_object
            gmat = bpy.data.materials.new("GroundMat")
            gmat.use_nodes = True
            gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.18, 0.21, 0.25, 1.0)
            gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
            gp.data.materials.append(gmat)

        # Pull camera slightly further back on tall character rigs so crowns & boots sit cleanly inside frame
        zoom = 0.94 if (is_char and mount_type == "floor") else 0.86

        # 3/4 view (+X, +Y, +Z in Blender -> front-right 3/4 view since +Y is glTF -Z Forward)
        frame_camera(cam, mn, mx, Vector((0.82, 1.0, 0.42)), zoom_factor=zoom)
        scene.render.filepath = os.path.join(tiles_dir, f"{sheet_group}__{model_id}__34.png")
        bpy.ops.render.render(write_still=True)

        # Extra multi-angle verification shots for hero train & hero characters
        if model_id == "train_car_shell":
            frame_camera(cam, mn, mx, Vector((0.45, 1.15, 0.35)))
            scene.render.filepath = os.path.join(tiles_dir, f"train__{model_id}__front.png")
            bpy.ops.render.render(write_still=True)

            frame_camera(cam, mn, mx, Vector((-0.75, -1.05, 0.42)))
            scene.render.filepath = os.path.join(tiles_dir, f"train__{model_id}__back.png")
            bpy.ops.render.render(write_still=True)

            cam.location = Vector((0.0, -3.5, 2.35))
            cam.rotation_euler = (Vector((0.0, 7.5, 2.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
            pt_d = bpy.data.lights.new("CabFill", type='POINT')
            pt_d.energy = 140.0
            pt_d.color = (1.0, 0.84, 0.60)
            pt_o = bpy.data.objects.new("CabFill", pt_d)
            scene.collection.objects.link(pt_o)
            pt_o.location = (0.0, 2.5, 3.0)
            scene.render.filepath = os.path.join(tiles_dir, f"train__{model_id}__interior.png")
            bpy.ops.render.render(write_still=True)

            # Verify animated Open clip on VestibuleAirlockDoor_Hinge
            activate_nla_pose(imported, "Open", frame=24)
            cam.location = Vector((5.6, -7.8, 2.9))
            cam.rotation_euler = (Vector((1.8, -5.5, 2.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
            scene.render.filepath = os.path.join(tiles_dir, f"train__{model_id}__airlock_open.png")
            bpy.ops.render.render(write_still=True)

        elif model_id == "curtain_window":
            activate_nla_pose(imported, "Open", frame=20)
            frame_camera(cam, mn, mx, Vector((0.82, 1.0, 0.42)), zoom_factor=zoom)
            scene.render.filepath = os.path.join(tiles_dir, f"decor__{model_id}__open.png")
            bpy.ops.render.render(write_still=True)

        elif model_id in ("char_player", "char_survivor_01", "char_zombie_01"):
            frame_camera(cam, mn, mx, Vector((0.0, 1.15, 0.14)), zoom_factor=0.96)
            scene.render.filepath = os.path.join(tiles_dir, f"characters__{model_id}__front.png")
            bpy.ops.render.render(write_still=True)

            frame_camera(cam, mn, mx, Vector((0.0, -1.15, 0.18)), zoom_factor=0.96)
            scene.render.filepath = os.path.join(tiles_dir, f"characters__{model_id}__back.png")
            bpy.ops.render.render(write_still=True)

            # Verify animated NLA pose + Head-bone tracking of Face_Neutral!
            pose_map = {
                "char_player": [("AimRifle", 12), ("Walk", 1), ("HoldFlashlight", 12), ("Interact", 12)],
                "char_survivor_01": [("Sit", 12), ("Walk", 1), ("WarmHands", 12), ("CookStir", 12)],
                "char_zombie_01": [("SprintLunge", 12), ("Shamble", 1), ("PoundDoor", 10), ("IdleLook", 12)],
            }
            for idx_p, (clip_n, fr) in enumerate(pose_map[model_id]):
                activate_nla_pose(imported, clip_n, frame=fr)
                frame_camera(cam, mn, mx, Vector((0.82, 1.0, 0.32)), zoom_factor=0.98)
                if idx_p == 0:
                    scene.render.filepath = os.path.join(tiles_dir, f"characters__{model_id}__{clip_n}.png")
                    bpy.ops.render.render(write_still=True)
                scene.render.filepath = os.path.join(tiles_dir, f"animations__{model_id}__{clip_n}.png")
                bpy.ops.render.render(write_still=True)

            # Reset back to rest pose for head expression closeups
            for o in imported:
                if o.animation_data:
                    for t in o.animation_data.nla_tracks:
                        t.mute = True
                if o.type == 'ARMATURE' and o.pose:
                    for pb in o.pose.bones:
                        pb.location = (0, 0, 0)
                        pb.rotation_quaternion = (1, 0, 0, 0)
                        pb.rotation_euler = (0, 0, 0)
            bpy.context.view_layer.update()

        # Render close-up face expression verification tiles for characters!
        if model_id in ("char_player", "char_survivor_01", "char_zombie_01", "char_survivor_02", "char_survivor_03"):
            head_mn = Vector((-0.16, -0.16, 1.38))
            head_mx = Vector((0.16, 0.18, 1.72))
            frame_camera(cam, head_mn, head_mx, Vector((0.14, 1.0, 0.06)), zoom_factor=0.78)
            expr_names = sidecar.get(model_id, {}).get("faceExpressions", [])
            if model_id in ("char_survivor_02", "char_survivor_03"):
                expr_names = [e for e in expr_names if e in ("Neutral", "Happy")]
            for ex in expr_names:
                set_face_expression(imported, ex)
                scene.render.filepath = os.path.join(tiles_dir, f"expressions__{model_id}__{ex}.png")
                bpy.ops.render.render(write_still=True)

        customizable = [m for m in mats_glb if m.startswith("MAT_")]
        entry = {
            "id": model_id,
            "path": rel_path,
            "category": category,
            "mountType": mount_type,
            "bounds": bounds_gltf,
            "customizableMaterials": customizable,
            "animations": anims_glb,
        }
        if model_id in sidecar and "surfaceY" in sidecar[model_id]:
            entry["surfaceY"] = sidecar[model_id]["surfaceY"]
        if model_id in sidecar and "faceExpressions" in sidecar[model_id]:
            entry["faceExpressions"] = sidecar[model_id]["faceExpressions"]

        manifest_assets.append(entry)
        print(f"Verified & Rendered: {model_id} | bounds={bounds_gltf} | anims={anims_glb}")

    if only_group is None:
        manifest = {
            "version": "1.1.0",
            "coordinateSystem": {"up": "+Y", "forward": "-Z", "units": "meters"},
            "totalAssets": len(manifest_assets),
            "assets": manifest_assets,
        }
        os.makedirs("assets", exist_ok=True)
        with open("assets/manifest.json", "w") as f:
            json.dump(manifest, f, indent=2)
        print(f"Wrote assets/manifest.json with {len(manifest_assets)} assets!")


if __name__ == "__main__":
    main()
