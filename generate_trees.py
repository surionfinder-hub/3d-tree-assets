"""
Procedural 3D Tree Asset Generator for Blender 4.0+
Generates 30 distinct, colorful, multi-material 3D tree assets.
Each tree is placed in its own folder under the output directory with:
  - tree.glb       (glTF 2.0 binary with embedded PBR materials)
  - tree.obj       (Wavefront OBJ geometry)
  - tree.mtl       (Wavefront MTL material library)
  - metadata.json  (species details, palette, dimensions, mesh stats)
"""

import json
import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "trees")


# ---------------------------------------------------------------------------
# Color & Material Helpers
# ---------------------------------------------------------------------------

def hex_to_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    # Convert sRGB to linear for Blender Principled BSDF
    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (s2l(r), s2l(g), s2l(b), alpha)


def make_material(name, hex_color, roughness=0.72, metallic=0.0,
                  emission_hex=None, emission_strength=0.0, specular=0.35):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgba = hex_to_rgba(hex_color)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    elif "Specular" in bsdf.inputs:
        bsdf.inputs["Specular"].default_value = specular
    if emission_hex and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_to_rgba(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    # Also set viewport diffuse color for OBJ/MTL clarity
    mat.diffuse_color = rgba
    return mat


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def create_mesh_obj(name, bm, mat, smooth=True):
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
# Procedural Geometry Helpers (bmesh)
# ---------------------------------------------------------------------------

def ortho_basis(tangent):
    t = tangent.normalized()
    up = Vector((0.0, 0.0, 1.0))
    if abs(t.dot(up)) > 0.92:
        up = Vector((1.0, 0.0, 0.0))
    u = t.cross(up).normalized()
    v = t.cross(u).normalized()
    return u, v


def add_tube(bm, points, radii, segments=8, cap_bottom=True, cap_top=True,
             flute_amp=0.0, flute_freq=5):
    if len(points) < 2:
        return
    rings = []
    n_pts = len(points)
    for i, (pt, rad) in enumerate(zip(points, radii)):
        if i == 0:
            tangent = points[1] - points[0]
        elif i == n_pts - 1:
            tangent = points[-1] - points[-2]
        else:
            tangent = points[i + 1] - points[i - 1]
        if tangent.length < 1e-6:
            tangent = Vector((0.0, 0.0, 1.0))
        u, v = ortho_basis(tangent)
        ring = []
        t_frac = i / max(1, n_pts - 1)
        flute_fade = max(0.0, 1.0 - t_frac * 1.4)
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments
            flute = 1.0 + flute_amp * flute_fade * math.sin(ang * flute_freq)
            offset = (u * math.cos(ang) + v * math.sin(ang)) * (rad * flute)
            ring.append(bm.verts.new(pt + offset))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for s in range(segments):
            sn = (s + 1) % segments
            try:
                bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            except ValueError:
                pass

    if cap_bottom and len(rings[0]) >= 3:
        try:
            bm.faces.new(list(reversed(rings[0])))
        except ValueError:
            pass
    if cap_top and len(rings[-1]) >= 3:
        try:
            bm.faces.new(rings[-1])
        except ValueError:
            pass


def add_roots(bm, base_radius, count, length, height, rng, segments=6):
    for i in range(count):
        ang = (2.0 * math.pi * i / count) + rng.uniform(-0.22, 0.22)
        d = Vector((math.cos(ang), math.sin(ang), 0.0))
        pts = [
            Vector((0, 0, height * rng.uniform(0.75, 1.15))) + d * (base_radius * 0.45),
            d * (base_radius * 0.85 + length * 0.45) + Vector((0, 0, height * 0.32)),
            d * (base_radius * 0.9 + length * rng.uniform(0.85, 1.15)) + Vector((0, 0, -0.02)),
        ]
        rads = [base_radius * 0.38, base_radius * 0.24, base_radius * 0.08]
        add_tube(bm, pts, rads, segments=segments)


def add_foliage_blob(bm, center, radii_xyz, subdivisions=2, noise=0.18, rng=None, squash_bottom=0.0):
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    verts = res["verts"]
    rx, ry, rz = radii_xyz
    rot = Matrix.Identity(3)
    if rng is not None:
        rot = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))).to_matrix()
    for v in verts:
        p = v.co.copy()
        if rng is not None and noise > 0:
            n = 1.0 + rng.uniform(-noise, noise)
            p *= n
        p = rot @ p
        if squash_bottom > 0 and p.z < 0:
            p.z *= (1.0 - squash_bottom)
        v.co = Vector((p.x * rx, p.y * ry, p.z * rz)) + center


def add_crystal_cluster(bm, center, radius, count, rng):
    for _ in range(count):
        dir_v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.2, 1.2))).normalized()
        length = radius * rng.uniform(0.65, 1.35)
        w = radius * rng.uniform(0.18, 0.34)
        u, v = ortho_basis(dir_v)
        sides = 5
        base = center + dir_v * rng.uniform(-radius * 0.2, radius * 0.1)
        mid = base + dir_v * (length * 0.72)
        tip = base + dir_v * length
        base_ring = [bm.verts.new(base + (u * math.cos(2 * math.pi * s / sides) + v * math.sin(2 * math.pi * s / sides)) * (w * 0.65)) for s in range(sides)]
        mid_ring = [bm.verts.new(mid + (u * math.cos(2 * math.pi * s / sides) + v * math.sin(2 * math.pi * s / sides)) * w) for s in range(sides)]
        tip_v = bm.verts.new(tip)
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((base_ring[s], base_ring[sn], mid_ring[sn], mid_ring[s]))
            bm.faces.new((mid_ring[s], mid_ring[sn], tip_v))
        bm.faces.new(list(reversed(base_ring)))


