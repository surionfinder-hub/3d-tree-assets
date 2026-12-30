"""
Procedural Articulated 3D Figures & Animation Generator (v3.0) for Blender 4.0+
Creates 22 high-quality articulated 3D figures with hierarchical joint pivots
and embedded glTF animations (Idle, Walk, Wave / HeadTurn):
  - figures/men/       (4 diverse men: white, indian, black, asian)
  - figures/women/     (4 diverse women: white, indian, black, asian)
  - figures/children/  (8 diverse children: 4 boys + 4 girls)
  - figures/animals/   (6 articulated animals: dog, cat, horse, pig, cow, llama)

Each folder contains:
  - asset.glb      (with named joint hierarchy + embedded animations)
  - asset.obj
  - asset.mtl
  - metadata.json  (joints, animations, palette, dimensions, mesh stats)
"""

import json
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FIGURES_DIR = os.path.join(SCRIPT_DIR, "figures")


# ---------------------------------------------------------------------------
# Color & Material Helpers
# ---------------------------------------------------------------------------

def hex_to_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (s2l(r), s2l(g), s2l(b), alpha)


def make_mat(name, hex_color, roughness=0.68, metallic=0.0, specular=0.38):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgba = hex_to_rgba(hex_color)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    mat.diffuse_color = rgba
    return mat


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pivot(name, loc=(0, 0, 0), parent=None):
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_size = 0.08
    empty.location = Vector(loc)
    empty.rotation_mode = "XYZ"
    bpy.context.collection.objects.link(empty)
    if parent is not None:
        empty.parent = parent
    return empty


def make_mesh(name, bm, mat, loc=(0, 0, 0), parent=None, smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.location = Vector(loc)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# Smooth Organic Primitives (bmesh)
# ---------------------------------------------------------------------------

def add_ellipsoid(bm, center, radii, seg=14, rings=10, rot=(0, 0, 0)):
    mat = (Matrix.Translation(Vector(center))
           @ Euler(rot).to_matrix().to_4x4()
           @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0)))
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0, matrix=mat)


def add_capsule_z(bm, center, radius_bot, radius_top, height, seg=12):
    mat = Matrix.Translation(Vector(center))
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=seg,
        radius1=radius_bot, radius2=radius_top, depth=height, matrix=mat,
    )
    add_ellipsoid(bm, (center[0], center[1], center[2] + height * 0.5), (radius_top, radius_top, radius_top * 0.85), seg, 6)
    add_ellipsoid(bm, (center[0], center[1], center[2] - height * 0.5), (radius_bot, radius_bot, radius_bot * 0.85), seg, 6)


def add_box(bm, center, size, rot=(0, 0, 0)):
    mat = (Matrix.Translation(Vector(center))
           @ Euler(rot).to_matrix().to_4x4()
           @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def add_cone(bm, center, r1, r2, height, seg=12, rot=(0, 0, 0)):
    mat = Matrix.Translation(Vector(center)) @ Euler(rot).to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=height, matrix=mat)


# ---------------------------------------------------------------------------
# Animation Helper (NLA tracks -> glTF named animations)
# ---------------------------------------------------------------------------

def add_nla_action(obj, track_name, keyframes, prop="rotation_euler"):
    """keyframes: list of (frame, (x, y, z))"""
    if obj.animation_data is None:
        obj.animation_data_create()
    action = bpy.data.actions.new(name=f"{obj.name}_{track_name}")
    obj.animation_data.action = action
    for axis in range(3):
        fcurve = action.fcurves.new(data_path=prop, index=axis)
        for frame, val in keyframes:
            kp = fcurve.keyframe_points.insert(frame, val[axis])
            kp.interpolation = "BEZIER"
    track = obj.animation_data.nla_tracks.new()
    track.name = track_name
    strip = track.strips.new(track_name, int(keyframes[0][0]), action)
    strip.name = track_name
    track.mute = False
    obj.animation_data.action = None


# ---------------------------------------------------------------------------
# Humanoid Builder (Men, Women, Children)
# ---------------------------------------------------------------------------

