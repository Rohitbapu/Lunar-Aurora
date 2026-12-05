"""Procedural stylised 3D builder for the Monolithic Elephant (Pancha Rathas, Mahabalipuram).

Builds one unified watertight carved granite sculpture by merging anatomical forms via
Blender Voxel Remesh + Smooth + Decimate (preserving continuous sculpted limbs, broad fan ears,
integrated cranial dome, recessed uncarved rock web under the belly, and chamfered granite plinth).

Dimensions (APPROXIMATE - measured proportionally against Wikimedia references
Elephant_Mahabalipuram.jpg, CinqRathaElephant_(2).jpg, WUS01916.jpg):
- Total height ~2.80 m (plinth 0.34 m + elephant ~2.46 m), total length ~3.35 m, ear span ~1.88 m.
"""

import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

COL_PLINTH = (0.39, 0.285, 0.19, 1.0)
COL_ROCK_WEB = (0.31, 0.225, 0.15, 1.0)
COL_BODY = (0.48, 0.355, 0.235, 1.0)
COL_HEAD = (0.53, 0.395, 0.265, 1.0)
COL_SHADOW = (0.24, 0.175, 0.115, 1.0)


def _loft_sections(bm, sections, segs=18, cap_ends=True):
    rings = []
    for cx, cy, cz, rx, rzt, rzb in sections:
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            pz = cz + sa * (rzt if sa >= 0 else rzb)
            ring.append(bm.verts.new((cx + ca * rx, cy, pz)))
        rings.append(ring)
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    if cap_ends:
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            mv = bm.verts.new(sum((v.co for v in ring), Vector((0, 0, 0))) / len(ring))
            for i in range(segs):
                j = (i + 1) % segs
                bm.faces.new((mv, ring[j], ring[i]) if rev else (mv, ring[i], ring[j]))


def _add_ellipsoid(bm, cx, cy, cz, rx, ry, rz, subdiv=2):
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in ret["verts"]:
        v.co.x = cx + v.co.x * rx
        v.co.y = cy + v.co.y * ry
        v.co.z = cz + v.co.z * rz


def _add_pillar_leg(bm, x, y, z0, z1, r_pad, r_ankle, r_mid, r_top, segs=16):
    levels = [
        (z0, r_pad),
        (z0 + 0.08, r_pad * 1.04),
        (z0 + 0.20, r_ankle),
        (z0 + (z1 - z0) * 0.50, r_mid),
        (z1 - 0.14, r_top),
        (z1, r_top * 1.08),
    ]
    rings = []
    for zz, rr in levels:
        rings.append([bm.verts.new((x + math.cos(2 * math.pi * i / segs) * rr, y + math.sin(2 * math.pi * i / segs) * rr, zz)) for i in range(segs)])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def _add_swept_trunk(bm):
    # Flows boldly forward from forehead face (-0.98) down in front of the legs (clear separation!) to curl back on plinth
    pts = [
        (-0.88, 2.08, 0.28, 0.30, 56),
        (-1.12, 1.88, 0.24, 0.26, 34),
        (-1.24, 1.60, 0.21, 0.23, 14),
        (-1.29, 1.26, 0.18, 0.20, 4),
        (-1.30, 0.90, 0.16, 0.18, 0),
        (-1.26, 0.58, 0.15, 0.17, -10),
        (-1.18, 0.42, 0.15, 0.16, -38),
        (-1.02, 0.40, 0.13, 0.14, -75),
    ]
    segs = 14
    rings = []
    for py, pz, rx, ry, tilt_deg in pts:
        tilt = math.radians(tilt_deg)
        ct, st = math.cos(tilt), math.sin(tilt)
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            lx = math.cos(a) * rx
            ly_loc = math.sin(a) * ry
            ring.append(bm.verts.new((lx, py + ly_loc * ct, pz - ly_loc * st)))
        rings.append(ring)
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    mv0 = bm.verts.new(sum((v.co for v in rings[0]), Vector((0, 0, 0))) / segs)
    mv1 = bm.verts.new(sum((v.co for v in rings[-1]), Vector((0, 0, 0))) / segs)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((mv0, rings[0][j], rings[0][i]))
        bm.faces.new((mv1, rings[-1][i], rings[-1][j]))


