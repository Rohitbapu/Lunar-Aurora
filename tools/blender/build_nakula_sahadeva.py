"""Procedural stylised 3D builder for Nakula Sahadeva Ratha (Pancha Rathas, Mahabalipuram).

Generates a single-mesh binary FBX 7400 for the Unity 6 compound scene (+Y up, +Z front, Y>=0):
- Scale: 1 unit = 1 meter
- Anchor: OpenStreetMap way/576022679 centroid; Wikipedia (Nakula Sahadeva Ratha) describes a
  two-tiered (dvitala) apsidal (gajaprishtakara / elephant-back curved vault) south-facing monolith
  with an uncarved pilastered porch. Intermediate dimensions & vault ratios are APPROXIMATE.
"""

import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

COL_PLINTH = (0.39, 0.285, 0.19, 1.0)
COL_RECESS = (0.29, 0.21, 0.14, 1.0)
COL_WALL = (0.47, 0.345, 0.23, 1.0)
COL_PILLAR = (0.51, 0.38, 0.255, 1.0)
COL_CORNICE = (0.55, 0.415, 0.28, 1.0)
COL_ROOF = (0.57, 0.43, 0.295, 1.0)


def _clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in (bpy.data.meshes, bpy.data.materials):
        for item in list(col):
            if item.users == 0:
                col.remove(item)


def _create_granite_material():
    mat = bpy.data.materials.new(name="PallavaNakulaGranite")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Col"
    if bsdf:
        nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.88
    return mat


def _apsidal_outline(half_w: float, front_y: float, back_straight_y: float, arc_segs: int = 12):
    """2D apsidal footprint: straight flat porch at front_y, semicircular apse curving toward +Y."""
    pts = [(-half_w, front_y), (half_w, front_y)]
    for i in range(arc_segs + 1):
        a = math.pi * i / arc_segs
        pts.append((math.cos(a) * half_w, back_straight_y + math.sin(a) * half_w))
    return pts


def _add_apsidal_prism(bm, color_layer, half_w, front_y, back_straight_y, z0, z1, col, arc_segs=12):
    pts = _apsidal_outline(half_w, front_y, back_straight_y, arc_segs)
    bot = [bm.verts.new((px, py, z0)) for px, py in pts]
    top = [bm.verts.new((px, py, z1)) for px, py in pts]
    faces = [bm.faces.new(list(reversed(bot))), bm.faces.new(top)]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((bot[i], bot[j], top[j], top[i])))
    for f in faces:
        f.smooth = False
        for l in f.loops:
            l[color_layer] = col