def build_humanoid(spec):
    clear_scene()
    s = spec["scale"]
    is_female = spec["gender"] == "female"
    is_child = spec["age"] == "child"
    head_scale = 1.24 if is_child else 1.0

    m_skin = make_mat("Skin", spec["skin"], roughness=0.58)
    m_hair = make_mat("Hair", spec["hair"], roughness=0.72)
    m_top = make_mat("Top", spec["top"], roughness=0.74)
    m_bot = make_mat("Bottom", spec["bottom"], roughness=0.78)
    m_shoe = make_mat("Shoes", spec["shoes"], roughness=0.52)
    m_eye = make_mat("Eyes", "#1A1A1A", roughness=0.12, specular=0.8)
    m_acc = make_mat("Accent", spec.get("accent", spec["top"]), roughness=0.55)

    # Proportions
    hip_z = 0.88 * s
    torso_h = (0.48 if is_child else 0.56) * s
    shoulder_w = (0.20 if is_female else 0.23) * s * (0.9 if is_child else 1.0)
    hip_w = (0.105 if is_female else 0.098) * s
    head_r = 0.125 * s * head_scale
    upper_arm_l = 0.28 * s
    forearm_l = 0.26 * s
    thigh_l = 0.42 * s
    shin_l = 0.40 * s
    leg_r = 0.068 * s
    arm_r = (0.048 if is_female else 0.056) * s

    # Joint Pivot Hierarchy
    root = make_pivot("Root", (0, 0, 0))
    hips = make_pivot("Hips", (0, 0, hip_z), root)
    torso = make_pivot("Torso", (0, 0, 0.08 * s), hips)
    head_piv = make_pivot("Head", (0, 0, torso_h + 0.08 * s), torso)

    sh_l = make_pivot("Shoulder_L", (-shoulder_w, 0, torso_h - 0.04 * s), torso)
    fa_l = make_pivot("Forearm_L", (0, 0, -upper_arm_l), sh_l)
    sh_r = make_pivot("Shoulder_R", (shoulder_w, 0, torso_h - 0.04 * s), torso)
    fa_r = make_pivot("Forearm_R", (0, 0, -upper_arm_l), sh_r)

    th_l = make_pivot("Thigh_L", (-hip_w, 0, -0.02 * s), hips)
    sn_l = make_pivot("Shin_L", (0, 0, -thigh_l), th_l)
    th_r = make_pivot("Thigh_R", (hip_w, 0, -0.02 * s), hips)
    sn_r = make_pivot("Shin_R", (0, 0, -thigh_l), th_r)

    # --- Hips / Pelvis ---
    bm_hip = bmesh.new()
    add_ellipsoid(bm_hip, (0, 0, 0.02 * s), ((0.185 if is_female else 0.165) * s, 0.115 * s, 0.10 * s))
    if spec.get("skirt"):
        add_cone(bm_hip, (0, 0, -0.14 * s), 0.25 * s, 0.16 * s, 0.34 * s, seg=14)
    make_mesh("Pelvis", bm_hip, m_bot, parent=hips)

    # --- Torso / Outfit ---
    bm_torso = bmesh.new()
    waist_rx = (0.145 if is_female else 0.165) * s
    chest_rx = (0.175 if is_female else 0.205) * s
    add_capsule_z(bm_torso, (0, 0, torso_h * 0.48), waist_rx, chest_rx, torso_h * 0.72, seg=14)
    add_ellipsoid(bm_torso, (0, 0, torso_h * 0.52), (chest_rx * 0.96, 0.118 * s, torso_h * 0.48))
    if spec.get("kurta"):
        add_cone(bm_torso, (0, 0, -0.06 * s), 0.21 * s, 0.16 * s, 0.26 * s, seg=14)
    make_mesh("TorsoMesh", bm_torso, m_top, parent=torso)

    # Sash / scarf / collar accent
    bm_acc = bmesh.new()
    if spec.get("saree_drape"):
        add_box(bm_acc, (0, -0.105 * s, torso_h * 0.45), (0.11 * s, 0.045 * s, torso_h * 0.92), rot=(0, 0.48, 0))
    else:
        add_ellipsoid(bm_acc, (0, 0, torso_h - 0.02 * s), (0.095 * s, 0.09 * s, 0.045 * s))
    make_mesh("OutfitAccent", bm_acc, m_acc, parent=torso)

    # Neck
    bm_neck = bmesh.new()
    add_capsule_z(bm_neck, (0, 0, torso_h + 0.03 * s), 0.052 * s, 0.048 * s, 0.09 * s, seg=10)
    make_mesh("Neck", bm_neck, m_skin, parent=torso)

    # --- Head, Face, Eyes & Hair ---
    bm_head = bmesh.new()
    add_ellipsoid(bm_head, (0, 0, head_r * 0.92), (head_r * 0.90, head_r * 0.96, head_r * 1.06), seg=16, rings=12)
    # Ears
    add_ellipsoid(bm_head, (-head_r * 0.90, 0, head_r * 0.92), (head_r * 0.18, head_r * 0.16, head_r * 0.26), 8, 6)
    add_ellipsoid(bm_head, (head_r * 0.90, 0, head_r * 0.92), (head_r * 0.18, head_r * 0.16, head_r * 0.26), 8, 6)
    # Nose (faces -Y forward so front view looks right)
    add_ellipsoid(bm_head, (0, -head_r * 0.92, head_r * 0.86), (head_r * 0.16, head_r * 0.22, head_r * 0.18), 8, 6)
    make_mesh("HeadMesh", bm_head, m_skin, parent=head_piv)

    # Eyes
    bm_eyes = bmesh.new()
    for ex in (-head_r * 0.34, head_r * 0.34):
        add_ellipsoid(bm_eyes, (ex, -head_r * 0.84, head_r * 1.04), (head_r * 0.12, head_r * 0.08, head_r * 0.13), 8, 6)
    make_mesh("Eyes", bm_eyes, m_eye, parent=head_piv)

    # Hair Styles
    bm_hair = bmesh.new()
    hs = spec["hair_style"]
    add_ellipsoid(bm_hair, (0, 0.02 * head_r, head_r * 1.24), (head_r * 0.98, head_r * 1.02, head_r * 0.78), 14, 10)
    if hs == "long":
        add_ellipsoid(bm_hair, (0, head_r * 0.62, head_r * 0.42), (head_r * 0.88, head_r * 0.45, head_r * 1.12), 12, 8)
    elif hs == "braid":
        add_ellipsoid(bm_hair, (0, head_r * 0.65, head_r * 0.78), (head_r * 0.68, head_r * 0.52, head_r * 0.58), 10, 8)
        add_capsule_z(bm_hair, (0, head_r * 0.78, -head_r * 0.25), head_r * 0.22, head_r * 0.30, head_r * 1.45, 10)
    elif hs == "afro":
        add_ellipsoid(bm_hair, (0, head_r * 0.08, head_r * 1.38), (head_r * 1.32, head_r * 1.26, head_r * 1.08), 14, 10)
    elif hs == "bob":
        add_ellipsoid(bm_hair, (0, head_r * 0.26, head_r * 0.78), (head_r * 1.06, head_r * 0.92, head_r * 0.66), 12, 8)
    elif hs == "pigtails":
        for sx in (-1, 1):
            add_ellipsoid(bm_hair, (sx * head_r * 1.08, head_r * 0.25, head_r * 1.05), (head_r * 0.38, head_r * 0.36, head_r * 0.55), 10, 8)
    elif hs == "ponytail":
        add_ellipsoid(bm_hair, (0, head_r * 1.02, head_r * 1.08), (head_r * 0.34, head_r * 0.38, head_r * 0.62), 10, 8)
    elif hs == "spiky":
        for dx in (-0.38, 0.0, 0.38):
            add_cone(bm_hair, (dx * head_r, -0.1 * head_r, head_r * 1.98), head_r * 0.28, 0.01, head_r * 0.55, 8)
    make_mesh("Hair", bm_hair, m_hair, parent=head_piv)

    # --- Arms & Hands ---
    for side, sh, fa in (("L", sh_l, fa_l), ("R", sh_r, fa_r)):
        bm_ua = bmesh.new()
        add_capsule_z(bm_ua, (0, 0, -upper_arm_l * 0.5), arm_r * 0.92, arm_r, upper_arm_l * 0.85, 10)
        make_mesh(f"UpperArm_{side}", bm_ua, m_top, parent=sh)

        bm_fa = bmesh.new()
        add_capsule_z(bm_fa, (0, 0, -forearm_l * 0.45), arm_r * 0.78, arm_r * 0.88, forearm_l * 0.8, 10)
        make_mesh(f"ForearmMesh_{side}", bm_fa, m_skin, parent=fa)

        bm_hand = bmesh.new()
        add_ellipsoid(bm_hand, (0, 0, -forearm_l - 0.02 * s), (arm_r * 0.85, arm_r * 0.62, arm_r * 1.05), 10, 8)
        make_mesh(f"Hand_{side}", bm_hand, m_skin, parent=fa)

    # --- Legs & Shoes ---
    for side, th, sn in (("L", th_l, sn_l), ("R", th_r, sn_r)):
        bm_th = bmesh.new()
        add_capsule_z(bm_th, (0, 0, -thigh_l * 0.5), leg_r * 0.88, leg_r * 1.08, thigh_l * 0.88, 10)
        make_mesh(f"ThighMesh_{side}", bm_th, m_bot, parent=th)

        bm_sn = bmesh.new()
        add_capsule_z(bm_sn, (0, 0, -shin_l * 0.48), leg_r * 0.72, leg_r * 0.86, shin_l * 0.84, 10)
        make_mesh(f"ShinMesh_{side}", bm_sn, m_bot if not spec.get("skirt") else m_skin, parent=sn)

        bm_shoe = bmesh.new()
        add_ellipsoid(bm_shoe, (0, -0.055 * s, -shin_l - 0.02 * s), (leg_r * 0.92, leg_r * 1.65, leg_r * 0.68), 10, 8)
        make_mesh(f"Shoe_{side}", bm_shoe, m_shoe, parent=sn)

    # --- Embedded Keyframe Animations (NLA Tracks) ---
    # 1. Idle (subtle breathing & head turn)
    add_nla_action(torso, "Idle", [(1, (0, 0, 0)), (25, (0.03, 0, 0)), (49, (0, 0, 0))])
    add_nla_action(head_piv, "Idle", [(1, (0, 0, 0)), (16, (0.03, 0, 0.22)), (34, (-0.02, 0, -0.22)), (49, (0, 0, 0))])
    add_nla_action(sh_l, "Idle", [(1, (0, 0, 0.06)), (25, (0.04, 0, 0.09)), (49, (0, 0, 0.06))])
    add_nla_action(sh_r, "Idle", [(1, (0, 0, -0.06)), (25, (0.04, 0, -0.09)), (49, (0, 0, -0.06))])

    # 2. Walk (opposite arm/leg swing + knee bend + head bob)
    add_nla_action(th_l, "Walk", [(1, (0.52, 0, 0)), (13, (0, 0, 0)), (25, (-0.52, 0, 0)), (37, (0, 0, 0)), (49, (0.52, 0, 0))])
    add_nla_action(th_r, "Walk", [(1, (-0.52, 0, 0)), (13, (0, 0, 0)), (25, (0.52, 0, 0)), (37, (0, 0, 0)), (49, (-0.52, 0, 0))])
    add_nla_action(sn_l, "Walk", [(1, (0.12, 0, 0)), (13, (0.48, 0, 0)), (25, (0.08, 0, 0)), (37, (0.05, 0, 0)), (49, (0.12, 0, 0))])
    add_nla_action(sn_r, "Walk", [(1, (0.08, 0, 0)), (13, (0.05, 0, 0)), (25, (0.12, 0, 0)), (37, (0.48, 0, 0)), (49, (0.08, 0, 0))])
    add_nla_action(sh_l, "Walk", [(1, (-0.42, 0, 0.06)), (25, (0.42, 0, 0.06)), (49, (-0.42, 0, 0.06))])
    add_nla_action(sh_r, "Walk", [(1, (0.42, 0, -0.06)), (25, (-0.42, 0, -0.06)), (49, (0.42, 0, -0.06))])
    add_nla_action(fa_l, "Walk", [(1, (-0.28, 0, 0)), (25, (-0.12, 0, 0)), (49, (-0.28, 0, 0))])
    add_nla_action(fa_r, "Walk", [(1, (-0.12, 0, 0)), (25, (-0.28, 0, 0)), (49, (-0.12, 0, 0))])
    add_nla_action(hips, "Walk", [(1, (0, 0, 0.04)), (13, (0.02, 0, 0)), (25, (0, 0, -0.04)), (37, (0.02, 0, 0)), (49, (0, 0, 0.04))])
    add_nla_action(head_piv, "Walk", [(1, (0, 0, -0.06)), (25, (0, 0, 0.06)), (49, (0, 0, -0.06))])

    # 3. Wave (raise right arm + wave forearm + smile/turn head)
    add_nla_action(sh_r, "Wave", [(1, (0, 0, -0.1)), (12, (-2.35, 0, -0.45)), (38, (-2.35, 0, -0.45)), (49, (0, 0, -0.1))])
    add_nla_action(fa_r, "Wave", [(1, (0, 0, 0)), (12, (0, 0, 0.35)), (20, (0, 0, -0.35)), (28, (0, 0, 0.35)), (36, (0, 0, -0.35)), (49, (0, 0, 0))])
    add_nla_action(head_piv, "Wave", [(1, (0, 0, 0)), (16, (-0.06, 0.08, 0.18)), (34, (-0.06, -0.06, 0.12)), (49, (0, 0, 0))])

    joints = ["Root", "Hips", "Torso", "Head", "Shoulder_L", "Forearm_L", "Shoulder_R", "Forearm_R", "Thigh_L", "Shin_L", "Thigh_R", "Shin_R"]
    return root, joints, ["Idle", "Walk", "Wave"]