def add_conifer_tier(bm, z_top, radius, height, droop=0.22, points=10, rng=None):
    inner_r = radius * 0.52
    outer_pts = []
    upper_pts = []
    n = points * 2
    for i in range(n):
        ang = 2.0 * math.pi * i / n
        r = radius if i % 2 == 0 else inner_r
        if rng:
            r *= rng.uniform(0.88, 1.12)
        z_off = -height * (1.0 + (droop if i % 2 == 0 else 0.0))
        if rng:
            z_off += rng.uniform(-0.08, 0.08)
        outer_pts.append(bm.verts.new(Vector((math.cos(ang) * r, math.sin(ang) * r, z_top + z_off))))
        upper_r = r * 0.34
        upper_pts.append(bm.verts.new(Vector((math.cos(ang) * upper_r, math.sin(ang) * upper_r, z_top - height * 0.22))))

    apex = bm.verts.new(Vector((0.0, 0.0, z_top + height * 0.14)))
    center_bot = bm.verts.new(Vector((0.0, 0.0, z_top - height * 0.85)))
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((apex, upper_pts[i], upper_pts[inext]))
        bm.faces.new((upper_pts[i], outer_pts[i], outer_pts[inext], upper_pts[inext]))
        bm.faces.new((center_bot, outer_pts[inext], outer_pts[i]))


def add_droop_curtain(bm, origin, length, width, sway_vec, segments=6, taper=0.35):
    pts = []
    rads = []
    for i in range(segments + 1):
        t = i / segments
        p = origin + sway_vec * (t ** 1.4) + Vector((0, 0, -length * t))
        r = width * (1.0 - (1.0 - taper) * t)
        pts.append(p)
        rads.append(max(0.015, r))
    add_tube(bm, pts, rads, segments=5, cap_bottom=True, cap_top=True)


def add_palm_frond(bm, origin, azimuth, elev_deg, length, max_width, arch, leaflets=9):
    elev = math.radians(elev_deg)
    fwd = Vector((math.cos(azimuth) * math.cos(elev), math.sin(azimuth) * math.cos(elev), math.sin(elev)))
    side = Vector((-math.sin(azimuth), math.cos(azimuth), 0.0))
    prev_l = None
    prev_r = None
    prev_c = None
    for i in range(leaflets + 1):
        t = i / leaflets
        droop = -arch * (t ** 1.9)
        pos = origin + fwd * (length * t) + Vector((0, 0, droop))
        # Taper profile widest at middle
        w = max_width * math.sin(max(0.08, min(0.98, t)) * math.pi)
        if i == leaflets:
            w = 0.02
        vc = bm.verts.new(pos + Vector((0, 0, w * 0.14)))
        vl = bm.verts.new(pos - side * w + Vector((0, 0, -w * 0.28)))
        vr = bm.verts.new(pos + side * w + Vector((0, 0, -w * 0.28)))
        if prev_c is not None:
            bm.faces.new((prev_l, vl, vc, prev_c))
            bm.faces.new((prev_c, vc, vr, prev_r))
        prev_l, prev_r, prev_c = vl, vr, vc


def add_ground_mound(bm, radius, height=0.14, segments=16):
    rings = [
        (radius * 0.01, height),
        (radius * 0.55, height * 0.65),
        (radius * 0.92, height * 0.18),
        (radius, 0.0),
    ]
    prev = None
    for r, z in rings:
        ring = [bm.verts.new(Vector((math.cos(2 * math.pi * i / segments) * r,
                                     math.sin(2 * math.pi * i / segments) * r, z)))
                for i in range(segments)]
        if prev is not None:
            for i in range(segments):
                inext = (i + 1) % segments
                bm.faces.new((prev[i], prev[inext], ring[inext], ring[i]))
        prev = ring
    bm.faces.new(list(reversed(prev)))


def make_curved_trunk_points(height, lean_x, lean_y, curve_amp, steps, rng):
    pts = []
    phase = rng.uniform(0, 6.28)
    for i in range(steps + 1):
        t = i / steps
        x = lean_x * t + curve_amp * math.sin(t * math.pi * 1.3 + phase) * t
        y = lean_y * t + curve_amp * math.cos(t * math.pi * 1.1 + phase) * t * 0.7
        pts.append(Vector((x, y, height * t)))
    return pts


def build_branch_tips(bm_bark, trunk_pts, trunk_rads, start_frac, count,
                      length_range, spread_deg, elev_range, rng, sub_branches=2):
    tips = []
    n = len(trunk_pts) - 1
    for i in range(count):
        frac = rng.uniform(start_frac, 0.98)
        idx = min(n - 1, max(1, int(frac * n)))
        base = trunk_pts[idx].lerp(trunk_pts[idx + 1], rng.uniform(0, 1))
        base_r = trunk_rads[idx] * rng.uniform(0.55, 0.78)
        az = (2.0 * math.pi * i / count) + rng.uniform(-0.35, 0.35)
        elev = math.radians(rng.uniform(*elev_range))
        blen = rng.uniform(*length_range) * (1.15 - 0.35 * frac)
        d = Vector((math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev), math.sin(elev)))
        mid = base + d * (blen * 0.52) + Vector((0, 0, rng.uniform(-0.1, 0.25)))
        end = base + d * blen + Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(0.0, 0.35)))
        add_tube(bm_bark, [base, mid, end], [base_r, base_r * 0.62, max(0.03, base_r * 0.26)], segments=6)
        tips.append((end, blen * 0.55))

        for sb in range(sub_branches):
            s_az = az + rng.uniform(-math.radians(spread_deg), math.radians(spread_deg))
            s_elev = elev + math.radians(rng.uniform(-12, 22))
            sd = Vector((math.cos(s_az) * math.cos(s_elev), math.sin(s_az) * math.cos(s_elev), math.sin(s_elev)))
            slen = blen * rng.uniform(0.45, 0.72)
            s_base = mid.lerp(end, rng.uniform(0.0, 0.45))
            s_end = s_base + sd * slen
            add_tube(bm_bark, [s_base, s_end], [base_r * 0.48, max(0.025, base_r * 0.2)], segments=5)
            tips.append((s_end, slen * 0.7))
    return tips


# ---------------------------------------------------------------------------
# 30 Distinct Tree Archetypes
# ---------------------------------------------------------------------------

