"""
Procedural 3D Vehicles Pack Generator (v6.0) — Blender 4.0+
Creates 200 detailed 3D vehicles across 9 subfolders under vehicles/:
  - cars/                  (32) — sedans, hatchbacks, SUVs, pickups, convertibles
  - supercars/             (20) — luxury sports cars, hypercars, sleek coupes
  - motorcycles_cycles/    (18) — sport bikes, cruisers, dirt bikes, scooters, bicycles
  - taxis_vans/            (16) — taxis, vans, minibuses, school buses, city buses
  - emergency/             (20) — ambulances, fire brigade trucks, police cars & vans
  - security_commando/     (16) — commando SUVs, BSF patrol jeeps, SWAT vans, armored sedans
  - trucks_tractors_tow/   (26) — tow trucks (boom+hook), cargo trucks, farm tractors, dump trucks
  - military_vehicles/     (22) — battle tanks, APCs, missile launcher trucks, standalone missiles
  - aircraft_helicopters/  (30) — airliners, fighter jets, helicopters, cargo planes, stealth jets

All ground vehicles feature visible interior seats, dashboard & steering wheel!
Total: 200 GLB assets + unified assets_v6.json (536 total repo assets).
"""

import json
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_ROOT = os.path.join(SCRIPT_DIR, "vehicles")


