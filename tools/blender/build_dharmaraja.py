"""Procedural stylised 3D builder for Dharmaraja Ratha (Pancha Rathas, Mahabalipuram).

Builds a single-mesh, Draco-compressed glTF Binary (.glb) directly in Blender 5.2+:
- Scale: 1 unit = 1 meter
- Coordinate convention on export (glTF export_yup=True): +Y up, front facade +Z, base centered on (0, 0, 0) with Y_min >= 0.0
- Target budget: < 15,000 triangles and < 1.5 MB .glb
- Ground-truth dimension anchors:
  - Base plinth footprint 10.30 m x 10.80 m from OpenStreetMap way/576022688 edges (10.29 m x 10.81 m)
  - Ground pavilion square 8.50 m x 8.50 m and total height 11.00 m from Wikipedia (28 ft x 28 ft plan, 35 ft height)
  - Architectural structure (trithala three-storey pyramidal tower, octagonal shikhara dome, four open 2-pillar + 2-pilaster facades) from Wikipedia
  - Intermediate tier heights, pillar bay ratios, and dormer proportions are APPROXIMATE values measured visually from Wikimedia Commons reference photographs
    (WUS01885.jpg and Dharmaraja_Ratha_front_view.jpg).
"""

import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


# Warm Pallava granite palette (subtle tonal separation for sunlit edges vs recessed bays)
COL_PLINTH = (0.40, 0.295, 0.20, 1.0)
COL_PLINTH_RECESS = (0.31, 0.225, 0.15, 1.0)
COL_SHADOW = (0.20, 0.145, 0.095, 1.0)
COL_WALL = (0.45, 0.33, 0.22, 1.0)
COL_PILLAR = (0.49, 0.365, 0.245, 1.0)
COL_CORNICE = (0.54, 0.405, 0.275, 1.0)
COL_SHRINE = (0.50, 0.37, 0.25, 1.0)
COL_DOME = (0.56, 0.425, 0.29, 1.0)


def _add_box(bm, color_layer, cx, cy, z0, z1, sx, sy, col, chamfer=0.0):
    """Add an axis-aligned rectangular prism centered at (cx, cy) spanning [z0, z1]."""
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


def _add_frustum(bm, color_layer, cx, cy, z0, z1, r0x, r0y, r1x, r1y, segs, col, smooth=False, cap=True, rot_z=0.0):
    """Add a lofted elliptical/polygonal frustum between z0 and z1."""
    ring0 = []
    ring1 = []
    for i in range(segs):
        a = rot_z + 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring0.append(bm.verts.new((cx + ca * r0x, cy + sa * r0y, z0)))
        ring1.append(bm.verts.new((cx + ca * r1x, cy + sa * r1y, z1)))

    faces = []
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        f.smooth = smooth
        faces.append(f)

    if cap:
        f_bot = bm.faces.new(list(reversed(ring0)))
        f_bot.smooth = False
        f_top = bm.faces.new(ring1)
        f_top.smooth = False
        faces.extend([f_bot, f_top])

    for f in faces:
        for l in f.loops:
            l[color_layer] = col
    return faces


