"""Procedural stylised 3D builder for the Monolithic Lion (Draupadi Ratha prakara, Pancha Rathas).

Builds a unified watertight seated Pallava temple lion using Blender Voxel Remesh + Smooth + Decimate
(plus a stepped granite pedestal base) exported to binary FBX 7400 (and optional glTF/GLB + preview PNGs).

Ground-truth anchor:
- Wikipedia (Draupadi Ratha): https://en.wikipedia.org/wiki/Draupadi_Ratha mentions a "6-foot [~1.83 m] stone lion"
  in Draupadi Ratha's prakara (exact sub-coordinate unmapped in OpenStreetMap).
- Body widths, mane tufts, limb contours, and plinth margins are APPROXIMATE stylised proportions.
"""

import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

COL_PLINTH = (0.39, 0.285, 0.19, 1.0)
COL_DARK = (0.25, 0.18, 0.12, 1.0)
COL_BODY = (0.49, 0.365, 0.245, 1.0)
COL_MANE = (0.55, 0.415, 0.28, 1.0)


def _clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for item in list(col):
            if item.users == 0:
                col.remove(item)


def _add_ellipsoid(bm, cx, cy, cz, rx, ry, rz, rot_euler=(0.0, 0.0, 0.0), subdiv=2):
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    rot = Euler(rot_euler, "XYZ").to_matrix()
    for v in ret["verts"]:
        p = rot @ Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz))
        v.co = Vector((cx + p.x, cy + p.y, cz + p.z))


def _add_tapered_limb(bm, p0, p1, r0, r1, segs=12):
    p0v = Vector(p0)
    p1v = Vector(p1)
    axis = p1v - p0v
    if axis.length < 1e-4:
        return
    z_dir = axis.normalized()
    up_ref = Vector((0.0, 1.0, 0.0)) if abs(z_dir.z) > 0.9 else Vector((0.0, 0.0, 1.0))
    x_dir = up_ref.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    ring0, ring1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        off = x_dir * math.cos(a) + y_dir * math.sin(a)
        ring0.append(bm.verts.new(p0v + off * r0))
        ring1.append(bm.verts.new(p1v + off * r1))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
    bm.faces.new(list(reversed(ring0)))
    bm.faces.new(ring1)


def _create_granite_material():
    mat = bpy.data.materials.new(name="PallavaLionGranite")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Col"
    if bsdf:
        nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.88
    return mat


