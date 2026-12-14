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
        arr = np.empty(len(img.pixels), dtype=np.float32)
        img.pixels.foreach_get(arr)
        arr = arr.reshape((-1, 4))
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


def make_face_atlas_material(
    name: str,
    atlas_path: str,
    emission_path: str | None = None,
    emission_strength: float = 3.2,
):
    """Creates a clean transparent 2D decal-atlas material (alphaMode=BLEND) for Roblox-style face meshes."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.blend_method = 'BLEND'
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Metallic"].default_value = 0.0

    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = _load_image_cached(atlas_path, 'sRGB')
    t_alb.extension = 'CLIP'
    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_alb.outputs["Alpha"], bsdf.inputs["Alpha"])

    if emission_path and os.path.exists(emission_path):
        t_em = nt.nodes.new("ShaderNodeTexImage")
        t_em.image = _load_image_cached(emission_path, 'sRGB')
        t_em.extension = 'CLIP'
        nt.links.new(t_em.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    return mat


def make_skin_material(name: str, skin_path: str):
    """Clean smooth matte-satin skin material from solid skin PNG."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.56
    bsdf.inputs["Metallic"].default_value = 0.0
    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = _load_image_cached(skin_path, 'sRGB')
    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_hair_material(name: str, color: tuple = (0.18, 0.13, 0.10), roughness: float = 0.72):
    """Smooth matte stylized hair material without plastic glare or fabric noise."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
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


def create_lathe_profile(name: str, profile_rz: list[tuple[float, float]], loc: tuple = (0, 0, 0), rot: tuple = (0, 0, 0), segs: int = 24, mat=None, uv_scale: float = 1.5):
    """Revolves a 2D (radius, z) profile cleanly around Z. Endpoints with r<=1e-4 merge to a pole."""
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        if r <= 1e-4:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
        else:
            row = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                row.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z)))
            rings.append(row)

    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        if len(r0) == 1 and len(r1) == segs:
            c = r0[0]
            for i in range(segs):
                bm.faces.new((c, r1[i], r1[(i + 1) % segs]))
        elif len(r0) == segs and len(r1) == 1:
            c = r1[0]
            for i in range(segs):
                bm.faces.new((r0[i], c, r0[(i + 1) % segs]))
        elif len(r0) == segs and len(r1) == segs:
            for i in range(segs):
                ni = (i + 1) % segs
                bm.faces.new((r0[i], r1[i], r1[ni], r0[ni]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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


def create_tube_path(name: str, pts_r: list[tuple[float, float, float, float]], segs: int = 12, cap_ends: bool = True, mat=None, uv_scale: float = 2.0):
    """Sweeps a smooth circular cross-section along 3D polyline [(x, y, z, r), ...]."""
    bm = bmesh.new()
    pts = [Vector((p[0], p[1], p[2])) for p in pts_r]
    rads = [p[3] for p in pts_r]
    n_pts = len(pts)

    prev_t = (pts[1] - pts[0]).normalized()
    up = Vector((0, 0, 1)) if abs(prev_t.z) < 0.9 else Vector((1, 0, 0))
    n_vec = prev_t.cross(up).normalized()
    b_vec = prev_t.cross(n_vec).normalized()

    rings = []
    for i in range(n_pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
            if t.length < 1e-6:
                t = prev_t
        q = prev_t.rotation_difference(t)
        n_vec = (q @ n_vec).normalized()
        b_vec = t.cross(n_vec).normalized()
        prev_t = t

        r = rads[i]
        row = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            offset = (n_vec * math.cos(a) + b_vec * math.sin(a)) * r
            row.append(bm.verts.new(pts[i] + offset))
        rings.append(row)

    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))

    if cap_ends:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    set_smooth(obj, True)
    uv_box_project(obj, scale=uv_scale)
    if mat:
        assign_material(obj, mat)
    return obj


def create_cushion_mesh(name: str, size: tuple, loc: tuple = (0, 0, 0), crown: float = 0.018, mat=None, uv_scale: float = 1.2):
    """Creates a plump rounded cushion/pillow/duvet with soft crowned center and smooth beveled corners."""
    obj = create_box(name, size, loc=loc, bevel=min(size) * 0.28, mat=mat, uv_scale=uv_scale)
    if crown != 0.0:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        hx = max(0.01, size[0] * 0.5)
        hy = max(0.01, size[1] * 0.5)
        for v in bm.verts:
            if v.co.z > 0:
                nx = max(0.0, 1.0 - (v.co.x / hx) ** 2)
                ny = max(0.0, 1.0 - (v.co.y / hy) ** 2)
                v.co.z += crown * (nx * ny)
        bm.to_mesh(obj.data)
        bm.free()
    set_smooth(obj, True)
    uv_box_project(obj, scale=uv_scale)
    return obj


def create_loft_profiles(
    name: str,
    sections: list[tuple[float, float, float, float, float, float]],
    segs: int = 24,
    cap_bottom: bool = True,
    cap_top: bool = True,
    mat=None,
    uv_scale: float = 1.5,
):
    """
    Lofts smooth superellipse cross-sections [(cx, cy, z, rx, ry, power), ...].
    power=2.0 gives a smooth ellipse; power=2.8..3.4 gives a tailored rounded-rect silhouette.
    """
    bm = bmesh.new()
    rings = []
    for cx, cy, z, rx, ry, pwr in sections:
        row = []
        exp = 2.0 / max(1.0, pwr)
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            x = cx + math.copysign(abs(ca) ** exp, ca) * rx
            y = cy + math.copysign(abs(sa) ** exp, sa) * ry
            row.append(bm.verts.new((x, y, z)))
        rings.append(row)

    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    if cap_bottom and len(rings) > 0:
        cx, cy, z, _, _, _ = sections[0]
        c_bot = bm.verts.new((cx, cy, z - 0.002))
        r0 = rings[0]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((c_bot, r0[ni], r0[i]))

    if cap_top and len(rings) > 0:
        cx, cy, z, _, _, _ = sections[-1]
        c_top = bm.verts.new((cx, cy, z + 0.002))
        rt = rings[-1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((c_top, rt[i], rt[ni]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    set_smooth(obj, True)
    uv_box_project(obj, scale=uv_scale)
    if mat:
        assign_material(obj, mat)
    return obj


def create_hair_strand(
    name: str,
    pts_w_h: list[tuple[float, float, float, float, float]],
    segs: int = 10,
    mat=None,
):
    """
    Sweeps a tapered almond-shaped stylized hair lock along 3D points [(x, y, z, width, thickness), ...].
    Gives crisp pointed ribbon tips and clean stylized silhouette.
    """
    bm = bmesh.new()
    pts = [Vector((p[0], p[1], p[2])) for p in pts_w_h]
    ws = [p[3] for p in pts_w_h]
    hs = [p[4] for p in pts_w_h]
    n_pts = len(pts)

    prev_t = (pts[1] - pts[0]).normalized()
    up_ref = Vector((0, 0, 1)) if abs(prev_t.z) < 0.88 else Vector((0, 1, 0))
    n_vec = prev_t.cross(up_ref).normalized()
    b_vec = prev_t.cross(n_vec).normalized()

    rings = []
    for i in range(n_pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
            if t.length < 1e-6:
                t = prev_t
        q = prev_t.rotation_difference(t)
        n_vec = (q @ n_vec).normalized()
        b_vec = t.cross(n_vec).normalized()
        prev_t = t

        w, h = max(0.0005, ws[i]), max(0.0005, hs[i])
        row = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            # Almond cross-section: sharp side edges, plump center ridge
            ca, sa = math.cos(a), math.sin(a)
            off = n_vec * (ca * w) + b_vec * (sa * abs(sa) ** 0.35 * h)
            row.append(bm.verts.new(pts[i] + off))
        rings.append(row)

    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    set_smooth(obj, True)
    uv_box_project(obj, scale=2.0)
    if mat:
        assign_material(obj, mat)
    return obj


def create_rounded_head(name: str, head_center: tuple, radius: float = 0.092, height: float = 0.214, scale: tuple = (1.0, 1.0, 1.0), mat=None):
    """
    Creates a smooth, proportionally sculpted stylized Roblox/comic head
    with softly tapered jawline, rounded cheeks, and domed cranium (zero cylindrical tin-can walls).
    """
    cx, cy, cz = head_center
    w = radius * scale[0]
    d = (radius * 1.06) * scale[1]
    hh = (height * 0.5) * scale[2]
    sections = [
        (cx, cy + d * 0.10, cz - hh * 0.96, w * 0.28, d * 0.28, 2.0),
        (cx, cy + d * 0.08, cz - hh * 0.84, w * 0.62, d * 0.64, 2.1),
        (cx, cy + d * 0.05, cz - hh * 0.62, w * 0.86, d * 0.88, 2.15),
        (cx, cy + d * 0.02, cz - hh * 0.30, w * 0.98, d * 0.97, 2.2),
        (cx, cy + d * 0.00, cz + hh * 0.12, w * 1.00, d * 1.00, 2.2),
        (cx, cy - d * 0.03, cz + hh * 0.52, w * 0.95, d * 0.96, 2.15),
        (cx, cy - d * 0.05, cz + hh * 0.78, w * 0.76, d * 0.80, 2.05),
        (cx, cy - d * 0.06, cz + hh * 0.94, w * 0.42, d * 0.46, 2.0),
        (cx, cy - d * 0.06, cz + hh * 1.00, w * 0.10, d * 0.12, 2.0),
    ]
    obj = create_loft_profiles(name, sections, segs=36, cap_bottom=True, cap_top=True, mat=mat, uv_scale=2.0)
    return obj


def create_face_overlay_mesh(
    name: str,
    head_obj,
    head_center: Vector,
    atlas_cols: int,
    atlas_rows: int,
    col: int,
    row: int,
    cell_frac: float,
    mat,
    z_offset: float = -0.010,
    half_angle_deg: float = 42.0,
    half_height: float = 0.098,
    offset_normal: float = 0.0022,
):
    """
    Creates a curved decal mesh molded 2.2mm proud of the front of `head_obj`,
    UV-mapped to a specific cell (col, row) of a pure-2D Roblox expression atlas.
    Its object origin is set to `head_center` so scaling inactive expressions to 0.0001 shrinks cleanly inside the head.
    """
    nx, nz = 16, 12
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    deps = bpy.context.evaluated_depsgraph_get()
    head_eval = head_obj.evaluated_get(deps)
    inv_mw = head_obj.matrix_world.inverted()

    u_center = (col + 0.5) / float(atlas_cols)
    v_center = 1.0 - (row + 0.5) / float(atlas_rows)
    half_uv = cell_frac * 0.5

    verts_grid = []
    for iz in range(nz + 1):
        vz = -1.0 + 2.0 * (iz / float(nz))
        row_verts = []
        for ix in range(nx + 1):
            ux = -1.0 + 2.0 * (ix / float(nx))
            ang = math.radians(ux * half_angle_deg)
            world_probe = Vector((
                head_center.x + math.sin(ang) * 0.28,
                head_center.y + math.cos(ang) * 0.28,
                head_center.z + z_offset + vz * half_height,
            ))
            world_target = Vector((
                head_center.x,
                head_center.y,
                head_center.z + z_offset + vz * half_height,
            ))
            ray_orig = inv_mw @ world_probe
            ray_dir = ((inv_mw @ world_target) - ray_orig).normalized()
            hit, loc_local, norm_local, _ = head_eval.ray_cast(ray_orig, ray_dir)
            if hit:
                world_hit = head_obj.matrix_world @ loc_local
                world_norm = (head_obj.matrix_world.to_3x3() @ norm_local).normalized()
                world_pt = world_hit + world_norm * offset_normal
            else:
                ok, loc_local, norm_local, _ = head_eval.closest_point_on_mesh(ray_orig)
                world_hit = head_obj.matrix_world @ loc_local
                world_norm = (head_obj.matrix_world.to_3x3() @ norm_local).normalized()
                world_pt = world_hit + world_norm * offset_normal

            # Local coordinate relative to object origin (head_center)
            v = bm.verts.new(world_pt - head_center)
            row_verts.append((v, ux, vz))
        verts_grid.append(row_verts)

    for iz in range(nz):
        for ix in range(nx):
            v00, ux00, vz00 = verts_grid[iz][ix]
            v10, ux10, vz10 = verts_grid[iz][ix + 1]
            v11, ux11, vz11 = verts_grid[iz + 1][ix + 1]
            v01, ux01, vz01 = verts_grid[iz + 1][ix]
            face = bm.faces.new((v00, v10, v11, v01))
            uvs = [
                (u_center + ux00 * half_uv, v_center + vz00 * half_uv),
                (u_center + ux10 * half_uv, v_center + vz10 * half_uv),
                (u_center + ux11 * half_uv, v_center + vz11 * half_uv),
                (u_center + ux01 * half_uv, v_center + vz01 * half_uv),
            ]
            for loop, uv in zip(face.loops, uvs):
                loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = head_center
    set_smooth(obj, True)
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
        offset = Vector((-cx, -mn.y, -cz))
    elif mount_type == "ceiling":
        offset = Vector((-cx, -cy, -mx.z))
    else:
        offset = Vector((0, 0, 0))

    obj_set = set(objs)
    for o in objs:
        if o.parent not in obj_set:
            o.location += offset

    bpy.context.view_layer.update()
    mn2, mx2 = compute_world_bounds(meshes)
    return mn2, mx2


def export_glb(objs, out_path: str, mount_type: str = "floor", apply_pivot: bool = True, surface_z: float | None = None, face_expressions: list[str] | None = None):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    if apply_pivot:
        mn, mx = shift_objects_pivot(objs, mount_type=mount_type)
    else:
        mn, mx = compute_world_bounds([o for o in objs if o.type == 'MESH'])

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
        export_extras=True,
    )

    size = mx - mn
    bounds_gltf = [round(size.x, 4), round(size.z, 4), round(size.y, 4)]

    mat_names = []
    for o in objs:
        if o.type == 'MESH':
            for m in o.data.materials:
                if m and m.name not in mat_names:
                    mat_names.append(m.name)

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
    if face_expressions is not None:
        meta["faceExpressions"] = face_expressions

    print(f"Exported {out_path} | bounds={bounds_gltf} | mats={mat_names} | anims={anim_names}")
    return meta