def _add_kapota_eave(bm, color_layer, cx, cy, z0, z1, in_x, in_y, out_x, out_y, col):
    """Add an overhanging curved Pallava kapota cornice flare (4-sided curved apron)."""
    mid_z = z0 + (z1 - z0) * 0.42
    ring_top = [
        bm.verts.new((cx - in_x * 0.5, cy - in_y * 0.5, z1)),
        bm.verts.new((cx + in_x * 0.5, cy - in_y * 0.5, z1)),
        bm.verts.new((cx + in_x * 0.5, cy + in_y * 0.5, z1)),
        bm.verts.new((cx - in_x * 0.5, cy + in_y * 0.5, z1)),
    ]
    mid_x = (in_x * 0.25 + out_x * 0.75) * 0.5
    mid_y = (in_y * 0.25 + out_y * 0.75) * 0.5
    ring_mid = [
        bm.verts.new((cx - mid_x, cy - mid_y, mid_z)),
        bm.verts.new((cx + mid_x, cy - mid_y, mid_z)),
        bm.verts.new((cx + mid_x, cy + mid_y, mid_z)),
        bm.verts.new((cx - mid_x, cy + mid_y, mid_z)),
    ]
    ring_lip = [
        bm.verts.new((cx - out_x * 0.5, cy - out_y * 0.5, z0 + 0.02)),
        bm.verts.new((cx + out_x * 0.5, cy - out_y * 0.5, z0 + 0.02)),
        bm.verts.new((cx + out_x * 0.5, cy + out_y * 0.5, z0 + 0.02)),
        bm.verts.new((cx - out_x * 0.5, cy + out_y * 0.5, z0 + 0.02)),
    ]
    soffit_x = max(in_x * 0.45, out_x * 0.43)
    soffit_y = max(in_y * 0.45, out_y * 0.43)
    ring_sof = [
        bm.verts.new((cx - soffit_x, cy - soffit_y, z0 + 0.12)),
        bm.verts.new((cx + soffit_x, cy - soffit_y, z0 + 0.12)),
        bm.verts.new((cx + soffit_x, cy + soffit_y, z0 + 0.12)),
        bm.verts.new((cx - soffit_x, cy + soffit_y, z0 + 0.12)),
    ]

    faces = []
    for r_a, r_b in ((ring_top, ring_mid), (ring_mid, ring_lip), (ring_lip, ring_sof)):
        for i in range(4):
            j = (i + 1) % 4
            f = bm.faces.new((r_a[i], r_a[j], r_b[j], r_b[i]))
            faces.append(f)
    faces.append(bm.faces.new(ring_top))
    faces.append(bm.faces.new(list(reversed(ring_sof))))
    for f in faces:
        f.smooth = False
        for l in f.loops:
            l[color_layer] = col
    return faces


def _add_oriented_arch_tab(bm, color_layer, x, y, z, yaw, width, height, depth, col, smooth=False):
    """Add a stylised arched kudu / horseshoe dormer motif oriented outward along yaw."""
    rot = Matrix.Rotation(yaw, 4, "Z")
    pos = Vector((x, y, z))

    pts_2d = [
        (-width * 0.5, 0.0),
        (-width * 0.5, height * 0.42),
        (-width * 0.36, height * 0.80),
        (0.0, height),
        (width * 0.36, height * 0.80),
        (width * 0.5, height * 0.42),
        (width * 0.5, 0.0),
    ]
    v_back = [bm.verts.new(pos + (rot @ Vector((px, -depth * 0.5, pz)))) for px, pz in pts_2d]
    v_front = [bm.verts.new(pos + (rot @ Vector((px, depth * 0.5, pz)))) for px, pz in pts_2d]

    faces = [bm.faces.new(v_front), bm.faces.new(list(reversed(v_back)))]
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((v_back[i], v_back[j], v_front[j], v_front[i])))

    for f in faces:
        f.smooth = smooth
        for l in f.loops:
            l[color_layer] = col
    return faces