def _add_box(bm, color_layer, cx, cy, z0, z1, sx, sy, col, chamfer=0.0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    for v in verts:
        v.co.x = cx + v.co.x * sx
        v.co.y = cy + v.co.y * sy
        v.co.z = z0 + (v.co.z + 0.5) * (z1 - z0)
    if chamfer > 0.0 and sx > 2.5 * chamfer and sy > 2.5 * chamfer:
        edges = list({e for v in verts for e in v.link_edges})
        bev = bmesh.ops.bevel(bm, geom=edges, offset=chamfer, segments=1, affect="EDGES", clamp_overlap=True)
        faces = list({f for v in bev["verts"] for f in v.link_faces} | {f for v in verts if v.is_valid for f in v.link_faces})
    else:
        faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.smooth = False
        for l in f.loops:
            l[color_layer] = col


def _add_gajaprishta_roof(bm, color_layer, z_base, z_apex, half_w, front_y, back_straight_y, arc_segs=12):
    """Curved elephant-back (gajaprishtakara) apsidal barrel vault tapering across levels."""
    levels = [
        (0.00, 1.04, 1.02, COL_CORNICE),
        (0.22, 1.00, 0.98, COL_ROOF),
        (0.50, 0.84, 0.84, COL_ROOF),
        (0.76, 0.56, 0.56, COL_ROOF),
        (0.94, 0.24, 0.26, COL_CORNICE),
        (1.00, 0.06, 0.10, COL_CORNICE),
    ]
    rings = []
    h_tot = z_apex - z_base
    for frac, sw, sl, col in levels:
        z = z_base + frac * h_tot
        hw = half_w * sw
        fy = front_y * sl
        by = back_straight_y * sl
        pts = _apsidal_outline(hw, fy, by, arc_segs)
        rings.append(([bm.verts.new((px, py, z)) for px, py in pts], col))
    for ri in range(len(rings) - 1):
        r0, col0 = rings[ri]
        r1, col1 = rings[ri + 1]
        n = len(r0)
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.smooth = False
            for l in f.loops:
                l[color_layer] = col1
    top_ring, top_col = rings[-1]
    tf = bm.faces.new(top_ring)
    for l in tf.loops:
        l[color_layer] = top_col
    # Front horseshoe chaitya/kudu gable face accent
    _add_box(bm, color_layer, 0.0, front_y + 0.02, z_base + 0.15, z_base + h_tot * 0.72, half_w * 0.72, 0.12, COL_RECESS, chamfer=0.03)


def build_nakula_mesh():
    bm = bmesh.new()
    color_layer = bm.loops.layers.color.new("Col")

    # Plinth & front entrance stair (-Y front facing south in compound when rotated)
    _add_apsidal_prism(bm, color_layer, 2.35, -2.95, 0.55, 0.0, 0.65, COL_PLINTH, arc_segs=12)
    _add_box(bm, color_layer, 0.0, -3.25, 0.0, 0.34, 1.85, 0.62, COL_PLINTH, chamfer=0.02)
    _add_box(bm, color_layer, 0.0, -2.92, 0.32, 0.65, 1.55, 0.40, COL_CORNICE, chamfer=0.02)

    # Recessed Mukhamandapa front porch with two lion-based pillars (-Y entrance)
    _add_box(bm, color_layer, 0.0, -2.45, 0.65, 2.55, 2.80, 0.60, COL_RECESS)
    for px in (-0.82, 0.82):
        _add_box(bm, color_layer, px, -2.55, 0.65, 0.98, 0.36, 0.36, COL_PLINTH, chamfer=0.02)
        _add_box(bm, color_layer, px, -2.55, 0.98, 2.38, 0.24, 0.24, COL_PILLAR, chamfer=0.02)
        _add_box(bm, color_layer, px, -2.55, 2.38, 2.60, 0.38, 0.38, COL_CORNICE, chamfer=0.02)

    # Ground-floor apsidal sanctum body + pilasters
    _add_apsidal_prism(bm, color_layer, 1.95, -2.18, 0.45, 0.65, 2.68, COL_WALL, arc_segs=12)
    for sx in (-1.94, 1.94):
        for py in (-1.65, -0.55, 0.45):
            _add_box(bm, color_layer, sx, py, 0.72, 2.58, 0.14, 0.24, COL_PILLAR, chamfer=0.015)

    # First cornice + dvitala upper gallery tier
    _add_apsidal_prism(bm, color_layer, 2.18, -2.62, 0.50, 2.68, 3.00, COL_CORNICE, arc_segs=12)
    _add_apsidal_prism(bm, color_layer, 1.55, -1.95, 0.32, 3.00, 3.85, COL_WALL, arc_segs=12)
    _add_apsidal_prism(bm, color_layer, 1.72, -2.12, 0.36, 3.85, 4.08, COL_CORNICE, arc_segs=12)

    # Signature Gajaprishtakara curved elephant-back roof + ridge kalasa finials
    _add_gajaprishta_roof(bm, color_layer, 4.08, 5.65, 1.48, -1.85, 0.25, arc_segs=12)
    for ry in (-1.05, -0.35, 0.35):
        _add_box(bm, color_layer, 0.0, ry, 5.62, 5.88, 0.14, 0.14, COL_CORNICE, chamfer=0.02)

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new("Nakula_Sahadeva_Ratha")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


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
    p.add_argument("--fbx-output", default=os.path.join("tools", "blender", "exports_unity", "nakula_sahadeva_ratha.fbx"))
    args = p.parse_args(argv)

    _clear_scene()
    mesh = build_nakula_mesh()
    obj = bpy.data.objects.new("Nakula_Sahadeva_Ratha", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(_create_granite_material())

    tri_count = sum(len(poly.vertices) - 2 for poly in mesh.polygons)
    print(f"[Stats] Nakula_Sahadeva_Ratha Triangles: {tri_count}, Vertices: {len(mesh.vertices)}, Materials: 1")
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if args.fbx_output:
        export_fbx(args.fbx_output)


if __name__ == "__main__":
    main()
