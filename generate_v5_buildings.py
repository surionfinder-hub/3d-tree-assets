"""
Procedural 3D Buildings & Architecture Pack Generator (v5.0) — Blender 4.0+
Generates 160 distinct, scaled, architecturally detailed 3D building assets with
emissive lighting systems across 9 organized subfolders under buildings/:
  - houses/             (25)
  - countryside/        (20)
  - apartments/         (20)
  - skyscrapers/        (20)
  - commercial/         (20 — incl. petrol pumps / gas stations)
  - emergency_civic/    (18 — incl. fire stations, police stations, hospitals)
  - towers_lights/      (15 — incl. lighthouses, floodlight & radio towers)
  - military_bases/     (12 — incl. full army base compound, radar, bunker, hangar)
  - airport_transport/  (10 — incl. airport terminal, ATC tower, train/bus/port)

Total new assets: 160 | Grand total v5.0 repo assets: 236
"""

import json
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BUILDINGS_DIR = os.path.join(SCRIPT_DIR, "buildings")


# ---------------------------------------------------------------------------
# Material & Color Helpers (with Emissive Lighting System!)
# ---------------------------------------------------------------------------

def hex_to_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (s2l(r), s2l(g), s2l(b), alpha)


def make_mat(name, hex_color, roughness=0.72, metallic=0.0,
             emission_hex=None, emission_strength=0.0, specular=0.4):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgba = hex_to_rgba(hex_color)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if emission_hex and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_to_rgba(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.diffuse_color = rgba
    return mat


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_obj(name, bm, mat, smooth=False):
    if len(bm.verts) == 0:
        bm.free()
        return None
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Architectural bmesh Primitives
# ---------------------------------------------------------------------------

def add_box(bm, center, size, rot_z=0.0, rot_x=0.0, rot_y=0.0):
    mat = (Matrix.Translation(Vector(center))
           @ Euler((rot_x, rot_y, rot_z)).to_matrix().to_4x4()
           @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def add_cyl(bm, center, r1, r2, height, seg=12, rot_x=0.0, rot_y=0.0, rot_z=0.0):
    mat = Matrix.Translation(Vector(center)) @ Euler((rot_x, rot_y, rot_z)).to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=height, matrix=mat)


def add_dome(bm, center, radius, seg=14, rings=8):
    mat = Matrix.Translation(Vector(center))
    res = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=radius, matrix=mat)
    # Keep upper hemisphere + slightly flatten base
    for v in res["verts"]:
        if v.co.z < center[2]:
            v.co.z = center[2]


def add_gable_roof(bm, center_xy, z_base, width, depth, height, overhang=0.35, axis="y"):
    cx, cy = center_xy
    hw, hd = width * 0.5 + overhang, depth * 0.5 + overhang
    if axis == "y":
        v = [
            bm.verts.new(Vector((cx - hw, cy - hd, z_base))),
            bm.verts.new(Vector((cx + hw, cy - hd, z_base))),
            bm.verts.new(Vector((cx + hw, cy + hd, z_base))),
            bm.verts.new(Vector((cx - hw, cy + hd, z_base))),
            bm.verts.new(Vector((cx, cy - hd, z_base + height))),
            bm.verts.new(Vector((cx, cy + hd, z_base + height))),
        ]
        bm.faces.new((v[0], v[1], v[4]))
        bm.faces.new((v[2], v[3], v[5]))
        bm.faces.new((v[0], v[4], v[5], v[3]))
        bm.faces.new((v[1], v[2], v[5], v[4]))
        bm.faces.new((v[3], v[2], v[1], v[0]))
    else:
        v = [
            bm.verts.new(Vector((cx - hw, cy - hd, z_base))),
            bm.verts.new(Vector((cx + hw, cy - hd, z_base))),
            bm.verts.new(Vector((cx + hw, cy + hd, z_base))),
            bm.verts.new(Vector((cx - hw, cy + hd, z_base))),
            bm.verts.new(Vector((cx - hw, cy, z_base + height))),
            bm.verts.new(Vector((cx + hw, cy, z_base + height))),
        ]
        bm.faces.new((v[0], v[4], v[3]))
        bm.faces.new((v[1], v[2], v[5]))
        bm.faces.new((v[0], v[1], v[5], v[4]))
        bm.faces.new((v[2], v[3], v[4], v[5]))
        bm.faces.new((v[3], v[2], v[1], v[0]))


def add_hip_roof(bm, center_xy, z_base, width, depth, height, overhang=0.35):
    cx, cy = center_xy
    hw, hd = width * 0.5 + overhang, depth * 0.5 + overhang
    rx, ry = hw * 0.42, hd * 0.42
    b = [
        bm.verts.new(Vector((cx - hw, cy - hd, z_base))),
        bm.verts.new(Vector((cx + hw, cy - hd, z_base))),
        bm.verts.new(Vector((cx + hw, cy + hd, z_base))),
        bm.verts.new(Vector((cx - hw, cy + hd, z_base))),
    ]
    t = [
        bm.verts.new(Vector((cx - rx, cy - ry, z_base + height))),
        bm.verts.new(Vector((cx + rx, cy - ry, z_base + height))),
        bm.verts.new(Vector((cx + rx, cy + ry, z_base + height))),
        bm.verts.new(Vector((cx - rx, cy + ry, z_base + height))),
    ]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((b[i], b[j], t[j], t[i]))
    bm.faces.new((t[0], t[1], t[2], t[3]))
    bm.faces.new((b[3], b[2], b[1], b[0]))


def add_windows_grid(bm_win, cx, cy, z0, width, depth, floors, floor_h,
                     cols_x=3, cols_y=2, win_w=0.95, win_h=1.25, lit_mask=None, rng=None):
    """Places crisp emissive window panes on all 4 facades."""
    for fl in range(floors):
        zc = z0 + fl * floor_h + floor_h * 0.54
        # Front / Back (+/-Y)
        for i in range(cols_x):
            x = cx - width * 0.5 + (i + 0.5) * (width / cols_x)
            if lit_mask is None or (rng and rng.random() < lit_mask):
                add_box(bm_win, (x, cy - depth * 0.5 - 0.04, zc), (win_w, 0.08, win_h))
            if lit_mask is None or (rng and rng.random() < lit_mask):
                add_box(bm_win, (x, cy + depth * 0.5 + 0.04, zc), (win_w, 0.08, win_h))
        # Left / Right (+/-X)
        for j in range(cols_y):
            y = cy - depth * 0.5 + (j + 0.5) * (depth / cols_y)
            if lit_mask is None or (rng and rng.random() < lit_mask):
                add_box(bm_win, (cx - width * 0.5 - 0.04, y, zc), (0.08, win_w, win_h))
            if lit_mask is None or (rng and rng.random() < lit_mask):
                add_box(bm_win, (cx + width * 0.5 + 0.04, y, zc), (0.08, win_w, win_h))


