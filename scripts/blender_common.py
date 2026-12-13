"""
Shared Blender 4.2 modeling, texturing, UV, pivot, and glTF 2.0 export helpers
for the stylized winter train-survival & decoration asset pipeline.

Coordinate conventions:
  - Blender world: +Z Up, +Y Forward, +X Right (1.0 unit = 1.0 meter)
  - glTF 2.0 export (export_yup=True): +Y Up, -Z Forward, +X Right
  - Pivots:
      * floor / tabletop: bottom-center (0, 0, 0) in Blender -> minY = 0 in glTF
      * wall: back-center at Y=0 in Blender, extending into +Y -> Z=0 in glTF, extending into -Z
      * ceiling: top-center at Z=0 in Blender, hanging into -Z -> Y=0 in glTF, hanging into -Y
"""
import os
import json
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
import numpy as np

TEX_DIR = os.path.abspath("assets/textures")
CACHE_TEX_DIR = os.path.abspath("assets/textures/cache")
os.makedirs(CACHE_TEX_DIR, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0


def _process_tex_via_blender(src_path: str, out_path: str, target_size: int | None, tint: tuple | None, is_color: bool):
    if os.path.exists(out_path):
        return
    if target_size is None and tint is None:
        import shutil
        shutil.copyfile(src_path, out_path)
        return
    img = bpy.data.images.load(src_path)
    img.colorspace_settings.name = 'sRGB' if is_color else 'Non-Color'
    _ = img.pixels[0]  # force decode into memory
    if target_size and (img.size[0] != target_size or img.size[1] != target_size):
        img.scale(target_size, target_size)
    if tint is not None:
        arr = np.array(img.pixels[:], dtype=np.float32).reshape((-1, 4))
        arr[:, 0] = np.clip(arr[:, 0] * tint[0], 0.0, 1.0)
        arr[:, 1] = np.clip(arr[:, 1] * tint[1], 0.0, 1.0)
        arr[:, 2] = np.clip(arr[:, 2] * tint[2], 0.0, 1.0)
        img.pixels.foreach_set(arr.ravel())
    img.filepath_raw = out_path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def _get_tinted_tex_path(tex_prefix: str, tint: tuple | None, target_size: int | None) -> tuple[str, str, str]:
    """Returns (albedo_path, normal_path, roughness_path), caching resized/tinted PNGs if requested."""
    alb_src = os.path.join(TEX_DIR, f"{tex_prefix}_albedo.png")
    nrm_src = os.path.join(TEX_DIR, f"{tex_prefix}_normal.png")
    rgh_src = os.path.join(TEX_DIR, f"{tex_prefix}_roughness.png")

    if tint is None and target_size is None:
        return alb_src, nrm_src, rgh_src

    tint_tag = "none" if tint is None else f"{int(tint[0]*100)}_{int(tint[1]*100)}_{int(tint[2]*100)}"
    size_tag = "orig" if target_size is None else str(target_size)
    key = f"{tex_prefix}_{tint_tag}_{size_tag}"

    alb_out = os.path.join(CACHE_TEX_DIR, f"{key}_albedo.png")
    nrm_out = os.path.join(CACHE_TEX_DIR, f"{tex_prefix}_{size_tag}_normal.png")
    rgh_out = os.path.join(CACHE_TEX_DIR, f"{tex_prefix}_{size_tag}_roughness.png")

    _process_tex_via_blender(alb_src, alb_out, target_size, tint, True)
    _process_tex_via_blender(nrm_src, nrm_out, target_size, None, False)
    _process_tex_via_blender(rgh_src, rgh_out, target_size, None, False)

    return alb_out, nrm_out, rgh_out


def _load_image_cached(filepath: str, colorspace: str = 'sRGB'):
    name = os.path.basename(filepath)
    if name in bpy.data.images:
        img = bpy.data.images[name]
    else:
        img = bpy.data.images.load(filepath)
        img.name = name
    img.colorspace_settings.name = colorspace
    return img


def make_pbr_material(
    name: str,
    tex_prefix: str,
    tint: tuple | None = None,
    metallic: float = 0.0,
    normal_strength: float = 0.85,
    tex_size: int | None = None,
    emission_tex_prefix: str | None = None,
    emission_strength: float = 0.0,
):
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = metallic

    alb_path, nrm_path, rgh_path = _get_tinted_tex_path(tex_prefix, tint, tex_size)

    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = _load_image_cached(alb_path, 'sRGB')
    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

    t_rgh = nt.nodes.new("ShaderNodeTexImage")
    t_rgh.image = _load_image_cached(rgh_path, 'Non-Color')
    nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    t_nrm.image = _load_image_cached(nrm_path, 'Non-Color')
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = normal_strength
    nt.links.new(t_nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    if emission_tex_prefix:
        em_path = os.path.join(TEX_DIR, f"{emission_tex_prefix}_emission.png")
        if os.path.exists(em_path):
            t_em = nt.nodes.new("ShaderNodeTexImage")
            t_em.image = _load_image_cached(em_path, 'sRGB')
            nt.links.new(t_em.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emission_strength if emission_strength > 0 else 2.5

    return mat


def make_emissive_material(name: str = "MAT_EMISSIVE", color=(1.0, 0.72, 0.28, 1.0), strength: float = 3.5, tex_prefix: str | None = None, tex_size: int = 512):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = color
    bsdf.inputs["Emission Strength"].default_value = strength
    if tex_prefix:
        em_path = os.path.join(TEX_DIR, f"{tex_prefix}_emission.png")
        if os.path.exists(em_path):
            t_em = nt.nodes.new("ShaderNodeTexImage")
            t_em.image = _load_image_cached(em_path, 'sRGB')
            nt.links.new(t_em.outputs["Color"], bsdf.inputs["Emission Color"])
    return mat


def make_glass_material(name: str = "MAT_GLASS", tint=(0.74, 0.87, 0.94, 1.0), roughness: float = 0.08, alpha: float = 0.34):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.blend_method = 'BLEND'
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.48
    bsdf.inputs["Alpha"].default_value = alpha
    return mat


def assign_material(obj, mat):
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat


def add_bevel(obj, width: float = 0.012, segments: int = 2, angle_limit_deg: float = 30.0):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(angle_limit_deg)
    mod.harden_normals = False
    return mod


def add_subsurf(obj, levels: int = 1):
    mod = obj.modifiers.new(name="Subsurf", type='SUBSURF')
    mod.levels = levels
    mod.render_levels = levels
    return mod


def add_solidify(obj, thickness: float = 0.02, offset: float = 0.0):
    mod = obj.modifiers.new(name="Solidify", type='SOLIDIFY')
    mod.thickness = thickness
    mod.offset = offset
    return mod


def set_smooth(obj, smooth: bool = True):
    if obj.type != 'MESH':
        return
    for poly in obj.data.polygons:
        poly.use_smooth = smooth


def apply_modifiers(obj):
    if obj.type != 'MESH' or len(obj.modifiers) == 0:
        return
    depsgraph = bpy.context.evaluated_depsgraph_get()
    obj_eval = obj.evaluated_get(depsgraph)
    mesh_from_eval = bpy.data.meshes.new_from_object(obj_eval)
    old_mesh = obj.data
    # preserve materials
    mats = list(old_mesh.materials)
    obj.modifiers.clear()
    obj.data = mesh_from_eval
    for m in mats:
        if m.name not in [mm.name for mm in obj.data.materials if mm]:
            obj.data.materials.append(m)
    if old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)


def uv_box_project(obj, scale: float = 1.0):
    """Fast deterministic tri-planar box UV projection in bmesh (no viewport required)."""
    if obj.type != 'MESH':
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay and ax >= az:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u + 0.5, v + 0.5)
    bm.to_mesh(obj.data)
    bm.free()


def uv_front_hemisphere_project(obj, center: Vector, radius: float):
    """Maps front-facing head vertices cleanly onto the center [0.35..0.65] of a 2D face texture."""
    if obj.type != 'MESH':
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        for loop in face.loops:
            p = loop.vert.co - center
            # Front is +Y in Blender
            if p.y > -radius * 0.15:
                u = 0.5 + (p.x / (radius * 2.1)) * 0.30
                v = 0.50 + (p.z / (radius * 2.1)) * 0.30
                loop[uv_layer].uv = (max(0.05, min(0.95, u)), max(0.05, min(0.95, v)))
            else:
                # Back of head maps to outer skin area away from facial features
                loop[uv_layer].uv = (0.10, 0.10)
    bm.to_mesh(obj.data)
    bm.free()


def create_box(name: str, size: tuple, loc: tuple = (0, 0, 0), bevel: float = 0.01, mat=None, uv_scale: float = 1.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    if bevel > 0:
        add_bevel(obj, width=bevel, segments=2)
        apply_modifiers(obj)
    set_smooth(obj, True)
    uv_box_project(obj, scale=uv_scale)
    if mat:
        assign_material(obj, mat)
    return obj


def create_cylinder(name: str, radius: float, depth: float, loc: tuple = (0, 0, 0), rot: tuple = (0, 0, 0), segs: int = 20, bevel: float = 0.008, mat=None, uv_scale: float = 1.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    if bevel > 0:
        add_bevel(obj, width=bevel, segments=2)
        apply_modifiers(obj)
    set_smooth(obj, True)
    uv_box_project(obj, scale=uv_scale)
    if mat:
        assign_material(obj, mat)
    return obj


def create_cone(name: str, r1: float, r2: float, depth: float, loc: tuple = (0, 0, 0), rot: tuple = (0, 0, 0), segs: int = 16, mat=None, uv_scale: float = 1.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    set_smooth(obj, True)
    uv_box_project(obj, scale=uv_scale)
    if mat:
        assign_material(obj, mat)
    return obj


def create_uv_sphere(name: str, radius: float, loc: tuple = (0, 0, 0), scale: tuple = (1, 1, 1), segs: int = 20, rings: int = 14, mat=None, uv_scale: float = 1.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    set_smooth(obj, True)
    uv_box_project(obj, scale=uv_scale)
    if mat:
        assign_material(obj, mat)
    return obj


def create_torus_ring(name: str, major_r: float, minor_r: float, loc: tuple = (0, 0, 0), rot: tuple = (0, 0, 0), segs: int = 24, ring_segs: int = 10, mat=None):
    bm = bmesh.new()
    for i in range(segs):
        theta0 = 2.0 * math.pi * i / segs
        c0, s0 = math.cos(theta0), math.sin(theta0)
        for j in range(ring_segs):
            phi0 = 2.0 * math.pi * j / ring_segs
            r = major_r + minor_r * math.cos(phi0)
            z = minor_r * math.sin(phi0)
            bm.verts.new((r * c0, r * s0, z))
    bm.verts.ensure_lookup_table()
    for i in range(segs):
        ni = (i + 1) % segs
        for j in range(ring_segs):
            nj = (j + 1) % ring_segs
            v00 = bm.verts[i * ring_segs + j]
            v10 = bm.verts[ni * ring_segs + j]
            v11 = bm.verts[ni * ring_segs + nj]
            v01 = bm.verts[i * ring_segs + nj]
            bm.faces.new((v00, v10, v11, v01))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    set_smooth(obj, True)
    uv_box_project(obj, scale=2.0)
    if mat:
        assign_material(obj, mat)
    return obj


def compute_world_bounds(objs) -> tuple[Vector, Vector]:
    """Returns (min_vec, max_vec) in Blender world space across all mesh objects."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for obj in objs:
        if obj.type != 'MESH':
            continue
        oe = obj.evaluated_get(depsgraph)
        mw = oe.matrix_world
        for v in oe.bound_box:
            wv = mw @ Vector(v)
            mn.x = min(mn.x, wv.x)
            mn.y = min(mn.y, wv.y)
            mn.z = min(mn.z, wv.z)
            mx.x = max(mx.x, wv.x)
            mx.y = max(mx.y, wv.y)
            mx.z = max(mx.z, wv.z)
    return mn, mx


def shift_objects_pivot(objs, mount_type: str = "floor"):
    """
    Shifts root objects so the asset obeys the exact pivot contract:
      - floor / tabletop: bottom-center -> (0, 0, 0), minZ = 0
      - wall: back-center at Y=0 (glTF Z=0), minY = 0
      - ceiling: top-center at Z=0 (glTF Y=0), maxZ = 0
    """
    meshes = [o for o in objs if o.type == 'MESH']
    if not meshes:
        return Vector((0, 0, 0)), Vector((0, 0, 0))
    mn, mx = compute_world_bounds(meshes)
    cx = 0.5 * (mn.x + mx.x)
    cy = 0.5 * (mn.y + mx.y)
    cz = 0.5 * (mn.z + mx.z)

    if mount_type in ("floor", "tabletop"):
        offset = Vector((-cx, -cy, -mn.z))
    elif mount_type == "wall":
        # Back face sits at Blender Y=0 (glTF Z=0), centered in X and Z
        offset = Vector((-cx, -mn.y, -cz))
    elif mount_type == "ceiling":
        # Top center sits at Blender Z=0 (glTF Y=0)
        offset = Vector((-cx, -cy, -mx.z))
    else:
        offset = Vector((0, 0, 0))

    # Only shift top-level objects (those without a parent in objs)
    obj_set = set(objs)
    for o in objs:
        if o.parent not in obj_set:
            o.location += offset

    bpy.context.view_layer.update()
    mn2, mx2 = compute_world_bounds(meshes)
    return mn2, mx2


def export_glb(objs, out_path: str, mount_type: str = "floor", apply_pivot: bool = True, surface_z: float | None = None):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    if apply_pivot:
        mn, mx = shift_objects_pivot(objs, mount_type=mount_type)
        # If surface_z was measured before pivot shift, adjust relative to min_z?
        # Better: callers specify surface_z AFTER pivot shift or pass surface_obj!
    else:
        mn, mx = compute_world_bounds([o for o in objs if o.type == 'MESH'])

    # Select objects to export
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_animations=True,
        export_nla_strips=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
        export_normals=True,
        export_tangents=False,
        export_texcoords=True,
    )

    # Convert Blender bounds (X, Y, Z) -> glTF bounds [w, h, d] = [sizeX, sizeZ, sizeY]
    size = mx - mn
    bounds_gltf = [round(size.x, 4), round(size.z, 4), round(size.y, 4)]

    # Collect unique customizable material names present
    mat_names = []
    for o in objs:
        if o.type == 'MESH':
            for m in o.data.materials:
                if m and m.name not in mat_names:
                    mat_names.append(m.name)

    # Collect animation names
    anim_names = []
    for o in objs:
        if o.animation_data:
            for track in o.animation_data.nla_tracks:
                if track.name not in anim_names:
                    anim_names.append(track.name)
            if o.animation_data.action and o.animation_data.action.name not in anim_names:
                anim_names.append(o.animation_data.action.name)

    meta = {
        "bounds": bounds_gltf,
        "min_gltf": [round(mn.x, 4), round(mn.z, 4), round(-mx.y, 4)],
        "max_gltf": [round(mx.x, 4), round(mx.z, 4), round(-mn.y, 4)],
        "materials": mat_names,
        "animations": anim_names,
    }
    if surface_z is not None:
        meta["surfaceY"] = round(surface_z, 4)

    print(f"Exported {out_path} | bounds={bounds_gltf} | mats={mat_names} | anims={anim_names}")
    return meta