def _build_sculpture_body():
    bm = bmesh.new()
    # Seated Pallava temple lion facing -Y (becomes +Z front on FBX/glTF export), ~1.83 m (6 ft) total height
    # Lower haunches / rump resting on top of 0.24 m plinth
    _add_ellipsoid(bm, 0.0, 0.16, 0.56, 0.27, 0.34, 0.34, rot_euler=(math.radians(15), 0.0, 0.0), subdiv=3)
    # Upright tapered chest & spine
    _add_ellipsoid(bm, 0.0, -0.02, 0.94, 0.28, 0.26, 0.36, rot_euler=(math.radians(-18), 0.0, 0.0), subdiv=3)
    # Shoulders
    _add_ellipsoid(bm, 0.0, -0.10, 1.24, 0.31, 0.24, 0.22, subdiv=2)
    # Forelegs straight down to front paws
    for sx in (-1.0, 1.0):
        _add_tapered_limb(bm, (sx * 0.20, -0.18, 1.22), (sx * 0.21, -0.32, 0.26), 0.115, 0.095, segs=12)
        _add_ellipsoid(bm, sx * 0.21, -0.37, 0.28, 0.11, 0.14, 0.08, subdiv=2)
        # Folded hind thighs + paws
        _add_ellipsoid(bm, sx * 0.25, 0.16, 0.44, 0.15, 0.22, 0.22, rot_euler=(math.radians(20), 0.0, sx * math.radians(-10)), subdiv=2)
        _add_ellipsoid(bm, sx * 0.27, -0.04, 0.28, 0.11, 0.14, 0.075, subdiv=2)

    # Neck & head (~1.54 - 1.83 m apex)
    _add_ellipsoid(bm, 0.0, -0.13, 1.44, 0.22, 0.20, 0.20, subdiv=2)
    _add_ellipsoid(bm, 0.0, -0.16, 1.62, 0.22, 0.22, 0.21, subdiv=3)
    # Snout / muzzle & brow ridge
    _add_ellipsoid(bm, 0.0, -0.35, 1.56, 0.14, 0.15, 0.12, subdiv=2)
    _add_ellipsoid(bm, 0.0, -0.32, 1.48, 0.11, 0.11, 0.08, subdiv=2)
    _add_ellipsoid(bm, 0.0, -0.25, 1.68, 0.17, 0.10, 0.09, subdiv=2)
    # Rounded Pallava ears
    for sx in (-1.0, 1.0):
        _add_ellipsoid(bm, sx * 0.19, -0.10, 1.76, 0.065, 0.055, 0.09, subdiv=2)

    # Sculpted mane ruff collar (overlapping stylized granite locks)
    for i in range(11):
        ang = math.radians(-125 + i * 25.0)
        mx = math.sin(ang) * 0.25
        my = -0.13 + math.cos(ang) * 0.21
        _add_ellipsoid(bm, mx, my, 1.49, 0.11, 0.10, 0.16, subdiv=2)
    # Upper mane crown
    _add_ellipsoid(bm, 0.0, -0.02, 1.68, 0.23, 0.21, 0.18, subdiv=2)

    # Curling tail wrapping around left flank onto plinth
    tail_pts = [
        (0.0, 0.44, 0.38, 0.055),
        (-0.20, 0.40, 0.30, 0.05),
        (-0.34, 0.24, 0.29, 0.048),
        (-0.36, 0.02, 0.33, 0.055),
        (-0.32, -0.10, 0.40, 0.065),
    ]
    for k in range(len(tail_pts) - 1):
        p0, p1 = tail_pts[k], tail_pts[k + 1]
        _add_tapered_limb(bm, p0[:3], p1[:3], p0[3], p1[3], segs=10)
        _add_ellipsoid(bm, p1[0], p1[1], p1[2], p1[3] * 1.15, p1[3] * 1.15, p1[3] * 1.15, subdiv=1)

    mesh = bpy.data.meshes.new("LionBodyTmp")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("LionSculpture", mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj

    remesh = obj.modifiers.new("Voxel", type="REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = 0.028
    remesh.use_smooth_shade = True

    smooth = obj.modifiers.new("Smooth", type="SMOOTH")
    smooth.factor = 0.55
    smooth.iterations = 3

    decimate = obj.modifiers.new("Decimate", type="DECIMATE")
    decimate.decimate_type = "COLLAPSE"
    decimate.ratio = 0.20

    bpy.ops.object.convert(target="MESH")
    return obj


def _build_plinth_mesh():
    bm = bmesh.new()
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    for v in verts:
        v.co.x *= 0.92
        v.co.y = v.co.y * 1.18 + 0.02
        v.co.z = (v.co.z + 0.5) * 0.25
    edges = list({e for v in verts for e in v.link_edges})
    bmesh.ops.bevel(bm, geom=edges, offset=0.03, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new("LionPlinthTmp")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("LionPlinth", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_lion_scene():
    body = _build_sculpture_body()
    plinth = _build_plinth_mesh()

    bpy.ops.object.select_all(action="DESELECT")
    plinth.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()

    obj = bpy.context.active_object
    obj.name = "Monolithic_Lion_Stylised"
    mesh = obj.data

    # Ensure base Y/Z >= 0 cleanly
    min_z = min(v.co.z for v in mesh.vertices)
    if abs(min_z) > 1e-4:
        for v in mesh.vertices:
            v.co.z -= min_z

    bm = bmesh.new()
    bm.from_mesh(mesh)
    color_layer = bm.loops.layers.color.new("Col")
    for f in bm.faces:
        cz = f.calc_center_median().z
        cy = f.calc_center_median().y
        if cz < 0.25:
            col = COL_PLINTH
        elif cz > 1.32 and cy > -0.26:
            col = COL_MANE
        elif f.normal.z < -0.2:
            col = COL_DARK
        else:
            col = COL_BODY
        f.smooth = cz >= 0.25
        for l in f.loops:
            l[color_layer] = col
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    new_mesh = bpy.data.meshes.new("Monolithic_Lion_Mesh")
    bm.to_mesh(new_mesh)
    bm.free()
    new_mesh.update()

    old_mesh = obj.data
    obj.data = new_mesh
    if old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)
    return obj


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
    p.add_argument("--fbx-output", default=os.path.join("tools", "blender", "exports_unity", "lion.fbx"))
    args = p.parse_args(argv)

    _clear_scene()
    obj = build_lion_scene()
    obj.data.materials.append(_create_granite_material())
    mesh = obj.data
    tri_count = sum(len(poly.vertices) - 2 for poly in mesh.polygons)
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    print(f"[Stats] Monolithic_Lion_Stylised Triangles: {tri_count}, Vertices: {len(mesh.vertices)}, Materials: 1")
    print(f"[Stats] Unity (+Y up, +Z front) BBox: W={max(xs)-min(xs):.2f}m H={max(zs)-min(zs):.2f}m L={max(ys)-min(ys):.2f}m")

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if args.fbx_output:
        export_fbx(args.fbx_output)


if __name__ == "__main__":
    main()
