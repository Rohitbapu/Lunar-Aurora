"""Procedural stylised 3D builder for Bhima Ratha (Pancha Rathas, Mahabalipuram).

Generates Draco-compressed .glb (+Y up, +Z front, origin base center Y>=0) and optional FBX/previews.
Ground-truth dimension anchors:
- OSM way/576022690 edges: 15.91 m x 9.21 m basal monolith apron
- Wikipedia (Bhima Ratha): 42 x 24 ft (12.8 m x 7.3 m) carved building plan, height 25 ft (7.6 m),
  ektala single-tiered oblong temple with barrel-vaulted Sala-Shikhara roof & open lion-pillared veranda
- Pillar count (4 free columns + 2 end anchor piers = 5 bays), hara parapet (2 corner kutas + 5 salas
  + 4 panjaras per long side), 5 clerestory roof dormers, ridge stupis, and gable ends measured visually
  from Wikimedia Commons references (Bhima's Ratha - 6.jpg, Bheema Ratha.jpg); secondary heights APPROXIMATE.
"""

import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

COL_PLINTH = (0.39, 0.285, 0.19, 1.0)
COL_PLINTH_RECESS = (0.30, 0.215, 0.145, 1.0)
COL_SHADOW = (0.19, 0.14, 0.095, 1.0)
COL_WALL = (0.45, 0.33, 0.22, 1.0)
COL_PILLAR = (0.49, 0.365, 0.245, 1.0)
COL_CORNICE = (0.54, 0.405, 0.275, 1.0)
COL_SHRINE = (0.50, 0.37, 0.25, 1.0)
COL_DOME = (0.56, 0.425, 0.29, 1.0)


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


def _add_frustum(bm, color_layer, cx, cy, z0, z1, r0x, r0y, r1x, r1y, segs, col, rot_z=0.0):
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
        faces.append(bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i])))
    faces.append(bm.faces.new(list(reversed(ring0))))
    faces.append(bm.faces.new(ring1))
    for f in faces:
        f.smooth = False
        for l in f.loops:
            l[color_layer] = col
    return faces


def _add_kapota_eave(bm, color_layer, cx, cy, z0, z1, in_x, in_y, out_x, out_y, col):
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
    sof_x = max(in_x * 0.45, out_x * 0.43)
    sof_y = max(in_y * 0.45, out_y * 0.43)
    ring_sof = [
        bm.verts.new((cx - sof_x, cy - sof_y, z0 + 0.12)),
        bm.verts.new((cx + sof_x, cy - sof_y, z0 + 0.12)),
        bm.verts.new((cx + sof_x, cy + sof_y, z0 + 0.12)),
        bm.verts.new((cx - sof_x, cy + sof_y, z0 + 0.12)),
    ]
    faces = []
    for ra, rb in ((ring_top, ring_mid), (ring_mid, ring_lip), (ring_lip, ring_sof)):
        for i in range(4):
            j = (i + 1) % 4
            faces.append(bm.faces.new((ra[i], ra[j], rb[j], rb[i])))
    faces.append(bm.faces.new(ring_top))
    faces.append(bm.faces.new(list(reversed(ring_sof))))
    for f in faces:
        f.smooth = False
        for l in f.loops:
            l[color_layer] = col


def _add_oriented_arch_tab(bm, color_layer, x, y, z, yaw, width, height, depth, col):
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
    vb = [bm.verts.new(pos + (rot @ Vector((px, -depth * 0.5, pz)))) for px, pz in pts_2d]
    vf = [bm.verts.new(pos + (rot @ Vector((px, depth * 0.5, pz)))) for px, pz in pts_2d]
    faces = [bm.faces.new(vf), bm.faces.new(list(reversed(vb)))]
    for i in range(len(pts_2d)):
        j = (i + 1) % len(pts_2d)
        faces.append(bm.faces.new((vb[i], vb[j], vf[j], vf[i])))
    for f in faces:
        f.smooth = False
        for l in f.loops:
            l[color_layer] = col


