"""Procedural stylised 3D builder for Draupadi Ratha (Pancha Rathas, Mahabalipuram).

Generates Draco-compressed .glb (+Y up, +Z front, origin base center Y>=0) and optional FBX/previews.
Ground-truth dimension anchors:
- OSM way/576022681 shared platform polygon: 4.335 m x 4.976 m envelope
- Wikipedia (Draupadi Ratha): exterior dimensions 11 x 11 ft (3.4 m x 3.4 m), height 18 ft (5.5 m),
  square hut plan with curved thatched-roof bangla cupola, four-step entrance staircase, corner pilasters,
  recessed dwarapalika guardian panels on facade, and Durga panels on outer walls
- Secondary moldings, bracket overhangs, stair widths, and cupola curvature are APPROXIMATE values measured
  visually from Wikimedia Commons references (Draupathi Ratha - 3.jpg, CinqRathaDraupadi.jpg).
"""

import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

COL_PLINTH = (0.40, 0.295, 0.20, 1.0)
COL_PLINTH_RECESS = (0.31, 0.225, 0.15, 1.0)
COL_SHADOW = (0.18, 0.13, 0.09, 1.0)
COL_WALL = (0.46, 0.34, 0.225, 1.0)
COL_PILLAR = (0.50, 0.375, 0.25, 1.0)
COL_CORNICE = (0.55, 0.415, 0.28, 1.0)
COL_SHRINE = (0.50, 0.37, 0.25, 1.0)
COL_ROOF = (0.57, 0.43, 0.295, 1.0)