TREE_SPECS = [
    # --- Broadleaf & Deciduous (01-08) ---
    {"folder": "01_royal_oak", "name": "Royal Oak", "category": "Deciduous", "style": "broadleaf",
     "bark": "#4E342E", "foliage": ["#2E7D32", "#388E3C", "#66BB6A"], "ground": "#558B2F",
     "height": 6.4, "trunk_r": 0.46, "canopy_r": 1.35, "blobs": 18, "branches": 6, "seed": 101},
    {"folder": "02_japanese_maple", "name": "Japanese Maple", "category": "Deciduous", "style": "broadleaf",
     "bark": "#3E2723", "foliage": ["#B71C1C", "#D32F2F", "#FF5722"], "ground": "#6D4C41",
     "height": 4.8, "trunk_r": 0.28, "canopy_r": 1.15, "blobs": 16, "branches": 6, "curve": 0.55, "seed": 102},
    {"folder": "03_silver_birch", "name": "Silver Birch", "category": "Deciduous", "style": "birch",
     "bark": "#ECEFF1", "accent": "#37474F", "foliage": ["#F9A825", "#FBC02D", "#FFF176"], "ground": "#8D6E63",
     "height": 6.8, "trunk_r": 0.22, "canopy_r": 0.95, "blobs": 15, "branches": 5, "seed": 103},
    {"folder": "04_weeping_willow", "name": "Weeping Willow", "category": "Deciduous", "style": "willow",
     "bark": "#5D4037", "foliage": ["#558B2F", "#7CB342", "#AED581"], "ground": "#43A047",
     "height": 5.8, "trunk_r": 0.42, "canopy_r": 1.2, "branches": 7, "seed": 104},
    {"folder": "05_golden_aspen", "name": "Golden Aspen", "category": "Deciduous", "style": "broadleaf",
     "bark": "#D7CCC8", "foliage": ["#FFB300", "#FFCA28", "#FFE082"], "ground": "#795548",
     "height": 7.2, "trunk_r": 0.24, "canopy_r": 0.88, "blobs": 16, "branches": 5, "seed": 105},
    {"folder": "06_autumn_elm", "name": "Autumn Elm", "category": "Deciduous", "style": "broadleaf",
     "bark": "#4A3728", "foliage": ["#BF360C", "#E64A19", "#FF8A65"], "ground": "#6D4C41",
     "height": 6.6, "trunk_r": 0.40, "canopy_r": 1.32, "blobs": 17, "branches": 6, "seed": 106},
    {"folder": "07_copper_beech", "name": "Copper Beech", "category": "Deciduous", "style": "broadleaf",
     "bark": "#616161", "foliage": ["#4A148C", "#6A1B9A", "#8E24AA"], "ground": "#558B2F",
     "height": 6.2, "trunk_r": 0.44, "canopy_r": 1.28, "blobs": 17, "branches": 6, "seed": 107},
    {"folder": "08_linden_heartwood", "name": "Linden Heartwood", "category": "Deciduous", "style": "broadleaf",
     "bark": "#54433A", "foliage": ["#689F38", "#8BC34A", "#C5E1A5"], "ground": "#388E3C",
     "height": 5.9, "trunk_r": 0.36, "canopy_r": 1.22, "blobs": 16, "branches": 5, "seed": 108},

    # --- Flowering & Ornamental (09-14) ---
    {"folder": "09_sakura_cherry", "name": "Sakura Cherry", "category": "Flowering", "style": "broadleaf",
     "bark": "#3E2A26", "foliage": ["#F48FB1", "#F8BBD0", "#FCE4EC"], "ground": "#66BB6A",
     "height": 5.4, "trunk_r": 0.34, "canopy_r": 1.25, "blobs": 18, "branches": 6, "curve": 0.6, "seed": 109},
    {"folder": "10_jacaranda_purple", "name": "Jacaranda Purple", "category": "Flowering", "style": "broadleaf",
     "bark": "#5D4037", "foliage": ["#7E57C2", "#9575CD", "#D1C4E9"], "ground": "#558B2F",
     "height": 6.0, "trunk_r": 0.36, "canopy_r": 1.38, "blobs": 17, "branches": 6, "seed": 110},
    {"folder": "11_royal_poinciana", "name": "Royal Poinciana", "category": "Flowering", "style": "umbrella",
     "bark": "#4E342E", "foliage": ["#D84315", "#FF5722", "#FFAB91"], "ground": "#689F38",
     "height": 5.2, "trunk_r": 0.38, "canopy_r": 1.65, "branches": 7, "seed": 111},
    {"folder": "12_magnolia_blossom", "name": "Magnolia Blossom", "category": "Flowering", "style": "broadleaf",
     "bark": "#5D524C", "foliage": ["#2E7D32", "#FFF8E1", "#F8BBD0"], "ground": "#4CAF50",
     "height": 5.1, "trunk_r": 0.32, "canopy_r": 1.18, "blobs": 15, "branches": 5, "seed": 112},
    {"folder": "13_wisteria_cascade", "name": "Wisteria Cascade", "category": "Flowering", "style": "willow",
     "bark": "#4A3B32", "foliage": ["#7B1FA2", "#BA68C8", "#E1BEE7"], "ground": "#558B2F",
     "height": 5.3, "trunk_r": 0.35, "canopy_r": 1.15, "branches": 6, "seed": 113},
    {"folder": "14_golden_laburnum", "name": "Golden Laburnum", "category": "Flowering", "style": "willow",
     "bark": "#5C4B3B", "foliage": ["#F57F17", "#FDD835", "#FFF59D"], "ground": "#689F38",
     "height": 5.0, "trunk_r": 0.28, "canopy_r": 1.05, "branches": 6, "seed": 114},

    # --- Conifers & Evergreens (15-20) ---
    {"folder": "15_alpine_pine", "name": "Alpine Pine", "category": "Conifer", "style": "conifer",
     "bark": "#5D3A1A", "foliage": ["#1B5E20", "#2E7D32", "#388E3C"], "ground": "#5D4037",
     "height": 7.6, "trunk_r": 0.32, "tiers": 6, "base_r": 2.1, "seed": 115},
    {"folder": "16_blue_spruce", "name": "Blue Spruce", "category": "Conifer", "style": "conifer",
     "bark": "#4E342E", "foliage": ["#006064", "#00838F", "#4DD0E1"], "ground": "#546E7A",
     "height": 7.8, "trunk_r": 0.30, "tiers": 7, "base_r": 1.95, "seed": 116},
    {"folder": "17_giant_sequoia", "name": "Giant Sequoia", "category": "Conifer", "style": "sequoia",
     "bark": "#8D3B28", "foliage": ["#1B5E20", "#2E7D32", "#558B2F"], "ground": "#6D4C41",
     "height": 9.8, "trunk_r": 0.85, "tiers": 5, "base_r": 1.9, "seed": 117},
    {"folder": "18_italian_cypress", "name": "Italian Cypress", "category": "Conifer", "style": "cypress",
     "bark": "#4E3B31", "foliage": ["#33691E", "#558B2F", "#689F38"], "ground": "#8D6E63",
     "height": 8.0, "trunk_r": 0.24, "base_r": 0.82, "seed": 118},
    {"folder": "19_cedar_of_lebanon", "name": "Cedar of Lebanon", "category": "Conifer", "style": "cedar",
     "bark": "#4B3621", "foliage": ["#1E4620", "#2E7D32", "#4CAF50"], "ground": "#795548",
     "height": 6.8, "trunk_r": 0.55, "base_r": 2.4, "seed": 119},
    {"folder": "20_frost_fir", "name": "Frost Fir", "category": "Conifer", "style": "snow_conifer",
     "bark": "#3E2723", "foliage": ["#004D40", "#00695C"], "snow": "#ECEFF1", "ground": "#CFD8DC",
     "height": 7.5, "trunk_r": 0.30, "tiers": 6, "base_r": 2.05, "seed": 120},

    # --- Tropical, Palm & Desert (21-26) ---
    {"folder": "21_coconut_palm", "name": "Coconut Palm", "category": "Tropical", "style": "palm",
     "bark": "#8D6E63", "foliage": ["#2E7D32", "#43A047", "#66BB6A"], "fruit": "#5D4037", "ground": "#E6C79C",
     "height": 7.2, "trunk_r": 0.28, "fronds": 11, "curve": 1.3, "seed": 121},
    {"folder": "22_date_palm", "name": "Date Palm", "category": "Tropical", "style": "palm",
     "bark": "#795548", "foliage": ["#00695C", "#00897B", "#4DB6AC"], "fruit": "#E65100", "ground": "#D7B484",
     "height": 6.8, "trunk_r": 0.36, "fronds": 13, "curve": 0.65, "seed": 122},
    {"folder": "23_savanna_acacia", "name": "Savanna Acacia", "category": "Tropical", "style": "umbrella",
     "bark": "#3E2723", "foliage": ["#689F38", "#9E9D24", "#C0CA33"], "ground": "#C2A166",
     "height": 5.4, "trunk_r": 0.34, "canopy_r": 1.75, "branches": 6, "seed": 123},
    {"folder": "24_baobab_giant", "name": "Baobab Giant", "category": "Tropical", "style": "baobab",
     "bark": "#8D7B68", "foliage": ["#33691E", "#558B2F", "#8BC34A"], "ground": "#C2A166",
     "height": 6.5, "trunk_r": 1.12, "branches": 7, "seed": 124},
    {"folder": "25_bamboo_grove", "name": "Bamboo Grove", "category": "Tropical", "style": "bamboo",
     "bark": "#7CB342", "foliage": ["#388E3C", "#66BB6A", "#A5D6A7"], "ground": "#558B2F",
     "height": 7.0, "stalks": 7, "seed": 125},
    {"folder": "26_joshua_yucca", "name": "Joshua Yucca", "category": "Desert", "style": "joshua",
     "bark": "#6D5A47", "foliage": ["#827717", "#AFB42B", "#DCE775"], "ground": "#D4A76A",
     "height": 4.9, "trunk_r": 0.34, "arms": 6, "seed": 126},

    # --- Fantasy, Stylized & Unique (27-30) ---
    {"folder": "27_dragon_blood_tree", "name": "Dragon Blood Tree", "category": "Unique", "style": "dragon",
     "bark": "#795548", "foliage": ["#1B5E20", "#2E7D32", "#43A047"], "ground": "#B58D67",
     "height": 5.2, "trunk_r": 0.48, "branches": 12, "seed": 127},
    {"folder": "28_bonsai_zen", "name": "Bonsai Zen", "category": "Stylized", "style": "bonsai",
     "bark": "#4E342E", "foliage": ["#2E7D32", "#4CAF50", "#81C784"], "ground": "#6D4C41",
     "height": 3.8, "trunk_r": 0.38, "seed": 128},
    {"folder": "29_crystal_biolum", "name": "Crystal Biolum", "category": "Fantasy", "style": "crystal",
     "bark": "#263238", "foliage": ["#00BCD4", "#26C6DA", "#80DEEA"], "ground": "#37474F",
     "height": 6.2, "trunk_r": 0.36, "branches": 6, "seed": 129},
    {"folder": "30_coral_ginkgo", "name": "Coral Autumn Ginkgo", "category": "Stylized", "style": "broadleaf",
     "bark": "#6D5F55", "foliage": ["#FF7043", "#FFAB40", "#FFD54F"], "ground": "#7CB342",
     "height": 6.1, "trunk_r": 0.34, "canopy_r": 1.18, "blobs": 18, "branches": 6, "seed": 130},
]