def _add_pillar(bm, color_layer, x, y, z_floor, z_lintel, yaw):
    """Build a stocky Pallava vyala/lion-based colonnade pillar facing outward along yaw."""
    h_tot = z_lintel - z_floor
    # Solid plinth pad + cohesive seated lion haunch rising into the octagonal shaft
    _add_box(bm, color_layer, x, y, z_floor, z_floor + 0.16, 0.72, 0.72, COL_PLINTH)
    _add_frustum(bm, color_layer, x, y, z_floor + 0.16, z_floor + 0.56, 0.34, 0.34, 0.28, 0.28, 8, COL_PILLAR, rot_z=math.pi / 8)
    _add_frustum(bm, color_layer, x, y, z_floor + 0.56, z_floor + 1.02, 0.28, 0.28, 0.24, 0.24, 8, COL_CORNICE, rot_z=math.pi / 8)
    dir_v = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    snout = Vector((x, y, 0.0)) + dir_v * 0.20
    _add_frustum(bm, color_layer, snout.x, snout.y, z_floor + 0.20, z_floor + 0.94, 0.22, 0.22, 0.17, 0.17, 6, COL_CORNICE, rot_z=yaw)
    _add_frustum(bm, color_layer, x, y, z_floor + 1.02, z_floor + h_tot * 0.75, 0.23, 0.23, 0.20, 0.20, 8, COL_PILLAR, rot_z=math.pi / 8)
    _add_frustum(bm, color_layer, x, y, z_floor + h_tot * 0.75, z_floor + h_tot * 0.84, 0.21, 0.21, 0.36, 0.36, 10, COL_CORNICE)
    _add_frustum(bm, color_layer, x, y, z_floor + h_tot * 0.84, z_floor + h_tot * 0.91, 0.36, 0.36, 0.21, 0.21, 10, COL_CORNICE)
    _add_box(bm, color_layer, x, y, z_floor + h_tot * 0.91, z_lintel, 0.68, 0.60, COL_CORNICE)


def _add_corner_pier(bm, color_layer, cx, cy, z0, z1, sx, sy, out_signs):
    """Build a solid corner pier with recessed relief niches and stylised guardian silhouettes on both outer faces."""
    _add_box(bm, color_layer, cx, cy, z0, z1, sx, sy, COL_WALL)
    sign_x, sign_y = out_signs

    # X-facing outer niche
    fx = cx + sign_x * (sx * 0.5)
    niche_w = sy * 0.54
    pil_w = (sy - niche_w) * 0.5
    h_fig = (z1 - z0) * 0.74
    zf0 = z0 + 0.22
    for sy_off in (-1, 1):
        py = cy + sy_off * (sy * 0.5 - pil_w * 0.5)
        _add_box(bm, color_layer, fx + sign_x * 0.03, py, z0, z1, 0.08, pil_w, COL_CORNICE)
    _add_box(bm, color_layer, fx + sign_x * 0.03, cy, z0, z0 + 0.22, 0.08, sy, COL_CORNICE)
    _add_box(bm, color_layer, fx + sign_x * 0.03, cy, z1 - 0.32, z1, 0.08, sy, COL_CORNICE)
    _add_box(bm, color_layer, fx + sign_x * 0.015, cy, zf0, zf0 + h_fig * 0.45, 0.06, 0.22, COL_SHRINE, chamfer=0.02)
    _add_box(bm, color_layer, fx + sign_x * 0.02, cy, zf0 + h_fig * 0.44, zf0 + h_fig * 0.76, 0.08, 0.30, COL_SHRINE, chamfer=0.02)
    _add_box(bm, color_layer, fx + sign_x * 0.02, cy, zf0 + h_fig * 0.76, zf0 + h_fig * 0.96, 0.07, 0.16, COL_CORNICE, chamfer=0.02)

    # Y-facing outer niche
    fy = cy + sign_y * (sy * 0.5)
    niche_wx = sx * 0.54
    pil_wx = (sx - niche_wx) * 0.5
    for sx_off in (-1, 1):
        px = cx + sx_off * (sx * 0.5 - pil_wx * 0.5)
        _add_box(bm, color_layer, px, fy + sign_y * 0.03, z0, z1, pil_wx, 0.08, COL_CORNICE)
    _add_box(bm, color_layer, cx, fy + sign_y * 0.03, z0, z0 + 0.22, sx, 0.08, COL_CORNICE)
    _add_box(bm, color_layer, cx, fy + sign_y * 0.03, z1 - 0.32, z1, sx, 0.08, COL_CORNICE)
    _add_box(bm, color_layer, cx, fy + sign_y * 0.015, zf0, zf0 + h_fig * 0.45, 0.22, 0.06, COL_SHRINE, chamfer=0.02)
    _add_box(bm, color_layer, cx, fy + sign_y * 0.02, zf0 + h_fig * 0.44, zf0 + h_fig * 0.76, 0.30, 0.08, COL_SHRINE, chamfer=0.02)
    _add_box(bm, color_layer, cx, fy + sign_y * 0.02, zf0 + h_fig * 0.76, zf0 + h_fig * 0.96, 0.16, 0.07, COL_CORNICE, chamfer=0.02)