def _add_fan_ear(bm, sx):
    """Add wide forward-flaring Pallava granite fan ear extending ~0.92 m from midline."""
    # Measured from elephant_front_grid: ear top y=13% (~2.48m), widest shoulder x=±0.94m at z=2.12m, lower lobe z=1.50m
    # Built as a sculpted multi-section wedge/fan flared outward in X and cupped slightly forward in Y
    contour = [
        (0.38, -0.82, 2.34),
        (0.64, -0.78, 2.40),
        (0.86, -0.72, 2.24),
        (0.92, -0.66, 1.96),
        (0.84, -0.66, 1.66),
        (0.64, -0.70, 1.46),
        (0.46, -0.74, 1.48),
        (0.38, -0.78, 1.72),
    ]
    vf = [bm.verts.new((sx * x, y - 0.08, z)) for x, y, z in contour]
    vb = [bm.verts.new((sx * x, y + 0.10, z)) for x, y, z in contour]
    if sx < 0:
        vf, vb = list(reversed(vf)), list(reversed(vb))
    bm.faces.new(vf)
    bm.faces.new(list(reversed(vb)))
    n = len(contour)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vb[i], vb[j], vf[j], vf[i]))


def build_elephant_scene():
    bm = bmesh.new()

    # 1. Spine + rounded barrel body + massive monolithic hindquarters reaching cleanly to plinth
    # Look at elephant_side_ref_grid: rear drop sits vertically near y=+1.32m all the way to plinth!
    torso = [
        (0.0, 1.34, 1.15, 0.34, 0.62, 0.80),   # rear buttress descending smoothly behind hind legs
        (0.0, 1.18, 1.56, 0.62, 0.64, 1.05),   # broad rump arch
        (0.0, 0.82, 1.76, 0.72, 0.68, 0.78),   # hindquarter
        (0.0, 0.28, 1.84, 0.75, 0.68, 0.68),   # broad barrel ribcage
        (0.0, -0.26, 1.88, 0.72, 0.66, 0.66),  # massive shoulders
        (0.0, -0.64, 1.98, 0.56, 0.62, 0.56),  # short muscular Pallava neck
        (0.0, -0.92, 2.02, 0.44, 0.52, 0.46),  # upper snout/cheek transition
    ]
    _loft_sections(bm, torso, segs=20, cap_ends=True)

    # Smooth broad low-domed skull (gentle integrated bilateral swell, zero bulging frog eyes!)
    _add_ellipsoid(bm, 0.0, -0.80, 2.34, rx=0.46, ry=0.40, rz=0.38, subdiv=3)
    for sx in (-0.17, 0.17):
        _add_ellipsoid(bm, sx, -0.82, 2.52, rx=0.22, ry=0.26, rz=0.20, subdiv=2)

    # Rear tail/haunch stone fillet connecting cleanly down onto rock plinth (matching WUS01916 side view)
    ret_tail = bmesh.ops.create_cube(bm, size=1.0)
    for v in ret_tail["verts"]:
        v.co.x *= 0.46
        v.co.y = 1.24 + v.co.y * 0.32
        v.co.z = 0.32 + (v.co.z + 0.5) * 1.05

    # 2. Four sturdy columnar legs slightly wider apart so trunk separates cleanly in front view
    _add_pillar_leg(bm, -0.43, -0.46, 0.32, 1.86, r_pad=0.35, r_ankle=0.26, r_mid=0.27, r_top=0.34)
    _add_pillar_leg(bm, 0.43, -0.46, 0.32, 1.86, r_pad=0.35, r_ankle=0.26, r_mid=0.27, r_top=0.34)
    _add_pillar_leg(bm, -0.40, 0.96, 0.32, 1.80, r_pad=0.34, r_ankle=0.25, r_mid=0.26, r_top=0.34)
    _add_pillar_leg(bm, 0.40, 0.96, 0.32, 1.80, r_pad=0.34, r_ankle=0.25, r_mid=0.26, r_top=0.34)

    # 3. Trunk + wide scalloped fan ears + subtle carved cheek tusk-ridge swells
    _add_swept_trunk(bm)
    _add_fan_ear(bm, -1.0)
    _add_fan_ear(bm, 1.0)
    for sx in (-0.28, 0.28):
        _add_ellipsoid(bm, sx, -1.00, 1.72, rx=0.14, ry=0.14, rz=0.16, subdiv=2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    raw_mesh = bpy.data.meshes.new("Elephant_Raw")
    bm.to_mesh(raw_mesh)
    bm.free()

    obj = bpy.data.objects.new("Elephant_Sculpt", raw_mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj

    obj.data.remesh_voxel_size = 0.038
    obj.data.remesh_mode = "VOXEL"
    bpy.ops.object.voxel_remesh()

    sm = obj.modifiers.new("SmoothStone", "SMOOTH")
    sm.factor = 0.65
    sm.iterations = 5
    bpy.ops.object.modifier_apply(modifier=sm.name)

    dec = obj.modifiers.new("DecimateTarget", "DECIMATE")
    dec.ratio = 0.22
    bpy.ops.object.modifier_apply(modifier=dec.name)

    # Uniform smooth sandstone granite gradient (zero blotchy face warpaint!)
    bm_final = bmesh.new()
    bm_final.from_mesh(obj.data)
    for f in bm_final.faces:
        f.smooth = True

    cl = bm_final.loops.layers.color.new("Col")
    for f in bm_final.faces:
        cz = sum(v.co.z for v in f.verts) / len(f.verts)
        t = max(0.0, min(1.0, (cz - 0.5) / 2.0))
        col = (
            COL_BODY[0] + (COL_HEAD[0] - COL_BODY[0]) * t,
            COL_BODY[1] + (COL_HEAD[1] - COL_BODY[1]) * t,
            COL_BODY[2] + (COL_HEAD[2] - COL_BODY[2]) * t,
            1.0,
        )
        for l in f.loops:
            l[cl] = col

    # Recessed rough rock curtain between front & rear legs (Pallava unfinished boulder bridge)
    ret_web = bmesh.ops.create_cube(bm_final, size=1.0)
    for v in ret_web["verts"]:
        v.co.x *= 0.56
        v.co.y = 0.24 + v.co.y * 1.15
        v.co.z = 0.34 + (v.co.z + 0.5) * 1.02
    for f in {f for v in ret_web["verts"] for f in v.link_faces}:
        f.smooth = False
        for l in f.loops:
            l[cl] = COL_ROCK_WEB

    # Carved chamfered oval granite plinth (0.00 -> 0.35 m)
    ret_p = bmesh.ops.create_cone(bm_final, cap_ends=True, cap_tris=False, segments=16, radius1=1.84, radius2=1.70, depth=0.35)
    for v in ret_p["verts"]:
        v.co.x *= 0.62
        v.co.y *= 1.02
        v.co.z += 0.175
    for f in {f for v in ret_p["verts"] for f in v.link_faces}:
        f.smooth = False
        for l in f.loops:
            l[cl] = COL_PLINTH

    bmesh.ops.recalc_face_normals(bm_final, faces=bm_final.faces)
    bmesh.ops.triangulate(bm_final, faces=bm_final.faces)

    out_mesh = bpy.data.meshes.new("Monolithic_Elephant_Mesh")
    bm_final.to_mesh(out_mesh)
    bm_final.free()
    out_mesh.update()

    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(raw_mesh)

    out_obj = bpy.data.objects.new("Monolithic_Elephant", out_mesh)
    bpy.context.scene.collection.objects.link(out_obj)
    return out_obj


def _create_granite_material():
    mat = bpy.data.materials.new(name="Pallava_Granite_Stylised")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Col"
    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _look_at(obj, eye, target):
    rot_quat = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y")
    obj.location = eye
    obj.rotation_euler = rot_quat.to_euler()


def render_previews(preview_dir):
    os.makedirs(preview_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items else "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.76, 0.85, 0.96, 1.0)
        bg.inputs["Strength"].default_value = 0.78
    for name, eng, col, rot in (
        ("KeySun", 3.2, (1.0, 0.94, 0.84), (48, 15, -38)),
        ("SkyFill", 1.1, (0.72, 0.84, 1.0), (65, 0, 145)),
    ):
        ld = bpy.data.lights.new(name=name, type="SUN")
        ld.energy, ld.color = eng, col
        lo = bpy.data.objects.new(name=name, object_data=ld)
        scene.collection.objects.link(lo)
        lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot), "XYZ")
    cd = bpy.data.cameras.new("PreviewCam")
    cd.lens = 45.0
    cam = bpy.data.objects.new("PreviewCam", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    target = (0.0, 0.15, 1.38)
    views = {
        "front.png": (0.0, -7.2, 1.55),
        "three_quarter.png": (5.4, -5.4, 2.2),
        "side.png": (7.4, 0.15, 1.55),
        "top.png": (0.0, -2.5, 7.6),
    }
    for fname, eye in views.items():
        _look_at(cam, eye, target)
        scene.render.filepath = os.path.join(preview_dir, fname)
        bpy.ops.render.render(write_still=True)
        print(f"[Preview] Rendered {fname}")


def export_glb(output_path):
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    rna_props = bpy.ops.export_scene.gltf.get_rna_type().properties
    kwargs = {
        "filepath": os.path.abspath(output_path),
        "export_format": "GLB",
        "use_selection": True,
        "export_yup": True,
        "export_apply": True,
        "export_materials": "EXPORT",
        "export_normals": True,
        "export_draco_mesh_compression_enable": True,
        "export_draco_mesh_compression_level": 6,
    }
    if "export_vertex_color" in rna_props:
        enum_ids = [item.identifier for item in rna_props["export_vertex_color"].enum_items]
        for pref in ("MATERIAL", "ACTIVE", "ALL"):
            if pref in enum_ids:
                kwargs["export_vertex_color"] = pref
                break
    bpy.ops.export_scene.gltf(**kwargs)
    print(f"[Export GLB] {output_path} ({os.path.getsize(output_path)} bytes)")


def export_fbx(fbx_path):
    os.makedirs(os.path.dirname(os.path.abspath(fbx_path)), exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=os.path.abspath(fbx_path),
        use_selection=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=True,
    )
    print(f"[Export FBX] {fbx_path} ({os.path.getsize(fbx_path)} bytes)")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--output", default="")
    p.add_argument("--fbx-output", default="")
    p.add_argument("--preview-dir", default="")
    args = p.parse_args(argv)

    _clear_scene()
    obj = build_elephant_scene()
    obj.data.materials.append(_create_granite_material())
    mesh = obj.data

    tri_count = sum(len(poly.vertices) - 2 for poly in mesh.polygons)
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    print(f"[Stats] Elephant Triangles: {tri_count}, Vertices: {len(mesh.vertices)}, Materials: 1")
    print(f"[Stats] glTF (+Y up, +Z front) BBox: X[{min(xs):.3f}, {max(xs):.3f}] Y[{min(zs):.3f}, {max(zs):.3f}] Z[{-max(ys):.3f}, {-min(ys):.3f}]")

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if args.output:
        export_glb(args.output)
    if args.fbx_output:
        export_fbx(args.fbx_output)
    if args.preview_dir:
        render_previews(args.preview_dir)


if __name__ == "__main__":
    main()