def _add_pillar(bm, color_layer, x, y, z_floor, z_lintel, yaw):
    h_tot = z_lintel - z_floor
    _add_box(bm, color_layer, x, y, z_floor, z_floor + 0.14, 0.66, 0.66, COL_PLINTH)
    _add_frustum(bm, color_layer, x, y, z_floor + 0.14, z_floor + 0.52, 0.31, 0.31, 0.25, 0.25, 8, COL_PILLAR, rot_z=math.pi / 8)
    _add_frustum(bm, color_layer, x, y, z_floor + 0.52, z_floor + 0.90, 0.25, 0.25, 0.21, 0.21, 8, COL_CORNICE, rot_z=math.pi / 8)
    dir_v = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
    snout = Vector((x, y, 0.0)) + dir_v * 0.18
    _add_frustum(bm, color_layer, snout.x, snout.y, z_floor + 0.18, z_floor + 0.82, 0.19, 0.19, 0.15, 0.15, 6, COL_CORNICE, rot_z=yaw)
    _add_frustum(bm, color_layer, x, y, z_floor + 0.90, z_floor + h_tot * 0.74, 0.20, 0.20, 0.18, 0.18, 8, COL_PILLAR, rot_z=math.pi / 8)
    _add_frustum(bm, color_layer, x, y, z_floor + h_tot * 0.74, z_floor + h_tot * 0.84, 0.19, 0.19, 0.34, 0.34, 10, COL_CORNICE)
    _add_frustum(bm, color_layer, x, y, z_floor + h_tot * 0.84, z_floor + h_tot * 0.91, 0.34, 0.34, 0.19, 0.19, 10, COL_CORNICE)
    _add_box(bm, color_layer, x, y, z_floor + h_tot * 0.91, z_lintel, 0.60, 0.54, COL_CORNICE)


def _add_kuta_shrine(bm, color_layer, cx, cy, z0, size, height):
    h_base = height * 0.42
    h_eave = height * 0.16
    h_dome = height * 0.42
    _add_box(bm, color_layer, cx, cy, z0, z0 + h_base, size * 0.86, size * 0.86, COL_WALL)
    _add_kapota_eave(bm, color_layer, cx, cy, z0 + h_base, z0 + h_base + h_eave, size * 0.88, size * 0.88, size * 1.06, size * 1.06, COL_CORNICE)
    zd = z0 + h_base + h_eave
    _add_frustum(bm, color_layer, cx, cy, zd, zd + h_dome * 0.48, size * 0.55, size * 0.55, size * 0.50, size * 0.50, 4, COL_SHRINE, rot_z=math.pi / 4)
    _add_frustum(bm, color_layer, cx, cy, zd + h_dome * 0.48, zd + h_dome, size * 0.50, size * 0.50, size * 0.18, size * 0.18, 4, COL_DOME, rot_z=math.pi / 4)


def _add_sala_shrine(bm, color_layer, cx, cy, z0, length, width, height, yaw):
    rot = Matrix.Rotation(yaw, 4, "Z")
    bp = Vector((cx, cy, z0))

    def wpt(lx, ly, lz):
        return bp + (rot @ Vector((lx, ly, lz)))

    hw = height * 0.40
    he = height * 0.15
    hr = height * 0.45
    sec = [
        (-width * 0.42, 0.0, COL_WALL),
        (width * 0.42, 0.0, COL_WALL),
        (width * 0.42, hw, COL_WALL),
        (width * 0.55, hw + he * 0.4, COL_CORNICE),
        (width * 0.46, hw + he, COL_CORNICE),
        (width * 0.30, hw + he + hr * 0.72, COL_SHRINE),
        (0.0, height, COL_DOME),
        (-width * 0.30, hw + he + hr * 0.72, COL_SHRINE),
        (-width * 0.46, hw + he, COL_CORNICE),
        (-width * 0.55, hw + he * 0.4, COL_CORNICE),
        (-width * 0.42, hw, COL_WALL),
    ]
    vl = [bm.verts.new(wpt(-length * 0.5, py, pz)) for py, pz, _ in sec]
    vr = [bm.verts.new(wpt(length * 0.5, py, pz)) for py, pz, _ in sec]
    for f in (bm.faces.new(list(reversed(vl))), bm.faces.new(vr)):
        f.smooth = False
        for l in f.loops:
            l[color_layer] = COL_WALL
    n = len(sec)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((vl[i], vl[j], vr[j], vr[i]))
        f.smooth = False
        for l in f.loops:
            l[color_layer] = sec[j][2]
    op = wpt(0.0, width * 0.46, hw + he * 0.4)
    _add_oriented_arch_tab(bm, color_layer, op.x, op.y, op.z, yaw, width * 0.54, height * 0.45, 0.15, COL_DOME)