def _add_kuta_shrine(bm, color_layer, cx, cy, z0, size, height):
    """Add a square corner kuta miniature pavilion with tall rounded Pallava cupola cap."""
    h_base = height * 0.40
    h_eave = height * 0.14
    h_dome = height * 0.46
    _add_box(bm, color_layer, cx, cy, z0, z0 + h_base, size * 0.84, size * 0.84, COL_WALL)
    _add_kapota_eave(bm, color_layer, cx, cy, z0 + h_base, z0 + h_base + h_eave, size * 0.86, size * 0.86, size * 1.06, size * 1.06, COL_CORNICE)
    z_d0 = z0 + h_base + h_eave
    _add_frustum(bm, color_layer, cx, cy, z_d0, z_d0 + h_dome * 0.45, size * 0.56, size * 0.56, size * 0.52, size * 0.52, 4, COL_SHRINE, rot_z=math.pi / 4)
    _add_frustum(bm, color_layer, cx, cy, z_d0 + h_dome * 0.45, z_d0 + h_dome * 0.82, size * 0.52, size * 0.52, size * 0.32, size * 0.32, 4, COL_DOME, rot_z=math.pi / 4)
    _add_frustum(bm, color_layer, cx, cy, z_d0 + h_dome * 0.82, z_d0 + h_dome, size * 0.32, size * 0.32, size * 0.12, size * 0.12, 4, COL_DOME, rot_z=math.pi / 4)


def _add_sala_shrine(bm, color_layer, cx, cy, z0, length, width, height, yaw):
    """Add a rectangular barrel-vaulted sala pavilion aligned along yaw."""
    rot = Matrix.Rotation(yaw, 4, "Z")
    base_pos = Vector((cx, cy, z0))

    def _wpt(lx, ly, lz):
        return base_pos + (rot @ Vector((lx, ly, lz)))

    h_wall = height * 0.40
    h_eave = height * 0.15
    h_roof = height * 0.45

    sec_yz = [
        (-width * 0.42, 0.0, COL_WALL),
        (width * 0.42, 0.0, COL_WALL),
        (width * 0.42, h_wall, COL_WALL),
        (width * 0.56, h_wall + h_eave * 0.4, COL_CORNICE),
        (width * 0.46, h_wall + h_eave, COL_CORNICE),
        (width * 0.30, h_wall + h_eave + h_roof * 0.72, COL_SHRINE),
        (0.0, height, COL_DOME),
        (-width * 0.30, h_wall + h_eave + h_roof * 0.72, COL_SHRINE),
        (-width * 0.46, h_wall + h_eave, COL_CORNICE),
        (-width * 0.56, h_wall + h_eave * 0.4, COL_CORNICE),
        (-width * 0.42, h_wall, COL_WALL),
    ]
    v_left = [bm.verts.new(_wpt(-length * 0.5, py, pz)) for py, pz, _ in sec_yz]
    v_right = [bm.verts.new(_wpt(length * 0.5, py, pz)) for py, pz, _ in sec_yz]

    f_l = bm.faces.new(list(reversed(v_left)))
    f_r = bm.faces.new(v_right)
    for f in (f_l, f_r):
        f.smooth = False
        for l in f.loops:
            l[color_layer] = COL_WALL

    n = len(sec_yz)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((v_left[i], v_left[j], v_right[j], v_right[i]))
        f.smooth = False
        col = sec_yz[j][2]
        for l in f.loops:
            l[color_layer] = col

    out_pt = _wpt(0.0, width * 0.48, h_wall + h_eave * 0.45)
    _add_oriented_arch_tab(bm, color_layer, out_pt.x, out_pt.y, out_pt.z, yaw, width * 0.56, height * 0.46, 0.16, COL_DOME)