def add_pillars(bm, positions, z0, height, radius=0.18, seg=8):
    for px, py in positions:
        add_cyl(bm, (px, py, z0 + height * 0.5), radius, radius, height, seg=seg)


def add_base_pad(bm, w, d, h=0.22):
    add_box(bm, (0, 0, h * 0.5), (w, d, h))


# ---------------------------------------------------------------------------
# Color Palettes
# ---------------------------------------------------------------------------

WALL_PALETTES = [
    ("#F4F1EA", "#B84A39"), ("#E8DEC8", "#4E342E"), ("#D8E2DC", "#3D5A80"),
    ("#FFE5D9", "#9D4EDD"), ("#E6ECEF", "#2B2D42"), ("#F2E9E4", "#C97B63"),
    ("#DCE1DE", "#2D6A4F"), ("#FAF0CA", "#D95D39"), ("#EDF2F4", "#8D99AE"),
    ("#E5E5E5", "#1D3557"),
]

GLASS_COLORS = ["#6EC1E4", "#48CAE4", "#90E0EF", "#3A86FF", "#2EC4B6", "#A2D2FF"]
LIGHT_WARM = "#FFE599"
LIGHT_COOL = "#B8F2FF"
LIGHT_RED = "#FF3B30"
LIGHT_BLUE = "#00A2FF"
LIGHT_GREEN = "#39FF14"


# ---------------------------------------------------------------------------
# 9 Architectural Category Builders
# ---------------------------------------------------------------------------