# ---------------------------------------------------------------------------
# Quadruped Animal Builder (Dog, Cat, Horse, Pig, Cow, Llama)
# ---------------------------------------------------------------------------

def build_animal(spec):
    clear_scene()
    m_main = make_mat("Coat", spec["coat"], roughness=0.78)
    m_sec = make_mat("Accent", spec["accent"], roughness=0.75)
    m_dark = make_mat("Details", spec["dark"], roughness=0.45)
    m_eye = make_mat("Eyes", "#111111", roughness=0.1, specular=0.85)

    bx, by, bz = spec["body"]  # width, length, height
    leg_l = spec["leg_l"]
    leg_r = spec["leg_r"]
    neck_l = spec["neck_l"]
    head_s = spec["head_s"]
    body_z = leg_l + bz * 0.48

    root = make_pivot("Root", (0, 0, 0))
    body = make_pivot("Body", (0, 0, body_z), root)
    neck = make_pivot("Neck", (0, -by * 0.42, bz * 0.22), body)
    head = make_pivot("Head", (0, -neck_l * 0.35, neck_l * 0.78), neck)
    tail = make_pivot("Tail", (0, by * 0.46, bz * 0.18), body)

    fl = make_pivot("Leg_FL", (-bx * 0.34, -by * 0.32, -bz * 0.32), body)
    fr = make_pivot("Leg_FR", (bx * 0.34, -by * 0.32, -bz * 0.32), body)
    bl = make_pivot("Leg_BL", (-bx * 0.34, by * 0.32, -bz * 0.32), body)
    br = make_pivot("Leg_BR", (bx * 0.34, by * 0.32, -bz * 0.32), body)

    # Body
    bm_b = bmesh.new()
    add_ellipsoid(bm_b, (0, 0, 0), (bx * 0.56, by * 0.56, bz * 0.54), 14, 10)
    make_mesh("BodyMesh", bm_b, m_main, parent=body)

    # Species markings (cow spots, udder, horse mane, etc.)
    bm_s = bmesh.new()
    if spec["id"] == "05_cow":
        add_ellipsoid(bm_s, (-bx * 0.36, -by * 0.12, bz * 0.16), (0.16, 0.26, 0.20), 10, 8)
        add_ellipsoid(bm_s, (bx * 0.34, by * 0.18, bz * 0.10), (0.18, 0.24, 0.22), 10, 8)
        add_ellipsoid(bm_s, (0, by * 0.22, -bz * 0.45), (0.16, 0.18, 0.12), 10, 8)  # udder
    elif spec["id"] == "03_horse":
        add_ellipsoid(bm_s, (0, 0.04, neck_l * 0.42), (0.06, 0.14, neck_l * 0.46), 8, 8)  # mane
    elif spec["id"] == "06_llama":
        add_ellipsoid(bm_s, (0, 0, 0.04), (bx * 0.60, by * 0.58, bz * 0.58), 12, 8)  # fluffy fleece
    elif spec["id"] == "01_dog":
        add_ellipsoid(bm_s, (0, -by * 0.28, bz * 0.05), (bx * 0.48, 0.22, bz * 0.46), 10, 8)  # chest ruff
    if len(bm_s.verts) > 0:
        make_mesh("BodyAccent", bm_s, m_sec if spec["id"] != "05_cow" else m_dark, parent=body)
    else:
        bm_s.free()

    # Neck
    bm_n = bmesh.new()
    add_capsule_z(bm_n, (0, -neck_l * 0.18, neck_l * 0.42), bx * 0.26, bx * 0.20, neck_l * 0.85, 10)
    make_mesh("NeckMesh", bm_n, m_main, parent=neck)

    # Head & Snout
    bm_h = bmesh.new()
    add_ellipsoid(bm_h, (0, 0, head_s * 0.2), (head_s * 0.68, head_s * 0.78, head_s * 0.64), 12, 10)
    snout_l = head_s * (1.15 if spec["id"] == "03_horse" else (0.55 if spec["id"] == "04_pig" else 0.72))
    add_ellipsoid(bm_h, (0, -head_s * 0.72, head_s * 0.05), (head_s * 0.42, snout_l * 0.68, head_s * 0.36), 10, 8)
    # Ears
    ear_h = head_s * (0.95 if spec["id"] == "06_llama" else (0.55 if spec["id"] in ("02_cat", "03_horse") else 0.48))
    ear_rot = (0.35, 0, 0.25) if spec["id"] in ("01_dog", "04_pig") else (-0.2, 0, 0)
    for sx in (-1, 1):
        add_ellipsoid(bm_h, (sx * head_s * 0.52, head_s * 0.18, head_s * 0.78), (head_s * 0.18, head_s * 0.20, ear_h * 0.55), 8, 6, ear_rot)
    make_mesh("HeadMesh", bm_h, m_main, parent=head)

    # Nose / Horns
    bm_d = bmesh.new()
    add_ellipsoid(bm_d, (0, -head_s * (1.05 if spec["id"] == "03_horse" else 0.98), head_s * 0.08),
                  (head_s * 0.24, head_s * 0.12, head_s * 0.18), 8, 6)
    if spec["id"] == "05_cow":
        for sx in (-1, 1):
            add_cone(bm_d, (sx * head_s * 0.62, head_s * 0.08, head_s * 0.85), 0.04, 0.01, 0.22, 8, (0, sx * 0.65, 0))
    make_mesh("HeadDetails", bm_d, m_dark if spec["id"] != "04_pig" else m_sec, parent=head)

    # Eyes
    bm_e = bmesh.new()
    for sx in (-1, 1):
        add_ellipsoid(bm_e, (sx * head_s * 0.46, -head_s * 0.42, head_s * 0.36), (head_s * 0.11, head_s * 0.09, head_s * 0.11), 8, 6)
    make_mesh("Eyes", bm_e, m_eye, parent=head)

    # Tail
    bm_t = bmesh.new()
    tail_l = spec["tail_l"]
    add_capsule_z(bm_t, (0, tail_l * 0.35, -tail_l * 0.18), 0.04, 0.06, tail_l, 8)
    make_mesh("TailMesh", bm_t, m_sec if spec["id"] in ("03_horse", "05_cow") else m_main, parent=tail)

    # 4 Legs + Hooves/Paws
    for name, lp in (("FL", fl), ("FR", fr), ("BL", bl), ("BR", br)):
        bm_l = bmesh.new()
        add_capsule_z(bm_l, (0, 0, -leg_l * 0.46), leg_r * 0.78, leg_r * 1.12, leg_l * 0.86, 10)
        make_mesh(f"LegMesh_{name}", bm_l, m_main, parent=lp)
        bm_p = bmesh.new()
        add_ellipsoid(bm_p, (0, -0.03, -leg_l * 0.92), (leg_r * 0.92, leg_r * 1.15, leg_r * 0.62), 8, 6)
        make_mesh(f"Hoof_{name}", bm_p, m_dark, parent=lp)

    # --- Embedded Quadruped Animations (NLA Tracks) ---
    # 1. Idle (gentle breathing + tail wag + look around)
    add_nla_action(tail, "Idle", [(1, (0, 0, -0.35)), (13, (0, 0, 0.35)), (25, (0, 0, -0.35)), (37, (0, 0, 0.35)), (49, (0, 0, -0.35))])
    add_nla_action(head, "Idle", [(1, (0, 0, 0)), (18, (0.04, 0, 0.25)), (36, (-0.03, 0, -0.25)), (49, (0, 0, 0))])

    # 2. Walk (diagonal quadruped gait)
    add_nla_action(fl, "Walk", [(1, (0.48, 0, 0)), (25, (-0.48, 0, 0)), (49, (0.48, 0, 0))])
    add_nla_action(br, "Walk", [(1, (0.48, 0, 0)), (25, (-0.48, 0, 0)), (49, (0.48, 0, 0))])
    add_nla_action(fr, "Walk", [(1, (-0.48, 0, 0)), (25, (0.48, 0, 0)), (49, (-0.48, 0, 0))])
    add_nla_action(bl, "Walk", [(1, (-0.48, 0, 0)), (25, (0.48, 0, 0)), (49, (-0.48, 0, 0))])
    add_nla_action(neck, "Walk", [(1, (0.06, 0, 0)), (13, (-0.04, 0, 0)), (25, (0.06, 0, 0)), (37, (-0.04, 0, 0)), (49, (0.06, 0, 0))])
    add_nla_action(tail, "Walk", [(1, (0, 0, -0.25)), (25, (0, 0, 0.25)), (49, (0, 0, -0.25))])

    # 3. HeadTurn (clear head left/right turn + nod)
    add_nla_action(neck, "HeadTurn", [(1, (0, 0, 0)), (16, (0.08, 0, 0.42)), (34, (0.08, 0, -0.42)), (49, (0, 0, 0))])
    add_nla_action(head, "HeadTurn", [(1, (0, 0, 0)), (16, (0.05, 0, 0.48)), (34, (0.05, 0, -0.48)), (49, (0, 0, 0))])
    add_nla_action(tail, "HeadTurn", [(1, (0, 0, 0.3)), (25, (0, 0, -0.3)), (49, (0, 0, 0.3))])

    joints = ["Root", "Body", "Neck", "Head", "Tail", "Leg_FL", "Leg_FR", "Leg_BL", "Leg_BR"]
    return root, joints, ["Idle", "Walk", "HeadTurn"]