def _add_ring_hara(bm, color_layer, z0, ring_half, tier_h, num_salas, kuta_sz, sala_len, sala_wid, panjara_cnt=0):
    """Build a symmetrical connected Pallava hara perimeter cloister ring without overlapping joints."""
    cloister_outer = ring_half * 2.0 + kuta_sz * 0.28
    _add_box(bm, color_layer, 0.0, 0.0, z0, z0 + tier_h * 0.52, cloister_outer, cloister_outer, COL_WALL)

    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_kuta_shrine(bm, color_layer, sx * ring_half, sy * ring_half, z0, kuta_sz, tier_h)

    sides = [
        ((0.0, -ring_half), (1.0, 0.0), math.pi),
        ((0.0, ring_half), (-1.0, 0.0), 0.0),
        ((ring_half, 0.0), (0.0, -1.0), -math.pi * 0.5),
        ((-ring_half, 0.0), (0.0, 1.0), math.pi * 0.5),
    ]
    inner_edge = ring_half - kuta_sz * 0.52
    for (bcx, bcy), (tx, ty), yaw in sides:
        if num_salas == 1:
            sala_offsets = [0.0]
        else:
            step = (2.0 * inner_edge) / (num_salas + 0.55)
            sala_offsets = [(idx - (num_salas - 1) * 0.5) * step for idx in range(num_salas)]

        for off in sala_offsets:
            _add_sala_shrine(
                bm, color_layer, bcx + tx * off, bcy + ty * off, z0,
                sala_len, sala_wid, tier_h * 0.96, yaw
            )

        if panjara_cnt > 0:
            # Place compact panjara niches cleanly in the exact gaps flanking & separating the salas
            boundaries = [-inner_edge] + sala_offsets + [inner_edge]
            gap_mids = [(boundaries[i] + boundaries[i + 1]) * 0.5 for i in range(len(boundaries) - 1)]
            out_dir = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
            for off in gap_mids[:panjara_cnt]:
                ap = Vector((bcx + tx * off, bcy + ty * off, z0 + tier_h * 0.20)) + out_dir * (sala_wid * 0.38)
                _add_oriented_arch_tab(bm, color_layer, ap.x, ap.y, ap.z, yaw, 0.30, tier_h * 0.52, 0.16, COL_CORNICE)


def _add_eave_kudu_tabs(bm, color_layer, half_extent, z_eave, count_per_side, w=0.36, h=0.28):
    """Add horseshoe kudu dormer tabs along all 4 kapota eaves edges."""
    if count_per_side <= 0:
        return
    span = half_extent * 1.72
    configs = [
        (0.0, -half_extent, 1.0, 0.0, math.pi),
        (0.0, half_extent, -1.0, 0.0, 0.0),
        (half_extent, 0.0, 0.0, -1.0, -math.pi * 0.5),
        (-half_extent, 0.0, 0.0, 1.0, math.pi * 0.5),
    ]
    for bcx, bcy, tx, ty, yaw in configs:
        for i in range(count_per_side):
            t = 0.0 if count_per_side == 1 else (i / (count_per_side - 1) - 0.5)
            _add_oriented_arch_tab(
                bm, color_layer,
                bcx + tx * (t * span),
                bcy + ty * (t * span),
                z_eave,
                yaw, w, h, 0.14, COL_DOME
            )