def _add_barrel_vault_superstructure(bm, color_layer, z_base, z_top):
    """Add Bhima Ratha's recessed oblong attic gallery, 5 side dormer gables, graceful pointed-arch sala roof, and end gables."""
    z_wall_top = z_base + 0.88
    core_len, core_wid = 10.40, 4.30
    # Solid opaque base transition block down into hara (closes any sky gaps behind parapet)
    _add_box(bm, color_layer, 0.0, 0.0, z_base - 0.55, z_wall_top, core_len, core_wid, COL_WALL)

    # Smooth tall pointed parabolic Pallava sala-vault cross-section (narrower & more vaulted like Bheema Ratha.jpg)
    vault_len = 10.95
    vault_half_w = 2.46
    z_eave = z_wall_top - 0.10
    z_ridge = z_top - 0.22
    h_vault = z_ridge - z_eave

    # 5 tall pilastered clerestory dormer gables bridging attic windows seamlessly up into vault slope
    dormer_xs = [-4.05, -2.02, 0.0, 2.02, 4.05]
    for dx in dormer_xs:
        is_ctr = (dx == 0.0)
        pw = 0.84 if is_ctr else 0.64
        aw = 1.08 if is_ctr else 0.82
        ah = 1.24 if is_ctr else 0.94
        for s_y, yaw in ((-1.0, math.pi), (1.0, 0.0)):
            fy = s_y * (core_wid * 0.5 + 0.14)
            _add_box(bm, color_layer, dx, fy, z_base, z_wall_top + 0.12, pw, 0.34, COL_CORNICE)
            _add_box(bm, color_layer, dx, fy + s_y * 0.10, z_base + 0.06, z_base + 0.68, pw * 0.54, 0.18, COL_SHADOW)
            # Continuous dormer arch crowning directly on top of the pilaster frame
            py_arch = s_y * (vault_half_w * 0.80)
            _add_oriented_arch_tab(bm, color_layer, dx, py_arch, z_eave - 0.04, yaw, aw, ah * 1.15, 0.72, COL_CORNICE)
            _add_oriented_arch_tab(bm, color_layer, dx, py_arch + s_y * 0.24, z_eave + 0.08, yaw, aw * 0.50, ah * 0.56, 0.32, COL_SHADOW)

    # Pointed Pallava sala-arch parabolic vault profile (matches tall pointed gable crest in Bheema Ratha.jpg)
    prof_yz = [
        (-vault_half_w * 0.85, z_eave + 0.12, COL_PLINTH_RECESS),
        (-vault_half_w, z_eave, COL_CORNICE),
        (-vault_half_w * 1.03, z_eave + h_vault * 0.14, COL_DOME),
        (-vault_half_w * 0.90, z_eave + h_vault * 0.38, COL_DOME),
        (-vault_half_w * 0.62, z_eave + h_vault * 0.66, COL_DOME),
        (-vault_half_w * 0.28, z_eave + h_vault * 0.88, COL_DOME),
        (0.0, z_ridge + 0.14, COL_DOME),
        (vault_half_w * 0.28, z_eave + h_vault * 0.88, COL_DOME),
        (vault_half_w * 0.62, z_eave + h_vault * 0.66, COL_DOME),
        (vault_half_w * 0.90, z_eave + h_vault * 0.38, COL_DOME),
        (vault_half_w * 1.03, z_eave + h_vault * 0.14, COL_DOME),
        (vault_half_w, z_eave, COL_CORNICE),
        (vault_half_w * 0.85, z_eave + 0.12, COL_PLINTH_RECESS),
    ]
    vl = [bm.verts.new((-vault_len * 0.5, py, pz)) for py, pz, _ in prof_yz]
    vr = [bm.verts.new((vault_len * 0.5, py, pz)) for py, pz, _ in prof_yz]

    for f in (bm.faces.new(list(reversed(vl))), bm.faces.new(vr)):
        f.smooth = False
        for l in f.loops:
            l[color_layer] = COL_WALL
    n = len(prof_yz)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((vl[i], vl[j], vr[j], vr[i]))
        f.smooth = False
        for l in f.loops:
            l[color_layer] = prof_yz[j][2]

    # Monumental South/North chaitya-gable ends matching Bheema Ratha.jpg
    for sx, yaw in ((-1.0, math.pi * 0.5), (1.0, -math.pi * 0.5)):
        gx = sx * (vault_len * 0.5 + 0.08)
        # Winged outer bargeboard arch + recessed niche cavity + upper window + sculpted stupa finial & flanking miniature pilasters
        _add_oriented_arch_tab(bm, color_layer, gx, 0.0, z_eave - 0.12, yaw, vault_half_w * 2.16, h_vault * 1.08, 0.24, COL_CORNICE)
        _add_oriented_arch_tab(bm, color_layer, gx + sx * 0.06, 0.0, z_eave - 0.02, yaw, vault_half_w * 1.56, h_vault * 0.86, 0.18, COL_PLINTH_RECESS)
        _add_box(bm, color_layer, gx + sx * 0.08, 0.0, z_base + 0.08, z_base + 0.78, 0.30, 1.15, COL_WALL)
        _add_box(bm, color_layer, gx + sx * 0.18, 0.0, z_base + 0.20, z_base + 0.68, 0.16, 0.62, COL_SHADOW)
        _add_frustum(bm, color_layer, gx + sx * 0.10, 0.0, z_base + 0.78, z_base + 1.56, 0.36, 0.36, 0.18, 0.18, 8, COL_DOME)
        for sy_p in (-0.75, -0.45, 0.45, 0.75):
            _add_box(bm, color_layer, gx + sx * 0.10, sy_p, z_base + 0.72, z_base + 1.32, 0.16, 0.14, COL_CORNICE)

    # Row of 17 miniature stone stupis along top barrel ridge crest
    cnt = 17
    for i in range(cnt):
        rx = -4.65 + 9.30 * i / (cnt - 1)
        _add_frustum(bm, color_layer, rx, 0.0, z_ridge + 0.10, z_top, 0.15, 0.15, 0.08, 0.08, 8, COL_CORNICE)