# ---------------------------------------------------------------------------
# All 22 Figure Specs
# ---------------------------------------------------------------------------

MEN = [
    {"id": "01_white_man", "name": "White Man", "gender": "male", "age": "adult", "scale": 1.0,
     "skin": "#F2C9A5", "hair": "#6D4C41", "hair_style": "short", "top": "#1E88E5", "bottom": "#37474F", "shoes": "#3E2723", "accent": "#ECEFF1"},
    {"id": "02_indian_man", "name": "Indian Man", "gender": "male", "age": "adult", "scale": 1.0,
     "skin": "#B97A56", "hair": "#1C1C1C", "hair_style": "short", "top": "#FF8F00", "bottom": "#F5F5F0", "shoes": "#5D4037", "accent": "#FFF8E1", "kurta": True},
    {"id": "03_black_man", "name": "Black Man", "gender": "male", "age": "adult", "scale": 1.02,
     "skin": "#5C3A21", "hair": "#141414", "hair_style": "short", "top": "#2E7D32", "bottom": "#263238", "shoes": "#ECEFF1", "accent": "#A5D6A7"},
    {"id": "04_asian_man", "name": "Asian Man", "gender": "male", "age": "adult", "scale": 0.99,
     "skin": "#E6BC98", "hair": "#1B1B1B", "hair_style": "spiky", "top": "#3949AB", "bottom": "#455A64", "shoes": "#212121", "accent": "#C5CAE9"},
]