def _add_octagonal_shikhara(bm, color_layer, z_neck0, z_top):
    """Build a prominent tall octagonal griva neck and full beehive Dravidian shikhara dome."""
    z_neck1 = z_neck0 + 0.34
    _add_frustum(bm, color_layer, 0.0, 0.0, z_neck0, z_neck1, 1.10, 1.10, 1.02, 1.02, 8, COL_WALL, rot_z=math.pi / 8)

    h_dome = z_top - z_neck1  # ~1.64 m tall dome shell over 2.50 m span (matches reference photos)
    profile = [
        (0.00, 1.12, COL_CORNICE),
        (0.08, 1.24, COL_DOME),
        (0.24, 1.27, COL_DOME),
        (0.45, 1.20, COL_DOME),
        (0.66, 1.02, COL_DOME),
        (0.83, 0.76, COL_SHRINE),
        (0.94, 0.48, COL_CORNICE),
        (1.00, 0.36, COL_CORNICE),
    ]
    segs = 16
    rings = []
    for t, rad, col in profile:
        z = z_neck1 + t * h_dome
        ring = []
        for i in range(segs):
            a = math.pi / 8.0 + 2.0 * math.pi * i / segs
            oct_mod = 1.04 if (i % 2 == 0) else 0.955
            ring.append(bm.verts.new((math.cos(a) * rad * oct_mod, math.sin(a) * rad * oct_mod, z)))
        rings.append((ring, col))

    for r_idx in range(len(rings) - 1):
        r0, col0 = rings[r_idx]
        r1, col1 = rings[r_idx + 1]
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.smooth = False
            c = col1 if r_idx > 0 else col0
            for l in f.loops:
                l[color_layer] = c

    f_bot = bm.faces.new(list(reversed(rings[0][0])))
    f_top = bm.faces.new(rings[-1][0])
    for f, col in ((f_bot, COL_WALL), (f_top, COL_CORNICE)):
        f.smooth = False
        for l in f.loops:
            l[color_layer] = col

    # 4 cardinal maha-nasika / kudu gable dormers rising cleanly from lower rim onto dome belly
    for yaw in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        out_dir = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
        p = out_dir * 1.16
        _add_oriented_arch_tab(
            bm, color_layer, p.x, p.y, z_neck1 - 0.16, yaw,
            width=0.68, height=h_dome * 0.58, depth=0.30, col=COL_CORNICE
        )
        p_in = out_dir * 1.24
        _add_oriented_arch_tab(
            bm, color_layer, p_in.x, p_in.y, z_neck1 - 0.12, yaw,
            width=0.36, height=h_dome * 0.36, depth=0.16, col=COL_SHADOW
        )