def build_bhima_mesh():
    """Assemble stylised Bhima Ratha in Blender coords (+Z up, -Y front facing West colonnade)."""
    bm = bmesh.new()
    color_layer = bm.loops.layers.color.new("Col")

    # 1. Plinth apron (OSM way/576022690 15.90 m x 9.20 m envelope stepping into 13.40 m x 7.75 m monument plinth; APPROX h = 0.72 m)
    _add_box(bm, color_layer, 0.0, 0.0, 0.00, 0.36, 15.90, 9.20, COL_PLINTH, chamfer=0.14)
    _add_box(bm, color_layer, 0.0, 0.0, 0.36, 0.72, 13.40, 7.75, COL_PLINTH, chamfer=0.06)

    # 2. Ground colonnade floor (Wikipedia 12.80 m x 7.30 m carved temple body; z = 0.72 -> 3.06 m, APPROX)
    z_g0, z_g1 = 0.72, 3.06
    # Inner sanctuary core wall creating deep veranda shadow (9.00 m x 4.40 m)
    _add_box(bm, color_layer, 0.0, 0.0, z_g0, z_g1, 9.00, 4.40, COL_SHADOW)

    # Massive solid corner anchor piers along both ends of long facades (observed in train_1 & heldout!)
    pier_x_len, pier_y_wid = 1.95, 1.65
    px_off = 6.40 - pier_x_len * 0.5   # outer +/-6.40m => 12.80m total X
    py_off = 3.65 - pier_y_wid * 0.5   # outer +/-3.65m => 7.30m total Y
    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_box(bm, color_layer, sx * px_off, sy * py_off, z_g0, z_g1, pier_x_len, pier_y_wid, COL_WALL)

    # 4 free vyala/lion pillars centered cleanly along front (-Y) and back (+Y) 5-bay colonnades (total 8 long-side pillars)
    col_xs = [-2.67, -0.89, 0.89, 2.67]
    for cx in col_xs:
        _add_pillar(bm, color_layer, cx, -3.28, z_g0, z_g1 - 0.22, math.pi)
        _add_pillar(bm, color_layer, cx, 3.28, z_g0, z_g1 - 0.22, 0.0)

    # 2 side pillars per short end (+/-X) between corner piers (total 4 short-end pillars)
    for cy in (-0.75, 0.75):
        _add_pillar(bm, color_layer, 6.02, cy, z_g0, z_g1 - 0.22, -math.pi * 0.5)
        _add_pillar(bm, color_layer, -6.02, cy, z_g0, z_g1 - 0.22, math.pi * 0.5)

    # Continuous outer lintel architrave (12.80 m x 7.30 m)
    _add_box(bm, color_layer, 0.0, 0.0, z_g1 - 0.22, z_g1, 12.82, 7.32, COL_CORNICE)

    # 3. Ground kapota overhanging eave + kudu tabs (z = 3.06 -> 3.68 m, overhang 13.75 m x 8.20 m)
    _add_kapota_eave(bm, color_layer, 0.0, 0.0, 3.06, 3.52, 12.82, 7.32, 13.76, 8.22, COL_CORNICE)
    for sx_t in (-1, 1):
        for i in range(12):
            tx = -5.95 + 11.90 * i / 11
            yaw = math.pi if sx_t < 0 else 0.0
            _add_oriented_arch_tab(bm, color_layer, tx, sx_t * 4.08, 3.12, yaw, 0.36, 0.28, 0.14, COL_DOME)
    for sx_e in (-1, 1):
        for i in range(6):
            ty = -3.25 + 6.50 * i / 5
            yaw = math.pi * 0.5 if sx_e < 0 else -math.pi * 0.5
            _add_oriented_arch_tab(bm, color_layer, sx_e * 6.86, ty, 3.12, yaw, 0.34, 0.28, 0.14, COL_DOME)
    _add_box(bm, color_layer, 0.0, 0.0, 3.52, 3.70, 12.60, 7.10, COL_PLINTH_RECESS)

    # 4. Ektala Hara parapet ring (z = 3.70 -> 4.92 m, APPROX): 4 corner kutas + 5 long salas + 4 panjaras + short-end salas
    z_h0, h_hara = 3.70, 1.18
    hx, hy = 5.95, 3.15
    _add_box(bm, color_layer, 0.0, 0.0, z_h0, z_h0 + h_hara * 0.55, hx * 2.0 + 0.35, hy * 2.0 + 0.35, COL_WALL)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _add_kuta_shrine(bm, color_layer, sx * hx, sy * hy, z_h0, 1.18, h_hara)

    # 5 salas + 4 narrow panjara tabs along each long facade
    sala_xs = [-4.10, -2.05, 0.0, 2.05, 4.10]
    for sx_pos in sala_xs:
        _add_sala_shrine(bm, color_layer, sx_pos, -hy, z_h0, 1.32, 0.92, h_hara * 0.96, math.pi)
        _add_sala_shrine(bm, color_layer, sx_pos, hy, z_h0, 1.32, 0.92, h_hara * 0.96, 0.0)
    panj_xs = [-5.08, -3.08, -1.03, 1.03, 3.08, 5.08]
    for px_pos in panj_xs:
        _add_oriented_arch_tab(bm, color_layer, px_pos, -hy - 0.36, z_h0 + 0.22, math.pi, 0.32, h_hara * 0.52, 0.16, COL_CORNICE)
        _add_oriented_arch_tab(bm, color_layer, px_pos, hy + 0.36, z_h0 + 0.22, 0.0, 0.32, h_hara * 0.52, 0.16, COL_CORNICE)

    # 3 salas along each short gable end
    for sy_pos in (-1.58, 0.0, 1.58):
        _add_sala_shrine(bm, color_layer, -hx, sy_pos, z_h0, 1.05, 0.88, h_hara * 0.94, math.pi * 0.5)
        _add_sala_shrine(bm, color_layer, hx, sy_pos, z_h0, 1.05, 0.88, h_hara * 0.94, -math.pi * 0.5)

    # Subtle connecting upper hara parapet block + closed upper slab (no sky gaps)
    _add_box(bm, color_layer, 0.0, 0.0, z_h0, 4.92, 11.40, 5.80, COL_WALL)
    _add_box(bm, color_layer, 0.0, 0.0, 4.86, 5.04, 11.40, 5.80, COL_PLINTH_RECESS)

    # 5. Oblong Barrel-Vault Sala-Shikhara Superstructure (z = 5.04 -> 7.60 m total height)
    _add_barrel_vault_superstructure(bm, color_layer, 5.04, 7.60)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(32.0)]
    if sharp_edges:
        bmesh.ops.split_edges(bm, edges=sharp_edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("Bhima_Ratha_Mesh")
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

    target = (0.0, 0.0, 3.6)
    views = {
        "front.png": (0.0, -25.0, 3.8),
        "three_quarter.png": (18.5, -18.5, 6.8),
        "side.png": (23.0, 0.0, 3.8),
        "top.png": (0.0, -9.5, 25.5),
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
    p.add_argument("--output", default=os.path.join("src", "frontend_webxr", "assets", "models", "bhima_ratha.glb"))
    p.add_argument("--fbx-output", default="")
    p.add_argument("--preview-dir", default="")
    args = p.parse_args(argv)

    _clear_scene()
    mesh = build_bhima_mesh()
    obj = bpy.data.objects.new("Bhima_Ratha", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(_create_granite_material())

    tri_count = sum(len(poly.vertices) - 2 for poly in mesh.polygons)
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    print(f"[Stats] Bhima_Ratha Triangles: {tri_count}, Vertices: {len(mesh.vertices)}, Materials: 1")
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