WOMEN = [
    {"id": "01_white_woman", "name": "White Woman", "gender": "female", "age": "adult", "scale": 0.94,
     "skin": "#F5D0B5", "hair": "#C99A5B", "hair_style": "long", "top": "#E53935", "bottom": "#37474F", "shoes": "#5D4037", "accent": "#FFCDD2", "skirt": True},
    {"id": "02_indian_woman", "name": "Indian Woman", "gender": "female", "age": "adult", "scale": 0.93,
     "skin": "#C07F59", "hair": "#181818", "hair_style": "braid", "top": "#D81B60", "bottom": "#AD1457", "shoes": "#FFB300", "accent": "#FFD54F", "skirt": True, "saree_drape": True},
    {"id": "03_black_woman", "name": "Black Woman", "gender": "female", "age": "adult", "scale": 0.95,
     "skin": "#5E3B23", "hair": "#151515", "hair_style": "afro", "top": "#00897B", "bottom": "#263238", "shoes": "#FFB300", "accent": "#B2DFDB"},
    {"id": "04_asian_woman", "name": "Asian Woman", "gender": "female", "age": "adult", "scale": 0.92,
     "skin": "#E9C3A3", "hair": "#1D1D1D", "hair_style": "bob", "top": "#8E24AA", "bottom": "#ECEFF1", "shoes": "#3E2723", "accent": "#E1BEE7", "skirt": True},
]