def build_dharmaraja_mesh():
    """Assemble the complete stylised Dharmaraja Ratha bmesh in Blender coordinates (+Z up, -Y front)."""
    bm = bmesh.new()
    color_layer = bm.loops.layers.color.new("Col")

    # 1. Symmetrical stepped rock plinth (OSM way/576022688 10.30 m x 10.80 m envelope; APPROX height 1.68 m)
    _add_box(bm, color_layer, 0.0, 0.0, 0.00, 0.50, 10.30, 10.80, COL_PLINTH, chamfer=0.14)
    _add_box(bm, color_layer, 0.0, 0.0, 0.50, 0.96, 9.60, 9.80, COL_PLINTH, chamfer=0.08)
    _add_box(bm, color_layer, 0.0, 0.0, 0.96, 1.36, 9.00, 9.00, COL_PLINTH_RECESS)
    _add_box(bm, color_layer, 0.0, 0.0, 1.36, 1.68, 9.24, 9.24, COL_PLINTH, chamfer=0.05)

    # 2. Ground floor pavilion (8.50 m x 8.50 m square per Wikipedia; z = 1.68 m -> 4.38 m, APPROX)
    z_g0, z_g1 = 1.68, 4.38
    _add_box(bm, color_layer, 0.0, 0.0, z_g0, z_g1, 5.55, 5.55, COL_SHADOW)

    # Four 1.52m corner piers flush at 8.50m x 8.50m -> 5.46m open bay / 3 = 1.82m equal bays
    pier_sz = 1.52
    pier_off = 4.25 - pier_sz * 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_corner_pier(bm, color_layer, sx * pier_off, sy * pier_off, z_g0, z_g1, pier_sz, pier_sz, (sx, sy))

    p_line = 3.88
    p_sep = 0.91
    for p_off in (-p_sep, p_sep):
        _add_pillar(bm, color_layer, p_off, -p_line, z_g0, z_g1 - 0.24, math.pi)
        _add_pillar(bm, color_layer, p_off, p_line, z_g0, z_g1 - 0.24, 0.0)
        _add_pillar(bm, color_layer, p_line, p_off, z_g0, z_g1 - 0.24, -math.pi * 0.5)
        _add_pillar(bm, color_layer, -p_line, p_off, z_g0, z_g1 - 0.24, math.pi * 0.5)

    _add_box(bm, color_layer, 0.0, 0.0, z_g1 - 0.24, z_g1, 8.52, 8.52, COL_CORNICE)

    # 3. Ground kapota overhanging eave (z = 4.38 m -> 5.02 m, projecting to 9.38 m x 9.38 m)
    _add_kapota_eave(bm, color_layer, 0.0, 0.0, 4.38, 4.86, 8.52, 8.52, 9.38, 9.38, COL_CORNICE)
    _add_eave_kudu_tabs(bm, color_layer, 4.66, 4.44, count_per_side=8, w=0.36, h=0.28)
    _add_box(bm, color_layer, 0.0, 0.0, 4.86, 5.04, 8.46, 8.46, COL_PLINTH_RECESS)

    # 4. Tier 1 (Tala 1, z = 5.04 m -> 6.72 m, APPROX)
    _add_box(bm, color_layer, 0.0, 0.0, 5.04, 6.30, 6.26, 6.26, COL_WALL)
    _add_ring_hara(bm, color_layer, z0=5.04, ring_half=3.54, tier_h=1.18, num_salas=3, kuta_sz=1.18, sala_len=1.00, sala_wid=0.92, panjara_cnt=4)
    _add_kapota_eave(bm, color_layer, 0.0, 0.0, 6.28, 6.62, 6.30, 6.30, 7.06, 7.06, COL_CORNICE)
    _add_eave_kudu_tabs(bm, color_layer, 3.51, 6.33, count_per_side=6, w=0.32, h=0.24)
    _add_box(bm, color_layer, 0.0, 0.0, 6.62, 6.72, 6.18, 6.18, COL_PLINTH_RECESS)

    # 5. Tier 2 (Tala 2, z = 6.72 m -> 8.08 m, APPROX)
    _add_box(bm, color_layer, 0.0, 0.0, 6.72, 7.72, 4.46, 4.46, COL_WALL)
    _add_ring_hara(bm, color_layer, z0=6.72, ring_half=2.54, tier_h=0.98, num_salas=3, kuta_sz=0.94, sala_len=0.76, sala_wid=0.76, panjara_cnt=0)
    _add_kapota_eave(bm, color_layer, 0.0, 0.0, 7.70, 7.98, 4.50, 4.50, 5.08, 5.08, COL_CORNICE)
    _add_eave_kudu_tabs(bm, color_layer, 2.52, 7.74, count_per_side=4, w=0.28, h=0.22)
    _add_box(bm, color_layer, 0.0, 0.0, 7.98, 8.08, 4.30, 4.30, COL_PLINTH_RECESS)

    # 6. Tier 3 (Tala 3 upper hara encircling neck base, z = 8.08 m -> 9.02 m, APPROX)
    _add_box(bm, color_layer, 0.0, 0.0, 8.08, 8.78, 2.74, 2.74, COL_WALL)
    _add_ring_hara(bm, color_layer, z0=8.08, ring_half=1.48, tier_h=0.78, num_salas=1, kuta_sz=0.76, sala_len=0.92, sala_wid=0.68, panjara_cnt=0)
    _add_kapota_eave(bm, color_layer, 0.0, 0.0, 8.76, 9.02, 2.76, 2.76, 3.06, 3.06, COL_CORNICE)

    # 7. Tall Octagonal griva neck + bulbous beehive shikhara dome (z = 9.02 m -> 11.00 m total height)
    _add_octagonal_shikhara(bm, color_layer, 9.02, 11.00)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp_edges = [
        e for e in bm.edges
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(32.0)
    ]
    if sharp_edges:
        bmesh.ops.split_edges(bm, edges=sharp_edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("Dharmaraja_Ratha_Mesh")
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


def _configure_preview_scene():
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

    sun_data = bpy.data.lights.new(name="KeySun", type="SUN")
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.94, 0.84)
    sun_obj = bpy.data.objects.new(name="KeySun", object_data=sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = Euler((math.radians(48), math.radians(15), math.radians(-38)), "XYZ")

    fill_data = bpy.data.lights.new(name="SkyFill", type="SUN")
    fill_data.energy = 1.1
    fill_data.color = (0.72, 0.84, 1.0)
    fill_obj = bpy.data.objects.new(name="SkyFill", object_data=fill_data)
    scene.collection.objects.link(fill_obj)
    fill_obj.rotation_euler = Euler((math.radians(65), 0.0, math.radians(145)), "XYZ")

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 42.0
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def _look_at(obj, eye, target):
    direction = Vector(target) - Vector(eye)
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.location = eye
    obj.rotation_euler = rot_quat.to_euler()


def render_previews(preview_dir):
    os.makedirs(preview_dir, exist_ok=True)
    cam = _configure_preview_scene()
    target = (0.0, 0.0, 5.4)
    views = {
        "front.png": (0.0, -21.5, 5.2),
        "three_quarter.png": (15.5, -16.5, 7.8),
        "side.png": (21.5, 0.0, 5.2),
        "top.png": (0.0, -8.5, 22.5),
    }
    for fname, eye in views.items():
        _look_at(cam, eye, target)
        bpy.context.scene.render.filepath = os.path.join(preview_dir, fname)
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
    size_bytes = os.path.getsize(output_path)
    print(f"[Export] Wrote {output_path} ({size_bytes} bytes, {size_bytes / 1024:.1f} KB)")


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


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Build stylised Dharmaraja Ratha .glb via Blender 5.2+")
    p.add_argument("--output", default=os.path.join("src", "frontend_webxr", "assets", "models", "dharmaraja_ratha.glb"))
    p.add_argument("--skip-glb", action="store_true", help="Skip writing .glb (e.g., when exporting .fbx only)")
    p.add_argument("--fbx-output", default="", help="Optional .fbx export path for Unity kiosk")
    p.add_argument("--preview-dir", default="", help="Optional folder for front/three_quarter/side/top PNG renders")
    return p.parse_args(argv)


def main():
    args = parse_args()
    _clear_scene()
    mesh = build_dharmaraja_mesh()
    obj = bpy.data.objects.new("Dharmaraja_Ratha", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(_create_granite_material())

    tri_count = sum(len(p.vertices) - 2 for p in mesh.polygons)
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    print(f"[Stats] Triangles: {tri_count} (limit < 15000), Vertices: {len(mesh.vertices)}, Materials: {len(obj.data.materials)}")
    print(f"[Stats] Blender BBox: X[{min(xs):.3f}, {max(xs):.3f}] Y[{min(ys):.3f}, {max(ys):.3f}] Z[{min(zs):.3f}, {max(zs):.3f}]")
    print(f"[Stats] glTF (+Y up, +Z front) BBox: X[{min(xs):.3f}, {max(xs):.3f}] Y[{min(zs):.3f}, {max(zs):.3f}] Z[{-max(ys):.3f}, {-min(ys):.3f}]")

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if args.output and not args.skip_glb:
        export_glb(args.output)
    if args.fbx_output:
        export_fbx(args.fbx_output)

    if args.preview_dir:
        render_previews(args.preview_dir)


if __name__ == "__main__":
    main()
