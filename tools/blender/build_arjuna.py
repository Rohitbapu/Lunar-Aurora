"""Procedural stylised 3D builder for Arjuna Ratha (Pancha Rathas, Mahabalipuram).

Reuses the shared Pallava vimana builder architecture from build_dharmaraja.py, adapted with
Wikipedia's documented differences for Arjuna Ratha:
- Verbatim Wikipedia (Arjuna_Ratha): "This ratha is similar in form to the Dharmaraja Ratha
  except that it has one less tier at the top, and has an octagonal dome with a stone lion carved
  in the front yard. It is a monolithic rock-cut ratha with a garbhagriha (sanctum sanctorum),
  a dvitala (two-tiered) Vimana (flying aircraft) with a mukhamandapa (inner porch)."
- Plan footprint anchored to OSM way/576022684 (5.175 m x 6.278 m shared upapitha platform);
  pavilion square (~4.20 m) and total height (~6.40 m) are APPROXIMATE based on two-tiered proportions.
- Exported only to tools/blender/exports/arjuna_ratha.glb (not a vision class) and FBX for Unity.
"""

import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_dharmaraja as dh


def build_arjuna_mesh():
    """Assemble stylised dvitala Arjuna Ratha in Blender coords (+Z up, -Y front)."""
    bm = bmesh.new()
    cl = bm.loops.layers.color.new("Col")

    # 1. Shared upapitha platform base (OSM way/576022684 5.18 m x 6.28 m envelope; APPROX h = 0.96 m)
    dh._add_box(bm, cl, 0.0, 0.0, 0.00, 0.30, 5.18, 6.28, dh.COL_PLINTH, chamfer=0.08)
    dh._add_box(bm, cl, 0.0, 0.0, 0.30, 0.62, 4.72, 4.72, dh.COL_PLINTH, chamfer=0.05)
    dh._add_box(bm, cl, 0.0, 0.0, 0.62, 0.84, 4.42, 4.42, dh.COL_PLINTH_RECESS)
    dh._add_box(bm, cl, 0.0, 0.0, 0.84, 1.00, 4.56, 4.56, dh.COL_PLINTH, chamfer=0.04)

    # 2. Ground pavilion (APPROX 4.20 m x 4.20 m square, 2 pillars + 2 corner pilasters per side, z = 1.00 -> 2.86 m)
    z_g0, z_g1 = 1.00, 2.86
    dh._add_box(bm, cl, 0.0, 0.0, z_g0, z_g1, 2.80, 2.80, dh.COL_SHADOW)
    pier_sz = 0.82
    pier_off = 2.10 - pier_sz * 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            dh._add_corner_pier(bm, cl, sx * pier_off, sy * pier_off, z_g0, z_g1, pier_sz, pier_sz, (sx, sy))

    # 2 pillars centered per face (3 equal bays across [-1.28, +1.28])
    p_line, p_sep = 1.92, 0.44
    for p_off in (-p_sep, p_sep):
        for px, py, yaw in (
            (p_off, -p_line, math.pi),
            (p_off, p_line, 0.0),
            (p_line, p_off, -math.pi * 0.5),
            (-p_line, p_off, math.pi * 0.5),
        ):
            # Scaled sleek pillar matching Arjuna's smaller monolith
            dh._add_box(bm, cl, px, py, z_g0, z_g0 + 0.12, 0.42, 0.42, dh.COL_PLINTH)
            dh._add_frustum(bm, cl, px, py, z_g0 + 0.12, z_g1 - 0.34, 0.16, 0.16, 0.13, 0.13, 8, dh.COL_PILLAR, rot_z=math.pi / 8)
            dh._add_frustum(bm, cl, px, py, z_g1 - 0.34, z_g1 - 0.22, 0.14, 0.14, 0.24, 0.24, 8, dh.COL_CORNICE)
            dh._add_box(bm, cl, px, py, z_g1 - 0.22, z_g1 - 0.14, 0.42, 0.38, dh.COL_CORNICE)

    dh._add_box(bm, cl, 0.0, 0.0, z_g1 - 0.16, z_g1, 4.22, 4.22, dh.COL_CORNICE)

    # 3. Ground kapota cornice (z = 2.86 -> 3.30 m, APPROX)
    dh._add_kapota_eave(bm, cl, 0.0, 0.0, 2.86, 3.20, 4.22, 4.22, 4.78, 4.78, dh.COL_CORNICE)
    dh._add_eave_kudu_tabs(bm, cl, 2.38, 2.90, count_per_side=6, w=0.22, h=0.18)
    dh._add_box(bm, cl, 0.0, 0.0, 3.20, 3.32, 4.18, 4.18, dh.COL_PLINTH_RECESS)

    # 4. Dvitala Tier 1 (one tier fewer than Dharmaraja's trithala; z = 3.32 -> 4.46 m, APPROX)
    dh._add_box(bm, cl, 0.0, 0.0, 3.32, 4.22, 3.00, 3.00, dh.COL_WALL)
    dh._add_ring_hara(bm, cl, z0=3.32, ring_half=1.74, tier_h=0.78, num_salas=2, kuta_sz=0.72, sala_len=0.72, sala_wid=0.58, panjara_cnt=3)
    dh._add_kapota_eave(bm, cl, 0.0, 0.0, 4.20, 4.44, 3.04, 3.04, 3.48, 3.48, dh.COL_CORNICE)
    dh._add_eave_kudu_tabs(bm, cl, 1.72, 4.24, count_per_side=4, w=0.20, h=0.16)

    # 5. Upper Neck Ring + Dvitala Tier 2 Collar (z = 4.44 -> 5.04 m, APPROX)
    dh._add_box(bm, cl, 0.0, 0.0, 4.44, 4.90, 1.98, 1.98, dh.COL_WALL)
    dh._add_ring_hara(bm, cl, z0=4.44, ring_half=1.08, tier_h=0.54, num_salas=1, kuta_sz=0.54, sala_len=0.68, sala_wid=0.48, panjara_cnt=0)
    dh._add_kapota_eave(bm, cl, 0.0, 0.0, 4.90, 5.08, 1.98, 1.98, 2.22, 2.22, dh.COL_CORNICE)

    # 6. Octagonal griva neck + bulbous shikhara dome (Wikipedia: "octagonal dome"; z = 5.08 -> 6.40 m, APPROX)
    # Build scaled octagonal dome centered cleanly on z=5.08..6.40 m matching Dharmaraja dome proportions
    dh._add_frustum(bm, cl, 0.0, 0.0, 5.08, 5.34, 0.80, 0.80, 0.74, 0.74, 8, dh.COL_WALL, rot_z=math.pi / 8)
    z_d0, h_d = 5.34, 1.06
    profile = [
        (0.00, 0.82, dh.COL_CORNICE),
        (0.10, 0.92, dh.COL_DOME),
        (0.28, 0.94, dh.COL_DOME),
        (0.50, 0.88, dh.COL_DOME),
        (0.72, 0.74, dh.COL_DOME),
        (0.88, 0.50, dh.COL_SHRINE),
        (1.00, 0.24, dh.COL_CORNICE),
    ]
    segs = 16
    rings = []
    for t, rad, col in profile:
        zz = z_d0 + t * h_d
        ring = []
        for i in range(segs):
            a = math.pi / 8.0 + 2.0 * math.pi * i / segs
            oct_mod = 1.04 if (i % 2 == 0) else 0.955
            ring.append(bm.verts.new((math.cos(a) * rad * oct_mod, math.sin(a) * rad * oct_mod, zz)))
        rings.append((ring, col))
    for ri in range(len(rings) - 1):
        r0, c0 = rings[ri]
        r1, c1 = rings[ri + 1]
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.smooth = False
            for l in f.loops:
                l[cl] = c1 if ri > 0 else c0
    for f, c in ((bm.faces.new(list(reversed(rings[0][0]))), dh.COL_WALL), (bm.faces.new(rings[-1][0]), dh.COL_CORNICE)):
        f.smooth = False
        for l in f.loops:
            l[cl] = c
    for yaw in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        out_dir = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
        p = out_dir * 0.84
        dh._add_oriented_arch_tab(bm, cl, p.x, p.y, z_d0 - 0.10, yaw, 0.48, h_d * 0.58, 0.22, dh.COL_CORNICE)
        pi = out_dir * 0.90
        dh._add_oriented_arch_tab(bm, cl, pi.x, pi.y, z_d0 - 0.06, yaw, 0.26, h_d * 0.36, 0.12, dh.COL_SHADOW)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(32.0)]
    if sharp_edges:
        bmesh.ops.split_edges(bm, edges=sharp_edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("Arjuna_Ratha_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def render_previews(preview_dir):
    os.makedirs(preview_dir, exist_ok=True)
    cam = dh._configure_preview_scene()
    target = (0.0, 0.0, 3.2)
    views = {
        "front.png": (0.0, -13.5, 3.2),
        "three_quarter.png": (9.8, -10.5, 4.8),
        "side.png": (13.5, 0.0, 3.2),
        "top.png": (0.0, -5.0, 14.0),
    }
    for fname, eye in views.items():
        dh._look_at(cam, eye, target)
        bpy.context.scene.render.filepath = os.path.join(preview_dir, fname)
        bpy.ops.render.render(write_still=True)
        print(f"[Preview] Rendered {fname}")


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
    p.add_argument("--output", default=os.path.join("src", "frontend_webxr", "assets", "models", "arjuna_ratha.glb"))
    p.add_argument("--fbx-output", default="")
    p.add_argument("--preview-dir", default="")
    args = p.parse_args(argv)

    dh._clear_scene()
    mesh = build_arjuna_mesh()
    obj = bpy.data.objects.new("Arjuna_Ratha", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(dh._create_granite_material())

    tri_count = sum(len(poly.vertices) - 2 for poly in mesh.polygons)
    xs, ys, zs = [v.co.x for v in mesh.vertices], [v.co.y for v in mesh.vertices], [v.co.z for v in mesh.vertices]
    print(f"[Stats] Arjuna_Ratha Triangles: {tri_count}, Vertices: {len(mesh.vertices)}, Materials: 1")
    print(f"[Stats] glTF (+Y up, +Z front) BBox: X[{min(xs):.3f}, {max(xs):.3f}] Y[{min(zs):.3f}, {max(zs):.3f}] Z[{-max(ys):.3f}, {-min(ys):.3f}]")

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if args.output:
        dh.export_glb(args.output)
    if args.fbx_output:
        export_fbx(args.fbx_output)
    if args.preview_dir:
        render_previews(args.preview_dir)


if __name__ == "__main__":
    main()