# ---------------------------------------------------------------------------
# Builders by Archetype Style
# ---------------------------------------------------------------------------

def build_tree(spec):
    clear_scene()
    rng = random.Random(spec["seed"])
    style = spec["style"]
    h = spec["height"]

    mat_bark = make_material("Bark", spec["bark"], roughness=0.88)
    mat_ground = make_material("Ground", spec["ground"], roughness=0.95)
    mat_foliage = [
        make_material(f"Foliage_{i}", c, roughness=0.62 if style != "crystal" else 0.18,
                      metallic=0.12 if style == "crystal" else 0.0,
                      emission_hex=c if style == "crystal" else None,
                      emission_strength=1.4 if style == "crystal" else 0.0)
        for i, c in enumerate(spec["foliage"])
    ]

    bm_bark = bmesh.new()
    bm_foliage = [bmesh.new() for _ in mat_foliage]
    bm_ground = bmesh.new()
    extra_objs = []

    if style == "broadleaf":
        tr = spec["trunk_r"]
        curve = spec.get("curve", 0.25)
        trunk_h = h * 0.62
        pts = make_curved_trunk_points(trunk_h, rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), curve, 7, rng)
        rads = [tr * (1.0 - 0.58 * (i / (len(pts) - 1))) for i in range(len(pts))]
        add_tube(bm_bark, pts, rads, segments=10, flute_amp=0.1, flute_freq=5)
        add_roots(bm_bark, tr, 5, tr * 1.4, tr * 1.1, rng)
        tips = build_branch_tips(bm_bark, pts, rads, 0.48, spec["branches"],
                                 (h * 0.24, h * 0.36), 34, (22, 54), rng, sub_branches=2)
        cr = spec["canopy_r"]
        for i, (tip, scale) in enumerate(tips):
            bi = i % len(bm_foliage)
            rx = cr * rng.uniform(0.55, 0.85)
            ry = cr * rng.uniform(0.55, 0.85)
            rz = cr * rng.uniform(0.45, 0.72)
            add_foliage_blob(bm_foliage[bi], tip + Vector((0, 0, rz * 0.25)), (rx, ry, rz),
                             subdivisions=2, noise=0.2, rng=rng, squash_bottom=0.2)
        # Central crown top blob
        top = pts[-1] + Vector((0, 0, cr * 0.95))
        add_foliage_blob(bm_foliage[0], top, (cr * 1.05, cr * 0.98, cr * 0.78),
                         subdivisions=2, noise=0.18, rng=rng, squash_bottom=0.15)
        add_ground_mound(bm_ground, tr * 4.5, 0.14)

    elif style == "birch":
        tr = spec["trunk_r"]
        trunk_h = h * 0.78
        pts = make_curved_trunk_points(trunk_h, rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), 0.22, 8, rng)
        rads = [tr * (1.0 - 0.65 * (i / (len(pts) - 1))) for i in range(len(pts))]
        add_tube(bm_bark, pts, rads, segments=9)
        add_roots(bm_bark, tr, 4, tr * 1.2, tr * 0.8, rng)
        # Dark bark horizontal stripes
        mat_acc = make_material("BirchBands", spec["accent"], roughness=0.9)
        bm_acc = bmesh.new()
        for k in range(1, len(pts) - 1):
            p = pts[k]
            r = rads[k] * 1.06
            add_tube(bm_acc, [p - Vector((0, 0, 0.04)), p + Vector((0, 0, 0.04))], [r, r], segments=9)
        extra_objs.append(create_mesh_obj("BirchBands", bm_acc, mat_acc))

        tips = build_branch_tips(bm_bark, pts, rads, 0.44, spec["branches"],
                                 (h * 0.18, h * 0.28), 32, (28, 56), rng, sub_branches=2)
        cr = spec["canopy_r"]
        for i, (tip, _) in enumerate(tips):
            bi = i % len(bm_foliage)
            add_foliage_blob(bm_foliage[bi], tip + Vector((0, 0, 0.15)),
                             (cr * rng.uniform(0.55, 0.8), cr * rng.uniform(0.55, 0.8), cr * rng.uniform(0.5, 0.75)),
                             subdivisions=2, noise=0.22, rng=rng)
        add_ground_mound(bm_ground, tr * 5.5, 0.12)

    elif style == "willow":
        tr = spec["trunk_r"]
        trunk_h = h * 0.56
        pts = make_curved_trunk_points(trunk_h, rng.uniform(-0.35, 0.35), rng.uniform(-0.25, 0.25), 0.38, 7, rng)
        rads = [tr * (1.0 - 0.52 * (i / (len(pts) - 1))) for i in range(len(pts))]
        add_tube(bm_bark, pts, rads, segments=10, flute_amp=0.14, flute_freq=6)
        add_roots(bm_bark, tr, 6, tr * 1.5, tr * 1.1, rng)
        tips = build_branch_tips(bm_bark, pts, rads, 0.55, spec["branches"],
                                 (h * 0.28, h * 0.40), 38, (18, 42), rng, sub_branches=1)
        cr = spec["canopy_r"]
        top = pts[-1] + Vector((0, 0, cr * 0.5))
        add_foliage_blob(bm_foliage[0], top, (cr * 1.1, cr * 1.1, cr * 0.65),
                         subdivisions=2, noise=0.16, rng=rng, squash_bottom=0.25)
        for i, (tip, _) in enumerate(tips):
            bi = i % len(bm_foliage)
            add_foliage_blob(bm_foliage[bi], tip + Vector((0, 0, 0.25)),
                             (cr * 0.55, cr * 0.55, cr * 0.42), subdivisions=2, noise=0.18, rng=rng)
            # Hanging cascading strands
            for s in range(5):
                ang = rng.uniform(0, 6.28)
                dist = rng.uniform(0.1, cr * 0.52)
                anchor = tip + Vector((math.cos(ang) * dist, math.sin(ang) * dist, 0.1))
                slen = rng.uniform(h * 0.28, h * 0.46)
                sway = Vector((math.cos(ang) * 0.25, math.sin(ang) * 0.25, 0.0))
                add_droop_curtain(bm_foliage[(i + s) % len(bm_foliage)], anchor, slen, 0.11, sway, segments=6)
        add_ground_mound(bm_ground, tr * 4.8, 0.14)

    elif style == "umbrella":
        tr = spec["trunk_r"]
        trunk_h = h * 0.68
        pts = make_curved_trunk_points(trunk_h, rng.uniform(-0.4, 0.4), rng.uniform(-0.3, 0.3), 0.35, 7, rng)
        rads = [tr * (1.0 - 0.55 * (i / (len(pts) - 1))) for i in range(len(pts))]
        add_tube(bm_bark, pts, rads, segments=10, flute_amp=0.1, flute_freq=5)
        add_roots(bm_bark, tr, 5, tr * 1.6, tr * 0.9, rng)
        tips = build_branch_tips(bm_bark, pts, rads, 0.62, spec["branches"],
                                 (h * 0.36, h * 0.50), 38, (14, 28), rng, sub_branches=2)
        cr = spec["canopy_r"]
        for i, (tip, _) in enumerate(tips):
            bi = i % len(bm_foliage)
            add_foliage_blob(bm_foliage[bi], tip + Vector((0, 0, 0.18)),
                             (cr * rng.uniform(0.45, 0.68), cr * rng.uniform(0.45, 0.68), 0.42),
                             subdivisions=2, noise=0.16, rng=rng, squash_bottom=0.55)
        add_foliage_blob(bm_foliage[0], pts[-1] + Vector((0, 0, 0.95)),
                         (cr * 1.0, cr * 0.95, 0.55), subdivisions=2, noise=0.14, rng=rng, squash_bottom=0.6)
        add_ground_mound(bm_ground, tr * 5.2, 0.12)

    elif style in ("conifer", "snow_conifer"):
        tr = spec["trunk_r"]
        pts = [Vector((0, 0, h * (i / 6))) for i in range(7)]
        rads = [tr * (1.0 - 0.85 * (i / 6)) for i in range(7)]
        add_tube(bm_bark, pts, rads, segments=9)
        add_roots(bm_bark, tr, 5, tr * 1.3, tr * 0.8, rng)
        tiers = spec["tiers"]
        base_r = spec["base_r"]
        z_start = h * 0.22
        z_span = h * 0.78
        bm_snow = bmesh.new() if style == "snow_conifer" else None
        for t in range(tiers):
            frac = t / max(1, tiers - 1)
            z_top = z_start + z_span * (frac * 0.82 + 0.18)
            rad = base_r * (1.0 - 0.68 * frac)
            th = (z_span / tiers) * 1.55
            bi = t % len(bm_foliage)
            add_conifer_tier(bm_foliage[bi], z_top, rad, th, droop=0.2, points=10 - t // 2, rng=rng)
            if bm_snow is not None:
                add_conifer_tier(bm_snow, z_top + 0.10, rad * 0.86, th * 0.52, droop=0.1, points=10 - t // 2, rng=rng)
        if bm_snow is not None:
            mat_snow = make_material("Snow", spec["snow"], roughness=0.5)
            extra_objs.append(create_mesh_obj("SnowCap", bm_snow, mat_snow, smooth=False))
        add_ground_mound(bm_ground, base_r * 0.85, 0.16)

    elif style == "sequoia":
        tr = spec["trunk_r"]
        pts = [Vector((0, 0, h * (i / 8))) for i in range(9)]
        rads = [tr * (1.0 - 0.72 * ((i / 8) ** 0.75)) for i in range(9)]
        add_tube(bm_bark, pts, rads, segments=14, flute_amp=0.16, flute_freq=7)
        add_roots(bm_bark, tr, 7, tr * 0.9, tr * 1.2, rng)
        tiers = spec["tiers"]
        base_r = spec["base_r"]
        for t in range(tiers):
            frac = t / max(1, tiers - 1)
            z_top = h * (0.58 + 0.42 * frac)
            rad = base_r * (1.0 - 0.55 * frac)
            add_conifer_tier(bm_foliage[t % len(bm_foliage)], z_top, rad, h * 0.14, droop=0.18, points=11, rng=rng)
        add_ground_mound(bm_ground, tr * 2.8, 0.22)

    elif style == "cypress":
        tr = spec["trunk_r"]
        add_tube(bm_bark, [Vector((0, 0, 0)), Vector((0, 0, h * 0.28))], [tr, tr * 0.6], segments=8)
        base_r = spec["base_r"]
        for t in range(7):
            frac = t / 6.0
            z = h * (0.18 + 0.74 * frac)
            r = base_r * math.sin(max(0.18, min(0.96, 1.0 - frac * 0.82)) * math.pi * 0.82)
            rz = h * 0.14 * (1.0 - 0.35 * frac)
            add_foliage_blob(bm_foliage[t % len(bm_foliage)], Vector((0, 0, z)), (r, r, rz),
                             subdivisions=2, noise=0.12, rng=rng)
        add_ground_mound(bm_ground, base_r * 1.6, 0.12)

    elif style == "cedar":
        tr = spec["trunk_r"]
        pts = make_curved_trunk_points(h * 0.86, 0.12, -0.08, 0.22, 8, rng)
        rads = [tr * (1.0 - 0.65 * (i / 7)) for i in range(8)]
        add_tube(bm_bark, pts, rads, segments=10, flute_amp=0.12, flute_freq=6)
        add_roots(bm_bark, tr, 6, tr * 1.2, tr * 0.9, rng)
        levels = [0.42, 0.58, 0.74, 0.88, 0.98]
        for li, lf in enumerate(levels):
            z = h * lf
            span = spec["base_r"] * (1.0 - li * 0.14)
            cnt = 5 if li < 3 else 4
            for k in range(cnt):
                ang = (2.0 * math.pi * k / cnt) + li * 0.65
                end = Vector((math.cos(ang) * span * 0.75, math.sin(ang) * span * 0.75, z + 0.15))
                start = Vector((0, 0, z - 0.25))
                add_tube(bm_bark, [start, end], [tr * 0.26, tr * 0.08], segments=6)
                add_foliage_blob(bm_foliage[(li + k) % len(bm_foliage)], end + Vector((0, 0, 0.12)),
                                 (span * 0.42, span * 0.36, 0.26), subdivisions=2, noise=0.16, rng=rng, squash_bottom=0.55)
        add_ground_mound(bm_ground, tr * 3.8, 0.16)

    elif style == "palm":
        tr = spec["trunk_r"]
        curve = spec["curve"]
        steps = 11
        pts = []
        rads = []
        lean_ang = rng.uniform(0, 6.28)
        for i in range(steps + 1):
            t = i / steps
            dx = math.cos(lean_ang) * curve * (t ** 1.6)
            dy = math.sin(lean_ang) * curve * (t ** 1.6)
            pts.append(Vector((dx, dy, h * t)))
            # Subtle ringed palm trunk
            ring = 1.0 + 0.09 * math.sin(i * 2.2)
            rads.append(tr * (1.0 - 0.45 * t) * ring)
        add_tube(bm_bark, pts, rads, segments=10)
        crown = pts[-1]
        fronds = spec["fronds"]
        for i in range(fronds):
            az = (2.0 * math.pi * i / fronds) + rng.uniform(-0.14, 0.14)
            tier = i % 3
            elev = 36 if tier == 0 else (18 if tier == 1 else 2)
            flen = rng.uniform(2.1, 2.75)
            arch = rng.uniform(1.15, 1.65)
            add_palm_frond(bm_foliage[tier % len(bm_foliage)], crown, az, elev, flen, 0.42, arch, leaflets=9)
        # Fruit cluster (coconuts or dates)
        mat_fruit = make_material("Fruit", spec["fruit"], roughness=0.6)
        bm_fruit = bmesh.new()
        for f in range(5):
            ang = 2.0 * math.pi * f / 5
            fpos = crown + Vector((math.cos(ang) * 0.24, math.sin(ang) * 0.24, -0.22))
            add_foliage_blob(bm_fruit, fpos, (0.14, 0.14, 0.17), subdivisions=1, noise=0.05, rng=rng)
        extra_objs.append(create_mesh_obj("PalmFruit", bm_fruit, mat_fruit))
        add_ground_mound(bm_ground, tr * 4.8, 0.18)

    elif style == "baobab":
        tr = spec["trunk_r"]
        steps = 8
        pts = [Vector((0, 0, h * 0.68 * (i / steps))) for i in range(steps + 1)]
        rads = []
        for i in range(steps + 1):
            t = i / steps
            bulge = 1.0 + 0.18 * math.sin(t * math.pi)
            rads.append(tr * bulge * (1.0 - 0.36 * t))
        add_tube(bm_bark, pts, rads, segments=14, flute_amp=0.08, flute_freq=6)
        add_roots(bm_bark, tr, 6, tr * 0.75, tr * 0.65, rng)
        tips = build_branch_tips(bm_bark, pts, rads, 0.85, spec["branches"],
                                 (h * 0.26, h * 0.38), 34, (28, 62), rng, sub_branches=2)
        for i, (tip, _) in enumerate(tips):
            add_foliage_blob(bm_foliage[i % len(bm_foliage)], tip + Vector((0, 0, 0.25)),
                             (0.95, 0.88, 0.42), subdivisions=2, noise=0.18, rng=rng, squash_bottom=0.45)
        add_ground_mound(bm_ground, tr * 2.4, 0.16)

    elif style == "bamboo":
        stalks = spec["stalks"]
        for s in range(stalks):
            ang = 2.0 * math.pi * s / stalks + rng.uniform(-0.2, 0.2)
            dist = 0.0 if s == 0 else rng.uniform(0.32, 0.92)
            bx = math.cos(ang) * dist
            by = math.sin(ang) * dist
            sh = h * rng.uniform(0.76, 1.08)
            segs = 7
            pts = []
            rads = []
            lean = rng.uniform(0.25, 0.65)
            for i in range(segs + 1):
                t = i / segs
                pts.append(Vector((bx + math.cos(ang) * lean * t * t, by + math.sin(ang) * lean * t * t, sh * t)))
                rads.append(0.11 * (1.0 - 0.35 * t))
            add_tube(bm_bark, pts, rads, segments=8)
            # Bamboo node rings + feathery top leaf clusters
            for k in range(3, segs + 1):
                if k >= segs - 2:
                    add_foliage_blob(bm_foliage[(s + k) % len(bm_foliage)],
                                     pts[k] + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0.18)),
                                     (0.68, 0.56, 0.32), subdivisions=2, noise=0.28, rng=rng)
        add_ground_mound(bm_ground, 1.55, 0.12)

    elif style == "joshua":
        tr = spec["trunk_r"]
        pts = make_curved_trunk_points(h * 0.58, 0.14, -0.1, 0.18, 6, rng)
        rads = [tr * (1.0 - 0.3 * (i / 5)) for i in range(6)]
        add_tube(bm_bark, pts, rads, segments=9, flute_amp=0.06, flute_freq=7)
        tips = build_branch_tips(bm_bark, pts, rads, 0.55, spec["arms"],
                                 (h * 0.24, h * 0.36), 28, (35, 68), rng, sub_branches=1)
        for i, (tip, _) in enumerate(tips):
            add_crystal_cluster(bm_foliage[i % len(bm_foliage)], tip, 0.52, 9, rng)
        add_ground_mound(bm_ground, tr * 4.5, 0.14)

    elif style == "dragon":
        tr = spec["trunk_r"]
        pts = [Vector((0, 0, h * 0.45 * (i / 5))) for i in range(6)]
        rads = [tr * (1.0 - 0.25 * (i / 5)) for i in range(6)]
        add_tube(bm_bark, pts, rads, segments=11, flute_amp=0.08, flute_freq=5)
        add_roots(bm_bark, tr, 5, tr * 1.1, tr * 0.7, rng)
        crown_base = pts[-1]
        for i in range(spec["branches"]):
            az = 2.0 * math.pi * i / spec["branches"]
            r1 = 1.15
            r2 = 2.05
            p1 = crown_base + Vector((math.cos(az) * r1, math.sin(az) * r1, 0.65))
            p2 = crown_base + Vector((math.cos(az) * r2, math.sin(az) * r2, 1.45))
            add_tube(bm_bark, [crown_base, p1, p2], [tr * 0.28, tr * 0.18, tr * 0.08], segments=6)
        add_foliage_blob(bm_foliage[0], crown_base + Vector((0, 0, 1.65)),
                         (2.45, 2.45, 0.68), subdivisions=3, noise=0.1, rng=rng, squash_bottom=0.65)
        add_ground_mound(bm_ground, tr * 3.8, 0.16)

    elif style == "bonsai":
        tr = spec["trunk_r"]
        pts = [
            Vector((0.0, 0.0, 0.0)),
            Vector((0.45, 0.15, h * 0.22)),
            Vector((-0.35, 0.22, h * 0.48)),
            Vector((0.28, -0.10, h * 0.72)),
            Vector((0.05, 0.05, h * 0.88)),
        ]
        rads = [tr, tr * 0.76, tr * 0.56, tr * 0.36, tr * 0.18]
        add_tube(bm_bark, pts, rads, segments=10, flute_amp=0.12, flute_freq=5)
        add_roots(bm_bark, tr, 5, tr * 1.4, tr * 0.8, rng)
        pads = [
            (Vector((-1.15, 0.35, h * 0.52)), (0.95, 0.78, 0.28)),
            (Vector((1.05, -0.25, h * 0.72)), (0.88, 0.72, 0.26)),
            (Vector((0.05, 0.08, h * 0.96)), (1.15, 0.92, 0.34)),
        ]
        for i, (center, sz) in enumerate(pads):
            add_tube(bm_bark, [pts[min(i + 2, len(pts) - 1)], center - Vector((0, 0, 0.1))],
                     [tr * 0.30, tr * 0.10], segments=6)
            add_foliage_blob(bm_foliage[i % len(bm_foliage)], center, sz,
                             subdivisions=2, noise=0.15, rng=rng, squash_bottom=0.55)
        add_ground_mound(bm_ground, tr * 4.2, 0.15)

    elif style == "crystal":
        tr = spec["trunk_r"]
        pts = make_curved_trunk_points(h * 0.62, 0.25, -0.2, 0.42, 7, rng)
        rads = [tr * (1.0 - 0.55 * (i / 6)) for i in range(7)]
        add_tube(bm_bark, pts, rads, segments=7, flute_amp=0.18, flute_freq=4)
        add_roots(bm_bark, tr, 5, tr * 1.5, tr * 1.0, rng)
        tips = build_branch_tips(bm_bark, pts, rads, 0.48, spec["branches"],
                                 (h * 0.25, h * 0.38), 32, (24, 58), rng, sub_branches=1)
        for i, (tip, _) in enumerate(tips):
            add_crystal_cluster(bm_foliage[i % len(bm_foliage)], tip, 0.92, 7, rng)
        add_crystal_cluster(bm_foliage[0], pts[-1] + Vector((0, 0, 0.7)), 1.25, 10, rng)
        add_ground_mound(bm_ground, tr * 4.4, 0.15)

    objs = [
        create_mesh_obj("Trunk", bm_bark, mat_bark, smooth=(style != "crystal")),
        create_mesh_obj("GroundMound", bm_ground, mat_ground, smooth=True),
    ]
    for idx, bmf in enumerate(bm_foliage):
        if len(bmf.verts) > 0:
            objs.append(create_mesh_obj(f"Foliage_{idx}", bmf, mat_foliage[idx],
                                        smooth=(style not in ("conifer", "snow_conifer", "sequoia", "crystal"))))
        else:
            bmf.free()
    objs.extend(extra_objs)
    return objs


