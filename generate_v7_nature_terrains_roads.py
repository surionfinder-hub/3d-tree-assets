"""
Professional Nature, Terrains/Terraces & Winding/Hilly Roads Pack (v7.0) — Blender 4.0+
Adds 180 high-quality sculpted 3D assets to the existing repository:
  - trees/     (+25 new grass, tall grass, ferns, reeds, hedges & flowering bushes -> 55 total)
  - terrains/  (+55 new sculpted 3D terrains & multi-tier stepped terraces -> 65 total)
  - roads/     (+100 new parametric winding, S-curve, hairpin, up/down hill, banked & bridge roads -> 108 total)

Total new v7.0 assets: 180 | Grand total repo assets: 716
"""

import json
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def hex_to_rgba(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    s2l = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (s2l(r), s2l(g), s2l(b), a)


def make_mat(name, color, roughness=0.78, metallic=0.0, emission=None, em_str=0.0, specular=0.38):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgba = hex_to_rgba(color)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_to_rgba(emission)
        bsdf.inputs["Emission Strength"].default_value = em_str
    mat.diffuse_color = rgba
    return mat


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_obj(name, bm, mat, smooth=True):
    if len(bm.verts) == 0:
        bm.free()
        return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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


def add_box(bm, c, s, rx=0.0, ry=0.0, rz=0.0):
    m = Matrix.Translation(Vector(c)) @ Euler((rx, ry, rz)).to_matrix().to_4x4() @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def add_blade(bm, base, height, width, tilt_ang, az, segs=4):
    """Curved tapered grass blade / reed / frond."""
    dx, dy = math.cos(az), math.sin(az)
    sx, sy = -dy, dx
    prev_l = prev_r = None
    for i in range(segs + 1):
        t = i / segs
        lean = math.sin(tilt_ang) * height * (t ** 1.6)
        z = height * t - 0.18 * lean * t
        px = base[0] + dx * lean
        py = base[1] + dy * lean
        hw = width * 0.5 * (1.0 - 0.92 * t)
        vl = bm.verts.new(Vector((px - sx * hw, py - sy * hw, base[2] + z)))
        vr = bm.verts.new(Vector((px + sx * hw, py + sy * hw, base[2] + z)))
        if prev_l is not None:
            bm.faces.new((prev_l, vl, vr, prev_r))
        prev_l, prev_r = vl, vr


def add_ellipsoid(bm, c, r, seg=12, rings=8):
    m = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((r[0], r[1], r[2], 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0, matrix=m)


# ---------------------------------------------------------------------------
# 1. GRASS, REEDS, FERNS & FLOWERING BUSHES (25 new inside trees/)
# ---------------------------------------------------------------------------

def build_foliage_asset(idx, seed):
    clear_scene()
    rng = random.Random(seed)
    style = idx % 5
    greens = ["#2E7D32", "#43A047", "#66BB6A", "#7CB342", "#9E9D24", "#558B2F", "#1B5E20", "#8BC34A"]
    blooms = ["#EC407A", "#FF7043", "#FDD835", "#AB47BC", "#FFFFFF", "#FF5252", "#42A5F5"]
    g_col = greens[idx % len(greens)]
    m_g = make_mat("Foliage", g_col, roughness=0.72)
    m_d = make_mat("Stem", "#5D4037", roughness=0.88)
    m_f = make_mat("Bloom", blooms[idx % len(blooms)], roughness=0.58)
    bm_g, bm_d, bm_f = bmesh.new(), bmesh.new(), bmesh.new()

    if style == 0:  # Normal / Wild Grass Tuft Patch
        cnt = rng.randint(18, 30)
        for _ in range(cnt):
            r = rng.uniform(0, 0.75)
            a = rng.uniform(0, 6.28)
            add_blade(bm_g, (math.cos(a) * r, math.sin(a) * r, 0), rng.uniform(0.38, 0.78), 0.08, rng.uniform(0.18, 0.55), a)
        add_ellipsoid(bm_d, (0, 0, 0.04), (0.85, 0.85, 0.06), 14, 6)
    elif style == 1:  # Tall Grass / Pampas / Reeds
        cnt = rng.randint(14, 22)
        for k in range(cnt):
            r = rng.uniform(0, 0.55)
            a = rng.uniform(0, 6.28)
            h = rng.uniform(1.15, 1.85)
            bx, by = math.cos(a) * r, math.sin(a) * r
            add_blade(bm_g, (bx, by, 0), h, 0.10, rng.uniform(0.12, 0.35), a, segs=5)
            if k % 3 == 0:
                add_ellipsoid(bm_f, (bx + math.cos(a) * 0.18, by + math.sin(a) * 0.18, h * 0.92), (0.09, 0.09, 0.24), 8, 6)
    elif style == 2:  # Lush Rounded Garden Bush (Jhaad)
        for k in range(7):
            a = 2 * math.pi * k / 7
            d = 0.0 if k == 0 else rng.uniform(0.32, 0.58)
            add_ellipsoid(bm_g, (math.cos(a) * d, math.sin(a) * d, rng.uniform(0.42, 0.68)),
                          (rng.uniform(0.42, 0.58), rng.uniform(0.40, 0.56), rng.uniform(0.38, 0.52)), 12, 8)
        for k in range(8):
            a = rng.uniform(0, 6.28)
            d = rng.uniform(0.25, 0.72)
            add_ellipsoid(bm_f, (math.cos(a) * d, math.sin(a) * d, rng.uniform(0.55, 0.95)), (0.11, 0.11, 0.09), 8, 6)
    elif style == 3:  # Sculpted Rectangular Hedge Wall
        add_box(bm_g, (0, 0, 0.62), (2.8, 0.85, 1.24))
        for dx in (-1.0, -0.35, 0.35, 1.0):
            add_ellipsoid(bm_g, (dx, rng.uniform(-0.15, 0.15), 1.18), (0.42, 0.45, 0.26), 10, 6)
        add_box(bm_d, (0, 0, 0.08), (2.85, 0.90, 0.16))
    else:  # Woodland Fern Rosette
        for k in range(10):
            a = 2 * math.pi * k / 10 + rng.uniform(-0.1, 0.1)
            add_blade(bm_g, (0, 0, 0.08), rng.uniform(0.9, 1.35), 0.24, rng.uniform(0.55, 0.85), a, segs=5)
        add_ellipsoid(bm_d, (0, 0, 0.06), (0.35, 0.35, 0.08), 10, 6)

    return [o for o in [make_obj("Foliage", bm_g, m_g), make_obj("StemBase", bm_d, m_d), make_obj("Blooms", bm_f, m_f)] if o], g_col


# ---------------------------------------------------------------------------
# 2. PROFESSIONAL TERRAINS & STEPPED TERRACES (55 new inside terrains/)
# ---------------------------------------------------------------------------

def build_terrain_v7(idx, seed):
    clear_scene()
    rng = random.Random(seed)
    theme = idx % 8
    size = 8.0
    grid = 18
    half = size * 0.5

    palettes = [
        ("#4CAF50", "#6D4C41", "#8BC34A", 0.78),  # 0: Lush Grass / Stepped Rice Terrace
        ("#E9C46A", "#B88B4A", "#F4A261", 0.88),  # 1: Desert Sand Dunes
        ("#ECEFF1", "#90A4AE", "#CFD8DC", 0.18),  # 2: Polished Marble / Stone Terrace
        ("#546E7A", "#263238", "#78909C", 0.92),  # 3: Mountain Cliff Rock
        ("#F0F4F8", "#607D8B", "#80DEEA", 0.38),  # 4: Snow & Glacier
        ("#212121", "#121212", "#FF5722", 0.90),  # 5: Volcanic Magma
        ("#00BCD4", "#D7B484", "#E0F7FA", 0.08),  # 6: Coastal Water / River
        ("#C96F4B", "#6D4C41", "#8D6E63", 0.86),  # 7: Canyon / Farmland Terrace
    ]
    c_top, c_base, c_acc, rough = palettes[theme]
    m_top = make_mat("Surface", c_top, roughness=rough, specular=0.65 if theme in (2, 4, 6) else 0.35)
    m_base = make_mat("BaseRock", c_base, roughness=0.92)
    m_acc = make_mat("Accent", c_acc, roughness=0.45 if theme != 5 else 0.2,
                     emission="#FF6D00" if theme == 5 else None, em_str=3.0 if theme == 5 else 0.0)

    bm_t, bm_b, bm_a = bmesh.new(), bmesh.new(), bmesh.new()
    is_terrace = idx % 3 == 0  # Every 3rd tile is a crisp multi-tier stepped terrace!
    steps = rng.randint(3, 5)
    phase = rng.uniform(0, 6.28)

    verts = []
    for iy in range(grid + 1):
        row = []
        y = -half + (iy / grid) * size
        for ix in range(grid + 1):
            x = -half + (ix / grid) * size
            if is_terrace:
                raw = (x + y * 0.55) / (size * 1.1) + 0.5
                h = 0.55 + math.floor(max(0, min(steps - 0.01, raw * steps))) * 0.52
            elif theme == 1:
                h = 0.55 + 0.42 * math.sin(x * 0.65 + 0.3 * math.sin(y * 0.7) + phase)
            elif theme == 3:
                h = 0.55 + 1.15 * math.exp(-((x - 0.4) ** 2 + (y + 0.3) ** 2) / 9.5) + 0.22 * math.sin(x * 1.3 + y)
            elif theme == 6:
                h = 0.48 + 0.16 * math.sin(x * 1.15 + phase) * math.cos(y * 1.05)
            else:
                h = 0.55 + 0.28 * math.sin(x * 0.7 + phase) * math.cos(y * 0.65) + 0.08 * math.sin(x * 1.9 + y)
            row.append(bm_t.verts.new(Vector((x, y, h))))
        verts.append(row)

    for iy in range(grid):
        for ix in range(grid):
            bm_t.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))

    # Solid side skirt walls
    add_box(bm_b, (0, 0, 0.24), (size, size, 0.48))
    if theme == 5:
        add_box(bm_a, (0, 0, 0.52), (size * 0.96, size * 0.18, 0.16), rz=rng.uniform(-0.4, 0.4))
    elif is_terrace:
        for k in range(steps):
            off = -half + (k + 0.5) * (size / steps)
            add_box(bm_a, (off, 0, 0.55 + k * 0.52 + 0.04), (0.18, size * 0.92, 0.14))

    return [o for o in [make_obj("Surface", bm_t, m_top, smooth=not is_terrace),
                        make_obj("BaseRock", bm_b, m_base, smooth=False),
                        make_obj("Accent", bm_a, m_acc, smooth=False)] if o], [c_top, c_base, c_acc]