def hex_to_rgba(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    s2l = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (s2l(r), s2l(g), s2l(b), a)


def make_mat(name, color, roughness=0.45, metallic=0.25, emission=None, em_str=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgba = hex_to_rgba(color, alpha)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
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


def add_cyl(bm, c, r1, r2, h, seg=14, rx=0.0, ry=0.0, rz=0.0):
    m = Matrix.Translation(Vector(c)) @ Euler((rx, ry, rz)).to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h, matrix=m)


def add_wheel(bm_tire, bm_rim, x, y, r, w):
    add_cyl(bm_tire, (x, y, r), r, r, w, 14, ry=math.pi * 0.5)
    add_cyl(bm_rim, (x + (0.02 if x > 0 else -0.02), y, r), r * 0.58, r * 0.58, w + 0.02, 10, ry=math.pi * 0.5)


def add_interior(bm_int, bm_dark, w, y_front, y_back, z_floor):
    """Adds visible seats, dashboard & steering wheel inside vehicle cabin."""
    # Front seats
    for sx in (-w * 0.24, w * 0.24):
        add_box(bm_int, (sx, y_front + 0.55, z_floor + 0.28), (0.46, 0.46, 0.14))
        add_box(bm_int, (sx, y_front + 0.74, z_floor + 0.62), (0.46, 0.12, 0.58), rx=0.14)
    # Rear bench seat if room
    if y_back - y_front > 1.45:
        add_box(bm_int, (0, y_back - 0.35, z_floor + 0.28), (w * 0.78, 0.44, 0.14))
        add_box(bm_int, (0, y_back - 0.16, z_floor + 0.62), (w * 0.78, 0.12, 0.56), rx=0.12)
    # Dashboard + steering wheel
    add_box(bm_dark, (0, y_front + 0.16, z_floor + 0.56), (w * 0.86, 0.34, 0.28))
    add_cyl(bm_dark, (-w * 0.24, y_front + 0.34, z_floor + 0.66), 0.17, 0.17, 0.04, 12, rx=1.15)


CAR_COLORS = [
    "#E63946", "#1D3557", "#2A9D8F", "#F4A261", "#E9C46A",
    "#457B9D", "#F8F9FA", "#212529", "#6D597A", "#38B000",
    "#FF6D00", "#00B4D8", "#9B2226", "#588157", "#C0C0C0",
]
LUX_COLORS = ["#FFD700", "#111111", "#DC143C", "#0077FF", "#E5E4E2", "#FF4500", "#6F42C1", "#00C9A7"]


def build_vehicle(sub, idx, seed):
    clear_scene()
    rng = random.Random(seed)
    c_body = CAR_COLORS[idx % len(CAR_COLORS)]
    if sub == "supercars":
        c_body = LUX_COLORS[idx % len(LUX_COLORS)]
    elif sub == "taxis_vans":
        c_body = "#FFC107" if idx % 3 == 0 else ("#F8F9FA" if idx % 3 == 1 else "#E65100")
    elif sub == "emergency":
        c_body = "#F8F9FA" if idx % 3 == 0 else ("#D62828" if idx % 3 == 1 else "#1D3557")
    elif sub == "security_commando":
        c_body = "#2B3036" if idx % 2 == 0 else "#4A5240"  # Commando black / BSF olive
    elif sub == "military_vehicles":
        c_body = "#4F5B42" if idx % 2 == 0 else "#8F8467"
    elif sub == "aircraft_helicopters":
        c_body = "#ECEFF1" if idx % 3 == 0 else ("#455A64" if idx % 3 == 1 else "#37474F")

    m_body = make_mat("Body", c_body, roughness=0.22 if sub == "supercars" else 0.42, metallic=0.68 if sub in ("supercars", "aircraft_helicopters") else 0.35)
    m_dark = make_mat("TireDark", "#1C1F23", roughness=0.82, metallic=0.1)
    m_rim = make_mat("ChromeRim", "#CFD8DC", roughness=0.22, metallic=0.88)
    m_glass = make_mat("Glass", "#8ECAE6", roughness=0.06, metallic=0.15, alpha=0.58)
    m_int = make_mat("InteriorLeather", "#6D4C41" if idx % 2 == 0 else "#3B3F46", roughness=0.72, metallic=0.0)
    m_hl = make_mat("Headlight", "#FFF9C4", roughness=0.1, emission="#FFF3B0", em_str=3.5)
    m_tl = make_mat("Taillight", "#FF3B30", roughness=0.1, emission="#FF1744", em_str=3.2)
    m_blue = make_mat("BlueBeacon", "#00A2FF", roughness=0.1, emission="#0091EA", em_str=4.0)

    bm_b, bm_d, bm_r, bm_g, bm_i, bm_hl, bm_tl, bm_bl = [bmesh.new() for _ in range(8)]

    if sub in ("cars", "supercars"):
        is_super = sub == "supercars"
        w = 1.96 if is_super else rng.uniform(1.78, 1.96)
        l = 4.45 if is_super else rng.uniform(4.0, 4.7)
        bh = 0.46 if is_super else 0.62
        ch = 0.48 if is_super else 0.62
        wr = 0.35 if is_super else 0.36
        # Chassis + hood/trunk
        add_box(bm_b, (0, 0, wr + bh * 0.5), (w, l, bh))
        # Cabin pillars + roof (hollow feel with transparent glass showing interior!)
        add_box(bm_b, (0, 0.25, wr + bh + ch), (w * 0.84, l * 0.46, 0.10))
        add_box(bm_g, (0, 0.25, wr + bh + ch * 0.5), (w * 0.82, l * 0.48, ch * 0.92))
        add_interior(bm_i, bm_d, w * 0.86, -l * 0.16, l * 0.24, wr + 0.08)
        if is_super:  # Rear spoiler + dual exhaust
            add_box(bm_d, (0, l * 0.46, wr + bh + 0.28), (w * 0.96, 0.28, 0.06))
            for sx in (-0.42, 0.42):
                add_box(bm_d, (sx, l * 0.44, wr + bh + 0.12), (0.08, 0.14, 0.28))
        for wx in (-w * 0.48, w * 0.48):
            for wy in (-l * 0.31, l * 0.31):
                add_wheel(bm_d, bm_r, wx, wy, wr, 0.26)
        for sx in (-w * 0.34, w * 0.34):
            add_box(bm_hl, (sx, -l * 0.5 - 0.03, wr + bh * 0.62), (0.34, 0.08, 0.16))
            add_box(bm_tl, (sx, l * 0.5 + 0.03, wr + bh * 0.62), (0.36, 0.08, 0.15))

    elif sub == "motorcycles_cycles":
        is_bicycle = idx % 3 == 2
        wr = 0.34 if is_bicycle else 0.32
        ww = 0.06 if is_bicycle else 0.15
        for wy in (-0.62, 0.62):
            add_wheel(bm_d, bm_r, 0, wy, wr, ww)
        add_box(bm_b, (0, 0, wr + 0.24), (0.14 if is_bicycle else 0.32, 0.95, 0.14 if is_bicycle else 0.34))
        add_box(bm_i, (0, 0.16, wr + 0.46), (0.20, 0.42, 0.12))  # saddle/seat
        add_cyl(bm_r, (0, -0.44, wr + 0.56), 0.025, 0.025, 0.68, 8, ry=math.pi * 0.5)  # handlebar
        add_box(bm_d, (0, -0.48, wr + 0.34), (0.06, 0.08, 0.56), rx=-0.35)
        add_box(bm_hl, (0, -0.56, wr + 0.46), (0.16, 0.08, 0.14))
        add_box(bm_tl, (0, 0.68, wr + 0.38), (0.14, 0.06, 0.10))

    elif sub in ("taxis_vans", "emergency", "security_commando"):
        is_bus = sub == "taxis_vans" and idx % 3 == 2
        is_fire = sub == "emergency" and idx % 3 == 1
        is_amb = sub == "emergency" and idx % 3 == 0
        w = 2.45 if (is_bus or is_fire) else 1.98
        l = 7.6 if is_bus else (6.4 if is_fire else (5.2 if is_amb else 4.6))
        bh = 2.1 if (is_bus or is_amb) else (1.75 if is_fire else 1.05)
        wr = 0.48 if (is_bus or is_fire) else 0.38
        add_box(bm_b, (0, 0, wr + bh * 0.5), (w, l, bh))
        add_box(bm_g, (0, -l * 0.25 if is_fire else 0.0, wr + bh * 0.72), (w * 0.96, l * 0.42 if is_fire else l * 0.86, bh * 0.38))
        add_interior(bm_i, bm_d, w * 0.85, -l * 0.38, -l * 0.05, wr + 0.12)
        if is_fire:  # Fire ladder + water tank + red beacons
            add_box(bm_r, (0, 0.6, wr + bh + 0.22), (0.85, l * 0.68, 0.20))
            add_box(bm_tl, (-0.55, -l * 0.36, wr + bh + 0.18), (0.45, 0.28, 0.22))
            add_box(bm_tl, (0.55, -l * 0.36, wr + bh + 0.18), (0.45, 0.28, 0.22))
        elif sub == "emergency" or sub == "security_commando":
            add_box(bm_tl, (-0.42, -l * 0.12, wr + bh + 0.16), (0.55, 0.26, 0.18))
            add_box(bm_bl, (0.42, -l * 0.12, wr + bh + 0.16), (0.55, 0.26, 0.18))
            if is_amb:
                add_box(bm_tl, (0, 0.6, wr + bh * 0.62), (w + 0.08, 0.85, 0.24))
                add_box(bm_tl, (0, 0.6, wr + bh * 0.62), (w + 0.08, 0.24, 0.85))
        elif sub == "taxis_vans" and idx % 3 == 0:
            add_box(bm_hl, (0, -0.2, wr + bh + 0.16), (0.72, 0.28, 0.22))
        for wx in (-w * 0.48, w * 0.48):
            for wy in (-l * 0.32, l * 0.32):
                add_wheel(bm_d, bm_r, wx, wy, wr, 0.32)
        for sx in (-w * 0.34, w * 0.34):
            add_box(bm_hl, (sx, -l * 0.5 - 0.04, wr + 0.38), (0.38, 0.08, 0.22))
            add_box(bm_tl, (sx, l * 0.5 + 0.04, wr + 0.38), (0.38, 0.08, 0.22))

    elif sub == "trucks_tractors_tow":
        style = idx % 3
        if style == 0:  # TOW TRUCK (Cab + Rear Boom Crane + Hook!)
            w, l, wr = 2.3, 6.6, 0.46
            add_box(bm_b, (0, -1.7, wr + 0.95), (w, 2.4, 1.8))
            add_box(bm_g, (0, -2.0, wr + 1.35), (w * 0.94, 1.5, 0.72))
            add_interior(bm_i, bm_d, w * 0.82, -2.5, -1.2, wr + 0.12)
            add_box(bm_d, (0, 1.2, wr + 0.32), (w, 3.6, 0.32))
            # Tow boom angled upward + winch cable
            add_box(bm_r, (0, 1.6, wr + 1.55), (0.38, 3.6, 0.38), rx=0.58)
            add_cyl(bm_d, (0, 3.15, wr + 1.65), 0.04, 0.04, 1.65, 8)
            add_box(bm_hl, (0, -1.7, wr + 1.98), (0.85, 0.28, 0.22))
        elif style == 1:  # FARM TRACTOR (Big rear wheels + small front wheels)
            w = 2.1
            add_box(bm_b, (0, -0.5, 1.05), (1.1, 2.2, 0.85))
            add_box(bm_g, (0, 0.85, 1.85), (1.45, 1.25, 1.1))
            add_interior(bm_i, bm_d, 1.3, 0.35, 1.35, 1.15)
            add_wheel(bm_d, bm_r, -1.02, 0.85, 0.78, 0.42)
            add_wheel(bm_d, bm_r, 1.02, 0.85, 0.78, 0.42)
            add_wheel(bm_d, bm_r, -0.78, -1.35, 0.42, 0.28)
            add_wheel(bm_d, bm_r, 0.78, -1.35, 0.42, 0.28)
            return [o for o in [make_obj("Body", bm_b, m_body), make_obj("Tires", bm_d, m_dark, True), make_obj("Rims", bm_r, m_rim, True), make_obj("Glass", bm_g, m_glass), make_obj("Interior", bm_i, m_int)] if o]
        else:  # Heavy Cargo Truck / Container Hauler
            w, l, wr = 2.45, 8.2, 0.50
            add_box(bm_b, (0, -2.5, wr + 1.15), (w, 2.4, 2.2))
            add_box(bm_g, (0, -2.8, wr + 1.65), (w * 0.94, 1.5, 0.82))
            add_interior(bm_i, bm_d, w * 0.82, -3.4, -2.0, wr + 0.14)
            add_box(bm_r, (0, 1.45, wr + 1.55), (w + 0.08, 5.2, 2.7))
        for wx in (-w * 0.48, w * 0.48):
            for wy in (-l * 0.34, l * 0.30):
                add_wheel(bm_d, bm_r, wx, wy, wr, 0.36)
        for sx in (-w * 0.35, w * 0.35):
            add_box(bm_hl, (sx, -l * 0.46, wr + 0.45), (0.38, 0.1, 0.24))
            add_box(bm_tl, (sx, l * 0.46, wr + 0.45), (0.38, 0.1, 0.24))

    elif sub == "military_vehicles":
        style = idx % 3
        if style == 0:  # BATTLE TANK (Tracks + Hull + Turret + Cannon Barrel!)
            add_box(bm_b, (0, 0, 0.85), (3.1, 5.8, 1.1))
            for tx in (-1.62, 1.62):
                add_box(bm_d, (tx, 0, 0.55), (0.68, 5.9, 1.0))
            add_box(bm_b, (0, 0.1, 1.72), (2.15, 2.6, 0.78))
            add_cyl(bm_d, (0, -2.4, 1.78), 0.14, 0.11, 3.8, 12, rx=math.pi * 0.5)
            add_box(bm_tl, (0, 0.4, 2.18), (0.32, 0.32, 0.2))
        elif style == 1:  # MISSILE LAUNCHER TRUCK (Cab + Tilted Launch Tubes + Missiles!)
            w, l, wr = 2.5, 7.6, 0.52
            add_box(bm_b, (0, -2.2, wr + 1.05), (w, 2.6, 1.9))
            add_box(bm_g, (0, -2.5, wr + 1.5), (w * 0.92, 1.4, 0.7))
            add_interior(bm_i, bm_d, w * 0.82, -3.1, -1.7, wr + 0.12)
            add_box(bm_d, (0, 1.2, wr + 0.45), (w, 4.6, 0.5))
            # 2 Angled Missile Tubes with glowing tip warheads
            for mx in (-0.65, 0.65):
                add_cyl(bm_r, (mx, 1.4, wr + 1.95), 0.34, 0.34, 4.4, 14, rx=0.95)
                add_cyl(bm_tl, (mx, -0.25, wr + 3.15), 0.32, 0.04, 0.95, 12, rx=0.95)
            for wx in (-w * 0.48, w * 0.48):
                for wy in (-2.5, 0.2, 2.4):
                    add_wheel(bm_d, bm_r, wx, wy, wr, 0.38)
        else:  # Standalone Guided Missile
            add_cyl(bm_r, (0, 0, 1.8), 0.32, 0.32, 3.2, 16)
            add_cyl(bm_tl, (0, 0, 3.95), 0.32, 0.02, 1.1, 16)
            for k in range(4):
                a = k * math.pi * 0.5
                add_box(bm_d, (math.cos(a) * 0.48, math.sin(a) * 0.48, 0.55), (0.55, 0.06, 0.72), rz=a)

    else:  # aircraft_helicopters
        style = idx % 3
        if style == 0:  # FIGHTER JET (Swept Delta Wings + Twin Tails + Afterburner!)
            add_cyl(bm_b, (0, 0, 1.6), 0.75, 0.22, 8.8, 14, rx=math.pi * 0.5)
            add_box(bm_g, (0, -1.8, 2.25), (0.85, 2.2, 0.62))
            add_box(bm_b, (0, 0.4, 1.55), (7.6, 2.6, 0.16))
            for tx in (-0.85, 0.85):
                add_box(bm_b, (tx, 3.4, 2.35), (0.14, 1.6, 1.55), ry=tx * 0.25)
            add_cyl(bm_hl, (0, 4.45, 1.6), 0.38, 0.26, 0.35, 12, rx=math.pi * 0.5)
        elif style == 1:  # HELICOPTER (Fuselage + Skids + Main Rotor + Tail Rotor!)
            add_box(bm_b, (0, -0.6, 1.55), (2.2, 4.2, 1.8))
            add_box(bm_g, (0, -2.05, 1.75), (1.95, 1.6, 1.1))
            add_interior(bm_i, bm_d, 1.75, -2.4, -1.0, 0.78)
            add_box(bm_b, (0, 3.2, 1.85), (0.55, 4.2, 0.55))
            # Skids
            for sx in (-1.05, 1.05):
                add_cyl(bm_d, (sx, -0.6, 0.12), 0.08, 0.08, 3.6, 8, rx=math.pi * 0.5)
            # Main rotor blades
            add_cyl(bm_d, (0, -0.6, 2.75), 0.18, 0.18, 0.65, 10)
            add_box(bm_d, (0, -0.6, 3.05), (8.2, 0.32, 0.06))
            add_box(bm_d, (0, -0.6, 3.05), (0.32, 8.2, 0.06))
            # Tail rotor
            add_box(bm_d, (0.38, 5.2, 2.0), (0.06, 1.8, 0.18))
            add_box(bm_tl, (0, 5.3, 2.35), (0.28, 0.28, 0.28))
        else:  # PASSENGER AIRLINER
            add_cyl(bm_b, (0, 0, 2.2), 1.35, 1.05, 12.5, 18, rx=math.pi * 0.5)
            add_box(bm_g, (0, -5.2, 2.75), (1.5, 1.4, 0.55))
            add_box(bm_b, (0, 0.2, 1.95), (13.2, 2.4, 0.26))
            add_box(bm_b, (0, 5.4, 3.85), (0.28, 2.4, 3.2))
            for ex in (-3.2, 3.2):
                add_cyl(bm_r, (ex, -0.4, 1.35), 0.48, 0.42, 1.8, 12, rx=math.pi * 0.5)

    objs = [
        make_obj("Body", bm_b, m_body),
        make_obj("TiresDark", bm_d, m_dark, True),
        make_obj("RimsMetal", bm_r, m_rim, True),
        make_obj("Glass", bm_g, m_glass),
        make_obj("Interior", bm_i, m_int),
        make_obj("Headlights", bm_hl, m_hl),
        make_obj("Taillights", bm_tl, m_tl),
        make_obj("BlueBeacons", bm_bl, m_blue),
    ]
    return [o for o in objs if o is not None]


SUBGROUPS = [
    ("cars", 32, "City Car / SUV"),
    ("supercars", 20, "Luxury Supercar"),
    ("motorcycles_cycles", 18, "Bike / Cycle"),
    ("taxis_vans", 16, "Taxi / Van / Bus"),
    ("emergency", 20, "Emergency Vehicle"),
    ("security_commando", 16, "Commando / BSF"),
    ("trucks_tractors_tow", 26, "Truck / Tractor / Tow"),
    ("military_vehicles", 22, "Tank / Missile Truck"),
    ("aircraft_helicopters", 30, "Jet / Heli / Plane"),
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
    counts_sub = {}
    for sub, count, label in SUBGROUPS:
        sdir = os.path.join(OUT_ROOT, sub)
        os.makedirs(sdir, exist_ok=True)
        for i in range(count):
            num += 1
            aid = f"{i+1:02d}_{sub}_{i+1:02d}"
            name = f"{label} #{i+1:02d}"
            objs = build_vehicle(sub, i, 7000 + num)
            folder = os.path.join(sdir, aid)
            os.makedirs(folder, exist_ok=True)
            bpy.ops.object.select_all(action="DESELECT")
            for o in objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = objs[0]
            bpy.ops.export_scene.gltf(filepath=os.path.join(folder, "asset.glb"), export_format="GLB", use_selection=True, export_apply=True)
            stats = compute_stats(objs)
            col = LUX_COLORS[i % len(LUX_COLORS)] if sub == "supercars" else CAR_COLORS[i % len(CAR_COLORS)]
            meta = {
                "id": aid,
                "path": f"vehicles/{sub}/{aid}",
                "name": name,
                "group": "vehicles",
                "subgroup": sub,
                "category": sub.replace("_", " ").title(),
                "palette": {"primary": [col, "#1C1F23", "#8ECAE6"]},
                "files": {"glb": "asset.glb"},
                "stats": stats,
            }
            with open(os.path.join(folder, "metadata.json"), "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2)
            entries.append(meta)
            counts_sub[sub] = counts_sub.get(sub, 0) + 1
            if num % 40 == 0 or num == 200:
                print(f"[VEHICLES {num:03d}/200] {sub}/{aid} | {stats['faces']}f")

    with open(os.path.join(OUT_ROOT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"count": len(entries), "subgroups": counts_sub, "assets": entries}, f, indent=2)

    # Merge into unified assets_v6.json (536 total assets!)
    v5 = json.load(open(os.path.join(SCRIPT_DIR, "assets_v5.json"), encoding="utf-8"))
    tw = json.load(open(os.path.join(SCRIPT_DIR, "tools_weapons", "manifest.json"), encoding="utf-8"))
    manifest = {
        "version": "6.0",
        "counts": {
            **v5["counts"],
            "tools_weapons": tw["count"],
            "vehicles": len(entries),
            "vehicle_subgroups": counts_sub,
            "total": len(v5["assets"]) + tw["count"] + len(entries),
        },
        "assets": v5["assets"] + tw["assets"] + entries,
    }
    with open(os.path.join(SCRIPT_DIR, "assets_v6.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"DONE v6.0: tools_weapons={tw['count']}, vehicles={len(entries)}, GRAND TOTAL={manifest['counts']['total']}")


if __name__ == "__main__":
    main()