def build_building(group, spec):
    clear_scene()
    rng = random.Random(spec["seed"])
    idx = spec["idx"]
    wall_hex, roof_hex = WALL_PALETTES[idx % len(WALL_PALETTES)]
    wall_hex = spec.get("wall", wall_hex)
    roof_hex = spec.get("roof", roof_hex)

    m_wall = make_mat("Wall", wall_hex, roughness=0.78)
    m_roof = make_mat("Roof", roof_hex, roughness=0.70)
    m_trim = make_mat("Trim", spec.get("trim", "#CFD4DA"), roughness=0.55)
    m_dark = make_mat("DarkDetail", spec.get("dark", "#2B3036"), roughness=0.52, metallic=0.25)
    m_base = make_mat("Foundation", "#6C757D", roughness=0.90)
    m_glow = make_mat("WindowGlow", spec.get("glow", LIGHT_WARM), roughness=0.12,
                      emission_hex=spec.get("glow", LIGHT_WARM), emission_strength=2.2)
    m_beacon = make_mat("Beacon", spec.get("beacon", LIGHT_RED), roughness=0.1,
                        emission_hex=spec.get("beacon", LIGHT_RED), emission_strength=4.0)
    m_accent = make_mat("Accent", spec.get("accent", LIGHT_BLUE), roughness=0.25,
                        emission_hex=spec.get("accent_em"), emission_strength=3.2 if spec.get("accent_em") else 0.0)

    bm_w = bmesh.new()
    bm_r = bmesh.new()
    bm_t = bmesh.new()
    bm_d = bmesh.new()
    bm_b = bmesh.new()
    bm_g = bmesh.new()
    bm_bc = bmesh.new()
    bm_a = bmesh.new()

    if group == "houses":
        w = rng.uniform(6.2, 9.2)
        d = rng.uniform(5.6, 8.2)
        floors = 1 if idx % 3 == 0 else (2 if idx % 3 == 1 else 3)
        fh = 2.9
        h = floors * fh
        add_base_pad(bm_b, w + 2.4, d + 2.4, 0.25)
        add_box(bm_w, (0, 0, 0.25 + h * 0.5), (w, d, h))
        # Porch & pillars
        pw, pd = w * 0.52, 1.5
        add_box(bm_b, (0, -d * 0.5 - pd * 0.5, 0.16), (pw, pd, 0.32))
        add_box(bm_r, (0, -d * 0.5 - pd * 0.5, 0.25 + fh + 0.12), (pw + 0.3, pd + 0.25, 0.22))
        add_pillars(bm_t, [(-pw * 0.44, -d * 0.5 - pd + 0.2), (pw * 0.44, -d * 0.5 - pd + 0.2)], 0.25, fh, 0.14)
        # Door + porch light
        add_box(bm_d, (0, -d * 0.5 - 0.06, 0.25 + 1.1), (1.1, 0.12, 2.2))
        add_box(bm_g, (0.78, -d * 0.5 - 0.10, 0.25 + 1.85), (0.20, 0.16, 0.28))
        # Roof variation
        if idx % 3 == 0:
            add_gable_roof(bm_r, (0, 0), 0.25 + h, w, d, 2.2, 0.45, axis="y" if idx % 2 == 0 else "x")
        elif idx % 3 == 1:
            add_hip_roof(bm_r, (0, 0), 0.25 + h, w, d, 2.1, 0.45)
        else:
            # Modern flat villa roof + overhang + parapet
            add_box(bm_r, (0, 0, 0.25 + h + 0.22), (w + 0.9, d + 0.9, 0.42))
            add_box(bm_t, (0, 0, 0.25 + h + 0.52), (w + 0.4, d + 0.4, 0.24))
        # Chimney or garage wing
        if idx % 2 == 0:
            add_box(bm_t, (w * 0.28, d * 0.15, 0.25 + h + 1.6), (0.75, 0.75, 2.2))
        else:
            add_box(bm_w, (w * 0.5 + 1.7, 0.2, 0.25 + 1.5), (3.4, d * 0.78, 3.0))
            add_box(bm_r, (w * 0.5 + 1.7, 0.2, 0.25 + 3.12), (3.8, d * 0.84, 0.28))
            add_box(bm_t, (w * 0.5 + 1.7, -d * 0.39 - 0.05, 0.25 + 1.25), (2.4, 0.1, 2.1))
        add_windows_grid(bm_g, 0, 0, 0.25, w, d, floors, fh, cols_x=3, cols_y=2, win_w=1.0, win_h=1.25)

    elif group == "countryside":
        style = idx % 5
        add_base_pad(bm_b, 10.5, 9.5, 0.22)
        if style == 0:  # Red Barn + Silo
            w, d, h = 7.4, 9.0, 4.4
            add_box(bm_w, (0, 0, 0.22 + h * 0.5), (w, d, h))
            add_gable_roof(bm_r, (0, 0), 0.22 + h, w, d, 3.0, 0.45, axis="y")
            add_box(bm_t, (0, -d * 0.5 - 0.06, 0.22 + 1.7), (2.8, 0.12, 3.4))
            add_cyl(bm_t, (w * 0.5 + 1.6, 1.5, 0.22 + 4.2), 1.45, 1.45, 8.4, 16)
            add_dome(bm_r, (w * 0.5 + 1.6, 1.5, 0.22 + 8.4), 1.48, 16, 8)
            add_box(bm_g, (0, -d * 0.5 - 0.08, 0.22 + h + 1.1), (1.1, 0.12, 1.1))
        elif style == 1:  # Windmill with 4 blades
            add_cyl(bm_w, (0, 0, 0.22 + 5.2), 2.35, 1.25, 10.4, 12)
            add_dome(bm_r, (0, 0, 0.22 + 10.4), 1.32, 12, 8)
            add_box(bm_d, (0, -1.65, 0.22 + 8.8), (0.38, 0.75, 0.38))
            for k in range(4):
                ang = k * math.pi * 0.5 + 0.35
                add_box(bm_t, (math.cos(ang) * 2.4, -2.02, 0.22 + 8.8 + math.sin(ang) * 2.4), (4.6, 0.08, 0.68), rot_y=-ang)
            add_box(bm_g, (0, -2.05, 0.22 + 3.2), (0.7, 0.1, 1.1))
            add_box(bm_g, (0, -1.75, 0.22 + 6.4), (0.65, 0.1, 0.95))
            add_box(bm_d, (0, -2.28, 0.22 + 1.1), (1.1, 0.12, 2.2))
        elif style == 2:  # Cozy Log Cabin
            w, d, h = 6.2, 5.2, 3.0
            add_box(bm_w, (0, 0, 0.22 + h * 0.5), (w, d, h))
            add_gable_roof(bm_r, (0, 0), 0.22 + h, w, d, 2.5, 0.65, axis="y")
            add_box(bm_t, (w * 0.3, d * 0.2, 0.22 + 4.2), (0.85, 0.85, 2.6))
            add_box(bm_d, (0, -d * 0.5 - 0.06, 0.22 + 1.05), (1.0, 0.12, 2.1))
            add_windows_grid(bm_g, 0, 0, 0.22, w, d, 1, 2.9, cols_x=2, cols_y=2, win_w=0.9, win_h=1.0)
        elif style == 3:  # Grain Silo Pair
            for sx in (-1.9, 1.9):
                add_cyl(bm_w, (sx, 0, 0.22 + 4.8), 1.65, 1.65, 9.6, 16)
                add_dome(bm_r, (sx, 0, 0.22 + 9.6), 1.70, 16, 8)
            add_box(bm_t, (0, -1.6, 0.22 + 4.5), (1.2, 1.2, 9.0))
            add_box(bm_g, (0, -2.22, 0.22 + 8.0), (0.6, 0.1, 0.7))
        else:  # Countryside Cottage / Farmhouse
            w, d, h = 7.8, 6.2, 3.2
            add_box(bm_w, (0, 0, 0.22 + h * 0.5), (w, d, h))
            add_hip_roof(bm_r, (0, 0), 0.22 + h, w, d, 2.4, 0.55)
            add_pillars(bm_t, [(-2.6, -d * 0.5 - 1.1), (0, -d * 0.5 - 1.1), (2.6, -d * 0.5 - 1.1)], 0.22, 2.8, 0.13)
            add_box(bm_r, (0, -d * 0.5 - 0.65, 0.22 + 3.0), (w * 0.85, 1.5, 0.22))
            add_windows_grid(bm_g, 0, 0, 0.22, w, d, 1, 3.1, cols_x=3, cols_y=2, win_w=1.0, win_h=1.2)

    elif group == "apartments":
        floors = rng.randint(4, 9)
        w = rng.uniform(9.5, 14.0)
        d = rng.uniform(7.0, 10.0)
        fh = 2.85
        h = floors * fh
        add_base_pad(bm_b, w + 2.4, d + 2.4, 0.3)
        add_box(bm_w, (0, 0, 0.3 + h * 0.5), (w, d, h))
        add_box(bm_r, (0, 0, 0.3 + h + 0.28), (w + 0.6, d + 0.6, 0.56))
        # Balconies along front & back
        for fl in range(1, floors):
            zb = 0.3 + fl * fh + 0.12
            for col in range(3):
                bx = -w * 0.33 + col * w * 0.33
                add_box(bm_t, (bx, -d * 0.5 - 0.55, zb), (2.2, 1.1, 0.18))
                add_box(bm_d, (bx, -d * 0.5 - 1.05, zb + 0.5), (2.2, 0.10, 0.92))
        # Entrance canopy
        add_box(bm_r, (0, -d * 0.5 - 1.2, 0.3 + 2.9), (3.8, 2.4, 0.26))
        add_pillars(bm_t, [(-1.6, -d * 0.5 - 2.1), (1.6, -d * 0.5 - 2.1)], 0.3, 2.8, 0.16)
        add_box(bm_d, (0, -d * 0.5 - 0.06, 0.3 + 1.3), (2.2, 0.12, 2.6))
        # Rooftop stair bulkhead & water tank
        add_box(bm_t, (-w * 0.22, d * 0.15, 0.3 + h + 1.55), (2.8, 2.8, 2.1))
        add_cyl(bm_t, (w * 0.26, 0.0, 0.3 + h + 2.1), 1.05, 1.05, 1.9, 12)
        add_windows_grid(bm_g, 0, 0, 0.3, w, d, floors, fh, cols_x=4, cols_y=3, win_w=1.15, win_h=1.4, lit_mask=0.82, rng=rng)
        add_box(bm_bc, (0, 0, 0.3 + h + 2.8), (0.35, 0.35, 0.35))

    elif group == "skyscrapers":
        style = idx % 4
        floors = rng.randint(12, 24)
        w = rng.uniform(10.0, 14.5)
        d = rng.uniform(10.0, 14.5)
        fh = 3.1
        h = floors * fh
        add_base_pad(bm_b, w + 4.0, d + 4.0, 0.45)
        if style == 0:  # Stepped Art-Deco Tower
            add_box(bm_w, (0, 0, 0.45 + h * 0.35), (w, d, h * 0.7))
            add_box(bm_w, (0, 0, 0.45 + h * 0.80), (w * 0.72, d * 0.72, h * 0.24))
            add_box(bm_t, (0, 0, 0.45 + h * 0.96), (w * 0.44, d * 0.44, h * 0.12))
            add_cyl(bm_t, (0, 0, 0.45 + h * 1.12), 0.32, 0.06, 9.5, 10)
            add_box(bm_bc, (0, 0, 0.45 + h * 1.12 + 4.8), (0.65, 0.65, 0.65))
        elif style == 1:  # Twin Towers + Skybridge
            for sx in (-w * 0.36, w * 0.36):
                add_box(bm_w, (sx, 0, 0.45 + h * 0.5), (w * 0.48, d * 0.65, h))
                add_cyl(bm_t, (sx, 0, 0.45 + h + 3.2), 0.24, 0.05, 6.4, 8)
            add_box(bm_t, (0, 0, 0.45 + h * 0.62), (w * 0.6, d * 0.32, 2.8))
            add_box(bm_g, (0, -d * 0.17, 0.45 + h * 0.62), (w * 0.5, 0.12, 1.5))
            add_box(bm_bc, (0, 0, 0.45 + h + 6.4), (0.55, 0.55, 0.55))
        elif style == 2:  # Cylindrical Landmark Tower
            add_cyl(bm_w, (0, 0, 0.45 + h * 0.5), w * 0.48, w * 0.40, h, 20)
            for ring_i in range(4):
                rz = 0.45 + h * (0.2 + ring_i * 0.22)
                add_cyl(bm_t, (0, 0, rz), w * 0.48, w * 0.48, 0.55, 20)
            add_cyl(bm_t, (0, 0, 0.45 + h + 4.0), 0.35, 0.06, 8.0, 10)
            add_box(bm_bc, (0, 0, 0.45 + h + 8.0), (0.65, 0.65, 0.65))
        else:  # Sleek Glass Curtain Corporate Tower
            add_box(bm_w, (0, 0, 0.45 + h * 0.5), (w, d, h))
            add_box(bm_t, (0, 0, 0.45 + h + 0.9), (w + 0.5, d + 0.5, 1.8))
            # Corner architectural fins
            for sx in (-1, 1):
                for sy in (-1, 1):
                    add_box(bm_d, (sx * (w * 0.5 + 0.2), sy * (d * 0.5 + 0.2), 0.45 + h * 0.5), (0.5, 0.5, h))
            add_box(bm_bc, (0, 0, 0.45 + h + 2.2), (0.7, 0.7, 0.7))
        add_windows_grid(bm_g, 0, 0, 0.45, w if style != 1 else w * 0.96, d if style != 1 else d * 0.65,
                         min(floors, 18), h / min(floors, 18), cols_x=4, cols_y=4, win_w=1.4, win_h=1.75, lit_mask=0.72, rng=rng)

    elif group == "commercial":
        style = idx % 4
        if style == 0:  # PETROL PUMP / GAS STATION (Canopy + Pumps + Glowing Sign!)
            add_base_pad(bm_b, 15.0, 12.0, 0.22)
            # Convenience shop at back
            add_box(bm_w, (0, 3.2, 0.22 + 1.9), (10.5, 4.4, 3.8))
            add_box(bm_g, (0, 0.96, 0.22 + 1.5), (7.6, 0.12, 2.2))
            add_box(bm_a, (0, 0.94, 0.22 + 3.45), (10.7, 0.22, 0.55))
            # Tall glowing canopy with 4 thick pillars
            add_box(bm_r, (0, -2.0, 0.22 + 5.1), (12.4, 6.8, 0.85))
            add_box(bm_a, (0, -5.42, 0.22 + 5.1), (12.5, 0.18, 0.42))
            add_pillars(bm_t, [(-4.8, -4.4), (4.8, -4.4), (-4.8, 0.4), (4.8, 0.4)], 0.22, 4.7, 0.28)
            # Canopy underside LED light strips
            for lx in (-3.2, 0.0, 3.2):
                add_box(bm_g, (lx, -2.0, 0.22 + 4.62), (2.2, 0.45, 0.08))
            # 4 Fuel Pump Islands
            for px in (-2.8, 2.8):
                add_box(bm_t, (px, -2.0, 0.22 + 0.14), (1.3, 3.2, 0.28))
                for py in (-2.9, -1.1):
                    add_box(bm_d, (px, py, 0.22 + 1.05), (0.68, 0.56, 1.55))
                    add_box(bm_g, (px, py - 0.30, 0.22 + 1.35), (0.48, 0.06, 0.42))
            # Tall glowing pylon price sign
            add_cyl(bm_d, (6.4, -4.8, 0.22 + 3.6), 0.18, 0.18, 7.2, 10)
            add_box(bm_r, (6.4, -4.8, 0.22 + 6.4), (1.6, 0.4, 2.8))
            add_box(bm_g, (6.4, -5.02, 0.22 + 6.4), (1.25, 0.08, 2.1))
        elif style == 1:  # Bank / Classical Pillared Commercial
            w, d, h = 11.5, 9.0, 6.6
            add_base_pad(bm_b, w + 3.0, d + 3.2, 0.45)
            add_box(bm_w, (0, 0, 0.45 + h * 0.5), (w, d, h))
            add_box(bm_t, (0, 0, 0.45 + h + 0.45), (w + 0.8, d + 0.8, 0.9))
            add_pillars(bm_t, [(-4.2, -d * 0.5 - 1.0), (-1.4, -d * 0.5 - 1.0), (1.4, -d * 0.5 - 1.0), (4.2, -d * 0.5 - 1.0)], 0.45, h, 0.36, 12)
            add_windows_grid(bm_g, 0, 0, 0.45, w, d, 2, 3.2, cols_x=3, cols_y=2, win_w=1.4, win_h=1.8)
        elif style == 2:  # Café / Bakery with Striped Awning
            w, d, h = 8.4, 7.2, 4.4
            add_base_pad(bm_b, w + 2.4, d + 2.8, 0.22)
            add_box(bm_w, (0, 0, 0.22 + h * 0.5), (w, d, h))
            add_box(bm_r, (0, -d * 0.5 - 0.85, 0.22 + 2.85), (w + 0.3, 1.8, 0.24), rot_x=0.22)
            add_box(bm_g, (0, -d * 0.5 - 0.06, 0.22 + 1.4), (w * 0.72, 0.10, 1.9))
            add_box(bm_a, (0, -d * 0.5 - 0.12, 0.22 + 3.8), (4.2, 0.18, 0.72))
            add_windows_grid(bm_g, 0, d * 0.01, 0.22, w, d, 1, 3.6, cols_x=2, cols_y=2)
        else:  # Supermarket / Hotel Mall Block
            w, d, h = 14.0, 10.5, 6.2
            add_base_pad(bm_b, w + 2.6, d + 2.6, 0.26)
            add_box(bm_w, (0, 0, 0.26 + h * 0.5), (w, d, h))
            add_box(bm_r, (0, 0, 0.26 + h + 0.35), (w + 0.7, d + 0.7, 0.7))
            add_box(bm_a, (0, -d * 0.5 - 0.12, 0.26 + h - 0.4), (w * 0.85, 0.2, 0.75))
            add_windows_grid(bm_g, 0, 0, 0.26, w, d, 2, 3.0, cols_x=5, cols_y=3, win_w=1.5, win_h=1.5)

    elif group == "emergency_civic":
        style = idx % 3
        if style == 0:  # FIRE STATION (Red Garage Bays + Hose Tower + Red Beacons!)
            add_base_pad(bm_b, 15.0, 12.0, 0.25)
            add_box(bm_w, (0, 0, 0.25 + 3.2), (12.8, 9.2, 6.4))
            add_box(bm_r, (0, 0, 0.25 + 6.65), (13.4, 9.8, 0.5))
            # Tall hose drying tower
            add_box(bm_w, (4.8, 1.8, 0.25 + 5.8), (3.4, 3.4, 11.6))
            add_box(bm_r, (4.8, 1.8, 0.25 + 11.85), (3.9, 3.9, 0.5))
            add_box(bm_bc, (4.8, 1.8, 0.25 + 12.5), (0.8, 0.8, 0.8))
            # 3 Fire Truck Garage Bays
            for bx in (-3.8, -0.2, 3.4):
                add_box(bm_d, (bx, -4.64, 0.25 + 2.0), (2.9, 0.14, 4.0))
                add_box(bm_bc, (bx, -4.74, 0.25 + 4.3), (0.45, 0.25, 0.35))
            add_windows_grid(bm_g, 0, 0, 0.25 + 3.5, 12.8, 9.2, 1, 2.5, cols_x=4, cols_y=2, win_w=1.3, win_h=1.1)
        elif style == 1:  # POLICE STATION (Blue Beacons + Pillars + Shield Sign!)
            add_base_pad(bm_b, 14.5, 11.5, 0.32)
            add_box(bm_w, (0, 0, 0.32 + 3.8), (12.2, 9.0, 7.6))
            add_box(bm_t, (0, 0, 0.32 + 7.9), (12.8, 9.6, 0.6))
            add_pillars(bm_t, [(-4.2, -5.2), (-1.4, -5.2), (1.4, -5.2), (4.2, -5.2)], 0.32, 7.3, 0.34, 12)
            add_box(bm_a, (0, -4.56, 0.32 + 6.9), (5.4, 0.22, 0.95))
            for bx in (-3.0, 3.0):
                add_box(bm_bc, (bx, -4.6, 0.32 + 8.5), (0.65, 0.45, 0.45))
            add_windows_grid(bm_g, 0, 0, 0.32, 12.2, 9.0, 2, 3.6, cols_x=4, cols_y=3, win_w=1.25, win_h=1.5)
        else:  # HOSPITAL / CIVIC (Helipad + Red Cross + Tall Wing)
            add_base_pad(bm_b, 16.0, 13.0, 0.35)
            add_box(bm_w, (0, 0, 0.35 + 6.2), (13.4, 10.2, 12.4))
            add_box(bm_t, (0, 0, 0.35 + 12.7), (14.0, 10.8, 0.6))
            # Red Cross on facade
            add_box(bm_bc, (0, -5.18, 0.35 + 9.8), (2.4, 0.22, 0.68))
            add_box(bm_bc, (0, -5.18, 0.35 + 9.8), (0.68, 0.22, 2.4))
            # Rooftop Helipad
            add_cyl(bm_d, (0, 0, 0.35 + 13.08), 3.2, 3.2, 0.16, 16)
            add_box(bm_g, (-0.75, 0, 0.35 + 13.18), (0.35, 2.2, 0.08))
            add_box(bm_g, (0.75, 0, 0.35 + 13.18), (0.35, 2.2, 0.08))
            add_box(bm_g, (0, 0, 0.35 + 13.18), (1.8, 0.35, 0.08))
            add_windows_grid(bm_g, 0, 0, 0.35, 13.4, 10.2, 4, 2.9, cols_x=5, cols_y=3, win_w=1.2, win_h=1.35)

    elif group == "towers_lights":
        style = idx % 4
        add_base_pad(bm_b, 8.0, 8.0, 0.35)
        if style == 0:  # LIGHTHOUSE (Striped Tower + Glowing Beacon Room!)
            for k in range(5):
                r1 = 2.6 - k * 0.28
                r2 = 2.6 - (k + 1) * 0.28
                add_cyl(bm_w if k % 2 == 0 else bm_r, (0, 0, 0.35 + k * 2.8 + 1.4), r1, r2, 2.8, 16)
            add_cyl(bm_t, (0, 0, 0.35 + 14.3), 1.75, 1.75, 0.6, 16)
            add_cyl(bm_g, (0, 0, 0.35 + 15.6), 1.18, 1.18, 2.2, 16)
            add_cone_r = 1.45
            add_cyl(bm_r, (0, 0, 0.35 + 17.5), add_cone_r, 0.1, 1.8, 16)
            add_box(bm_bc, (0, 0, 0.35 + 18.6), (0.55, 0.55, 0.55))
        elif style == 1:  # Floodlight / Stadium Light Tower
            add_pillars(bm_d, [(-0.9, -0.9), (0.9, -0.9), (-0.9, 0.9), (0.9, 0.9)], 0.35, 16.0, 0.18, 8)
            for z in (4.0, 8.0, 12.0, 15.5):
                add_box(bm_t, (0, 0, z), (2.0, 2.0, 0.22))
            add_box(bm_d, (0, -0.6, 16.8), (5.2, 0.85, 2.2))
            for lx in (-1.8, -0.6, 0.6, 1.8):
                add_box(bm_g, (lx, -1.08, 16.8), (0.95, 0.18, 1.65))
        elif style == 2:  # Water Tower
            add_pillars(bm_d, [(-1.8, -1.8), (1.8, -1.8), (-1.8, 1.8), (1.8, 1.8)], 0.35, 9.5, 0.26, 8)
            add_cyl(bm_w, (0, 0, 12.2), 2.8, 2.8, 4.8, 18)
            add_cyl(bm_r, (0, 0, 15.6), 3.1, 0.15, 2.2, 18)
            add_box(bm_bc, (0, 0, 16.9), (0.45, 0.45, 0.45))
        else:  # Clock / Observation Tower
            add_box(bm_w, (0, 0, 0.35 + 9.0), (4.4, 4.4, 18.0))
            add_box(bm_t, (0, 0, 0.35 + 18.4), (5.2, 5.2, 0.9))
            for side_y in (-2.28, 2.28):
                add_cyl(bm_g, (0, side_y, 15.2), 1.35, 1.35, 0.18, 16, rot_x=math.pi * 0.5)
            add_cyl(bm_r, (0, 0, 0.35 + 21.0), 3.0, 0.1, 4.4, 4, rot_z=math.pi * 0.25)
            add_box(bm_bc, (0, 0, 0.35 + 23.4), (0.5, 0.5, 0.5))

    elif group == "military_bases":
        style = idx % 4
        if style == 0:  # FULL ARMY BASE COMPOUND (Wall + HQ + Barracks + Helipad + Watchtower + Radar!)
            add_base_pad(bm_b, 26.0, 22.0, 0.35)
            # Perimeter security walls
            add_box(bm_t, (0, 10.6, 0.35 + 1.4), (25.2, 0.65, 2.8))
            add_box(bm_t, (-12.4, 0, 0.35 + 1.4), (0.65, 21.2, 2.8))
            add_box(bm_t, (12.4, 0, 0.35 + 1.4), (0.65, 21.2, 2.8))
            add_box(bm_t, (-7.8, -10.6, 0.35 + 1.4), (9.6, 0.65, 2.8))
            add_box(bm_t, (7.8, -10.6, 0.35 + 1.4), (9.6, 0.65, 2.8))
            # HQ Command Building
            add_box(bm_w, (-4.5, 4.2, 0.35 + 3.2), (10.5, 6.8, 6.4))
            add_windows_grid(bm_g, -4.5, 4.2, 0.35, 10.5, 6.8, 2, 3.0, cols_x=4, cols_y=2, win_w=1.2, win_h=1.1)
            # Radar dome on HQ
            add_dome(bm_t, (-4.5, 4.2, 0.35 + 6.4), 2.1, 16, 8)
            # Barracks
            add_box(bm_w, (6.2, 4.2, 0.35 + 2.0), (8.2, 5.2, 4.0))
            add_box(bm_r, (6.2, 4.2, 0.35 + 4.25), (8.6, 5.6, 0.5))
            # Helipad
            add_cyl(bm_d, (5.5, -4.8, 0.35 + 0.14), 4.0, 4.0, 0.28, 18)
            add_box(bm_g, (4.6, -4.8, 0.35 + 0.30), (0.4, 2.6, 0.08))
            add_box(bm_g, (6.4, -4.8, 0.35 + 0.30), (0.4, 2.6, 0.08))
            add_box(bm_g, (5.5, -4.8, 0.35 + 0.30), (2.2, 0.4, 0.08))
            # Corner Guard Watchtowers + red beacons
            for wx, wy in ((-11.2, -9.4), (11.2, -9.4)):
                add_pillars(bm_d, [(wx - 0.8, wy - 0.8), (wx + 0.8, wy - 0.8), (wx - 0.8, wy + 0.8), (wx + 0.8, wy + 0.8)], 0.35, 5.5, 0.16, 8)
                add_box(bm_w, (wx, wy, 0.35 + 6.5), (2.6, 2.6, 2.2))
                add_box(bm_g, (wx, wy - 1.34, 0.35 + 6.7), (1.9, 0.1, 0.8))
                add_box(bm_bc, (wx, wy, 0.35 + 7.95), (0.5, 0.5, 0.5))
        elif style == 1:  # Radar Dome Station
            add_base_pad(bm_b, 11.0, 11.0, 0.35)
            add_box(bm_w, (0, 0, 0.35 + 2.8), (7.6, 7.6, 5.6))
            add_cyl(bm_t, (0, 0, 0.35 + 6.6), 3.4, 3.0, 2.2, 16)
            add_dome(bm_t, (0, 0, 0.35 + 7.7), 3.1, 18, 10)
            add_box(bm_bc, (0, 0, 0.35 + 11.1), (0.55, 0.55, 0.55))
            add_windows_grid(bm_g, 0, 0, 0.35, 7.6, 7.6, 1, 3.2, cols_x=3, cols_y=2)
        elif style == 2:  # Arched Aircraft Hangar
            add_base_pad(bm_b, 16.0, 18.0, 0.25)
            add_cyl(bm_w, (0, 0, 0.25 + 1.0), 6.8, 6.8, 14.5, 16, rot_x=math.pi * 0.5)
            add_box(bm_d, (0, -7.28, 0.25 + 2.6), (9.8, 0.18, 5.2))
            for lx in (-4.8, 0, 4.8):
                add_box(bm_g, (lx, -7.42, 0.25 + 5.6), (1.4, 0.2, 0.35))
        else:  # Concrete Bunker / Barracks
            add_base_pad(bm_b, 13.0, 9.5, 0.30)
            add_box(bm_w, (0, 0, 0.30 + 2.0), (10.5, 7.2, 4.0))
            add_box(bm_r, (0, 0, 0.30 + 4.35), (11.2, 7.9, 0.7))
            add_box(bm_d, (0, -3.65, 0.30 + 1.25), (2.2, 0.18, 2.5))
            add_box(bm_g, (-2.8, -3.65, 0.30 + 2.4), (2.0, 0.14, 0.55))
            add_box(bm_g, (2.8, -3.65, 0.30 + 2.4), (2.0, 0.14, 0.55))

    else:  # airport_transport
        style = idx % 3
        if style == 0:  # AIRPORT TERMINAL (Curved Roof + Glowing Glass Wall + Jetways!)
            add_base_pad(bm_b, 26.0, 14.0, 0.35)
            add_box(bm_w, (0, 0, 0.35 + 3.6), (22.0, 9.8, 7.2))
            add_box(bm_g, (0, -4.95, 0.35 + 3.2), (19.5, 0.18, 5.2))
            add_box(bm_g, (0, 4.95, 0.35 + 3.2), (19.5, 0.18, 5.2))
            add_box(bm_r, (0, 0, 0.35 + 7.65), (23.6, 11.4, 0.9))
            # Jet bridge corridors
            for jx in (-6.5, 6.5):
                add_box(bm_t, (jx, 7.2, 0.35 + 3.6), (2.2, 5.2, 2.4))
                add_box(bm_bc, (jx, 9.8, 0.35 + 5.1), (0.5, 0.5, 0.5))
            add_pillars(bm_t, [(-8, -5.8), (0, -5.8), (8, -5.8)], 0.35, 7.0, 0.32, 12)
        elif style == 1:  # AIR TRAFFIC CONTROL (ATC) TOWER
            add_base_pad(bm_b, 10.0, 10.0, 0.35)
            add_cyl(bm_w, (0, 0, 0.35 + 11.0), 2.4, 1.8, 22.0, 14)
            add_cyl(bm_t, (0, 0, 0.35 + 22.5), 2.4, 3.8, 1.4, 14)
            add_cyl(bm_g, (0, 0, 0.35 + 24.4), 3.6, 4.0, 2.8, 14)
            add_cyl(bm_r, (0, 0, 0.35 + 26.2), 4.3, 4.3, 0.85, 14)
            add_cyl(bm_t, (0, 0, 0.35 + 28.4), 0.25, 0.08, 3.6, 8)
            add_box(bm_bc, (0, 0, 0.35 + 30.3), (0.65, 0.65, 0.65))
        else:  # Train Station / Port Crane / Parking Garage
            add_base_pad(bm_b, 18.0, 11.0, 0.35)
            add_box(bm_w, (0, 0, 0.35 + 4.5), (15.5, 8.8, 9.0))
            for fl in range(3):
                add_box(bm_t, (0, -4.46, 0.35 + fl * 3.0 + 0.3), (15.8, 0.35, 0.6))
                add_box(bm_g, (0, -4.44, 0.35 + fl * 3.0 + 1.6), (13.8, 0.14, 1.25))
            add_box(bm_r, (0, 0, 0.35 + 9.35), (16.4, 9.6, 0.7))

    objs = [
        make_obj("Walls", bm_w, m_wall),
        make_obj("Roof", bm_r, m_roof),
        make_obj("TrimPillars", bm_t, m_trim),
        make_obj("DarkDetails", bm_d, m_dark),
        make_obj("Foundation", bm_b, m_base),
        make_obj("WindowsLights", bm_g, m_glow),
        make_obj("Beacons", bm_bc, m_beacon),
        make_obj("AccentSign", bm_a, m_accent),
    ]
    return [o for o in objs if o is not None]