CHILDREN = [
    {"id": "01_boy_white", "name": "White Boy", "gender": "male", "age": "child", "scale": 0.66,
     "skin": "#F4CCB0", "hair": "#8D6E63", "hair_style": "spiky", "top": "#29B6F6", "bottom": "#3949AB", "shoes": "#E53935", "accent": "#E1F5FE"},
    {"id": "02_girl_white", "name": "White Girl", "gender": "female", "age": "child", "scale": 0.64,
     "skin": "#F5D0B5", "hair": "#D4A359", "hair_style": "pigtails", "top": "#FF7043", "bottom": "#FFF3E0", "shoes": "#D81B60", "accent": "#FFE0B2", "skirt": True},
    {"id": "03_boy_indian", "name": "Indian Boy", "gender": "male", "age": "child", "scale": 0.66,
     "skin": "#B97A56", "hair": "#1A1A1A", "hair_style": "short", "top": "#43A047", "bottom": "#F5F5F0", "shoes": "#5D4037", "accent": "#C8E6C9", "kurta": True},
    {"id": "04_girl_indian", "name": "Indian Girl", "gender": "female", "age": "child", "scale": 0.64,
     "skin": "#C07F59", "hair": "#181818", "hair_style": "braid", "top": "#AB47BC", "bottom": "#FFD54F", "shoes": "#AD1457", "accent": "#FFE082", "skirt": True},
    {"id": "05_boy_black", "name": "Black Boy", "gender": "male", "age": "child", "scale": 0.67,
     "skin": "#5C3A21", "hair": "#121212", "hair_style": "short", "top": "#FFB300", "bottom": "#37474F", "shoes": "#FFFFFF", "accent": "#FFF8E1"},
    {"id": "06_girl_black", "name": "Black Girl", "gender": "female", "age": "child", "scale": 0.65,
     "skin": "#5E3B23", "hair": "#151515", "hair_style": "afro", "top": "#EC407A", "bottom": "#455A64", "shoes": "#FFFFFF", "accent": "#F8BBD0", "skirt": True},
    {"id": "07_boy_asian", "name": "Asian Boy", "gender": "male", "age": "child", "scale": 0.65,
     "skin": "#E6BC98", "hair": "#1C1C1C", "hair_style": "short", "top": "#26A69A", "bottom": "#4E342E", "shoes": "#212121", "accent": "#B2DFDB"},
    {"id": "08_girl_asian", "name": "Asian Girl", "gender": "female", "age": "child", "scale": 0.63,
     "skin": "#E9C3A3", "hair": "#1B1B1B", "hair_style": "ponytail", "top": "#FDD835", "bottom": "#5C6BC0", "shoes": "#E53935", "accent": "#FFF9C4", "skirt": True},
]