# ---------------------------------------------------------------------------
# Export & Metadata
# ---------------------------------------------------------------------------

def compute_bounds_and_stats(objs):
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    total_verts = 0
    total_faces = 0
    for obj in objs:
        mesh = obj.data
        total_verts += len(mesh.vertices)
        total_faces += len(mesh.polygons)
        for v in mesh.vertices:
            co = obj.matrix_world @ v.co
            min_v.x = min(min_v.x, co.x)
            min_v.y = min(min_v.y, co.y)
            min_v.z = min(min_v.z, co.z)
            max_v.x = max(max_v.x, co.x)
            max_v.y = max(max_v.y, co.y)
            max_v.z = max(max_v.z, co.z)
    dims = max_v - min_v
    return {
        "vertices": total_verts,
        "faces": total_faces,
        "dimensions_m": [round(dims.x, 3), round(dims.y, 3), round(dims.z, 3)],
        "bbox_min": [round(min_v.x, 3), round(min_v.y, 3), round(min_v.z, 3)],
        "bbox_max": [round(max_v.x, 3), round(max_v.y, 3), round(max_v.z, 3)],
    }


def export_tree(spec, objs):
    folder_path = os.path.join(OUTPUT_DIR, spec["folder"])
    os.makedirs(folder_path, exist_ok=True)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    glb_path = os.path.join(folder_path, "tree.glb")
    obj_path = os.path.join(folder_path, "tree.obj")

    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
    )
    bpy.ops.wm.obj_export(
        filepath=obj_path,
        export_selected_objects=True,
        export_materials=True,
    )

    stats = compute_bounds_and_stats(objs)
    meta = {
        "id": spec["folder"],
        "name": spec["name"],
        "category": spec["category"],
        "style": spec["style"],
        "palette": {
            "bark": spec["bark"],
            "foliage": spec["foliage"],
            "ground": spec["ground"],
        },
        "files": {
            "glb": "tree.glb",
            "obj": "tree.obj",
            "mtl": "tree.mtl",
        },
        "stats": stats,
    }
    if "snow" in spec:
        meta["palette"]["snow"] = spec["snow"]
    if "fruit" in spec:
        meta["palette"]["fruit"] = spec["fruit"]
    if "accent" in spec:
        meta["palette"]["accent"] = spec["accent"]

    with open(os.path.join(folder_path, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    return meta


def main():
    catalog = []
    for i, spec in enumerate(TREE_SPECS, start=1):
        objs = build_tree(spec)
        meta = export_tree(spec, objs)
        catalog.append(meta)
        s = meta["stats"]
        print(f"[{i:02d}/30] {spec['folder']:<24} | {s['verts' if 'verts' in s else 'vertices']:>5} verts | {s['faces']:>5} faces | {s['dimensions_m']} m")

    index_path = os.path.join(OUTPUT_DIR, "index.json")
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump({"count": len(catalog), "trees": catalog}, f, indent=2)

    readme_lines = [
        "# 3D Tree Assets Pack (30 Unique Trees)",
        "",
        "Procedurally generated in **Blender 4.0.2** (`bpy`, `bmesh`, `mathutils`) with multi-material PBR colors.",
        "Each folder contains `tree.glb` (glTF 2.0 binary), `tree.obj` + `tree.mtl` (Wavefront), and `metadata.json`.",
        "",
        "| # | Folder | Name | Category | Style | Vertices | Faces | Size (W x D x H m) | Foliage Colors |",
        "|---|---|---|---|---|---:|---:|---|---|",
    ]
    for idx, m in enumerate(catalog, start=1):
        s = m["stats"]
        dims = f"{s['dimensions_m'][0]} x {s['dimensions_m'][1]} x {s['dimensions_m'][2]}"
        colors = ", ".join(m["palette"]["foliage"])
        readme_lines.append(
            f"| {idx:02d} | `{m['id']}/` | {m['name']} | {m['category']} | `{m['style']}` | {s['vertices']} | {s['faces']} | {dims} | {colors} |"
        )
    readme_lines.extend([
        "",
        "## Re-generate",
        "```bash",
        "blender --background --python generate_trees.py",
        "```",
    ])
    with open(os.path.join(OUTPUT_DIR, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(readme_lines) + "\n")

    print(f"DONE: Generated {len(catalog)} tree folders in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