# ---------------------------------------------------------------------------
# 160 Curated Building Specifications (9 Subfolders)
# ---------------------------------------------------------------------------

def build_all_specs():
    specs = []
    # 1. Houses (25)
    house_names = [
        "Suburban Family House", "Modern Cubic Villa", "Sunny Duplex Home", "Gable Cottage House",
        "White Porch Bungalow", "Contemporary Townhouse", "Garden Courtyard Home", "Two-Story Colonial",
        "Minimalist Concrete Home", "Brick Classic Residence", "Blue Coastal Villa", "Corner Lot House",
        "Garage Wing House", "Terrace Roof Villa", "Cream Stucco Home", "Warm Cedar Residence",
        "Compact Starter Home", "Double Chimney Manor", "Slate Roof House", "Pastel Suburban Home",
        "Glass Balcony House", "Archway Entry Home", "Sunset Villa", "Green Roof Eco Home", "Luxury Estate House",
    ]
    for i, nm in enumerate(house_names):
        specs.append(("houses", f"{i+1:02d}_{nm.lower().replace(' ', '_').replace('-', '_')}", nm, {"idx": i, "seed": 1000 + i}))

    # 2. Countryside (20)
    cs_names = [
        "Red Dairy Barn + Silo", "Classic Windmill", "Mountain Log Cabin", "Twin Grain Silos",
        "Stone Farmhouse", "Timber Country Barn", "Hilltop Windmill", "Cedar Creek Cabin",
        "Farm Storage Silos", "Meadow Porch Cottage", "Harvest Barn Complex", "Old Mill Windmill",
        "Pinewoods Log Home", "Steel Farm Silos", "Village Stone House", "Ranch Timber Barn",
        "Dutch Field Windmill", "Lakeside Cabin", "Golden Wheat Silos", "Orchard Farmhouse",
    ]
    for i, nm in enumerate(cs_names):
        extra = {"idx": i, "seed": 1100 + i}
        if i % 5 == 0:
            extra["wall"] = "#B23A2E"
            extra["roof"] = "#4A4E54"
        specs.append(("countryside", f"{i+1:02d}_{nm.lower().replace(' ', '_').replace('+', 'and')}", nm, extra))

    # 3. Apartments (20)
    apt_names = [
        "City Brick Apartments", "Modern Glass Flats", "Balcony Terrace Block", "Metro Residence A",
        "Green Park Condos", "Downtown Loft Flats", "Skyview Apartments", "Urban Living Tower",
        "Sunny Court Flats", "Harbor View Condos", "Riverside Apartments", "Central Plaza Flats",
        "Garden Tower Block", "Oakwood Residences", "Maple Street Flats", "Horizon Condos",
        "Midtown Suites", "Crestview Apartments", "Silverline Flats", "Grand Court Condos",
    ]
    for i, nm in enumerate(apt_names):
        specs.append(("apartments", f"{i+1:02d}_{nm.lower().replace(' ', '_')}", nm, {"idx": i, "seed": 1200 + i, "glow": LIGHT_WARM if i % 2 == 0 else LIGHT_COOL}))

    # 4. Skyscrapers (20)
    sky_names = [
        "Art-Deco Landmark Tower", "Twin Metro Skybridge", "Cylindrical Spire Tower", "Glass Curtain HQ",
        "Apex Financial Tower", "Nexus Twin Towers", "Orbital Glass Cylinder", "Cobalt Corporate Tower",
        "Imperial Stepped Spire", "Unity Twin Towers", "Prism Round Tower", "Emerald Office Tower",
        "Crown Peak Skyscraper", "Horizon Twin Towers", "Helix Glass Tower", "Obsidian Plaza Tower",
        "Summit Corporate Spire", "Metro Dual Towers", "Meridian Round Tower", "Starlight Mega Tower",
    ]
    for i, nm in enumerate(sky_names):
        specs.append(("skyscrapers", f"{i+1:02d}_{nm.lower().replace(' ', '_').replace('-', '_')}", nm, {
            "idx": i, "seed": 1300 + i,
            "wall": GLASS_COLORS[i % len(GLASS_COLORS)] if i % 2 == 0 else "#3B4252",
            "glow": LIGHT_COOL if i % 2 == 0 else LIGHT_WARM,
        }))

    # 5. Commercial (20 — includes Petrol Pumps / Gas Stations!)
    com_names = [
        "Highway Petrol Pump", "First National Bank", "Corner Street Cafe", "City Supermarket",
        "Express Gas Station", "Royal Heritage Bank", "Artisan Bakery Shop", "Grand Mall Plaza",
        "24x7 Fuel Station", "Central Credit Bank", "Roast Coffee House", "Metro Hotel Block",
        "Metro Petrol Pump", "Civic Trust Bank", "Neon Retro Diner", "Tech Retail Mall",
        "Night Fuel Plaza", "Union Plaza Bank", "Sunset Bistro Cafe", "Hypermarket Center",
    ]
    for i, nm in enumerate(com_names):
        extra = {"idx": i, "seed": 1400 + i}
        if i % 4 == 0:
            extra.update({"roof": "#E63946", "accent": "#FFB703", "accent_em": "#FF9F1C", "glow": "#FFFFFF"})
        specs.append(("commercial", f"{i+1:02d}_{nm.lower().replace(' ', '_')}", nm, extra))

    # 6. Emergency & Civic (18 — Fire Stations, Police Stations, Hospitals!)
    civ_names = [
        "Central Fire Station", "Metro Police HQ", "General City Hospital", "North Fire House",
        "Precinct Police Station", "Medical Care Center", "Highway Fire Rescue", "Civic Police Post",
        "Emergency Trauma Center", "Harbor Fire Station", "Downtown Police HQ", "Children's Hospital",
        "Westside Fire Dept", "Highway Patrol Station", "Regional Medical Wing", "Airport Fire Station",
        "City Police Command", "University Hospital",
    ]
    for i, nm in enumerate(civ_names):
        extra = {"idx": i, "seed": 1500 + i}
        if i % 3 == 0:
            extra.update({"wall": "#ECEFF1", "roof": "#C1121F", "beacon": LIGHT_RED})
        elif i % 3 == 1:
            extra.update({"wall": "#DDE5EC", "accent": "#0077B6", "accent_em": "#0096C7", "beacon": LIGHT_BLUE})
        else:
            extra.update({"wall": "#F8F9FA", "beacon": LIGHT_RED})
        specs.append(("emergency_civic", f"{i+1:02d}_{nm.lower().replace(' ', '_').replace(chr(39), '')}", nm, extra))

    # 7. Towers & Lights (15 — Lighthouses, Floodlight, Water, Clock)
    tw_names = [
        "Coastal Red Lighthouse", "Stadium Floodlight Tower", "Municipal Water Tower", "Grand Clock Tower",
        "Harbor Beacon Lighthouse", "Highway Light Mast", "Village Water Tank Tower", "Bell Observation Tower",
        "Island White Lighthouse", "Arena Floodlight Pylon", "Industrial Water Tower", "City Hall Clock Tower",
        "Cliffside Lighthouse", "Port Floodlight Tower", "Historic Watch Tower",
    ]
    for i, nm in enumerate(tw_names):
        extra = {"idx": i, "seed": 1600 + i}
        if i % 4 == 0:
            extra.update({"wall": "#F8F9FA", "roof": "#D62828", "glow": "#FFF3B0", "beacon": "#FFD60A"})
        specs.append(("towers_lights", f"{i+1:02d}_{nm.lower().replace(' ', '_')}", nm, extra))

    # 8. Military Bases (12 — Full Army Base Compound, Radar, Hangars, Bunkers!)
    mil_names = [
        "Full Army Base Compound", "Radar Dome Station", "Stealth Aircraft Hangar", "Reinforced Command Bunker",
        "Forward Operating Base", "Long-Range Radar Facility", "Heavy Jet Hangar", "Concrete Ammo Depot",
        "Joint Ops Army HQ", "Missile Defense Radar", "Heli Maintenance Hangar", "Field Barracks Bunker",
    ]
    for i, nm in enumerate(mil_names):
        specs.append(("military_bases", f"{i+1:02d}_{nm.lower().replace(' ', '_').replace('-', '_')}", nm, {
            "idx": i, "seed": 1700 + i,
            "wall": "#5C6352" if i % 2 == 0 else "#6B705C",
            "roof": "#3B4036", "trim": "#8D99AE", "beacon": LIGHT_RED,
        }))

    # 9. Airport & Transport (10)
    air_names = [
        "International Airport Terminal", "Air Traffic Control Tower", "Central Train Station",
        "Regional Airport Terminal", "Harbor Control Tower", "Multi-Level Parking Garage",
        "Cargo Airport Terminal", "Metro ATC Beacon Tower", "Intercity Bus Terminal", "Logistics Transit Hub",
    ]
    for i, nm in enumerate(air_names):
        specs.append(("airport_transport", f"{i+1:02d}_{nm.lower().replace(' ', '_').replace('-', '_')}", nm, {
            "idx": i, "seed": 1800 + i,
            "wall": "#E9ECEF", "roof": "#343A40", "glow": LIGHT_COOL, "beacon": LIGHT_RED,
        }))

    return specs