# ---------------------------------------------------------------------------
# 3. PROFESSIONAL WINDING, S-CURVE, HAIRPIN, UP/DOWN & BRIDGE ROADS (100 new!)
# ---------------------------------------------------------------------------

def build_road_v7(idx, seed):
    clear_scene()
    rng = random.Random(seed)
    kind = idx % 10
    is_concrete = idx % 2 == 0
    m_deck = make_mat("RoadDeck", "#9EA4AA" if is_concrete else "#343A40", roughness=0.84)
    m_curb = make_mat("Curb", "#CFD4DA", roughness=0.76)
    m_line = make_mat("Stripe", "#FFC107" if idx % 3 == 0 else "#F8F9FA", roughness=0.52)
    m_rail = make_mat("Guardrail", "#5C636A", roughness=0.45, metallic=0.68)

    bm_d, bm_c, bm_l, bm_r = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()

    segs = 26
    road_w = rng.choice([5.4, 6.4, 7.6])
    hw = road_w * 0.5
    curb_w = 0.72
    length = 16.0 if kind in (2, 3, 5, 6, 7) else 12.0
    pts = []
    banks = []

    for i in range(segs + 1):
        t = i / segs
        y = (t - 0.5) * length
        if kind == 0:  # Straight smooth
            x, z, b = 0.0, 0.25, 0.0
        elif kind == 1:  # Gentle sweep curve left/right
            sgn = 1.0 if (idx // 10) % 2 == 0 else -1.0
            x = sgn * 3.8 * (t ** 1.7)
            z, b = 0.25, sgn * 0.08 * t
        elif kind == 2:  # Winding S-Curve!
            x = 3.6 * math.sin(t * math.pi * 2.0)
            z = 0.25
            b = 0.10 * math.cos(t * math.pi * 2.0)
        elif kind == 3:  # Double-S Snake Mountain Road!
            x = 3.2 * math.sin(t * math.pi * 3.0)
            z = 0.25 + 1.8 * t
            b = 0.12 * math.cos(t * math.pi * 3.0)
        elif kind == 4:  # 180° Hairpin Switchback!
            ang = math.pi * t
            rad = 4.8
            x = math.cos(ang) * rad
            y = math.sin(ang) * rad
            z = 0.25 + 1.4 * t
            b = 0.14
        elif kind == 5:  # Steep Uphill / Downhill Ramp!
            sgn = 1.0 if (idx // 10) % 2 == 0 else -1.0
            x = 0.0
            z = 0.25 + (3.2 * t if sgn > 0 else 3.2 * (1.0 - t))
            b = 0.0
        elif kind == 6:  # Crest Hill / Rollercoaster Hump!
            x = 0.0
            z = 0.25 + 2.8 * math.sin(t * math.pi)
            b = 0.0
        elif kind == 7:  # Up-Down Sine Wave Undulating Road!
            x = 1.4 * math.sin(t * math.pi * 2.0)
            z = 0.25 + 1.5 * math.sin(t * math.pi * 2.0) + 1.5
            b = 0.08 * math.cos(t * math.pi * 2.0)
        elif kind == 8:  # Elevated Highway Bridge / Viaduct w/ Pillars!
            x = 1.8 * math.sin(t * math.pi)
            z = 3.2 + 0.8 * math.sin(t * math.pi)
            b = 0.0
        else:  # Banked Racing Turn Curve!
            ang = (math.pi * 0.6) * t
            rad = 7.5
            x = math.sin(ang) * rad - rad * 0.4
            y = math.cos(ang) * rad - rad * 0.5
            z = 0.45
            b = 0.22 * math.sin(t * math.pi)
        pts.append(Vector((x, y, z)))
        banks.append(b)

    # Loft smooth road deck + curbs + center dashed stripe + guardrails
    prev_d = prev_cl = prev_cr = None
    for i in range(segs + 1):
        p = pts[i]
        tan = (pts[i + 1] - pts[i]) if i == 0 else ((pts[i] - pts[i - 1]) if i == segs else (pts[i + 1] - pts[i - 1]))
        tan = tan.normalized()
        side = tan.cross(Vector((0, 0, 1))).normalized()
        up = side.cross(tan).normalized()
        # Apply banking tilt
        cb, sb = math.cos(banks[i]), math.sin(banks[i])
        s_vec = side * cb + up * sb
        u_vec = -side * sb + up * cb

        dl = bm_d.verts.new(p - s_vec * hw)
        dr = bm_d.verts.new(p + s_vec * hw)
        dlb = bm_d.verts.new(p - s_vec * hw - u_vec * 0.32)
        drb = bm_d.verts.new(p + s_vec * hw - u_vec * 0.32)

        cl_in = bm_c.verts.new(p - s_vec * hw + u_vec * 0.16)
        cl_out = bm_c.verts.new(p - s_vec * (hw + curb_w) + u_vec * 0.16)
        cr_in = bm_c.verts.new(p + s_vec * hw + u_vec * 0.16)
        cr_out = bm_c.verts.new(p + s_vec * (hw + curb_w) + u_vec * 0.16)

        if prev_d is not None:
            bm_d.faces.new((prev_d[0], prev_d[1], dr, dl))
            bm_d.faces.new((prev_d[2], dl, dlb, prev_d[2])) if False else bm_d.faces.new((prev_d[0], dl, dlb, prev_d[2]))
            bm_d.faces.new((prev_d[3], drb, dr, prev_d[1]))
            bm_d.faces.new((prev_d[3], prev_d[2], dlb, drb))
            bm_c.faces.new((prev_cl[0], cl_in, cl_out, prev_cl[1]))
            bm_c.faces.new((prev_cr[1], cr_out, cr_in, prev_cr[0]))

        prev_d = (dl, dr, dlb, drb)
        prev_cl = (cl_in, cl_out)
        prev_cr = (cr_in, cr_out)

        # Dashed center stripe
        if i % 2 == 0 and i < segs:
            mid = (p + pts[i + 1]) * 0.5 + u_vec * 0.03
            add_box(bm_l, mid, (0.16, (pts[i + 1] - p).length * 0.72, 0.04), rz=math.atan2(tan.y, tan.x) - math.pi * 0.5)

        # Guardrails on curves, slopes, hairpins & bridges
        if kind in (2, 3, 4, 5, 6, 7, 8, 9) and i % 3 == 0:
            for sx in (-1, 1):
                rp = p + s_vec * (sx * (hw + curb_w * 0.65)) + u_vec * 0.58
                add_box(bm_r, rp, (0.12, 0.12, 0.92))
        # Tall bridge support pillars for viaducts (kind == 8)
        if kind == 8 and i in (4, 13, 22):
            for sx in (-1.6, 1.6):
                add_box(bm_c, (p.x + sx, p.y, p.z * 0.5), (0.85, 0.85, p.z))

    return [o for o in [make_obj("RoadDeck", bm_d, m_deck, True),
                        make_obj("Curbs", bm_c, m_curb, False),
                        make_obj("CenterStripe", bm_l, m_line, False),
                        make_obj("Guardrails", bm_r, m_rail, False)] if o], ["#9EA4AA" if is_concrete else "#343A40", "#CFD4DA", "#FFC107"]


# ---------------------------------------------------------------------------
# Main Export + Unified v7.0 Manifest (716 Total Assets!)
# ---------------------------------------------------------------------------

def compute_stats(objs):
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    tv = tf = 0
    for o in objs:
        m = o.data; tv += len(m.vertices); tf += len(m.polygons)
        for v in m.vertices:
            co = o.matrix_world @ v.co
            min_v.x, min_v.y, min_v.z = min(min_v.x, co.x), min(min_v.y, co.y), min(min_v.z, co.z)
            max_v.x, max_v.y, max_v.z = max(max_v.x, co.x), max(max_v.y, co.y), max(max_v.z, co.z)
    d = max_v - min_v
    return {"vertices": tv, "faces": tf, "dimensions_m": [round(d.x, 3), round(d.y, 3), round(d.z, 3)]}


def export_glb(folder, objs):
    os.makedirs(folder, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(folder, "asset.glb"), export_format="GLB", use_selection=True, export_apply=True)


def main():
    foliage_labels = ["Normal Grass Patch", "Tall Pampas Grass", "Flowering Bush", "Garden Hedge", "Woodland Fern"]
    terrain_labels = ["Grass Terrace", "Desert Sand Dunes", "Marble Terrace", "Mountain Cliff", "Snow Glacier", "Volcanic Magma", "Coastal Water", "Canyon Farmland"]
    road_labels = [
        "Straight Road", "Sweeping Curve", "Winding S-Curve", "Double-S Mountain",
        "180° Hairpin Turn", "Up/Down Slope Ramp", "Hill Crest Hump", "Sine Wave Up-Down",
        "Elevated Bridge Viaduct", "Banked Racing Turn",
    ]

    new_entries = []

    # 1. 25 Grass, Reeds, Ferns & Bushes inside trees/
    for i in range(25):
        aid = f"{31+i:02d}_foliage_{i+1:02d}"
        name = f"{foliage_labels[i % 5]} #{i+1:02d}"
        objs, col = build_foliage_asset(i, 9000 + i)
        folder = os.path.join(SCRIPT_DIR, "trees", aid)
        export_glb(folder, objs)
        stats = compute_stats(objs)
        meta = {"id": aid, "path": f"trees/{aid}", "name": name, "group": "trees", "category": "Grass & Bushes",
                "palette": {"primary": [col, "#5D4037"]}, "files": {"glb": "asset.glb"}, "stats": stats}
        json.dump(meta, open(os.path.join(folder, "metadata.json"), "w"), indent=2)
        new_entries.append(meta)
    print("[v7.0] Created 25 grass/reeds/ferns/bushes inside trees/")

    # 2. 55 Sculpted Terrains & Stepped Terraces inside terrains/
    for i in range(55):
        aid = f"{11+i:02d}_terrain_{i+1:02d}"
        name = f"{terrain_labels[i % 8]}{' (Stepped)' if i % 3 == 0 else ''} #{i+1:02d}"
        objs, cols = build_terrain_v7(i, 9100 + i)
        folder = os.path.join(SCRIPT_DIR, "terrains", aid)
        export_glb(folder, objs)
        stats = compute_stats(objs)
        meta = {"id": aid, "path": f"terrains/{aid}", "name": name, "group": "terrains", "category": "Terrains & Terraces",
                "palette": {"primary": cols}, "files": {"glb": "asset.glb"}, "stats": stats}
        json.dump(meta, open(os.path.join(folder, "metadata.json"), "w"), indent=2)
        new_entries.append(meta)
    print("[v7.0] Created 55 terrains & stepped terraces inside terrains/")

    # 3. 100 Winding, S-Curve, Hairpin, Up-Down & Bridge Roads inside roads/
    for i in range(100):
        aid = f"{9+i:03d}_road_{i+1:03d}"
        name = f"{road_labels[i % 10]} #{i+1:02d}"
        objs, cols = build_road_v7(i, 9200 + i)
        folder = os.path.join(SCRIPT_DIR, "roads", aid)
        export_glb(folder, objs)
        stats = compute_stats(objs)
        meta = {"id": aid, "path": f"roads/{aid}", "name": name, "group": "roads", "category": "Winding & Hilly Roads",
                "palette": {"primary": cols}, "files": {"glb": "asset.glb"}, "stats": stats}
        json.dump(meta, open(os.path.join(folder, "metadata.json"), "w"), indent=2)
        new_entries.append(meta)
    print("[v7.0] Created 100 winding/curved/up-down/bridge roads inside roads/")

    v6 = json.load(open(os.path.join(SCRIPT_DIR, "assets_v6.json"), encoding="utf-8"))
    manifest = {
        "version": "7.0",
        "counts": {
            **v6["counts"],
            "trees": v6["counts"]["trees"] + 25,
            "terrains": v6["counts"]["terrains"] + 55,
            "roads": v6["counts"]["roads"] + 100,
            "v7_new": len(new_entries),
            "total": len(v6["assets"]) + len(new_entries),
        },
        "assets": v6["assets"] + new_entries,
    }
    json.dump(manifest, open(os.path.join(SCRIPT_DIR, "assets_v7.json"), "w"), indent=2)
    print(f"DONE v7.0: +{len(new_entries)} assets | GRAND TOTAL={manifest['counts']['total']}")


if __name__ == "__main__":
    main()
