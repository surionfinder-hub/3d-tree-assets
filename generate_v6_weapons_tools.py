"""
Procedural 3D Tools, Game Weapons, Ammo & Attachments Generator (v6.0) — Blender 4.0+
Creates 100 clean, stylized, game-ready 3D assets across 7 subfolders under tools_weapons/:
  - pistols/           (16)
  - rifles_smgs/       (20)
  - snipers_shotguns/  (14)
  - heavy_launchers/   (10)
  - ammo_magazines/    (18)
  - melee_tools/       (12)
  - attachments_gear/  (10)

Total: 100 self-contained GLB assets with embedded PBR materials.
"""

import json
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_ROOT = os.path.join(SCRIPT_DIR, "tools_weapons")


def hex_to_rgba(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    s2l = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (s2l(r), s2l(g), s2l(b), a)


def make_mat(name, color, roughness=0.42, metallic=0.65, emission=None, em_str=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgba = hex_to_rgba(color)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_to_rgba(emission)
        bsdf.inputs["Emission Strength"].default_value = em_str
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


def add_box(bm, c, s, rx=0.0, ry=0.0, rz=0.0):
    m = Matrix.Translation(Vector(c)) @ Euler((rx, ry, rz)).to_matrix().to_4x4() @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def add_cyl(bm, c, r1, r2, h, seg=12, rx=0.0, ry=0.0, rz=0.0):
    m = Matrix.Translation(Vector(c)) @ Euler((rx, ry, rz)).to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h, matrix=m)


FINISHES = [
    ("#2B3036", "#1C1F23", "#6C757D"), ("#3E4348", "#4E342E", "#B0BEC5"),
    ("#5C6352", "#2D3129", "#A8B09A"), ("#C9B38C", "#3E2F1E", "#D4A359"),
    ("#1F2937", "#0F172A", "#38BDF8"), ("#7F1D1D", "#1C1917", "#F59E0B"),
    ("#475569", "#1E293B", "#E2E8F0"), ("#B8860B", "#262626", "#FFD700"),
]


def build_asset(sub, idx, seed):
    clear_scene()
    rng = random.Random(seed)
    c_body, c_grip, c_metal = FINISHES[idx % len(FINISHES)]
    m_body = make_mat("Body", c_body, roughness=0.38, metallic=0.72)
    m_grip = make_mat("Grip", c_grip, roughness=0.76, metallic=0.08)
    m_metal = make_mat("Metal", c_metal, roughness=0.28, metallic=0.88)
    m_accent = make_mat("BrassAccent", "#D4AF37", roughness=0.26, metallic=0.92)
    m_glow = make_mat("OpticGlow", "#39FF14", roughness=0.1, emission="#39FF14", em_str=2.6)

    bm_b, bm_g, bm_m, bm_a, bm_gl = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()

    if sub == "pistols":
        blen = rng.uniform(0.22, 0.34)
        # Slide + frame
        add_box(bm_b, (0, 0, 0.14), (0.042, blen, 0.052))
        add_box(bm_m, (0, -blen * 0.52, 0.145), (0.024, blen * 0.45, 0.024))
        # Barrel bore
        add_cyl(bm_m, (0, -blen * 0.72, 0.145), 0.011, 0.011, blen * 0.38, 10, rx=math.pi * 0.5)
        # Grip + mag base
        add_box(bm_g, (0, blen * 0.28, 0.055), (0.036, 0.058, 0.13), rx=0.24)
        add_box(bm_a, (0, blen * 0.31, -0.008), (0.038, 0.062, 0.016), rx=0.24)
        # Trigger guard + iron sights
        add_box(bm_m, (0, 0.06, 0.095), (0.018, 0.075, 0.012))
        add_box(bm_gl, (0, -blen * 0.44, 0.174), (0.012, 0.014, 0.014))
        if idx % 3 == 0:  # Suppressor variant
            add_cyl(bm_m, (0, -blen * 0.96, 0.145), 0.018, 0.018, 0.14, 12, rx=math.pi * 0.5)
        elif idx % 3 == 1:  # Revolver cylinder
            add_cyl(bm_a, (0, 0.0, 0.138), 0.032, 0.032, 0.055, 10, rx=math.pi * 0.5)

    elif sub == "rifles_smgs":
        blen = rng.uniform(0.58, 0.88)
        is_smg = idx % 3 == 2
        if is_smg:
            blen *= 0.72
        # Upper & lower receiver
        add_box(bm_b, (0, 0, 0.18), (0.055, blen * 0.52, 0.085))
        # Handguard + rail
        add_box(bm_m, (0, -blen * 0.34, 0.185), (0.048, blen * 0.34, 0.062))
        add_box(bm_m, (0, -blen * 0.08, 0.232), (0.028, blen * 0.58, 0.018))
        # Barrel + muzzle brake
        add_cyl(bm_m, (0, -blen * 0.62, 0.19), 0.014, 0.014, blen * 0.32, 10, rx=math.pi * 0.5)
        add_cyl(bm_a, (0, -blen * 0.78, 0.19), 0.019, 0.016, 0.045, 10, rx=math.pi * 0.5)
        # Stock
        add_box(bm_g, (0, blen * 0.38, 0.165), (0.044, blen * 0.30, 0.085))
        add_box(bm_g, (0, blen * 0.52, 0.145), (0.048, 0.045, 0.135))
        # Pistol grip + curved magazine
        add_box(bm_g, (0, blen * 0.14, 0.08), (0.036, 0.055, 0.125), rx=0.22)
        add_box(bm_a, (0, -blen * 0.06, 0.065), (0.038, 0.068, 0.175), rx=-0.16)
        # Top optic
        add_box(bm_b, (0, 0.02, 0.258), (0.038, 0.095, 0.042))
        add_box(bm_gl, (0, -0.028, 0.26), (0.026, 0.01, 0.024))

    elif sub == "snipers_shotguns":
        is_shotgun = idx % 2 == 1
        blen = 0.78 if is_shotgun else 1.15
        add_box(bm_b, (0, 0, 0.18), (0.056, blen * 0.42, 0.075))
        add_cyl(bm_m, (0, -blen * 0.48, 0.195), 0.018 if is_shotgun else 0.013, 0.016 if is_shotgun else 0.011, blen * 0.58, 12, rx=math.pi * 0.5)
        add_box(bm_g, (0, blen * 0.36, 0.155), (0.046, blen * 0.32, 0.095))
        add_box(bm_g, (0, blen * 0.12, 0.09), (0.036, 0.055, 0.115), rx=0.22)
        if is_shotgun:
            add_box(bm_g, (0, -blen * 0.26, 0.155), (0.054, 0.18, 0.048))  # pump handle
        else:
            # Long sniper scope + bipod
            add_cyl(bm_m, (0, -0.02, 0.265), 0.024, 0.024, 0.28, 12, rx=math.pi * 0.5)
            add_cyl(bm_gl, (0, -0.162, 0.265), 0.020, 0.020, 0.012, 12, rx=math.pi * 0.5)
            for sx in (-1, 1):
                add_cyl(bm_m, (sx * 0.06, -blen * 0.48, 0.06), 0.008, 0.008, 0.20, 8, rx=-0.18, rz=sx * 0.25)

    elif sub == "heavy_launchers":
        add_cyl(bm_b, (0, 0, 0.24), 0.085, 0.085, 1.05, 14, rx=math.pi * 0.5)
        add_cyl(bm_m, (0, -0.56, 0.24), 0.105, 0.095, 0.12, 14, rx=math.pi * 0.5)
        add_cyl(bm_m, (0, 0.56, 0.24), 0.105, 0.095, 0.12, 14, rx=math.pi * 0.5)
        add_box(bm_g, (0, -0.08, 0.10), (0.048, 0.065, 0.16), rx=0.18)
        add_box(bm_g, (0, -0.28, 0.11), (0.044, 0.055, 0.14))
        add_box(bm_a, (0, -0.68, 0.24), (0.06, 0.24, 0.06))
        add_cyl(bm_a, (0, -0.78, 0.24), 0.055, 0.005, 0.18, 12, rx=-math.pi * 0.5)
        add_box(bm_gl, (0.095, -0.1, 0.29), (0.032, 0.09, 0.042))

    elif sub == "ammo_magazines":
        style = idx % 4
        if style == 0:  # Brass Bullet / Cartridge Cluster
            for dx in (-0.03, 0.0, 0.03):
                add_cyl(bm_a, (dx, 0, 0.055), 0.014, 0.014, 0.11, 12)
                add_cyl(bm_m, (dx, 0, 0.135), 0.013, 0.002, 0.055, 12)
        elif style == 1:  # Box / Curved Magazine
            add_box(bm_b, (0, 0, 0.11), (0.042, 0.085, 0.22), rx=-0.12)
            add_box(bm_a, (0, 0.008, 0.22), (0.034, 0.072, 0.018), rx=-0.12)
        elif style == 2:  # Drum Magazine
            add_cyl(bm_b, (0, 0, 0.11), 0.11, 0.11, 0.075, 18, rx=math.pi * 0.5)
            add_box(bm_m, (0, 0, 0.23), (0.045, 0.075, 0.09))
            add_cyl(bm_a, (0, -0.04, 0.11), 0.06, 0.06, 0.012, 16, rx=math.pi * 0.5)
        else:  # Ammo Crate + Rocket
            add_box(bm_b, (0, 0, 0.14), (0.48, 0.28, 0.28))
            add_box(bm_a, (0, 0, 0.29), (0.50, 0.30, 0.045))
            add_box(bm_m, (0, -0.148, 0.16), (0.08, 0.02, 0.09))

    elif sub == "melee_tools":
        style = idx % 4
        if style == 0:  # Tactical Blade / Knife
            add_box(bm_g, (0, 0.08, 0.04), (0.028, 0.14, 0.036))
            add_box(bm_m, (0, 0.0, 0.04), (0.048, 0.016, 0.065))
            add_box(bm_m, (0, -0.12, 0.042), (0.010, 0.24, 0.042))
        elif style == 1:  # Fire / Camping Axe
            add_box(bm_g, (0, 0, 0.36), (0.042, 0.056, 0.72))
            add_box(bm_b, (0, -0.08, 0.66), (0.036, 0.22, 0.14))
            add_box(bm_a, (0, -0.19, 0.66), (0.014, 0.045, 0.16))
        elif style == 2:  # Heavy Wrench / Hammer
            add_box(bm_g, (0, 0, 0.26), (0.038, 0.044, 0.52))
            add_box(bm_m, (0, 0, 0.50), (0.085, 0.22, 0.085))
        else:  # Crowbar / Shovel
            add_box(bm_m, (0, 0, 0.42), (0.032, 0.032, 0.84))
            add_box(bm_a, (0, -0.06, 0.84), (0.032, 0.14, 0.032))

    else:  # attachments_gear
        style = idx % 3
        if style == 0:  # Tactical Scope / Optic
            add_cyl(bm_b, (0, 0, 0.08), 0.034, 0.034, 0.28, 14, rx=math.pi * 0.5)
            add_cyl(bm_gl, (0, -0.145, 0.08), 0.029, 0.029, 0.012, 14, rx=math.pi * 0.5)
            add_box(bm_m, (0, 0, 0.03), (0.042, 0.14, 0.042))
        elif style == 1:  # Medkit / Tactical Case
            add_box(bm_b, (0, 0, 0.10), (0.36, 0.26, 0.16))
            add_box(bm_a, (0, 0, 0.185), (0.14, 0.045, 0.018))
            add_box(bm_a, (0, 0, 0.185), (0.045, 0.14, 0.018))
        else:  # Suppressor / Flash Module
            add_cyl(bm_b, (0, 0, 0.06), 0.036, 0.036, 0.26, 14, rx=math.pi * 0.5)
            add_cyl(bm_gl, (0, -0.135, 0.06), 0.024, 0.024, 0.015, 14, rx=math.pi * 0.5)

    objs = [
        make_obj("Body", bm_b, m_body),
        make_obj("Grip", bm_g, m_grip),
        make_obj("Metal", bm_m, m_metal, smooth=True),
        make_obj("Accent", bm_a, m_accent),
        make_obj("OpticGlow", bm_gl, m_glow),
    ]
    return [o for o in objs if o is not None]


SUBGROUPS = [
    ("pistols", 16, "Tactical Pistol"),
    ("rifles_smgs", 20, "Game Rifle / SMG"),
    ("snipers_shotguns", 14, "Sniper / Shotgun"),
    ("heavy_launchers", 10, "Heavy Launcher"),
    ("ammo_magazines", 18, "Ammo / Magazine"),
    ("melee_tools", 12, "Melee / Tool"),
    ("attachments_gear", 10, "Attachment / Gear"),
]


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


def main():
    os.makedirs(OUT_ROOT, exist_ok=True)
    entries = []
    num = 0
    for sub, count, label in SUBGROUPS:
        sdir = os.path.join(OUT_ROOT, sub)
        os.makedirs(sdir, exist_ok=True)
        for i in range(count):
            num += 1
            aid = f"{i+1:02d}_{sub}_{i+1:02d}"
            name = f"{label} #{i+1:02d}"
            objs = build_asset(sub, i, 6000 + num)
            folder = os.path.join(sdir, aid)
            os.makedirs(folder, exist_ok=True)
            bpy.ops.object.select_all(action="DESELECT")
            for o in objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = objs[0]
            bpy.ops.export_scene.gltf(filepath=os.path.join(folder, "asset.glb"), export_format="GLB", use_selection=True, export_apply=True)
            stats = compute_stats(objs)
            fin = FINISHES[i % len(FINISHES)]
            meta = {
                "id": aid,
                "path": f"tools_weapons/{sub}/{aid}",
                "name": name,
                "group": "tools_weapons",
                "subgroup": sub,
                "category": sub.replace("_", " ").title(),
                "palette": {"primary": list(fin)},
                "files": {"glb": "asset.glb"},
                "stats": stats,
            }
            with open(os.path.join(folder, "metadata.json"), "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2)
            entries.append(meta)
            if num % 25 == 0:
                print(f"[TOOLS_WEAPONS {num:03d}/100] {sub}/{aid}")

    with open(os.path.join(OUT_ROOT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"count": len(entries), "assets": entries}, f, indent=2)
    print(f"DONE tools_weapons: {len(entries)} assets created!")


if __name__ == "__main__":
    main()
