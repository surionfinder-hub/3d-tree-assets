"""
Procedural Sculpted 3D Vehicles Pack Generator (v6.1) — Blender 4.0+
Major automotive quality overhaul — ZERO plain boxes!
Every car, SUV, hatchback, pickup, supercar, taxi, emergency & commando vehicle uses:
  - Extruded side-profile curved body silhouette (sloped hood, angled windshield, curved roof,
    tapered trunk/hatchback/open bed) with real BEVEL modifier for sleek highlights!
  - Distinct shapes & sizes (sedans, tall long SUVs w/ roof rails, compact hatchbacks,
    pickups w/ open bed, wide low-slung luxury supercars w/ aero wing & diffuser)
  - Real doors & door seam lines + chrome door handles + side wing mirrors
  - Front grille + front/rear bumpers + license plates + sculpted DRL headlights & taillight bars
  - Detailed multi-spoke wheels with rubber tires & chrome rims + visible interior seats/dashboard/wheel

Total: 200 sculpted GLB vehicles across 9 subfolders + updated assets_v6.json (536 total).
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


def make_mat(name, color, roughness=0.35, metallic=0.45, emission=None, em_str=0.0, alpha=1.0, specular=0.65):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgba = hex_to_rgba(color, alpha)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if alpha < 1.0 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_to_rgba(emission)
        bsdf.inputs["Emission Strength"].default_value = em_str
    mat.diffuse_color = rgba
    return mat


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_obj(name, bm, mat, smooth=True, bevel=0.0, bevel_segs=2):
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
    if bevel > 0.0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = bevel_segs
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(28)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def add_box(bm, c, s, rx=0.0, ry=0.0, rz=0.0):
    m = Matrix.Translation(Vector(c)) @ Euler((rx, ry, rz)).to_matrix().to_4x4() @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def add_cyl(bm, c, r1, r2, h, seg=16, rx=0.0, ry=0.0, rz=0.0):
    m = Matrix.Translation(Vector(c)) @ Euler((rx, ry, rz)).to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h, matrix=m)


def extrude_profile_x(bm, profile_yz, width):
    """Extrudes a 2D (y, z) side profile along X from -width/2 to +width/2."""
    hw = width * 0.5
    v_l = [bm.verts.new(Vector((-hw, y, z))) for y, z in profile_yz]
    v_r = [bm.verts.new(Vector((hw, y, z))) for y, z in profile_yz]
    n = len(profile_yz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_l[i], v_l[j], v_r[j], v_r[i]))
    bm.faces.new(list(reversed(v_l)))
    bm.faces.new(v_r)


def add_alloy_wheel(bm_tire, bm_rim, x, y, r, w):
    add_cyl(bm_tire, (x, y, r), r, r, w, 18, ry=math.pi * 0.5)
    sx = 1.0 if x > 0 else -1.0
    # Chrome rim barrel + hub + 5 sporty spokes!
    add_cyl(bm_rim, (x + sx * 0.025, y, r), r * 0.64, r * 0.64, w * 0.88, 16, ry=math.pi * 0.5)
    add_cyl(bm_rim, (x + sx * (w * 0.44), y, r), r * 0.22, r * 0.22, 0.05, 10, ry=math.pi * 0.5)
    for k in range(5):
        ang = 2 * math.pi * k / 5
        add_box(bm_rim,
                (x + sx * (w * 0.42), y + math.cos(ang) * r * 0.36, r + math.sin(ang) * r * 0.36),
                (0.04, r * 0.48, 0.055), rx=-ang)


def add_side_mirrors_and_doors(bm_body, bm_trim, bm_glass, w, y_front_door, y_rear_door, z_belt, z_roof, two_door=False):
    """Adds real door seam lines, chrome door handles, side wing mirrors & pillar frames."""
    hw = w * 0.5
    for sx in (-1.0, 1.0):
        # Recessed dark vertical door seams
        for sy in (y_front_door, (y_front_door + y_rear_door) * 0.5, y_rear_door):
            if two_door and abs(sy - (y_front_door + y_rear_door) * 0.5) < 0.05:
                continue
            add_box(bm_trim, (sx * (hw + 0.008), sy, z_belt - 0.24), (0.016, 0.022, 0.50))
        # Chrome door handles!
        handle_ys = [(y_front_door + y_rear_door) * 0.52] if two_door else [y_front_door + 0.62, y_rear_door - 0.28]
        for hy in handle_ys:
            add_box(bm_trim, (sx * (hw + 0.026), hy, z_belt - 0.08), (0.036, 0.17, 0.036))
        # Side wing mirrors on stalks!
        add_box(bm_body, (sx * (hw + 0.11), y_front_door + 0.06, z_belt + 0.07), (0.16, 0.12, 0.09))
        add_box(bm_trim, (sx * (hw + 0.04), y_front_door + 0.06, z_belt + 0.03), (0.09, 0.06, 0.04))
        add_box(bm_glass, (sx * (hw + 0.12), y_front_door + 0.125, z_belt + 0.07), (0.12, 0.015, 0.068))


def add_sculpted_front_rear(bm_trim, bm_hl, bm_tl, w, y_f, y_b, z_mid, wr, is_super=False):
    """Adds sculpted bumpers, slatted front grille, dark headlight housings, LED DRLs & taillights."""
    # Front & rear bumpers
    add_box(bm_trim, (0, y_f - 0.04, wr + 0.08), (w + 0.06, 0.16, 0.22))
    add_box(bm_trim, (0, y_b + 0.04, wr + 0.10), (w + 0.06, 0.16, 0.24))
    # Front grille + horizontal slats (proud of front bumper/nose!)
    gw = w * (0.56 if is_super else 0.46)
    gh = 0.18 if is_super else 0.24
    add_box(bm_trim, (0, y_f - 0.048, z_mid - 0.06), (gw, 0.08, gh))
    for k in range(3):
        gz = z_mid - 0.06 + (k - 1) * (gh * 0.28)
        add_box(bm_trim, (0, y_f - 0.085, gz), (gw * 0.94, 0.025, 0.024))
    # Recessed dark headlight bezels + crisp glowing LED bulbs + taillight blades
    hw_l = 0.42 if is_super else 0.36
    hh_l = 0.10 if is_super else 0.14
    for sx in (-1.0, 1.0):
        # Dark outer bezel housing
        add_box(bm_trim, (sx * (w * 0.34), y_f - 0.028, z_mid + 0.04), (hw_l + 0.07, 0.07, hh_l + 0.05))
        # Glowing LED inner lamp
        add_box(bm_hl, (sx * (w * 0.34), y_f - 0.052, z_mid + 0.04), (hw_l, 0.04, hh_l * 0.78))
        # Rear taillight housing + LED bar
        add_box(bm_trim, (sx * (w * 0.34), y_b + 0.028, z_mid + 0.07), (hw_l * 1.12 + 0.06, 0.07, hh_l * 0.95 + 0.04))
        add_box(bm_tl, (sx * (w * 0.34), y_b + 0.052, z_mid + 0.07), (hw_l * 1.08, 0.04, hh_l * 0.78))
    if is_super:
        add_box(bm_tl, (0, y_b + 0.054, z_mid + 0.07), (w * 0.72, 0.04, 0.04))


def add_matched_glass(bm_g, y_front_bot, y_front_top, y_back_top, y_back_bot, z_bot, z_top, width):
    """Extrudes a trapezoidal glass greenhouse slightly proud of front/rear/side pillars so windshield & rear glass NEVER hide inside the body!"""
    prof = [(y_front_bot - 0.045, z_bot), (y_front_top - 0.045, z_top),
            (y_back_top + 0.045, z_top), (y_back_bot + 0.045, z_bot)]
    extrude_profile_x(bm_g, prof, width + 0.020)


def add_interior(bm_int, bm_dark, w, y_front, y_back, z_floor):
    for sx in (-w * 0.23, w * 0.23):
        add_box(bm_int, (sx, y_front + 0.50, z_floor + 0.22), (0.44, 0.46, 0.12))
        add_box(bm_int, (sx, y_front + 0.68, z_floor + 0.54), (0.44, 0.11, 0.54), rx=0.14)
        add_box(bm_int, (sx, y_front + 0.74, z_floor + 0.86), (0.20, 0.10, 0.16))  # headrest
    if y_back - y_front > 1.4:
        add_box(bm_int, (0, y_back - 0.35, z_floor + 0.22), (w * 0.74, 0.42, 0.12))
        add_box(bm_int, (0, y_back - 0.18, z_floor + 0.52), (w * 0.74, 0.11, 0.50), rx=0.12)
    add_box(bm_dark, (0, y_front + 0.16, z_floor + 0.48), (w * 0.82, 0.30, 0.26))
    add_cyl(bm_dark, (-w * 0.23, y_front + 0.32, z_floor + 0.58), 0.15, 0.15, 0.035, 12, rx=1.15)


CAR_COLORS = [
    "#C81E2B", "#1E3A5F", "#1B7F79", "#E07A2B", "#D9A441",
    "#3B607E", "#F1F3F5", "#1F2428", "#5E4B6B", "#2D6A4F",
    "#D9480F", "#0077B6", "#7F1D1D", "#4A5240", "#9EA4AA",
]
LUX_COLORS = ["#FFD000", "#121316", "#D90429", "#0066FF", "#E5E7EB", "#FF4500", "#6D28D9", "#00B894"]


def build_sculpted_passenger(sub, idx, rng, force_type=None):
    """Builds distinctly shaped Sedan, SUV, Hatchback, Pickup, Luxury Supercar, City Taxi, or Police Car."""
    if force_type:
        archetype = force_type
    elif sub == "supercars":
        archetype = "supercar"
    elif sub == "security_commando":
        archetype = "suv"
    else:
        archetype = ("sedan", "suv", "hatchback", "pickup")[idx % 4]

    if sub == "taxis_vans" and force_type == "taxi":
        c_body = "#FFC107"
    elif sub == "emergency" and force_type == "police":
        c_body = "#1C2530"
    elif archetype == "supercar":
        c_body = LUX_COLORS[idx % len(LUX_COLORS)]
    elif sub == "security_commando":
        c_body = "#23282D" if idx % 2 == 0 else "#4A5240"
    else:
        c_body = CAR_COLORS[idx % len(CAR_COLORS)]

    m_body = make_mat("Body", c_body, roughness=0.16 if archetype == "supercar" else 0.28,
                      metallic=0.78 if archetype == "supercar" else 0.52, specular=0.85)
    m_dark = make_mat("TireTrim", "#1A1D21", roughness=0.78, metallic=0.18)
    m_rim = make_mat("ChromeAlloy", "#DCE2E8", roughness=0.18, metallic=0.92)
    m_glass = make_mat("TintedGlass", "#7CC6E8", roughness=0.04, metallic=0.25, alpha=0.52, specular=0.95)
    m_int = make_mat("Interior", "#7A4B2A" if idx % 2 == 0 else "#343940", roughness=0.72, metallic=0.0)
    m_hl = make_mat("Headlight", "#FFFBE6", roughness=0.08, emission="#FFF5C2", em_str=3.8)
    m_tl = make_mat("Taillight", "#FF2A2A", roughness=0.08, emission="#FF1744", em_str=3.4)
    m_bl = make_mat("BlueLight", "#00A2FF", roughness=0.08, emission="#0091EA", em_str=4.2)

    bm_b, bm_d, bm_r, bm_g, bm_i, bm_hl, bm_tl, bm_bl = [bmesh.new() for _ in range(8)]

    if archetype == "supercar":
        w, wr = 2.08, 0.36
        prof = [(-2.40, 0.26), (-2.22, 0.62), (-1.45, 0.78), (-0.75, 1.18),
                (0.52, 1.20), (1.38, 0.90), (2.28, 0.84), (2.38, 0.34), (1.70, 0.26)]
        extrude_profile_x(bm_b, prof, w)
        add_matched_glass(bm_g, -1.36, -0.74, 0.48, 1.18, 0.81, 1.16, w + 0.016)
        add_interior(bm_i, bm_d, w * 0.82, -0.85, 0.45, 0.38)
        add_box(bm_d, (0, 2.20, 1.18), (w * 0.98, 0.34, 0.06))
        for sx in (-0.52, 0.52):
            add_box(bm_d, (sx, 2.15, 0.98), (0.07, 0.20, 0.36))
            add_box(bm_d, (sx * 1.92, 0.45, 0.56), (0.14, 0.85, 0.26))
        add_side_mirrors_and_doors(bm_b, bm_r, bm_g, w, -0.82, 0.52, 0.80, 1.18, two_door=True)
        add_sculpted_front_rear(bm_d, bm_hl, bm_tl, w, -2.40, 2.38, 0.58, wr, is_super=True)
        wy_f, wy_b = -1.52, 1.48

    elif archetype == "suv":
        w, wr = 2.12, 0.44
        prof = [(-2.45, 0.38), (-2.38, 0.98), (-1.22, 1.08), (-0.72, 1.78),
                (1.98, 1.80), (2.36, 1.62), (2.42, 0.48), (1.78, 0.38)]
        extrude_profile_x(bm_b, prof, w)
        add_matched_glass(bm_g, -1.16, -0.70, 1.92, 2.26, 1.12, 1.72, w + 0.016)
        add_interior(bm_i, bm_d, w * 0.86, -0.85, 1.72, 0.52)
        for sx in (-w * 0.38, w * 0.38):
            add_box(bm_r, (sx, 0.62, 1.88), (0.08, 2.45, 0.08))
        add_cyl(bm_d, (0, 2.50, 1.02), 0.40, 0.40, 0.22, 16, rx=math.pi * 0.5)
        add_cyl(bm_r, (0, 2.61, 1.02), 0.22, 0.22, 0.05, 12, rx=math.pi * 0.5)
        if sub == "security_commando":
            add_box(bm_d, (0, -2.56, 0.72), (w * 0.82, 0.14, 0.52))
            add_box(bm_tl, (-0.42, -0.35, 1.89), (0.55, 0.24, 0.14))
            add_box(bm_bl, (0.42, -0.35, 1.89), (0.55, 0.24, 0.14))
        add_side_mirrors_and_doors(bm_b, bm_r, bm_g, w, -0.82, 1.25, 1.10, 1.78)
        add_sculpted_front_rear(bm_d, bm_hl, bm_tl, w, -2.45, 2.42, 0.86, wr)
        wy_f, wy_b = -1.58, 1.56

    elif archetype == "hatchback":
        w, wr = 1.84, 0.34
        prof = [(-2.05, 0.28), (-1.98, 0.76), (-1.05, 0.88), (-0.52, 1.48),
                (1.28, 1.48), (1.88, 0.94), (1.96, 0.34)]
        extrude_profile_x(bm_b, prof, w)
        add_matched_glass(bm_g, -0.98, -0.50, 1.24, 1.76, 0.92, 1.42, w + 0.016)
        add_interior(bm_i, bm_d, w * 0.84, -0.62, 1.20, 0.40)
        add_box(bm_b, (0, 1.38, 1.50), (w * 0.82, 0.24, 0.06))
        add_side_mirrors_and_doors(bm_b, bm_r, bm_g, w, -0.62, 1.02, 0.90, 1.48)
        add_sculpted_front_rear(bm_d, bm_hl, bm_tl, w, -2.05, 1.96, 0.68, wr)
        wy_f, wy_b = -1.32, 1.28

    elif archetype == "pickup":
        w, wr = 2.06, 0.42
        prof = [(-2.55, 0.38), (-2.46, 0.98), (-1.22, 1.08), (-0.75, 1.76),
                (0.55, 1.76), (0.62, 1.04), (2.48, 1.04), (2.52, 0.44)]
        extrude_profile_x(bm_b, prof, w)
        add_matched_glass(bm_g, -1.16, -0.73, 0.48, 0.56, 1.12, 1.70, w + 0.016)
        add_interior(bm_i, bm_d, w * 0.84, -0.78, 0.45, 0.52)
        add_box(bm_d, (0, 1.55, 0.98), (w * 0.84, 1.65, 0.22))
        add_side_mirrors_and_doors(bm_b, bm_r, bm_g, w, -0.78, 0.48, 1.08, 1.76, two_door=True)
        add_sculpted_front_rear(bm_d, bm_hl, bm_tl, w, -2.55, 2.52, 0.84, wr)
        wy_f, wy_b = -1.66, 1.62

    else:  # sculpted sedan (also used for City Taxi & Police Car!)
        w, wr = 1.92, 0.36
        prof = [(-2.32, 0.28), (-2.24, 0.78), (-1.18, 0.90), (-0.56, 1.48),
                (0.88, 1.48), (1.46, 0.98), (2.22, 0.92), (2.28, 0.34)]
        extrude_profile_x(bm_b, prof, w)
        add_matched_glass(bm_g, -1.12, -0.54, 0.84, 1.38, 0.94, 1.43, w + 0.016)
        add_interior(bm_i, bm_d, w * 0.84, -0.68, 1.12, 0.40)
        add_side_mirrors_and_doors(bm_b, bm_r, bm_g, w, -0.68, 1.04, 0.92, 1.48)
        add_sculpted_front_rear(bm_d, bm_hl, bm_tl, w, -2.32, 2.28, 0.68, wr)
        if archetype == "taxi":
            # Glowing TAXI roof sign + dark side belt trim
            add_box(bm_d, (0, 0.16, 1.54), (0.68, 0.28, 0.08))
            add_box(bm_hl, (0, 0.16, 1.64), (0.58, 0.22, 0.16))
            for sx in (-1.0, 1.0):
                add_box(bm_d, (sx * (w * 0.5 + 0.006), 0.1, 0.74), (0.014, 3.6, 0.08))
        elif archetype == "police":
            # Police white doors + bull bar + red/blue roof lightbar
            add_box(bm_r, (0, 0.18, 1.24), (w + 0.008, 1.55, 0.58))
            add_box(bm_d, (0, -2.42, 0.62), (w * 0.68, 0.12, 0.46))
            add_box(bm_tl, (-0.36, 0.15, 1.59), (0.48, 0.24, 0.14))
            add_box(bm_bl, (0.36, 0.15, 1.59), (0.48, 0.24, 0.14))
        wy_f, wy_b = -1.48, 1.42

    for wx in (-w * 0.49, w * 0.49):
        add_alloy_wheel(bm_d, bm_r, wx, wy_f, wr, 0.26)
        add_alloy_wheel(bm_d, bm_r, wx, wy_b, wr, 0.26)

    objs = [
        make_obj("Body", bm_b, m_body, smooth=True, bevel=0.055, bevel_segs=2),
        make_obj("TiresTrim", bm_d, m_dark, smooth=True),
        make_obj("ChromeRims", bm_r, m_rim, smooth=True),
        make_obj("Glass", bm_g, m_glass, smooth=True),
        make_obj("Interior", bm_i, m_int, smooth=False),
        make_obj("Headlights", bm_hl, m_hl, smooth=False),
        make_obj("Taillights", bm_tl, m_tl, smooth=False),
        make_obj("BlueLights", bm_bl, m_bl, smooth=False),
    ]
    return [o for o in objs if o], c_body


def build_other_vehicle(sub, idx, rng):
    """Builds detailed Bikes, Taxis/Buses, Emergency, Trucks/Tractors/Tow, Military & Aircraft."""
    c_body = ("#FFC107" if idx % 3 == 0 else ("#F8F9FA" if idx % 3 == 1 else "#E65100")) if sub == "taxis_vans" else (
        ("#F8F9FA" if idx % 3 == 0 else ("#D62828" if idx % 3 == 1 else "#1D3557")) if sub == "emergency" else (
            ("#4F5B42" if idx % 2 == 0 else "#8B8064") if sub == "military_vehicles" else (
                ("#ECEFF1" if idx % 3 == 0 else "#455A64") if sub == "aircraft_helicopters" else CAR_COLORS[idx % len(CAR_COLORS)]
            )
        )
    )
    m_body = make_mat("Body", c_body, roughness=0.34, metallic=0.45)
    m_dark = make_mat("TireTrim", "#1A1D21", roughness=0.78, metallic=0.18)
    m_rim = make_mat("ChromeAlloy", "#DCE2E8", roughness=0.20, metallic=0.90)
    m_glass = make_mat("TintedGlass", "#7CC6E8", roughness=0.05, metallic=0.2, alpha=0.55)
    m_int = make_mat("Interior", "#5D4037", roughness=0.75, metallic=0.0)
    m_hl = make_mat("Headlight", "#FFFBE6", roughness=0.08, emission="#FFF5C2", em_str=3.6)
    m_tl = make_mat("Taillight", "#FF2A2A", roughness=0.08, emission="#FF1744", em_str=3.4)
    m_bl = make_mat("BlueLight", "#00A2FF", roughness=0.08, emission="#0091EA", em_str=4.2)

    bm_b, bm_d, bm_r, bm_g, bm_i, bm_hl, bm_tl, bm_bl = [bmesh.new() for _ in range(8)]

    if sub == "motorcycles_cycles":
        is_bike = idx % 3 == 2
        wr, ww = (0.35, 0.06) if is_bike else (0.33, 0.16)
        for wy in (-0.66, 0.66):
            add_alloy_wheel(bm_d, bm_r, 0, wy, wr, ww)
        add_box(bm_b, (0, 0, wr + 0.25), (0.12 if is_bike else 0.34, 0.98, 0.14 if is_bike else 0.36))
        add_box(bm_i, (0, 0.18, wr + 0.48), (0.20, 0.44, 0.12))
        add_cyl(bm_r, (0, -0.45, wr + 0.58), 0.024, 0.024, 0.68, 10, ry=math.pi * 0.5)
        add_box(bm_d, (0, -0.50, wr + 0.34), (0.06, 0.08, 0.58), rx=-0.35)
        add_box(bm_hl, (0, -0.58, wr + 0.46), (0.16, 0.08, 0.14))
        add_box(bm_tl, (0, 0.70, wr + 0.38), (0.14, 0.06, 0.10))
    elif sub in ("taxis_vans", "emergency"):
        is_bus = sub == "taxis_vans" and idx % 3 == 2
        is_fire = sub == "emergency" and idx % 3 == 1
        is_amb = sub == "emergency" and idx % 3 == 0
        w = 2.48 if (is_bus or is_fire) else 2.02
        l = 7.8 if is_bus else (6.6 if is_fire else (5.4 if is_amb else 4.7))
        bh = 2.15 if (is_bus or is_amb) else (1.78 if is_fire else 1.25)
        wr = 0.48 if (is_bus or is_fire) else 0.38
        prof = [(-l * 0.5, wr * 0.9), (-l * 0.48, wr + bh * 0.55), (-l * 0.36, wr + bh),
                (l * 0.46, wr + bh), (l * 0.5, wr + bh * 0.85), (l * 0.5, wr * 0.9)]
        extrude_profile_x(bm_b, prof, w)
        add_matched_glass(bm_g, -l * 0.44, -l * 0.34, l * 0.44, l * 0.48, wr + bh * 0.56, wr + bh * 0.90, w + 0.018)
        add_interior(bm_i, bm_d, w * 0.84, -l * 0.38, -l * 0.04, wr + 0.12)
        add_side_mirrors_and_doors(bm_b, bm_r, bm_g, w, -l * 0.30, l * 0.18, wr + bh * 0.58, wr + bh)
        add_sculpted_front_rear(bm_d, bm_hl, bm_tl, w, -l * 0.5, l * 0.5, wr + 0.52, wr)
        if is_fire:
            add_box(bm_r, (0, 0.65, wr + bh + 0.24), (0.86, l * 0.68, 0.22))
            add_box(bm_tl, (-0.55, -l * 0.36, wr + bh + 0.20), (0.45, 0.28, 0.22))
            add_box(bm_tl, (0.55, -l * 0.36, wr + bh + 0.20), (0.45, 0.28, 0.22))
        elif sub == "emergency":
            add_box(bm_tl, (-0.42, -l * 0.12, wr + bh + 0.16), (0.55, 0.26, 0.18))
            add_box(bm_bl, (0.42, -l * 0.12, wr + bh + 0.16), (0.55, 0.26, 0.18))
            if is_amb:
                add_box(bm_tl, (0, 0.55, wr + bh * 0.52), (w + 0.08, 0.85, 0.24))
                add_box(bm_tl, (0, 0.55, wr + bh * 0.52), (w + 0.08, 0.24, 0.85))
        elif sub == "taxis_vans" and idx % 3 == 0:
            add_box(bm_hl, (0, -0.2, wr + bh + 0.16), (0.72, 0.28, 0.22))
        for wx in (-w * 0.49, w * 0.49):
            add_alloy_wheel(bm_d, bm_r, wx, -l * 0.32, wr, 0.32)
            add_alloy_wheel(bm_d, bm_r, wx, l * 0.32, wr, 0.32)
    elif sub == "trucks_tractors_tow":
        style = idx % 3
        if style == 0:  # Tow Truck w/ boom + hook
            w, l, wr = 2.34, 6.8, 0.46
            add_box(bm_b, (0, -1.75, wr + 0.98), (w, 2.5, 1.85))
            add_box(bm_g, (0, -2.05, wr + 1.38), (w * 0.94, 1.55, 0.72))
            add_interior(bm_i, bm_d, w * 0.82, -2.55, -1.25, wr + 0.12)
            add_box(bm_d, (0, 1.25, wr + 0.32), (w, 3.7, 0.34))
            add_box(bm_r, (0, 1.65, wr + 1.58), (0.38, 3.6, 0.38), rx=0.58)
            add_cyl(bm_d, (0, 3.2, wr + 1.68), 0.04, 0.04, 1.65, 8)
            add_box(bm_hl, (0, -1.75, wr + 2.02), (0.85, 0.28, 0.22))
            for wx in (-w * 0.49, w * 0.49):
                add_alloy_wheel(bm_d, bm_r, wx, -2.15, wr, 0.34)
                add_alloy_wheel(bm_d, bm_r, wx, 2.15, wr, 0.34)
        elif style == 1:  # Farm Tractor
            add_box(bm_b, (0, -0.5, 1.05), (1.15, 2.25, 0.88))
            add_box(bm_g, (0, 0.85, 1.88), (1.48, 1.28, 1.12))
            add_interior(bm_i, bm_d, 1.32, 0.35, 1.35, 1.15)
            add_alloy_wheel(bm_d, bm_r, -1.04, 0.85, 0.80, 0.44)
            add_alloy_wheel(bm_d, bm_r, 1.04, 0.85, 0.80, 0.44)
            add_alloy_wheel(bm_d, bm_r, -0.78, -1.35, 0.42, 0.28)
            add_alloy_wheel(bm_d, bm_r, 0.78, -1.35, 0.42, 0.28)
        else:  # Cargo Truck
            w, l, wr = 2.48, 8.2, 0.50
            add_box(bm_b, (0, -2.5, wr + 1.18), (w, 2.45, 2.25))
            add_box(bm_g, (0, -2.8, wr + 1.68), (w * 0.94, 1.5, 0.82))
            add_interior(bm_i, bm_d, w * 0.82, -3.4, -2.0, wr + 0.14)
            add_box(bm_r, (0, 1.48, wr + 1.58), (w + 0.08, 5.2, 2.75))
            for wx in (-w * 0.49, w * 0.49):
                add_alloy_wheel(bm_d, bm_r, wx, -2.6, wr, 0.36)
                add_alloy_wheel(bm_d, bm_r, wx, 2.3, wr, 0.36)
    elif sub == "military_vehicles":
        style = idx % 3
        if style == 0:  # Battle Tank
            add_box(bm_b, (0, 0, 0.85), (3.1, 5.8, 1.1))
            for tx in (-1.62, 1.62):
                add_box(bm_d, (tx, 0, 0.55), (0.68, 5.9, 1.0))
            add_box(bm_b, (0, 0.1, 1.72), (2.15, 2.6, 0.78))
            add_cyl(bm_d, (0, -2.4, 1.78), 0.14, 0.11, 3.8, 12, rx=math.pi * 0.5)
            add_box(bm_tl, (0, 0.4, 2.18), (0.32, 0.32, 0.2))
        elif style == 1:  # Missile Launcher Truck
            w, wr = 2.5, 0.52
            add_box(bm_b, (0, -2.2, wr + 1.05), (w, 2.6, 1.9))
            add_box(bm_g, (0, -2.5, wr + 1.5), (w * 0.92, 1.4, 0.7))
            add_interior(bm_i, bm_d, w * 0.82, -3.1, -1.7, wr + 0.12)
            add_box(bm_d, (0, 1.2, wr + 0.45), (w, 4.6, 0.5))
            for mx in (-0.65, 0.65):
                add_cyl(bm_r, (mx, 1.4, wr + 1.95), 0.34, 0.34, 4.4, 14, rx=0.95)
                add_cyl(bm_tl, (mx, -0.25, wr + 3.15), 0.32, 0.04, 0.95, 12, rx=0.95)
            for wx in (-w * 0.49, w * 0.49):
                for wy in (-2.5, 0.2, 2.4):
                    add_alloy_wheel(bm_d, bm_r, wx, wy, wr, 0.38)
        else:  # Standalone Missile
            add_cyl(bm_r, (0, 0, 1.8), 0.32, 0.32, 3.2, 16)
            add_cyl(bm_tl, (0, 0, 3.95), 0.32, 0.02, 1.1, 16)
            for k in range(4):
                a = k * math.pi * 0.5
                add_box(bm_d, (math.cos(a) * 0.48, math.sin(a) * 0.48, 0.55), (0.55, 0.06, 0.72), rz=a)
    else:  # aircraft_helicopters
        style = idx % 3
        if style == 0:  # Fighter Jet
            add_cyl(bm_b, (0, 0, 1.6), 0.75, 0.22, 8.8, 16, rx=math.pi * 0.5)
            add_box(bm_g, (0, -1.8, 2.25), (0.85, 2.2, 0.62))
            add_box(bm_b, (0, 0.4, 1.55), (7.6, 2.6, 0.16))
            for tx in (-0.85, 0.85):
                add_box(bm_b, (tx, 3.4, 2.35), (0.14, 1.6, 1.55), ry=tx * 0.25)
            add_cyl(bm_hl, (0, 4.45, 1.6), 0.38, 0.26, 0.35, 12, rx=math.pi * 0.5)
        elif style == 1:  # Helicopter
            add_box(bm_b, (0, -0.6, 1.55), (2.2, 4.2, 1.8))
            add_box(bm_g, (0, -2.05, 1.75), (1.95, 1.6, 1.1))
            add_interior(bm_i, bm_d, 1.75, -2.4, -1.0, 0.78)
            add_box(bm_b, (0, 3.2, 1.85), (0.55, 4.2, 0.55))
            for sx in (-1.05, 1.05):
                add_cyl(bm_d, (sx, -0.6, 0.12), 0.08, 0.08, 3.6, 8, rx=math.pi * 0.5)
            add_cyl(bm_d, (0, -0.6, 2.75), 0.18, 0.18, 0.65, 10)
            add_box(bm_d, (0, -0.6, 3.05), (8.2, 0.32, 0.06))
            add_box(bm_d, (0, -0.6, 3.05), (0.32, 8.2, 0.06))
            add_box(bm_d, (0.38, 5.2, 2.0), (0.06, 1.8, 0.18))
            add_box(bm_tl, (0, 5.3, 2.35), (0.28, 0.28, 0.28))
        else:  # Airliner
            add_cyl(bm_b, (0, 0, 2.2), 1.35, 1.05, 12.5, 18, rx=math.pi * 0.5)
            add_box(bm_g, (0, -5.2, 2.75), (1.5, 1.4, 0.55))
            add_box(bm_b, (0, 0.2, 1.95), (13.2, 2.4, 0.26))
            add_box(bm_b, (0, 5.4, 3.85), (0.28, 2.4, 3.2))
            for ex in (-3.2, 3.2):
                add_cyl(bm_r, (ex, -0.4, 1.35), 0.48, 0.42, 1.8, 12, rx=math.pi * 0.5)

    objs = [
        make_obj("Body", bm_b, m_body, smooth=True, bevel=0.04 if sub != "motorcycles_cycles" else 0.0),
        make_obj("TiresTrim", bm_d, m_dark, smooth=True),
        make_obj("ChromeRims", bm_r, m_rim, smooth=True),
        make_obj("Glass", bm_g, m_glass, smooth=True),
        make_obj("Interior", bm_i, m_int, smooth=False),
        make_obj("Headlights", bm_hl, m_hl, smooth=False),
        make_obj("Taillights", bm_tl, m_tl, smooth=False),
        make_obj("BlueLights", bm_bl, m_bl, smooth=False),
    ]
    return [o for o in objs if o], c_body


SUBGROUPS = [
    ("cars", 32, ("Sedan", "SUV", "Hatchback", "Pickup")),
    ("supercars", 20, ("Luxury Supercar",)),
    ("motorcycles_cycles", 18, ("Sport Bike", "Cruiser Bike", "Bicycle")),
    ("taxis_vans", 16, ("City Taxi", "Passenger Van", "City Bus")),
    ("emergency", 20, ("Ambulance", "Fire Brigade", "Police Car")),
    ("security_commando", 16, ("Commando SUV", "BSF Patrol SUV")),
    ("trucks_tractors_tow", 26, ("Tow Truck", "Farm Tractor", "Cargo Truck")),
    ("military_vehicles", 22, ("Battle Tank", "Missile Truck", "Guided Missile")),
    ("aircraft_helicopters", 30, ("Fighter Jet", "Helicopter", "Airliner")),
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
    for sub, count, labels in SUBGROUPS:
        sdir = os.path.join(OUT_ROOT, sub)
        os.makedirs(sdir, exist_ok=True)
        for i in range(count):
            num += 1
            clear_scene()
            rng = random.Random(8000 + num)
            aid = f"{i+1:02d}_{sub}_{i+1:02d}"
            name = f"{labels[i % len(labels)]} #{i+1:02d}"
            if sub in ("cars", "supercars", "security_commando"):
                objs, col = build_sculpted_passenger(sub, i, rng)
            elif sub == "taxis_vans" and i % 3 == 0:
                objs, col = build_sculpted_passenger(sub, i, rng, force_type="taxi")
            elif sub == "emergency" and i % 3 == 2:
                objs, col = build_sculpted_passenger(sub, i, rng, force_type="police")
            else:
                objs, col = build_other_vehicle(sub, i, rng)
            folder = os.path.join(sdir, aid)
            os.makedirs(folder, exist_ok=True)
            bpy.ops.object.select_all(action="DESELECT")
            for o in objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = objs[0]
            bpy.ops.export_scene.gltf(filepath=os.path.join(folder, "asset.glb"), export_format="GLB", use_selection=True, export_apply=True)
            stats = compute_stats(objs)
            meta = {
                "id": aid,
                "path": f"vehicles/{sub}/{aid}",
                "name": name,
                "group": "vehicles",
                "subgroup": sub,
                "category": sub.replace("_", " ").title(),
                "quality": "v6.1-sculpted-bevel",
                "palette": {"primary": [col, "#1A1D21", "#7CC6E8"]},
                "files": {"glb": "asset.glb"},
                "stats": stats,
            }
            with open(os.path.join(folder, "metadata.json"), "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2)
            entries.append(meta)
            counts_sub[sub] = counts_sub.get(sub, 0) + 1
            if num % 40 == 0 or num == 200:
                print(f"[v6.1 VEHICLES {num:03d}/200] {name:<26} | {stats['faces']:>4}f | {stats['dimensions_m']} m")

    with open(os.path.join(OUT_ROOT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"count": len(entries), "subgroups": counts_sub, "assets": entries}, f, indent=2)

    v5 = json.load(open(os.path.join(SCRIPT_DIR, "assets_v5.json"), encoding="utf-8"))
    tw = json.load(open(os.path.join(SCRIPT_DIR, "tools_weapons", "manifest.json"), encoding="utf-8"))
    manifest = {
        "version": "6.1",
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
    print(f"DONE v6.1 SCULPTED VEHICLES: {len(entries)} | GRAND TOTAL={manifest['counts']['total']}")


if __name__ == "__main__":
    main()