ANIMALS = [
    {"id": "01_dog", "name": "Golden Dog", "coat": "#D4A359", "accent": "#F5DEB3", "dark": "#2B2118",
     "body": (0.42, 0.92, 0.42), "leg_l": 0.44, "leg_r": 0.068, "neck_l": 0.24, "head_s": 0.22, "tail_l": 0.42},
    {"id": "02_cat", "name": "Ginger Cat", "coat": "#E67E22", "accent": "#FDEBD0", "dark": "#3E2723",
     "body": (0.28, 0.64, 0.28), "leg_l": 0.32, "leg_r": 0.048, "neck_l": 0.16, "head_s": 0.17, "tail_l": 0.44},
    {"id": "03_horse", "name": "Bay Horse", "coat": "#7B4B2A", "accent": "#2C1B12", "dark": "#1E140E",
     "body": (0.68, 1.56, 0.68), "leg_l": 1.05, "leg_r": 0.088, "neck_l": 0.68, "head_s": 0.32, "tail_l": 0.72},
    {"id": "04_pig", "name": "Pink Pig", "coat": "#F4A6B8", "accent": "#E87A90", "dark": "#4A3136",
     "body": (0.58, 0.96, 0.56), "leg_l": 0.34, "leg_r": 0.082, "neck_l": 0.14, "head_s": 0.26, "tail_l": 0.22},
    {"id": "05_cow", "name": "Dairy Cow", "coat": "#F2F2F2", "accent": "#F8BBD0", "dark": "#212121",
     "body": (0.76, 1.48, 0.74), "leg_l": 0.88, "leg_r": 0.095, "neck_l": 0.42, "head_s": 0.34, "tail_l": 0.62},
    {"id": "06_llama", "name": "Cream Llama", "coat": "#F0E6D2", "accent": "#DCCBB0", "dark": "#5D4037",
     "body": (0.56, 1.12, 0.58), "leg_l": 0.92, "leg_r": 0.082, "neck_l": 0.86, "head_s": 0.24, "tail_l": 0.26},
]


