"""
High-Quality Smooth Articulated 3D Figures & Animals Generator (v4.0) — Blender 4.0+
Major visual overhaul over v3.0:
  - Humans (16): sculpted expressive faces with white sclera, colored irises, pupils,
    glossy eye catchlights, arched eyebrows, nose bridge & tip, sculpted smiling lips,
    subtle cheek warmth, multi-strand layered hair (swept bangs, curls, braids, ribbons),
    and smooth Subdivision-Surface rounded anatomy.
  - Animals (6): lofted organic variable-radius bodies (chest -> waist -> haunches),
    curved tapered legs with proper knee/hock joints, expressive faces with glossy layered
    eyes, inner ears, nostrils/snouts, and species-accurate curved tapered tails
    (plumed dog, S-curve cat, flowing horse mane+tail, corkscrew pig tail, tufted cow,
    fluffy llama).

Preserves full hierarchical joint rigs & embedded glTF animations:
  - Humans:  Idle, Walk, Wave
  - Animals: Idle, Walk, HeadTurn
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
# Color & PBR Material Helpers
# ---------------------------------------------------------------------------

def hex_to_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (s2l(r), s2l(g), s2l(b), alpha)


def make_mat(name, hex_color, roughness=0.62, metallic=0.0, specular=0.45,
             emission_hex=None, emission_strength=0.0):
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


def make_pivot(name, loc=(0, 0, 0), parent=None):
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_size = 0.07
    empty.location = Vector(loc)
    empty.rotation_mode = "XYZ"
    bpy.context.collection.objects.link(empty)
    if parent is not None:
        empty.parent = parent
    return empty


def make_mesh(name, bm, mat, loc=(0, 0, 0), parent=None, smooth=True, subsurf=0):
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
    obj.location = Vector(loc)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if subsurf > 0:
        mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        # Apply modifier cleanly so OBJ & glTF both receive the smooth high-res geometry
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


# ---------------------------------------------------------------------------
# Smooth Lofted & Organic bmesh Primitives
# ---------------------------------------------------------------------------

def ortho_basis(tangent):
    t = tangent.normalized()
    up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
    u = t.cross(up).normalized()
    v = t.cross(u).normalized()
    return u, v


def add_loft(bm, spine_pts, radii_xy, seg=14, cap_start=True, cap_end=True):
    """Smooth organic multi-ring loft along a 3D spine with elliptical (rx, ry) radii."""
    rings = []
    n = len(spine_pts)
    for i, (pt, (rx, ry)) in enumerate(zip(spine_pts, radii_xy)):
        if i == 0:
            tan = spine_pts[1] - spine_pts[0]
        elif i == n - 1:
            tan = spine_pts[-1] - spine_pts[-2]
        else:
            tan = spine_pts[i + 1] - spine_pts[i - 1]
        if tan.length < 1e-6:
            tan = Vector((0, 0, 1))
        u, v = ortho_basis(tan)
        ring = []
        for s in range(seg):
            a = 2.0 * math.pi * s / seg
            off = u * (math.cos(a) * rx) + v * (math.sin(a) * ry)
            ring.append(bm.verts.new(pt + off))
        rings.append(ring)

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(seg):
            sn = (s + 1) % seg
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    if cap_start:
        c = bm.verts.new(spine_pts[0] - (spine_pts[1] - spine_pts[0]).normalized() * (min(radii_xy[0]) * 0.25))
        for s in range(seg):
            sn = (s + 1) % seg
            bm.faces.new((rings[0][sn], rings[0][s], c))
    if cap_end:
        c = bm.verts.new(spine_pts[-1] + (spine_pts[-1] - spine_pts[-2]).normalized() * (min(radii_xy[-1]) * 0.25))
        for s in range(seg):
            sn = (s + 1) % seg
            bm.faces.new((rings[-1][s], rings[-1][sn], c))


def add_ellipsoid(bm, center, radii, seg=16, rings=12, rot=(0, 0, 0)):
    mat = (Matrix.Translation(Vector(center))
           @ Euler(rot).to_matrix().to_4x4()
           @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0)))
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0, matrix=mat)


def add_arc_tube(bm, pts, radii, seg=10):
    """Smooth circular curved tube for brows, lips, tails, hair strands, horns."""
    rxy = [(r, r) for r in radii]
    add_loft(bm, [Vector(p) for p in pts], rxy, seg=seg, cap_start=True, cap_end=True)


# ---------------------------------------------------------------------------
# Animation Helper (NLA -> glTF embedded clips)
# ---------------------------------------------------------------------------

def add_nla_action(obj, track_name, keyframes, prop="rotation_euler"):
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
# High-Quality Humanoid Builder (Expressive Face + Layered Hair + Smooth Body)
# ---------------------------------------------------------------------------

def build_humanoid(spec):
    clear_scene()
    s = spec["scale"]
    is_female = spec["gender"] == "female"
    is_child = spec["age"] == "child"
    head_s = 1.24 if is_child else 1.0

    m_skin = make_mat("Skin", spec["skin"], roughness=0.46, specular=0.42)
    m_hair = make_mat("Hair", spec["hair"], roughness=0.58, specular=0.52)
    m_top = make_mat("Top", spec["top"], roughness=0.72)
    m_bot = make_mat("Bottom", spec["bottom"], roughness=0.76)
    m_shoe = make_mat("Shoes", spec["shoes"], roughness=0.42, specular=0.55)
    m_acc = make_mat("Accent", spec.get("accent", spec["top"]), roughness=0.52)

    # Expressive face materials
    m_sclera = make_mat("EyeWhite", "#FAFAFC", roughness=0.10, specular=0.85)
    m_iris = make_mat("EyeIris", spec.get("iris", "#4A2E1B"), roughness=0.12, specular=0.85)
    m_pupil = make_mat("EyePupil", "#0B0B0D", roughness=0.05, specular=0.95)
    m_catch = make_mat("EyeShine", "#FFFFFF", roughness=0.02, emission_hex="#FFFFFF", emission_strength=1.4)
    m_lips = make_mat("Lips", spec.get("lips", "#C46A62"), roughness=0.38, specular=0.55)
    m_brow = make_mat("Eyebrows", spec["hair"], roughness=0.68)
    m_blush = make_mat("CheekBlush", spec.get("blush", "#E5989B"), roughness=0.75)

    hip_z = 0.88 * s
    torso_h = (0.48 if is_child else 0.56) * s
    # Tuck shoulder & hip pivots snugly into torso/pelvis so limbs stay 100% connected
    shoulder_w = (0.148 if is_female else 0.172) * s * (0.94 if is_child else 1.0)
    hip_w = (0.090 if is_female else 0.086) * s
    hr = 0.128 * s * head_s
    ua_l = 0.275 * s
    fa_l = 0.255 * s
    th_l = 0.42 * s
    sh_l = 0.40 * s
    arm_r = (0.048 if is_female else 0.056) * s
    leg_r = (0.064 if is_female else 0.070) * s

    # Joint Pivot Hierarchy
    root = make_pivot("Root", (0, 0, 0))
    hips = make_pivot("Hips", (0, 0, hip_z), root)
    torso = make_pivot("Torso", (0, 0, 0.06 * s), hips)
    head_piv = make_pivot("Head", (0, 0, torso_h + 0.055 * s), torso)

    sh_l_piv = make_pivot("Shoulder_L", (-shoulder_w, 0, torso_h - 0.07 * s), torso)
    fa_l_piv = make_pivot("Forearm_L", (0, 0, -ua_l), sh_l_piv)
    sh_r_piv = make_pivot("Shoulder_R", (shoulder_w, 0, torso_h - 0.07 * s), torso)
    fa_r_piv = make_pivot("Forearm_R", (0, 0, -ua_l), sh_r_piv)

    th_l_piv = make_pivot("Thigh_L", (-hip_w, 0, -0.01 * s), hips)
    sn_l_piv = make_pivot("Shin_L", (0, 0, -th_l), th_l_piv)
    th_r_piv = make_pivot("Thigh_R", (hip_w, 0, -0.01 * s), hips)
    sn_r_piv = make_pivot("Shin_R", (0, 0, -th_l), th_r_piv)

    # --- Hips / Pelvis / Skirt ---
    bm_hip = bmesh.new()
    hip_rx = (0.175 if is_female else 0.158) * s
    add_loft(bm_hip,
             [Vector((0, 0, -0.06 * s)), Vector((0, 0, 0.02 * s)), Vector((0, 0, 0.09 * s))],
             [(hip_rx * 0.92, 0.105 * s), (hip_rx, 0.118 * s), (hip_rx * 0.85, 0.102 * s)], seg=16)
    if spec.get("skirt"):
        add_loft(bm_hip,
                 [Vector((0, 0, -0.34 * s)), Vector((0, 0, -0.15 * s)), Vector((0, 0, 0.04 * s))],
                 [(0.255 * s, 0.215 * s), (0.205 * s, 0.165 * s), (hip_rx * 0.92, 0.118 * s)], seg=20)
    make_mesh("Pelvis", bm_hip, m_bot, parent=hips, subsurf=1)

    # --- Smooth Contoured Torso ---
    bm_t = bmesh.new()
    w_rx = (0.128 if is_female else 0.152) * s
    c_rx = (0.168 if is_female else 0.198) * s
    add_loft(bm_t,
             [Vector((0, 0, -0.02 * s)), Vector((0, 0, torso_h * 0.25)),
              Vector((0, 0, torso_h * 0.62)), Vector((0, 0, torso_h * 0.88)),
              Vector((0, 0, torso_h * 0.98))],
             [(hip_rx * 0.88, 0.10 * s), (w_rx, 0.095 * s), (c_rx, 0.118 * s),
              (c_rx * 0.95, 0.106 * s), (0.095 * s, 0.072 * s)], seg=18)
    if spec.get("kurta"):
        add_loft(bm_t,
                 [Vector((0, 0, -0.22 * s)), Vector((0, 0, -0.08 * s)), Vector((0, 0, 0.04 * s))],
                 [(0.205 * s, 0.155 * s), (0.185 * s, 0.135 * s), (0.155 * s, 0.105 * s)], seg=18)
    make_mesh("TorsoMesh", bm_t, m_top, parent=torso, subsurf=1)

    # Collar / Saree Drape / Scarf Accent
    bm_acc = bmesh.new()
    if spec.get("saree_drape"):
        add_arc_tube(bm_acc,
                     [Vector((-0.14 * s, -0.085 * s, torso_h * 0.86)),
                      Vector((0.0, -0.125 * s, torso_h * 0.48)),
                      Vector((0.14 * s, -0.095 * s, torso_h * 0.12)),
                      Vector((0.14 * s, 0.085 * s, torso_h * 0.05))],
                     [0.036 * s, 0.042 * s, 0.038 * s, 0.032 * s], seg=10)
    else:
        add_arc_tube(bm_acc,
                     [Vector((math.cos(a) * 0.082 * s, math.sin(a) * 0.074 * s, torso_h * 0.95))
                      for a in [i * 2 * math.pi / 12 for i in range(13)]],
                     [0.022 * s] * 13, seg=8)
    make_mesh("OutfitAccent", bm_acc, m_acc, parent=torso)

    # Smooth Neck (extended deeply into both torso and head so zero chin gap)
    bm_neck = bmesh.new()
    add_loft(bm_neck,
             [Vector((0, 0, torso_h * 0.78)), Vector((0, 0, torso_h + 0.145 * s))],
             [(0.062 * s, 0.062 * s), (0.056 * s, 0.056 * s)], seg=14)
    make_mesh("Neck", bm_neck, m_skin, parent=torso, subsurf=1)

    # --- Sculpted Human Head & Face ---
    bm_head = bmesh.new()
    # Cranium + tapered jaw/chin for realistic human head silhouette
    add_loft(bm_head,
             [Vector((0, -0.02 * hr, 0.06 * hr)),
              Vector((0, -0.05 * hr, 0.28 * hr)),
              Vector((0, -0.01 * hr, 0.65 * hr)),
              Vector((0, 0.02 * hr, 1.05 * hr)),
              Vector((0, 0.03 * hr, 1.48 * hr)),
              Vector((0, 0.03 * hr, 1.82 * hr))],
             [(0.28 * hr, 0.34 * hr),
              (0.62 * hr, 0.76 * hr),
              (0.84 * hr, 0.92 * hr),
              (0.92 * hr, 0.98 * hr),
              (0.88 * hr, 0.96 * hr),
              (0.42 * hr, 0.48 * hr)], seg=20)
    # Sculpted ears with gentle tilt
    for sx in (-1, 1):
        add_ellipsoid(bm_head, (sx * 0.91 * hr, 0.04 * hr, 0.96 * hr), (0.16 * hr, 0.16 * hr, 0.25 * hr), 10, 8, (0, sx * 0.12, 0))
    # Sculpted nose bridge + rounded tip
    add_arc_tube(bm_head,
                 [Vector((0, -0.84 * hr, 1.12 * hr)),
                  Vector((0, -0.98 * hr, 0.92 * hr)),
                  Vector((0, -1.04 * hr, 0.78 * hr))],
                 [0.095 * hr, 0.105 * hr, 0.125 * hr], seg=10)
    for sx in (-1, 1):
        add_ellipsoid(bm_head, (sx * 0.10 * hr, -0.96 * hr, 0.76 * hr), (0.08 * hr, 0.09 * hr, 0.07 * hr), 8, 6)
    make_mesh("HeadMesh", bm_head, m_skin, parent=head_piv, subsurf=1)

    # --- Expressive Multi-Layer Eyes (Sclera + Iris + Pupil + Catchlight) ---
    bm_sc, bm_ir, bm_pu, bm_ca = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    eye_y = -0.80 * hr
    eye_z = 1.04 * hr
    for sx in (-1, 1):
        ex = sx * 0.36 * hr
        # White sclera
        add_ellipsoid(bm_sc, (ex, eye_y, eye_z), (0.19 * hr, 0.14 * hr, 0.165 * hr), 14, 10)
        # Colored iris
        add_ellipsoid(bm_ir, (ex, eye_y - 0.10 * hr, eye_z), (0.115 * hr, 0.065 * hr, 0.125 * hr), 12, 8)
        # Deep dark pupil
        add_ellipsoid(bm_pu, (ex, eye_y - 0.135 * hr, eye_z), (0.065 * hr, 0.045 * hr, 0.072 * hr), 10, 8)
        # Glossy white catchlight spark (makes eyes look ALIVE!)
        add_ellipsoid(bm_ca, (ex + 0.045 * hr, eye_y - 0.168 * hr, eye_z + 0.055 * hr), (0.036 * hr, 0.025 * hr, 0.036 * hr), 8, 6)
    make_mesh("EyeSclera", bm_sc, m_sclera, parent=head_piv)
    make_mesh("EyeIris", bm_ir, m_iris, parent=head_piv)
    make_mesh("EyePupil", bm_pu, m_pupil, parent=head_piv)
    make_mesh("EyeCatchlight", bm_ca, m_catch, parent=head_piv)

    # --- Sculpted Arched Eyebrows + Eyelashes ---
    bm_br = bmesh.new()
    for sx in (-1, 1):
        add_arc_tube(bm_br,
                     [Vector((sx * 0.16 * hr, -0.88 * hr, 1.24 * hr)),
                      Vector((sx * 0.35 * hr, -0.92 * hr, 1.30 * hr)),
                      Vector((sx * 0.56 * hr, -0.82 * hr, 1.23 * hr))],
                     [0.036 * hr, 0.044 * hr, 0.028 * hr], seg=8)
        # Subtle upper lash line
        add_arc_tube(bm_br,
                     [Vector((sx * 0.19 * hr, -0.86 * hr, eye_z + 0.11 * hr)),
                      Vector((sx * 0.36 * hr, -0.91 * hr, eye_z + 0.155 * hr)),
                      Vector((sx * 0.53 * hr, -0.83 * hr, eye_z + 0.105 * hr))],
                     [0.020 * hr, 0.026 * hr, 0.020 * hr], seg=7)
    make_mesh("Eyebrows", bm_br, m_brow, parent=head_piv)

    # --- Sculpted Smiling Lips / Mouth ---
    bm_lip = bmesh.new()
    mz = 0.50 * hr
    # Upper lip bow
    add_arc_tube(bm_lip,
                 [Vector((-0.24 * hr, -0.84 * hr, mz + 0.03 * hr)),
                  Vector((-0.09 * hr, -0.92 * hr, mz + 0.055 * hr)),
                  Vector((0.0, -0.94 * hr, mz + 0.035 * hr)),
                  Vector((0.09 * hr, -0.92 * hr, mz + 0.055 * hr)),
                  Vector((0.24 * hr, -0.84 * hr, mz + 0.03 * hr))],
                 [0.026 * hr, 0.040 * hr, 0.036 * hr, 0.040 * hr, 0.026 * hr], seg=8)
    # Lower lip gentle smile curve
    add_arc_tube(bm_lip,
                 [Vector((-0.23 * hr, -0.84 * hr, mz + 0.025 * hr)),
                  Vector((0.0, -0.94 * hr, mz - 0.045 * hr)),
                  Vector((0.23 * hr, -0.84 * hr, mz + 0.025 * hr))],
                 [0.028 * hr, 0.052 * hr, 0.028 * hr], seg=8)
    make_mesh("Lips", bm_lip, m_lips, parent=head_piv)

    # Subtle warm cheek blush (women & children)
    if is_female or is_child:
        bm_bl = bmesh.new()
        for sx in (-1, 1):
            add_ellipsoid(bm_bl, (sx * 0.58 * hr, -0.76 * hr, 0.78 * hr), (0.14 * hr, 0.05 * hr, 0.09 * hr), 10, 6)
        make_mesh("CheekBlush", bm_bl, m_blush, parent=head_piv)

    # --- Rich Multi-Strand Layered Hair ---
    bm_hair = bmesh.new()
    hs = spec["hair_style"]
    # Base sculpted hair dome with realistic hairline
    add_ellipsoid(bm_hair, (0, 0.14 * hr, 1.44 * hr), (0.98 * hr, 1.00 * hr, 0.76 * hr), 18, 12)
    # Side temple locks
    for sx in (-1, 1):
        add_arc_tube(bm_hair,
                     [Vector((sx * 0.78 * hr, 0.05 * hr, 1.56 * hr)),
                      Vector((sx * 0.90 * hr, -0.20 * hr, 1.26 * hr)),
                      Vector((sx * 0.86 * hr, -0.35 * hr, 0.92 * hr))],
                     [0.22 * hr, 0.19 * hr, 0.11 * hr], seg=9)

    if hs == "afro":
        # Sculpted voluminous curly afro puffs
        add_ellipsoid(bm_hair, (0, 0.12 * hr, 1.56 * hr), (1.32 * hr, 1.24 * hr, 1.06 * hr), 18, 14)
        for k in range(12):
            ang = 2 * math.pi * k / 12
            add_ellipsoid(bm_hair, (math.cos(ang) * 0.98 * hr, math.sin(ang) * 0.85 * hr + 0.18 * hr, 1.56 * hr + 0.35 * hr * math.sin(k * 1.7)),
                          (0.38 * hr, 0.38 * hr, 0.36 * hr), 10, 8)
    elif hs == "long":
        # Flowing layered swept bangs + cascading back waves
        for dx in (-0.42, -0.15, 0.15, 0.42):
            add_arc_tube(bm_hair,
                         [Vector((dx * hr, 0.56 * hr, 1.45 * hr)),
                          Vector((dx * 1.1 * hr, 0.76 * hr, 0.82 * hr)),
                          Vector((dx * 1.18 * hr, 0.68 * hr, 0.05 * hr))],
                         [0.28 * hr, 0.25 * hr, 0.15 * hr], seg=10)
        # Swept front fringe
        add_arc_tube(bm_hair,
                     [Vector((-0.62 * hr, -0.58 * hr, 1.48 * hr)),
                      Vector((-0.10 * hr, -0.84 * hr, 1.52 * hr)),
                      Vector((0.52 * hr, -0.72 * hr, 1.38 * hr))],
                     [0.18 * hr, 0.22 * hr, 0.16 * hr], seg=10)
    elif hs == "braid":
        # Center-parted front waves + sculpted twisted braid down back
        for sx in (-1, 1):
            add_arc_tube(bm_hair,
                         [Vector((0, -0.62 * hr, 1.62 * hr)),
                          Vector((sx * 0.55 * hr, -0.70 * hr, 1.44 * hr)),
                          Vector((sx * 0.86 * hr, -0.18 * hr, 1.05 * hr))],
                         [0.18 * hr, 0.22 * hr, 0.18 * hr], seg=9)
        for bi in range(6):
            z = 0.85 * hr - bi * 0.28 * hr
            x_off = (0.06 if bi % 2 == 0 else -0.06) * hr
            add_ellipsoid(bm_hair, (x_off, 0.82 * hr, z), (0.23 * hr, 0.18 * hr, 0.20 * hr), 10, 8)
    elif hs == "bob":
        # Sleek curved bob framing the face + neat straight fringe
        for k in range(7):
            ang = -0.35 + k * 0.58
            cx = math.sin(ang) * 0.96 * hr
            cy = math.cos(ang) * 0.72 * hr + 0.18 * hr
            add_arc_tube(bm_hair,
                         [Vector((cx, cy, 1.48 * hr)),
                          Vector((cx * 1.08, cy + 0.10 * hr, 0.95 * hr)),
                          Vector((cx * 0.94, cy + 0.04 * hr, 0.56 * hr))],
                         [0.24 * hr, 0.26 * hr, 0.18 * hr], seg=9)
        add_arc_tube(bm_hair,
                     [Vector((-0.58 * hr, -0.68 * hr, 1.46 * hr)),
                      Vector((0.0, -0.90 * hr, 1.48 * hr)),
                      Vector((0.58 * hr, -0.68 * hr, 1.46 * hr))],
                     [0.16 * hr, 0.20 * hr, 0.16 * hr], seg=9)
    elif hs == "pigtails":
        for sx in (-1, 1):
            add_arc_tube(bm_hair,
                         [Vector((sx * 0.88 * hr, 0.18 * hr, 1.42 * hr)),
                          Vector((sx * 1.32 * hr, 0.24 * hr, 1.24 * hr)),
                          Vector((sx * 1.24 * hr, 0.26 * hr, 0.72 * hr))],
                         [0.24 * hr, 0.30 * hr, 0.14 * hr], seg=10)
    elif hs == "ponytail":
        add_arc_tube(bm_hair,
                     [Vector((0, 0.82 * hr, 1.48 * hr)),
                      Vector((0, 1.22 * hr, 1.28 * hr)),
                      Vector((0, 1.16 * hr, 0.68 * hr))],
                     [0.26 * hr, 0.32 * hr, 0.14 * hr], seg=10)
    elif hs == "spiky":
        for dx, dz in ((-0.42, 0.12), (-0.18, 0.28), (0.08, 0.34), (0.34, 0.22)):
            add_arc_tube(bm_hair,
                         [Vector((dx * hr, -0.35 * hr, 1.56 * hr)),
                          Vector((dx * 1.05 * hr, -0.62 * hr, 1.82 * hr + dz * hr)),
                          Vector((dx * 1.15 * hr, -0.82 * hr, 1.72 * hr + dz * hr))],
                         [0.22 * hr, 0.14 * hr, 0.04 * hr], seg=8)
    else:
        # Stylish modern swept short hair
        for dx in (-0.42, -0.14, 0.14, 0.42):
            add_arc_tube(bm_hair,
                         [Vector((dx * hr, 0.22 * hr, 1.68 * hr)),
                          Vector((dx * hr + 0.12 * hr, -0.45 * hr, 1.72 * hr)),
                          Vector((dx * hr + 0.22 * hr, -0.80 * hr, 1.46 * hr))],
                         [0.24 * hr, 0.21 * hr, 0.11 * hr], seg=9)
    make_mesh("Hair", bm_hair, m_hair, parent=head_piv)

    # --- Smooth Tapered Arms & Sculpted Hands (with connected ball joints!) ---
    for side, sh_p, fa_p in (("L", sh_l_piv, fa_l_piv), ("R", sh_r_piv, fa_r_piv)):
        sx = -1.0 if side == "L" else 1.0
        bm_ua = bmesh.new()
        # Rounded shoulder deltoid cap overlapping right into torso ribcage
        add_ellipsoid(bm_ua, (-sx * arm_r * 0.42, 0, 0.0), (arm_r * 1.45, arm_r * 1.25, arm_r * 1.32), 14, 10)
        add_loft(bm_ua, [Vector((0, 0, 0.03 * s)), Vector((0, 0, -ua_l * 0.5)), Vector((0, 0, -ua_l - 0.02 * s))],
                 [(arm_r * 1.15, arm_r * 1.15), (arm_r * 1.02, arm_r * 1.02), (arm_r * 0.92, arm_r * 0.92)], seg=14)
        make_mesh(f"UpperArm_{side}", bm_ua, m_top, parent=sh_p, subsurf=1)

        bm_fa = bmesh.new()
        # Rounded elbow ball joint overlapping both upper arm & forearm
        add_ellipsoid(bm_fa, (0, 0, 0.0), (arm_r * 0.96, arm_r * 0.96, arm_r * 0.96), 12, 10)
        add_loft(bm_fa, [Vector((0, 0, 0.025 * s)), Vector((0, 0, -fa_l * 0.55)), Vector((0, 0, -fa_l - 0.01 * s))],
                 [(arm_r * 0.92, arm_r * 0.92), (arm_r * 0.82, arm_r * 0.82), (arm_r * 0.72, arm_r * 0.68)], seg=14)
        # Connected wrist + sculpted hand
        add_ellipsoid(bm_fa, (0, -0.006 * s, -fa_l - 0.022 * s), (arm_r * 0.82, arm_r * 0.58, arm_r * 1.12), 12, 10)
        make_mesh(f"ForearmMesh_{side}", bm_fa, m_skin, parent=fa_p, subsurf=1)

    # --- Smooth Tapered Legs & Rounded Shoes (with connected ball joints!) ---
    for side, th_p, sn_p in (("L", th_l_piv, sn_l_piv), ("R", th_r_piv, sn_r_piv)):
        bm_th = bmesh.new()
        # Rounded hip ball cap tucked deeply inside pelvis/skirt
        add_ellipsoid(bm_th, (0, 0, 0.02 * s), (leg_r * 1.24, leg_r * 1.24, leg_r * 1.24), 14, 10)
        add_loft(bm_th, [Vector((0, 0, 0.08 * s)), Vector((0, 0, -th_l * 0.5)), Vector((0, 0, -th_l - 0.025 * s))],
                 [(leg_r * 1.18, leg_r * 1.18), (leg_r * 1.04, leg_r * 1.04), (leg_r * 0.90, leg_r * 0.90)], seg=14)
        make_mesh(f"ThighMesh_{side}", bm_th, m_bot, parent=th_p, subsurf=1)

        bm_sn = bmesh.new()
        # Rounded knee ball joint so walking bends never split open
        add_ellipsoid(bm_sn, (0, 0, 0.0), (leg_r * 0.98, leg_r * 0.98, leg_r * 0.98), 12, 10)
        add_loft(bm_sn, [Vector((0, 0, 0.04 * s)), Vector((0, 0, -sh_l * 0.45)), Vector((0, 0, -sh_l - 0.02 * s))],
                 [(leg_r * 0.90, leg_r * 0.90), (leg_r * 0.84, leg_r * 0.86), (leg_r * 0.68, leg_r * 0.70)], seg=14)
        make_mesh(f"ShinMesh_{side}", bm_sn, m_bot if not spec.get("skirt") else m_skin, parent=sn_p, subsurf=1)

        bm_shoe = bmesh.new()
        add_loft(bm_shoe, [Vector((0, 0.02 * s, -sh_l + 0.01 * s)), Vector((0, -0.055 * s, -sh_l - 0.005 * s)), Vector((0, -0.115 * s, -sh_l - 0.015 * s))],
                 [(leg_r * 0.90, leg_r * 0.78), (leg_r * 0.94, leg_r * 0.72), (leg_r * 0.74, leg_r * 0.48)], seg=12)
        make_mesh(f"Shoe_{side}", bm_shoe, m_shoe, parent=sn_p, subsurf=1)

    # --- Embedded NLA Animations ---
    add_nla_action(torso, "Idle", [(1, (0, 0, 0)), (25, (0.028, 0, 0)), (49, (0, 0, 0))])
    add_nla_action(head_piv, "Idle", [(1, (0, 0, 0)), (16, (0.03, 0, 0.22)), (34, (-0.02, 0, -0.22)), (49, (0, 0, 0))])
    add_nla_action(sh_l_piv, "Idle", [(1, (0, 0, 0.06)), (25, (0.04, 0, 0.09)), (49, (0, 0, 0.06))])
    add_nla_action(sh_r_piv, "Idle", [(1, (0, 0, -0.06)), (25, (0.04, 0, -0.09)), (49, (0, 0, -0.06))])

    add_nla_action(th_l_piv, "Walk", [(1, (0.50, 0, 0)), (13, (0, 0, 0)), (25, (-0.50, 0, 0)), (37, (0, 0, 0)), (49, (0.50, 0, 0))])
    add_nla_action(th_r_piv, "Walk", [(1, (-0.50, 0, 0)), (13, (0, 0, 0)), (25, (0.50, 0, 0)), (37, (0, 0, 0)), (49, (-0.50, 0, 0))])
    add_nla_action(sn_l_piv, "Walk", [(1, (0.12, 0, 0)), (13, (0.46, 0, 0)), (25, (0.08, 0, 0)), (37, (0.04, 0, 0)), (49, (0.12, 0, 0))])
    add_nla_action(sn_r_piv, "Walk", [(1, (0.08, 0, 0)), (13, (0.04, 0, 0)), (25, (0.12, 0, 0)), (37, (0.46, 0, 0)), (49, (0.08, 0, 0))])
    add_nla_action(sh_l_piv, "Walk", [(1, (-0.42, 0, 0.06)), (25, (0.42, 0, 0.06)), (49, (-0.42, 0, 0.06))])
    add_nla_action(sh_r_piv, "Walk", [(1, (0.42, 0, -0.06)), (25, (-0.42, 0, -0.06)), (49, (0.42, 0, -0.06))])
    add_nla_action(fa_l_piv, "Walk", [(1, (-0.26, 0, 0)), (25, (-0.12, 0, 0)), (49, (-0.26, 0, 0))])
    add_nla_action(fa_r_piv, "Walk", [(1, (-0.12, 0, 0)), (25, (-0.26, 0, 0)), (49, (-0.12, 0, 0))])
    add_nla_action(hips, "Walk", [(1, (0, 0, 0.04)), (13, (0.02, 0, 0)), (25, (0, 0, -0.04)), (37, (0.02, 0, 0)), (49, (0, 0, 0.04))])
    add_nla_action(head_piv, "Walk", [(1, (0, 0, -0.06)), (25, (0, 0, 0.06)), (49, (0, 0, -0.06))])

    add_nla_action(sh_r_piv, "Wave", [(1, (0, 0, -0.1)), (12, (-2.35, 0, -0.45)), (38, (-2.35, 0, -0.45)), (49, (0, 0, -0.1))])
    add_nla_action(fa_r_piv, "Wave", [(1, (0, 0, 0)), (12, (0, 0, 0.35)), (20, (0, 0, -0.35)), (28, (0, 0, 0.35)), (36, (0, 0, -0.35)), (49, (0, 0, 0))])
    add_nla_action(head_piv, "Wave", [(1, (0, 0, 0)), (16, (-0.06, 0.08, 0.18)), (34, (-0.06, -0.06, 0.12)), (49, (0, 0, 0))])

    joints = ["Root", "Hips", "Torso", "Head", "Shoulder_L", "Forearm_L", "Shoulder_R", "Forearm_R", "Thigh_L", "Shin_L", "Thigh_R", "Shin_R"]
    return root, joints, ["Idle", "Walk", "Wave"]


# ---------------------------------------------------------------------------
# Smooth Organic Quadruped Animal Builder (ZERO Cylinder Look!)
# ---------------------------------------------------------------------------

def build_animal(spec):
    clear_scene()
    aid = spec["id"]
    m_main = make_mat("Coat", spec["coat"], roughness=0.68, specular=0.42)
    m_sec = make_mat("Accent", spec["accent"], roughness=0.64, specular=0.42)
    m_dark = make_mat("Details", spec["dark"], roughness=0.38, specular=0.55)
    m_pink = make_mat("InnerEar", "#F2A6B3", roughness=0.62)
    m_sclera = make_mat("EyeWhite", "#FAFAFC", roughness=0.10, specular=0.85)
    m_iris = make_mat("EyeIris", spec.get("iris", "#2D1E14"), roughness=0.10, specular=0.90)
    m_catch = make_mat("EyeShine", "#FFFFFF", roughness=0.02, emission_hex="#FFFFFF", emission_strength=1.4)

    bx, by, bz = spec["body"]
    leg_l, leg_r, neck_l, hs = spec["leg_l"], spec["leg_r"], spec["neck_l"], spec["head_s"]
    body_z = leg_l + bz * 0.44

    root = make_pivot("Root", (0, 0, 0))
    body = make_pivot("Body", (0, 0, body_z), root)
    neck = make_pivot("Neck", (0, -by * 0.40, bz * 0.22), body)
    head = make_pivot("Head", (0, -neck_l * 0.34, neck_l * 0.80), neck)
    tail = make_pivot("Tail", (0, by * 0.46, bz * 0.22), body)

    fl = make_pivot("Leg_FL", (-bx * 0.34, -by * 0.30, -bz * 0.28), body)
    fr = make_pivot("Leg_FR", (bx * 0.34, -by * 0.30, -bz * 0.28), body)
    bl = make_pivot("Leg_BL", (-bx * 0.34, by * 0.30, -bz * 0.28), body)
    br = make_pivot("Leg_BR", (bx * 0.34, by * 0.30, -bz * 0.28), body)

    # --- Smooth Lofted Anatomical Body (Chest -> Ribcage -> Waist -> Haunches) ---
    bm_b = bmesh.new()
    waist = 0.82 if aid in ("01_dog", "02_cat", "03_horse") else 0.96
    add_loft(bm_b,
             [Vector((0, -by * 0.50, 0.04 * bz)),
              Vector((0, -by * 0.30, 0.0)),
              Vector((0, 0.0, -0.02 * bz)),
              Vector((0, by * 0.22, 0.02 * bz)),
              Vector((0, by * 0.48, 0.05 * bz))],
             [(bx * 0.34, bz * 0.36),
              (bx * 0.54, bz * 0.56),
              (bx * 0.48 * waist, bz * 0.48 * waist),
              (bx * 0.54, bz * 0.54),
              (bx * 0.34, bz * 0.36)], seg=18)
    make_mesh("BodyMesh", bm_b, m_main, parent=body, subsurf=1)

    # Species markings / fleece / mane
    bm_acc = bmesh.new()
    if aid == "05_cow":
        add_ellipsoid(bm_acc, (-bx * 0.35, -by * 0.14, bz * 0.16), (0.18, 0.28, 0.22), 14, 10)
        add_ellipsoid(bm_acc, (bx * 0.36, by * 0.18, bz * 0.12), (0.20, 0.26, 0.22), 14, 10)
        add_ellipsoid(bm_acc, (0, 0.06 * by, bz * 0.42), (0.22, 0.24, 0.10), 12, 8)
    elif aid == "01_dog":
        add_ellipsoid(bm_acc, (0, -by * 0.32, 0.0), (bx * 0.42, 0.24, bz * 0.44), 14, 10)  # fluffy chest
    elif aid == "06_llama":
        for fy in (-0.28, 0.0, 0.26):
            add_ellipsoid(bm_acc, (0, fy * by, 0.06 * bz), (bx * 0.56, 0.34 * by, bz * 0.52), 14, 10)
    if len(bm_acc.verts) > 0:
        make_mesh("BodyAccent", bm_acc, m_dark if aid == "05_cow" else m_sec, parent=body, subsurf=1)
    else:
        bm_acc.free()

    # Cow udder
    if aid == "05_cow":
        bm_ud = bmesh.new()
        add_ellipsoid(bm_ud, (0, by * 0.22, -bz * 0.42), (0.17, 0.20, 0.13), 12, 8)
        make_mesh("Udder", bm_ud, m_pink, parent=body, subsurf=1)

    # --- Smooth Curved Organic Neck (+ Horse Mane!) ---
    bm_n = bmesh.new()
    add_loft(bm_n,
             [Vector((0, 0.08 * neck_l, -0.05 * neck_l)),
              Vector((0, -0.14 * neck_l, 0.42 * neck_l)),
              Vector((0, -0.32 * neck_l, 0.85 * neck_l))],
             [(bx * 0.30, bx * 0.32), (bx * 0.24, bx * 0.26), (bx * 0.19, bx * 0.20)], seg=16)
    make_mesh("NeckMesh", bm_n, m_main, parent=neck, subsurf=1)

    if aid == "03_horse":
        bm_mn = bmesh.new()
        add_arc_tube(bm_mn,
                     [Vector((0, 0.22 * neck_l, 0.05 * neck_l)),
                      Vector((0, 0.02 * neck_l, 0.52 * neck_l)),
                      Vector((0, -0.16 * neck_l, 0.94 * neck_l))],
                     [0.09, 0.11, 0.08], seg=10)
        make_mesh("Mane", bm_mn, m_sec, parent=neck, subsurf=1)

    # --- Expressive Animal Head, Snout, Inner Ears & Layered Eyes ---
    bm_h = bmesh.new()
    snout_l = 1.18 if aid == "03_horse" else (0.58 if aid == "04_pig" else 0.78)
    add_loft(bm_h,
             [Vector((0, hs * 0.58, hs * 0.28)),
              Vector((0, hs * 0.05, hs * 0.24)),
              Vector((0, -hs * 0.55, hs * 0.08)),
              Vector((0, -hs * (0.72 + snout_l * 0.35), hs * 0.02))],
             [(hs * 0.54, hs * 0.52), (hs * 0.68, hs * 0.64),
              (hs * 0.44, hs * 0.38), (hs * (0.34 if aid == "04_pig" else 0.28), hs * 0.26)], seg=18)
    # Sculpted ears
    ear_h = hs * (0.98 if aid == "06_llama" else (0.64 if aid in ("02_cat", "03_horse") else 0.54))
    bm_ie = bmesh.new()
    for sx in (-1, 1):
        if aid in ("01_dog", "04_pig"):
            # Soft floppy curved ears
            add_arc_tube(bm_h,
                         [Vector((sx * hs * 0.52, hs * 0.18, hs * 0.64)),
                          Vector((sx * hs * 0.76, hs * 0.08, hs * 0.38)),
                          Vector((sx * hs * 0.80, 0.0, hs * 0.14))],
                         [hs * 0.16, hs * 0.19, hs * 0.12], seg=10)
        else:
            # Pointed sculpted upright ears + pink inner ear
            add_loft(bm_h,
                     [Vector((sx * hs * 0.42, hs * 0.18, hs * 0.64)),
                      Vector((sx * hs * 0.52, hs * 0.12, hs * 0.64 + ear_h * 0.55)),
                      Vector((sx * hs * 0.54, hs * 0.08, hs * 0.64 + ear_h))],
                     [(hs * 0.20, hs * 0.16), (hs * 0.14, hs * 0.12), (hs * 0.04, hs * 0.04)], seg=12)
            add_ellipsoid(bm_ie, (sx * hs * 0.49, hs * 0.04, hs * 0.64 + ear_h * 0.46), (hs * 0.08, hs * 0.04, ear_h * 0.32), 8, 6)
    make_mesh("HeadMesh", bm_h, m_main, parent=head, subsurf=1)
    if len(bm_ie.verts) > 0:
        make_mesh("InnerEars", bm_ie, m_pink, parent=head)
    else:
        bm_ie.free()

    # Nose tip / pig snout disc / cow horns
    bm_d = bmesh.new()
    ny = -hs * (0.74 + snout_l * 0.36)
    add_ellipsoid(bm_d, (0, ny, hs * 0.08), (hs * (0.28 if aid == "04_pig" else 0.18), hs * 0.10, hs * (0.20 if aid == "04_pig" else 0.14)), 12, 8)
    if aid == "05_cow":
        for sx in (-1, 1):
            add_arc_tube(bm_d,
                         [Vector((sx * hs * 0.52, hs * 0.10, hs * 0.72)),
                          Vector((sx * hs * 0.78, hs * 0.05, hs * 0.88)),
                          Vector((sx * hs * 0.84, -hs * 0.08, hs * 1.06))],
                         [0.048, 0.032, 0.012], seg=8)
    make_mesh("HeadDetails", bm_d, m_pink if aid == "04_pig" else m_dark, parent=head)

    # Expressive Animal Eyes (white sclera + dark iris + catchlight!)
    bm_sc, bm_ir, bm_ca = bmesh.new(), bmesh.new(), bmesh.new()
    for sx in (-1, 1):
        ep = Vector((sx * hs * 0.48, -hs * 0.36, hs * 0.38))
        add_ellipsoid(bm_sc, ep, (hs * 0.145, hs * 0.115, hs * 0.14), 12, 10)
        add_ellipsoid(bm_ir, ep + Vector((sx * hs * 0.05, -hs * 0.075, 0)), (hs * 0.085, hs * 0.06, hs * 0.095), 10, 8)
        add_ellipsoid(bm_ca, ep + Vector((sx * hs * 0.07, -hs * 0.115, hs * 0.04)), (hs * 0.032, hs * 0.025, hs * 0.032), 8, 6)
    make_mesh("EyeSclera", bm_sc, m_sclera, parent=head)
    make_mesh("EyeIris", bm_ir, m_iris, parent=head)
    make_mesh("EyeCatchlight", bm_ca, m_catch, parent=head)

    # --- Species-Accurate Curved Tapered Tails ---
    bm_t = bmesh.new()
    tl = spec["tail_l"]
    if aid == "01_dog":
        # Happy curved plumed golden tail
        add_arc_tube(bm_t,
                     [Vector((0, 0, 0)), Vector((0, tl * 0.35, tl * 0.25)),
                      Vector((0, tl * 0.58, tl * 0.62)), Vector((0, tl * 0.48, tl * 0.92))],
                     [0.065, 0.085, 0.075, 0.038], seg=12)
    elif aid == "02_cat":
        # Graceful slender S-curved cat tail
        add_arc_tube(bm_t,
                     [Vector((0, 0, 0)), Vector((0, tl * 0.30, tl * 0.22)),
                      Vector((0, tl * 0.38, tl * 0.64)), Vector((0, tl * 0.22, tl * 0.98)),
                      Vector((0, tl * 0.05, tl * 1.12))],
                     [0.042, 0.038, 0.036, 0.032, 0.024], seg=10)
    elif aid == "03_horse":
        # Flowing arched horse tail
        add_arc_tube(bm_t,
                     [Vector((0, 0, 0)), Vector((0, tl * 0.24, -tl * 0.12)),
                      Vector((0, tl * 0.34, -tl * 0.48)), Vector((0, tl * 0.28, -tl * 0.88))],
                     [0.085, 0.12, 0.10, 0.045], seg=12)
    elif aid == "04_pig":
        # Cute spiral corkscrew curly pig tail!
        pts = [Vector((math.sin(t * 2.2 * math.pi) * 0.06, 0.04 + t * tl * 0.8, 0.04 + math.cos(t * 2.2 * math.pi) * 0.06))
               for t in [i / 10.0 for i in range(11)]]
        add_arc_tube(bm_t, pts, [0.032 - 0.016 * (i / 10.0) for i in range(11)], seg=8)
    elif aid == "05_cow":
        # Slender curved tail with fluffy dark tuft at tip
        add_arc_tube(bm_t,
                     [Vector((0, 0, 0)), Vector((0, tl * 0.18, -tl * 0.26)),
                      Vector((0, tl * 0.22, -tl * 0.68)), Vector((0, tl * 0.18, -tl * 0.94))],
                     [0.048, 0.032, 0.028, 0.072], seg=10)
    else:  # llama
        add_arc_tube(bm_t,
                     [Vector((0, 0, 0)), Vector((0, tl * 0.52, tl * 0.18)), Vector((0, tl * 0.68, -tl * 0.22))],
                     [0.072, 0.088, 0.045], seg=10)
    make_mesh("TailMesh", bm_t, m_sec if aid in ("03_horse", "05_cow") else m_main, parent=tail, subsurf=1)

    # --- Smooth Curved Tapered Legs + Sculpted Hooves/Paws (deeply socketed!) ---
    for name, lp, is_back in (("FL", fl, False), ("FR", fr, False), ("BL", bl, True), ("BR", br, True)):
        bm_l = bmesh.new()
        bend = 0.05 * leg_l if is_back else -0.02 * leg_l
        add_ellipsoid(bm_l, (0, 0, 0.06 * leg_l), (leg_r * 1.65, leg_r * 1.75, leg_r * 1.65), 14, 10)
        add_loft(bm_l,
                 [Vector((0, 0, 0.14 * leg_l)),
                  Vector((0, bend * 0.8, -leg_l * 0.34)),
                  Vector((0, -bend * 0.5, -leg_l * 0.68)),
                  Vector((0, 0, -leg_l * 0.94))],
                 [(leg_r * 1.56, leg_r * 1.68), (leg_r * 1.08, leg_r * 1.18),
                  (leg_r * 0.84, leg_r * 0.90), (leg_r * 0.74, leg_r * 0.80)], seg=14)
        make_mesh(f"LegMesh_{name}", bm_l, m_main, parent=lp, subsurf=1)

        bm_p = bmesh.new()
        add_ellipsoid(bm_p, (0, -0.028, -leg_l * 0.94), (leg_r * 0.94, leg_r * 1.24, leg_r * 0.62), 12, 8)
        make_mesh(f"Hoof_{name}", bm_p, m_dark, parent=lp, subsurf=1)

    # --- Embedded Quadruped Animations ---
    add_nla_action(tail, "Idle", [(1, (0, 0, -0.35)), (13, (0, 0, 0.35)), (25, (0, 0, -0.35)), (37, (0, 0, 0.35)), (49, (0, 0, -0.35))])
    add_nla_action(head, "Idle", [(1, (0, 0, 0)), (18, (0.04, 0, 0.25)), (36, (-0.03, 0, -0.25)), (49, (0, 0, 0))])

    add_nla_action(fl, "Walk", [(1, (0.45, 0, 0)), (25, (-0.45, 0, 0)), (49, (0.45, 0, 0))])
    add_nla_action(br, "Walk", [(1, (0.45, 0, 0)), (25, (-0.45, 0, 0)), (49, (0.45, 0, 0))])
    add_nla_action(fr, "Walk", [(1, (-0.45, 0, 0)), (25, (0.45, 0, 0)), (49, (-0.45, 0, 0))])
    add_nla_action(bl, "Walk", [(1, (-0.45, 0, 0)), (25, (0.45, 0, 0)), (49, (-0.45, 0, 0))])
    add_nla_action(neck, "Walk", [(1, (0.05, 0, 0)), (13, (-0.04, 0, 0)), (25, (0.05, 0, 0)), (37, (-0.04, 0, 0)), (49, (0.05, 0, 0))])
    add_nla_action(tail, "Walk", [(1, (0, 0, -0.25)), (25, (0, 0, 0.25)), (49, (0, 0, -0.25))])

    add_nla_action(neck, "HeadTurn", [(1, (0, 0, 0)), (16, (0.08, 0, 0.42)), (34, (0.08, 0, -0.42)), (49, (0, 0, 0))])
    add_nla_action(head, "HeadTurn", [(1, (0, 0, 0)), (16, (0.05, 0, 0.48)), (34, (0.05, 0, -0.48)), (49, (0, 0, 0))])
    add_nla_action(tail, "HeadTurn", [(1, (0, 0, 0.3)), (25, (0, 0, -0.3)), (49, (0, 0, 0.3))])

    joints = ["Root", "Body", "Neck", "Head", "Tail", "Leg_FL", "Leg_FR", "Leg_BL", "Leg_BR"]
    return root, joints, ["Idle", "Walk", "HeadTurn"]


# ---------------------------------------------------------------------------
# All 22 Upgraded v4.0 Figure Specs (with eye iris colors & lip tones!)
# ---------------------------------------------------------------------------

MEN = [
    {"id": "01_white_man", "name": "White Man", "gender": "male", "age": "adult", "scale": 1.0,
     "skin": "#F2C9A5", "hair": "#6D4C41", "hair_style": "short", "iris": "#3B7DD8", "lips": "#C4756B",
     "top": "#1E88E5", "bottom": "#37474F", "shoes": "#3E2723", "accent": "#ECEFF1"},
    {"id": "02_indian_man", "name": "Indian Man", "gender": "male", "age": "adult", "scale": 1.0,
     "skin": "#B97A56", "hair": "#1C1C1C", "hair_style": "short", "iris": "#3E2723", "lips": "#9A5248",
     "top": "#FF8F00", "bottom": "#F5F5F0", "shoes": "#5D4037", "accent": "#FFF8E1", "kurta": True},
    {"id": "03_black_man", "name": "Black Man", "gender": "male", "age": "adult", "scale": 1.02,
     "skin": "#5C3A21", "hair": "#141414", "hair_style": "short", "iris": "#2B1B12", "lips": "#7A4338",
     "top": "#2E7D32", "bottom": "#263238", "shoes": "#ECEFF1", "accent": "#A5D6A7"},
    {"id": "04_asian_man", "name": "Asian Man", "gender": "male", "age": "adult", "scale": 0.99,
     "skin": "#E6BC98", "hair": "#1B1B1B", "hair_style": "spiky", "iris": "#2F2016", "lips": "#B96B61",
     "top": "#3949AB", "bottom": "#455A64", "shoes": "#212121", "accent": "#C5CAE9"},
]

WOMEN = [
    {"id": "01_white_woman", "name": "White Woman", "gender": "female", "age": "adult", "scale": 0.94,
     "skin": "#F5D0B5", "hair": "#C99A5B", "hair_style": "long", "iris": "#2E8B57", "lips": "#D15B62",
     "top": "#E53935", "bottom": "#37474F", "shoes": "#5D4037", "accent": "#FFCDD2", "skirt": True},
    {"id": "02_indian_woman", "name": "Indian Woman", "gender": "female", "age": "adult", "scale": 0.93,
     "skin": "#C07F59", "hair": "#181818", "hair_style": "braid", "iris": "#3B2418", "lips": "#B84755",
     "top": "#D81B60", "bottom": "#AD1457", "shoes": "#FFB300", "accent": "#FFD54F", "skirt": True, "saree_drape": True},
    {"id": "03_black_woman", "name": "Black Woman", "gender": "female", "age": "adult", "scale": 0.95,
     "skin": "#5E3B23", "hair": "#151515", "hair_style": "afro", "iris": "#2E1A12", "lips": "#8C4246",
     "top": "#00897B", "bottom": "#263238", "shoes": "#FFB300", "accent": "#B2DFDB"},
    {"id": "04_asian_woman", "name": "Asian Woman", "gender": "female", "age": "adult", "scale": 0.92,
     "skin": "#E9C3A3", "hair": "#1D1D1D", "hair_style": "bob", "iris": "#2C1D14", "lips": "#CE5C68",
     "top": "#8E24AA", "bottom": "#ECEFF1", "shoes": "#3E2723", "accent": "#E1BEE7", "skirt": True},
]

CHILDREN = [
    {"id": "01_boy_white", "name": "White Boy", "gender": "male", "age": "child", "scale": 0.66,
     "skin": "#F4CCB0", "hair": "#8D6E63", "hair_style": "spiky", "iris": "#42A5F5", "lips": "#CC746B",
     "top": "#29B6F6", "bottom": "#3949AB", "shoes": "#E53935", "accent": "#E1F5FE"},
    {"id": "02_girl_white", "name": "White Girl", "gender": "female", "age": "child", "scale": 0.64,
     "skin": "#F5D0B5", "hair": "#D4A359", "hair_style": "pigtails", "iris": "#43A047", "lips": "#D46A72",
     "top": "#FF7043", "bottom": "#FFF3E0", "shoes": "#D81B60", "accent": "#FFE0B2", "skirt": True},
    {"id": "03_boy_indian", "name": "Indian Boy", "gender": "male", "age": "child", "scale": 0.66,
     "skin": "#B97A56", "hair": "#1A1A1A", "hair_style": "short", "iris": "#3E2723", "lips": "#A4594E",
     "top": "#43A047", "bottom": "#F5F5F0", "shoes": "#5D4037", "accent": "#C8E6C9", "kurta": True},
    {"id": "04_girl_indian", "name": "Indian Girl", "gender": "female", "age": "child", "scale": 0.64,
     "skin": "#C07F59", "hair": "#181818", "hair_style": "braid", "iris": "#3B2418", "lips": "#BC5560",
     "top": "#AB47BC", "bottom": "#FFD54F", "shoes": "#AD1457", "accent": "#FFE082", "skirt": True},
    {"id": "05_boy_black", "name": "Black Boy", "gender": "male", "age": "child", "scale": 0.67,
     "skin": "#5C3A21", "hair": "#121212", "hair_style": "short", "iris": "#2A1A10", "lips": "#7D463B",
     "top": "#FFB300", "bottom": "#37474F", "shoes": "#FFFFFF", "accent": "#FFF8E1"},
    {"id": "06_girl_black", "name": "Black Girl", "gender": "female", "age": "child", "scale": 0.65,
     "skin": "#5E3B23", "hair": "#151515", "hair_style": "afro", "iris": "#2A1A10", "lips": "#8A474A",
     "top": "#EC407A", "bottom": "#455A64", "shoes": "#FFFFFF", "accent": "#F8BBD0", "skirt": True},
    {"id": "07_boy_asian", "name": "Asian Boy", "gender": "male", "age": "child", "scale": 0.65,
     "skin": "#E6BC98", "hair": "#1C1C1C", "hair_style": "short", "iris": "#2B1D14", "lips": "#BC6C64",
     "top": "#26A69A", "bottom": "#4E342E", "shoes": "#212121", "accent": "#B2DFDB"},
    {"id": "08_girl_asian", "name": "Asian Girl", "gender": "female", "age": "child", "scale": 0.63,
     "skin": "#E9C3A3", "hair": "#1B1B1B", "hair_style": "ponytail", "iris": "#2B1D14", "lips": "#CD636C",
     "top": "#FDD835", "bottom": "#5C6BC0", "shoes": "#E53935", "accent": "#FFF9C4", "skirt": True},
]

ANIMALS = [
    {"id": "01_dog", "name": "Golden Dog", "coat": "#D4A359", "accent": "#F5DEB3", "dark": "#2B2118", "iris": "#4A2E1B",
     "body": (0.42, 0.94, 0.42), "leg_l": 0.44, "leg_r": 0.068, "neck_l": 0.24, "head_s": 0.22, "tail_l": 0.42},
    {"id": "02_cat", "name": "Ginger Cat", "coat": "#E67E22", "accent": "#FDEBD0", "dark": "#3E2723", "iris": "#4CAF50",
     "body": (0.28, 0.66, 0.28), "leg_l": 0.32, "leg_r": 0.048, "neck_l": 0.16, "head_s": 0.17, "tail_l": 0.44},
    {"id": "03_horse", "name": "Bay Horse", "coat": "#7B4B2A", "accent": "#2C1B12", "dark": "#1E140E", "iris": "#2E1C12",
     "body": (0.68, 1.56, 0.68), "leg_l": 1.05, "leg_r": 0.088, "neck_l": 0.68, "head_s": 0.32, "tail_l": 0.72},
    {"id": "04_pig", "name": "Pink Pig", "coat": "#F4A6B8", "accent": "#E87A90", "dark": "#4A3136", "iris": "#2D1E18",
     "body": (0.58, 0.98, 0.56), "leg_l": 0.34, "leg_r": 0.082, "neck_l": 0.14, "head_s": 0.26, "tail_l": 0.22},
    {"id": "05_cow", "name": "Dairy Cow", "coat": "#F2F2F2", "accent": "#F8BBD0", "dark": "#212121", "iris": "#2B1D14",
     "body": (0.76, 1.50, 0.74), "leg_l": 0.88, "leg_r": 0.095, "neck_l": 0.42, "head_s": 0.34, "tail_l": 0.62},
    {"id": "06_llama", "name": "Cream Llama", "coat": "#F0E6D2", "accent": "#DCCBB0", "dark": "#5D4037", "iris": "#3A261A",
     "body": (0.56, 1.14, 0.58), "leg_l": 0.92, "leg_r": 0.082, "neck_l": 0.88, "head_s": 0.24, "tail_l": 0.26},
]


# ---------------------------------------------------------------------------
# Export & Unified Manifest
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

        bpy.ops.export_scene.gltf(
            filepath=os.path.join(folder, "asset.glb"),
            export_format="GLB",
            use_selection=True,
            export_animations=True,
            export_animation_mode="NLA_TRACKS",
            export_force_sampling=True,
        )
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
            "quality": "v4.0-smooth-subsurf",
            "palette": {"primary": colors},
            "files": {"glb": "asset.glb", "obj": "asset.obj", "mtl": "asset.mtl"},
            "rig": {"joints": joints, "animations": anims},
            "stats": stats,
        }
        with open(os.path.join(folder, "metadata.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)
        out.append(meta)
        print(f"[v4 {subgroup:<8} {i:02d}/{len(specs):02d}] {spec['id']:<18} | {stats['vertices']:>5}v | {stats['faces']:>5}f | anims={anims}")
    return out


def main():
    men = export_subgroup("men", MEN, build_humanoid)
    women = export_subgroup("women", WOMEN, build_humanoid)
    children = export_subgroup("children", CHILDREN, build_humanoid)
    animals = export_subgroup("animals", ANIMALS, build_animal)

    v2 = json.load(open(os.path.join(SCRIPT_DIR, "assets_v2.json"), encoding="utf-8"))
    all_figs = men + women + children + animals
    manifest = {
        "version": "4.0",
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
    # Update assets_v3.json too so the live viewer automatically gets v4.0 high-res stats!
    with open(os.path.join(SCRIPT_DIR, "assets_v3.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    with open(os.path.join(SCRIPT_DIR, "assets_v4.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"DONE v4.0 HIGH-QUALITY FIGURES: {manifest['counts']}")


if __name__ == "__main__":
    main()