def _add_box(bm, color_layer, cx, cy, z0, z1, sx, sy, col, chamfer=0.0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    for v in verts:
        v.co.x = cx + v.co.x * sx
        v.co.y = cy + v.co.y * sy
        v.co.z = z0 + (v.co.z + 0.5) * (z1 - z0)
    if chamfer > 0.0 and sx > 2.5 * chamfer and sy > 2.5 * chamfer and (z1 - z0) > 2.5 * chamfer:
        edges = list({e for v in verts for e in v.link_edges})
        bev = bmesh.ops.bevel(bm, geom=edges, offset=chamfer, segments=1, affect="EDGES", clamp_overlap=True)
        faces = list({f for v in bev["verts"] for f in v.link_faces} | {f for v in verts if v.is_valid for f in v.link_faces})
    else:
        faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.smooth = False
        for l in f.loops:
            l[color_layer] = col
    return faces


def _add_relief_figure(bm, color_layer, cx, cy, z0, h, yaw):
    """Add simplified upright guardian/deity relief silhouette facing outward at angle yaw (proper vertex color on every face)."""
    rot = Matrix.Rotation(yaw, 4, "Z")
    bp = Vector((cx, cy, z0))

    def part(lx, ly, lz0, lz1, wx, dy, col):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        for v in ret["verts"]:
            p = Vector((lx + v.co.x * wx, ly + v.co.y * dy, lz0 + (v.co.z + 0.5) * (lz1 - lz0)))
            v.co = bp + (rot @ Vector((p.x, p.y, 0.0))) + Vector((0.0, 0.0, p.z))
        faces = list({f for v in ret["verts"] for f in v.link_faces})
        for f in faces:
            f.smooth = False
            for l in f.loops:
                l[color_layer] = col

    part(0.0, 0.02, 0.0, h * 0.45, 0.24, 0.08, COL_SHRINE)
    part(0.0, 0.03, h * 0.44, h * 0.76, 0.30, 0.10, COL_SHRINE)
    part(0.0, 0.03, h * 0.76, h * 0.96, 0.17, 0.09, COL_CORNICE)


def _add_bangla_roof(bm, color_layer, z_eave, z_top):
    """Build Draupadi Ratha's signature 4-sided curvilinear bangla thatched-hut dome + corner hip scrolls."""
    # Eaves spread 4.46 m x 4.46 m tapering smoothly via rounded-square cross-sections to 0.84 m x 0.84 m flattened apex
    h_tot = z_top - z_eave
    levels = [
        (0.00, 2.24, 0.03, COL_CORNICE),  # eave flare bottom edge
        (0.08, 2.26, 0.04, COL_ROOF),
        (0.24, 2.12, 0.09, COL_ROOF),
        (0.45, 1.84, 0.14, COL_ROOF),
        (0.66, 1.44, 0.18, COL_ROOF),
        (0.84, 0.96, 0.20, COL_SHRINE),
        (0.95, 0.56, 0.22, COL_CORNICE),
        (1.00, 0.44, 0.20, COL_CORNICE),
    ]

    # Build smooth 12-point superellipse square profile per Z level (rounded corners read crisply)
    segs = 24
    rings = []
    for t, half_w, corner_round, col in levels:
        z = z_eave + t * h_tot
        ring = []
        p_exp = 2.0 + (1.0 - corner_round) * 4.5  # superellipse exponent -> square at eaves, rounder up top
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            sx = math.copysign(abs(ca) ** (2.0 / p_exp), ca) * half_w
            sy = math.copysign(abs(sa) ** (2.0 / p_exp), sa) * half_w
            ring.append(bm.verts.new((sx, sy, z)))
        rings.append((ring, col))

    for r_i in range(len(rings) - 1):
        r0, _ = rings[r_i]
        r1, c1 = rings[r_i + 1]
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.smooth = False
            for l in f.loops:
                l[color_layer] = c1

    # Underside eave soffit & small top flat cupola cap
    f_top = bm.faces.new(rings[-1][0])
    f_top.smooth = False
    for l in f_top.loops:
        l[color_layer] = COL_CORNICE

    soffit_ring = [
        bm.verts.new((-1.72, -1.72, z_eave + 0.04)),
        bm.verts.new((1.72, -1.72, z_eave + 0.04)),
        bm.verts.new((1.72, 1.72, z_eave + 0.04)),
        bm.verts.new((-1.72, 1.72, z_eave + 0.04)),
    ]
    # Connect outer rim every 6 segments to soffit quad corners cleanly
    f_sof = bm.faces.new(list(reversed(soffit_ring)))
    f_sof.smooth = False
    for l in f_sof.loops:
        l[color_layer] = COL_PLINTH_RECESS

    # Subtle lower eave-corner scroll tabs flush along roof apron corners (without vertical steps sticking up the roof)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_box(bm, color_layer, sx * 2.16, sy * 2.16, z_eave + 0.02, z_eave + 0.20, 0.24, 0.24, COL_CORNICE, chamfer=0.04)


def build_draupadi_mesh():
    """Assemble stylised Draupadi Ratha in Blender coords (+Z up, -Y front facing West entrance)."""
    bm = bmesh.new()
    color_layer = bm.loops.layers.color.new("Col")

    # 1. Ground upapitha apron + molded adhishthana shrine base (OSM way/576022681 4.34 m x 4.98 m base slab; APPROX h = 0.88 m)
    _add_box(bm, color_layer, 0.0, 0.0, 0.00, 0.18, 4.34, 4.98, COL_PLINTH, chamfer=0.05)
    _add_box(bm, color_layer, 0.0, 0.0, 0.18, 0.42, 3.88, 3.88, COL_PLINTH, chamfer=0.03)
    _add_box(bm, color_layer, 0.0, 0.0, 0.42, 0.68, 3.58, 3.58, COL_PLINTH_RECESS)
    _add_box(bm, color_layer, 0.0, 0.0, 0.68, 0.90, 3.74, 3.74, COL_PLINTH, chamfer=0.03)

    # Projecting West entrance stairway (-Y Blender / +Z glTF) with stepped treads & cheek rails
    _add_box(bm, color_layer, 0.0, -2.28, 0.18, 0.42, 0.92, 0.95, COL_PILLAR, chamfer=0.02)
    _add_box(bm, color_layer, 0.0, -2.14, 0.42, 0.66, 0.90, 0.66, COL_PILLAR, chamfer=0.02)
    _add_box(bm, color_layer, 0.0, -1.96, 0.66, 0.90, 0.90, 0.38, COL_PILLAR, chamfer=0.02)
    # Two curved stair rail cheeks
    for sx in (-0.42, 0.42):
        _add_box(bm, color_layer, sx, -2.22, 0.18, 0.72, 0.14, 0.92, COL_CORNICE, chamfer=0.03)

    # 2. Main square shrine sanctuary walls (Wikipedia 3.40 m x 3.40 m; z = 0.90 -> 3.30 m, APPROX)
    z_w0, z_w1 = 0.90, 3.30
    half_w = 1.70  # 3.40 m square

    # Hollow West entrance doorway (door opening centered X in [-0.46, +0.46], z = 0.90 -> 2.75 m)
    # Build rear core box + Left & Right front piers + Top doorway lintel block so interior sanctum shows true depth!
    _add_box(bm, color_layer, 0.0, 0.46, z_w0, z_w1, 3.40, 2.48, COL_WALL)  # back 2.48 m solid mass
    # Front -Y flanking jamb walls (Y from -1.70 to -0.78 -> depth 0.92 m)
    for sx in (-1.09, 1.09):
        _add_box(bm, color_layer, sx, -1.24, z_w0, z_w1, 1.22, 0.92, COL_WALL)
    # Lintel above doorway (z = 2.74 -> 3.30 m)
    _add_box(bm, color_layer, 0.0, -1.24, 2.74, z_w1, 0.96, 0.92, COL_WALL)
    # Stylised inner Durga bas-relief on dark rear sanctum wall visible through entrance
    _add_box(bm, color_layer, 0.0, -0.76, z_w0, 2.74, 0.96, 0.08, COL_SHADOW)
    _add_relief_figure(bm, color_layer, 0.0, -0.70, z_w0 + 0.15, 1.65, math.pi)

    # Corner square pilasters on all 4 corners + front doorway jambs
    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_box(bm, color_layer, sx * (half_w - 0.14), sy * (half_w - 0.14), z_w0, z_w1, 0.34, 0.34, COL_CORNICE)
    for sx in (-0.54, 0.54):
        _add_box(bm, color_layer, sx, -half_w - 0.02, z_w0, 2.86, 0.18, 0.14, COL_CORNICE)
    # Ornamental makara-torana door lintel crown
    _add_box(bm, color_layer, 0.0, -half_w - 0.04, 2.76, 3.04, 1.28, 0.16, COL_CORNICE, chamfer=0.03)

    # Two front dwarapalika guardian reliefs flanking the West doorway + closed-wall relief niches on East/North/South walls
    for fx in (-1.12, 1.12):
        _add_box(bm, color_layer, fx, -half_w - 0.01, 1.06, 2.66, 0.72, 0.06, COL_PLINTH_RECESS)
        _add_relief_figure(bm, color_layer, fx, -half_w - 0.02, 1.12, 1.48, math.pi)

    # Closed North (+Y), East (+X), South (-X) centered relief shrine niches
    _add_box(bm, color_layer, 0.0, half_w + 0.01, 1.08, 2.74, 1.08, 0.06, COL_PLINTH_RECESS)
    _add_relief_figure(bm, color_layer, 0.0, half_w + 0.02, 1.14, 1.52, 0.0)
    for sx_s, yaw_s in ((1.0, -math.pi * 0.5), (-1.0, math.pi * 0.5)):
        _add_box(bm, color_layer, sx_s * (half_w + 0.01), 0.0, 1.08, 2.74, 0.06, 1.08, COL_PLINTH_RECESS)
        _add_relief_figure(bm, color_layer, sx_s * (half_w + 0.02), 0.0, 1.14, 1.52, yaw_s)
        # Flanking niche pilasters on side/back walls
        for s2 in (-0.64, 0.64):
            _add_box(bm, color_layer, sx_s * (half_w + 0.02), s2, z_w0, z_w1, 0.12, 0.20, COL_CORNICE)
    for s2 in (-0.64, 0.64):
        _add_box(bm, color_layer, s2, half_w + 0.02, z_w0, z_w1, 0.20, 0.12, COL_CORNICE)

    # 3. Corbel cornice beam supporting overhanging eaves (z = 3.30 -> 3.66 m, APPROX)
    _add_box(bm, color_layer, 0.0, 0.0, 3.30, 3.52, 3.66, 3.66, COL_CORNICE)
    _add_box(bm, color_layer, 0.0, 0.0, 3.52, 3.70, 3.96, 3.96, COL_PLINTH_RECESS)

    # 4. Curvilinear Bangla Thatched-Hut Cupola Roof (z = 3.70 -> 5.50 m total height)
    _add_bangla_roof(bm, color_layer, 3.70, 5.50)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(32.0)]
    if sharp_edges:
        bmesh.ops.split_edges(bm, edges=sharp_edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("Draupadi_Ratha_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def _create_granite_material():
    mat = bpy.data.materials.new(name="Pallava_Granite_Stylised")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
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
    cd.lens = 42.0
    cam = bpy.data.objects.new("PreviewCam", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    target = (0.0, 0.0, 2.75)
    views = {
        "front.png": (0.0, -11.5, 2.8),
        "three_quarter.png": (8.5, -8.5, 4.0),
        "side.png": (11.5, 0.0, 2.8),
        "top.png": (0.0, -4.5, 11.5),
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
    p.add_argument("--output", default=os.path.join("src", "frontend_webxr", "assets", "models", "draupadi_ratha.glb"))
    p.add_argument("--fbx-output", default="")
    p.add_argument("--preview-dir", default="")
    args = p.parse_args(argv)

    _clear_scene()
    mesh = build_draupadi_mesh()
    obj = bpy.data.objects.new("Draupadi_Ratha", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(_create_granite_material())

    tri_count = sum(len(poly.vertices) - 2 for poly in mesh.polygons)
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    print(f"[Stats] Draupadi_Ratha Triangles: {tri_count}, Vertices: {len(mesh.vertices)}, Materials: 1")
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