# ---------------------------------------------------------------------------
# Export & Manifest
# ---------------------------------------------------------------------------

def collect_hierarchy(root):
    objs = [root]
    for child in root.children:
        objs.extend(collect_hierarchy(child))
    return objs


def compute_stats(objs):
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    tv = tf = 0
    for o in objs:
        if o.type != "MESH":
            continue
        m = o.data
        tv += len(m.vertices)
        tf += len(m.polygons)
        for v in m.vertices:
            co = o.matrix_world @ v.co
            min_v.x, min_v.y, min_v.z = min(min_v.x, co.x), min(min_v.y, co.y), min(min_v.z, co.z)
            max_v.x, max_v.y, max_v.z = max(max_v.x, co.x), max(max_v.y, co.y), max(max_v.z, co.z)
    dims = max_v - min_v
    return {"vertices": tv, "faces": tf, "dimensions_m": [round(dims.x, 3), round(dims.y, 3), round(dims.z, 3)]}


def export_subgroup(subgroup, specs, builder_fn):
    out = []
    sub_dir = os.path.join(FIGURES_DIR, subgroup)
    os.makedirs(sub_dir, exist_ok=True)
    for i, spec in enumerate(specs, start=1):
        root, joints, anims = builder_fn(spec)
        bpy.context.view_layer.update()
        objs = collect_hierarchy(root)

        folder = os.path.join(sub_dir, spec["id"])
        os.makedirs(folder, exist_ok=True)

        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = root

        # Export GLB with embedded NLA animations
        bpy.ops.export_scene.gltf(
            filepath=os.path.join(folder, "asset.glb"),
            export_format="GLB",
            use_selection=True,
            export_animations=True,
            export_animation_mode="NLA_TRACKS",
            export_force_sampling=True,
        )
        # Export OBJ (mesh objects only)
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            if o.type == "MESH":
                o.select_set(True)
        bpy.ops.wm.obj_export(
            filepath=os.path.join(folder, "asset.obj"),
            export_selected_objects=True,
            export_materials=True,
        )

        stats = compute_stats(objs)
        colors = [spec["skin"], spec["top"], spec["bottom"]] if "skin" in spec else [spec["coat"], spec["accent"], spec["dark"]]
        meta = {
            "id": spec["id"],
            "path": f"figures/{subgroup}/{spec['id']}",
            "name": spec["name"],
            "group": "figures",
            "subgroup": subgroup,
            "category": subgroup.capitalize(),
            "palette": {"primary": colors},
            "files": {"glb": "asset.glb", "obj": "asset.obj", "mtl": "asset.mtl"},
            "rig": {"joints": joints, "animations": anims},
            "stats": stats,
        }
        with open(os.path.join(folder, "metadata.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)
        out.append(meta)
        print(f"[{subgroup:<8} {i:02d}/{len(specs):02d}] {spec['id']:<18} | {stats['vertices']:>4}v | {stats['faces']:>4}f | {stats['dimensions_m']} m | anims={anims}")
    return out


def main():
    os.makedirs(FIGURES_DIR, exist_ok=True)
    men = export_subgroup("men", MEN, build_humanoid)
    women = export_subgroup("women", WOMEN, build_humanoid)
    children = export_subgroup("children", CHILDREN, build_humanoid)
    animals = export_subgroup("animals", ANIMALS, build_animal)

    v2 = json.load(open(os.path.join(SCRIPT_DIR, "assets_v2.json"), encoding="utf-8"))
    all_figs = men + women + children + animals
    manifest = {
        "version": "3.0",
        "counts": {
            "trees": v2["counts"]["trees"],
            "terrains": v2["counts"]["terrains"],
            "roads": v2["counts"]["roads"],
            "props": v2["counts"]["props"],
            "figures": len(all_figs),
            "men": len(men),
            "women": len(women),
            "children": len(children),
            "animals": len(animals),
            "total": len(v2["assets"]) + len(all_figs),
        },
        "assets": v2["assets"] + all_figs,
    }
    with open(os.path.join(SCRIPT_DIR, "assets_v3.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"DONE v3.0: {manifest['counts']}")


if __name__ == "__main__":
    main()
