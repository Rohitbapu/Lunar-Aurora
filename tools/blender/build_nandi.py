"""Procedural stylised 3D builder for the Monolithic Nandi Bull (Pancha Rathas, Mahabalipuram).

Builds a unified watertight recumbent Pallava Vrishabha (Nandi) sculpture on a granite plinth using
Blender Voxel Remesh + Smooth + Decimate, exported to binary FBX 7400.

Honest Attribution & Verification Notice:
- All dimensions (~2.05 m L x ~1.12 m W x ~1.36 m H) are APPROXIMATE stylised shapes.
- Placement inside the Pancha Rathas compound is UNVERIFIED (Wikipedia Pancha Rathas and Arjuna Ratha
  articles conflict between Dharmaraja Ratha and Draupadi/Arjuna Ratha; unmapped in OSM).
"""

import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

COL_PLINTH = (0.39, 0.285, 0.19, 1.0)
COL_DARK = (0.24, 0.175, 0.115, 1.0)
COL_BODY = (0.48, 0.355, 0.235, 1.0)
COL_HEAD = (0.54, 0.405, 0.27, 1.0)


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


def _add_tapered_seg(bm, p0, p1, r0, r1, segs=10):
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
    mat = bpy.data.materials.new(name="PallavaNandiGranite")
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
    # Recumbent Nandi facing -Y (+Z front on FBX/glTF export) resting on a 0.22 m rock plinth
    # Broad barrel belly & hind quarters
    _add_ellipsoid(bm, 0.0, 0.16, 0.54, 0.42, 0.64, 0.34, rot_euler=(math.radians(-4), 0.0, 0.0), subdiv=3)
    # Muscular front chest & dewlap resting forward
    _add_ellipsoid(bm, 0.0, -0.34, 0.56, 0.36, 0.36, 0.34, subdiv=3)
    _add_ellipsoid(bm, 0.0, -0.52, 0.46, 0.18, 0.20, 0.22, subdiv=2)
    # Prominent zebu shoulder hump
    _add_ellipsoid(bm, 0.0, -0.26, 0.90, 0.26, 0.26, 0.26, rot_euler=(math.radians(16), 0.0, 0.0), subdiv=3)

    # Folded recumbent forelegs & hind legs tucked against flanks
    for sx in (-1.0, 1.0):
        _add_ellipsoid(bm, sx * 0.34, -0.44, 0.31, 0.13, 0.28, 0.11, rot_euler=(0.0, 0.0, sx * math.radians(12)), subdiv=2)
        _add_ellipsoid(bm, sx * 0.38, 0.32, 0.32, 0.15, 0.30, 0.13, rot_euler=(0.0, 0.0, sx * math.radians(-10)), subdiv=2)

    # Neck collar & raised attentive bull head
    _add_ellipsoid(bm, 0.0, -0.46, 0.78, 0.24, 0.22, 0.22, subdiv=2)
    _add_ellipsoid(bm, 0.0, -0.62, 0.96, 0.21, 0.24, 0.19, rot_euler=(math.radians(24), 0.0, 0.0), subdiv=3)
    # Broad tapered bovine snout
    _add_ellipsoid(bm, 0.0, -0.82, 0.86, 0.14, 0.18, 0.12, rot_euler=(math.radians(28), 0.0, 0.0), subdiv=2)

    # Curved Pallava horns + flared ears
    for sx in (-1.0, 1.0):
        horn_pts = [
            (sx * 0.13, -0.58, 1.08, 0.055),
            (sx * 0.24, -0.56, 1.19, 0.042),
            (sx * 0.26, -0.62, 1.31, 0.024),
            (sx * 0.19, -0.68, 1.38, 0.012),
        ]
        for k in range(len(horn_pts) - 1):
            p0, p1 = horn_pts[k], horn_pts[k + 1]
            _add_tapered_seg(bm, p0[:3], p1[:3], p0[3], p1[3], segs=10)
        _add_ellipsoid(bm, sx * 0.23, -0.54, 0.95, 0.10, 0.05, 0.06, rot_euler=(0.0, 0.0, sx * math.radians(-22)), subdiv=2)

    # Folded tail resting against right flank
    tail_pts = [
        (0.0, 0.78, 0.56, 0.045),
        (0.24, 0.72, 0.44, 0.04),
        (0.36, 0.54, 0.30, 0.04),
    ]
    for k in range(len(tail_pts) - 1):
        p0, p1 = tail_pts[k], tail_pts[k + 1]
        _add_tapered_seg(bm, p0[:3], p1[:3], p0[3], p1[3], segs=8)

    mesh = bpy.data.meshes.new("NandiBodyTmp")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("NandiSculpture", mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj

    remesh = obj.modifiers.new("Voxel", type="REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = 0.032
    remesh.use_smooth_shade = True

    smooth = obj.modifiers.new("Smooth", type="SMOOTH")
    smooth.factor = 0.55
    smooth.iterations = 3

    decimate = obj.modifiers.new("Decimate", type="DECIMATE")
    decimate.decimate_type = "COLLAPSE"
    decimate.ratio = 0.22

    bpy.ops.object.convert(target="MESH")
    return obj


def _build_plinth_mesh():
    bm = bmesh.new()
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    for v in verts:
        v.co.x *= 1.12
        v.co.y = v.co.y * 2.02 - 0.04
        v.co.z = (v.co.z + 0.5) * 0.22
    edges = list({e for v in verts for e in v.link_edges})
    bmesh.ops.bevel(bm, geom=edges, offset=0.03, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new("NandiPlinthTmp")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("NandiPlinth", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_nandi_scene():
    body = _build_sculpture_body()
    plinth = _build_plinth_mesh()

    bpy.ops.object.select_all(action="DESELECT")
    plinth.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()

    obj = bpy.context.active_object
    obj.name = "Monolithic_Nandi_Stylised"
    mesh = obj.data

    min_z = min(v.co.z for v in mesh.vertices)
    if abs(min_z) > 1e-4:
        for v in mesh.vertices:
            v.co.z -= min_z

    bm = bmesh.new()
    bm.from_mesh(mesh)
    color_layer = bm.loops.layers.color.new("Col")
    for f in bm.faces:
        c = f.calc_center_median()
        if c.z < 0.22:
            col = COL_PLINTH
        elif c.y < -0.45 and c.z > 0.72:
            col = COL_HEAD
        elif f.normal.z < -0.2:
            col = COL_DARK
        else:
            col = COL_BODY
        f.smooth = c.z >= 0.22
        for l in f.loops:
            l[color_layer] = col
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    new_mesh = bpy.data.meshes.new("Monolithic_Nandi_Mesh")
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
    p.add_argument("--fbx-output", default=os.path.join("tools", "blender", "exports_unity", "nandi.fbx"))
    args = p.parse_args(argv)

    _clear_scene()
    obj = build_nandi_scene()
    obj.data.materials.append(_create_granite_material())
    mesh = obj.data
    tri_count = sum(len(poly.vertices) - 2 for poly in mesh.polygons)
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    print(f"[Stats] Monolithic_Nandi_Stylised Triangles: {tri_count}, Vertices: {len(mesh.vertices)}, Materials: 1")
    print(f"[Stats] Unity (+Y up, +Z front) BBox: W={max(xs)-min(xs):.2f}m H={max(zs)-min(zs):.2f}m L={max(ys)-min(ys):.2f}m")

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if args.fbx_output:
        export_fbx(args.fbx_output)


if __name__ == "__main__":
    main()