# ---------------------------------------------------------------------------
# Main Export Loop
# ---------------------------------------------------------------------------

def compute_stats(objs):
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    tv = tf = 0
    for o in objs:
        m = o.data
        tv += len(m.vertices)
        tf += len(m.polygons)
        for v in m.vertices:
            co = o.matrix_world @ v.co
            min_v.x, min_v.y, min_v.z = min(min_v.x, co.x), min(min_v.y, co.y), min(min_v.z, co.z)
            max_v.x, max_v.y, max_v.z = max(max_v.x, co.x), max(max_v.y, co.y), max(max_v.z, co.z)
    dims = max_v - min_v
    return {"vertices": tv, "faces": tf, "dimensions_m": [round(dims.x, 3), round(dims.y, 3), round(dims.z, 3)]}


def main():
    specs = build_all_specs()
    assert len(specs) == 160, f"Expected 160 building specs, got {len(specs)}"
    os.makedirs(BUILDINGS_DIR, exist_ok=True)
    new_entries = []
    counts_sub = {}

    for num, (sub, bid, name, spec) in enumerate(specs, start=1):
        objs = build_building(sub, spec)
        folder = os.path.join(BUILDINGS_DIR, sub, bid)
        os.makedirs(folder, exist_ok=True)

        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]

        bpy.ops.export_scene.gltf(
            filepath=os.path.join(folder, "asset.glb"),
            export_format="GLB",
            use_selection=True,
            export_apply=True,
        )
        bpy.ops.wm.obj_export(
            filepath=os.path.join(folder, "asset.obj"),
            export_selected_objects=True,
            export_materials=True,
        )

        stats = compute_stats(objs)
        meta = {
            "id": bid,
            "path": f"buildings/{sub}/{bid}",
            "name": name,
            "group": "buildings",
            "subgroup": sub,
            "category": sub.replace("_", " ").title(),
            "palette": {"primary": [spec.get("wall", WALL_PALETTES[spec["idx"] % len(WALL_PALETTES)][0]),
                                    spec.get("roof", WALL_PALETTES[spec["idx"] % len(WALL_PALETTES)][1]),
                                    spec.get("glow", LIGHT_WARM)]},
            "files": {"glb": "asset.glb", "obj": "asset.obj", "mtl": "asset.mtl"},
            "stats": stats,
        }
        with open(os.path.join(folder, "metadata.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)
        new_entries.append(meta)
        counts_sub[sub] = counts_sub.get(sub, 0) + 1
        if num % 20 == 0 or num == 160:
            print(f"[BUILDINGS {num:03d}/160] Latest: {sub}/{bid} | {stats['faces']}f | {stats['dimensions_m']} m")

    v4 = json.load(open(os.path.join(SCRIPT_DIR, "assets_v4.json"), encoding="utf-8"))
    manifest = {
        "version": "5.0",
        "counts": {
            **v4["counts"],
            "buildings": len(new_entries),
            "building_subgroups": counts_sub,
            "total": len(v4["assets"]) + len(new_entries),
        },
        "assets": v4["assets"] + new_entries,
    }
    with open(os.path.join(SCRIPT_DIR, "assets_v5.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"DONE v5.0 BUILDINGS: {len(new_entries)} created | Total repo assets: {manifest['counts']['total']}")
    print("Subgroups:", counts_sub)


if __name__ == "__main__":
    main()
