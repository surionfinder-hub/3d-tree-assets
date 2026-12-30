"""
Procedural 3D Assets Pack v2.0 Generator for Blender 4.0+
Creates 24 additional 3D assets organized in separate folders:
  - terrains/  (10 distinct 3D terrain tiles: grass, marble, sand, rock, snow, lava, dirt, cobble, water, terracotta)
  - roads/     (8 distinct 3D concrete/asphalt road segments: straight, crosswalk, curve, T-junction, 4-way, highway, cracked, cobble)
  - props/     (6 distinct 3D environment props: boulder, park bench, street lamp, fence, concrete barrier, flower planter)

Each asset folder contains:
  - asset.glb
  - asset.obj
  - asset.mtl
  - metadata.json
"""

import json
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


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


def make_mat(name, hex_color, roughness=0.75, metallic=0.0,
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
    if emission_hex and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_to_rgba(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.diffuse_color = rgba
    return mat


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_obj(name, bm, mat, smooth=False):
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
# Geometry Helpers
# ---------------------------------------------------------------------------

def add_box(bm, center, size, rot_z=0.0):
    mat = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def add_cylinder(bm, center, radius, depth, segments=12, rot_x=0.0, rot_y=0.0, rot_z=0.0):
    mat = (Matrix.Translation(center)
           @ Euler((rot_x, rot_y, rot_z)).to_matrix().to_4x4())
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=radius, depth=depth, matrix=mat,
    )


def add_terrain_slab(bm_top, bm_base, size=6.0, base_h=0.55, grid=14, height_fn=None):
    """Builds a solid 3D terrain tile with displaced top surface and crisp slab skirt."""
    half = size * 0.5
    top_verts = []
    for iy in range(grid + 1):
        row = []
        v = iy / grid
        y = -half + v * size
        for ix in range(grid + 1):
            u = ix / grid
            x = -half + u * size
            z = base_h + (height_fn(x, y, u, v) if height_fn else 0.0)
            row.append(bm_top.verts.new(Vector((x, y, z))))
        top_verts.append(row)

    for iy in range(grid):
        for ix in range(grid):
            bm_top.faces.new((
                top_verts[iy][ix],
                top_verts[iy][ix + 1],
                top_verts[iy + 1][ix + 1],
                top_verts[iy + 1][ix],
            ))

    # Solid soil/stone base slab underneath for clean 3D cross-section
    add_box(bm_base, Vector((0, 0, base_h * 0.5 - 0.02)), (size, size, base_h))


def add_arc_ring(bm, inner_r, outer_r, z_bot, z_top, segs=18, ang_start=0.0, ang_end=math.pi * 0.5, origin=Vector((0, 0, 0))):
    """Extruded curved quarter-ring block for 90-deg curved concrete road & curbs."""
    in_b, in_t, out_b, out_t = [], [], [], []
    for i in range(segs + 1):
        a = ang_start + (ang_end - ang_start) * (i / segs)
        ca, sa = math.cos(a), math.sin(a)
        in_b.append(bm.verts.new(origin + Vector((ca * inner_r, sa * inner_r, z_bot))))
        in_t.append(bm.verts.new(origin + Vector((ca * inner_r, sa * inner_r, z_top))))
        out_b.append(bm.verts.new(origin + Vector((ca * outer_r, sa * outer_r, z_bot))))
        out_t.append(bm.verts.new(origin + Vector((ca * outer_r, sa * outer_r, z_top))))
    for i in range(segs):
        bm.faces.new((in_t[i], out_t[i], out_t[i + 1], in_t[i + 1]))  # top
        bm.faces.new((out_b[i], in_b[i], in_b[i + 1], out_b[i + 1]))  # bottom
        bm.faces.new((out_b[i], out_b[i + 1], out_t[i + 1], out_t[i]))  # outer wall
        bm.faces.new((in_t[i], in_t[i + 1], in_b[i + 1], in_b[i]))  # inner wall
    # Caps
    bm.faces.new((in_b[0], out_b[0], out_t[0], in_t[0]))
    bm.faces.new((out_b[-1], in_b[-1], in_t[-1], out_t[-1]))


def add_icosphere(bm, center, radii, subdiv=2, noise=0.14, rng=None):
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    rx, ry, rz = radii
    for v in res["verts"]:
        p = v.co.copy()
        if rng and noise > 0:
            p *= 1.0 + rng.uniform(-noise, noise)
        v.co = Vector((p.x * rx, p.y * ry, p.z * rz)) + center


# ---------------------------------------------------------------------------
# 10 Terrains Builders
# ---------------------------------------------------------------------------

def build_terrain(spec):
    clear_scene()
    rng = random.Random(spec["seed"])
    tid = spec["id"]
    objs = []

    bm_top = bmesh.new()
    bm_base = bmesh.new()
    bm_detail = bmesh.new()

    if tid == "01_lush_grass":
        m_top = make_mat("GrassTop", "#4CAF50", roughness=0.82)
        m_base = make_mat("SoilBase", "#6D4C41", roughness=0.95)
        m_det = make_mat("GrassTufts", "#7CB342", roughness=0.78)
        add_terrain_slab(bm_top, bm_base, 6.0, 0.55, 16,
                         lambda x, y, u, v: 0.16 * math.sin(x * 0.9) * math.cos(y * 0.85) + 0.06 * math.sin(x * 2.1 + y))
        for _ in range(28):
            tx, ty = rng.uniform(-2.6, 2.6), rng.uniform(-2.6, 2.6)
            tz = 0.55 + 0.16 * math.sin(tx * 0.9) * math.cos(ty * 0.85)
            add_box(bm_detail, Vector((tx, ty, tz + 0.14)), (0.09, 0.09, rng.uniform(0.2, 0.36)), rng.uniform(0, 3.14))
        objs = [make_obj("GrassSurface", bm_top, m_top, True), make_obj("SoilBase", bm_base, m_base), make_obj("GrassTufts", bm_detail, m_det)]

    elif tid == "02_white_marble":
        m_top = make_mat("MarblePolished", "#F5F5F7", roughness=0.14, specular=0.65)
        m_base = make_mat("MarbleCore", "#CFD8DC", roughness=0.45)
        m_det = make_mat("MarbleVeins", "#90A4AE", roughness=0.22, specular=0.6)
        add_box(bm_base, Vector((0, 0, 0.22)), (6.0, 6.0, 0.44))
        # Beveled-look 3x3 marble tiles with crisp grout gaps
        tile_s = 1.92
        for r in range(3):
            for c in range(3):
                cx, cy = (c - 1) * 1.98, (r - 1) * 1.98
                add_box(bm_top, Vector((cx, cy, 0.49)), (tile_s, tile_s, 0.12))
                # Diagonal subtle vein strips
                add_box(bm_detail, Vector((cx + rng.uniform(-0.3, 0.3), cy, 0.552)),
                        (tile_s * 0.72, 0.07, 0.008), rng.uniform(-0.9, 0.9))
        objs = [make_obj("MarbleTiles", bm_top, m_top), make_obj("MarbleBase", bm_base, m_base), make_obj("MarbleVeins", bm_detail, m_det)]

    elif tid == "03_desert_sand":
        m_top = make_mat("DesertSand", "#E9C46A", roughness=0.88)
        m_base = make_mat("SandstoneBase", "#B88B4A", roughness=0.95)
        m_det = make_mat("DryPebbles", "#D4A373", roughness=0.9)
        add_terrain_slab(bm_top, bm_base, 6.0, 0.50, 18,
                         lambda x, y, u, v: 0.28 * math.sin(x * 0.85 + 0.35 * math.sin(y * 0.9)) + 0.05 * math.sin(x * 3.8))
        for _ in range(14):
            px, py = rng.uniform(-2.6, 2.6), rng.uniform(-2.6, 2.6)
            pz = 0.50 + 0.28 * math.sin(px * 0.85 + 0.35 * math.sin(py * 0.9))
            add_icosphere(bm_detail, Vector((px, py, pz + 0.04)), (rng.uniform(0.08, 0.18), rng.uniform(0.08, 0.16), 0.07), 1, 0.18, rng)
        objs = [make_obj("SandDunes", bm_top, m_top, True), make_obj("SandstoneBase", bm_base, m_base), make_obj("Pebbles", bm_detail, m_det)]

    elif tid == "04_mountain_rock":
        m_top = make_mat("GraniteRock", "#607D8B", roughness=0.92)
        m_base = make_mat("DarkSlate", "#37474F", roughness=0.96)
        m_det = make_mat("MossPatch", "#558B2F", roughness=0.86)
        add_terrain_slab(bm_top, bm_base, 6.0, 0.55, 14,
                         lambda x, y, u, v: 0.65 * math.exp(-((x - 0.5)**2 + (y + 0.4)**2) / 5.5) + 0.22 * math.sin(x * 1.4) * math.cos(y * 1.5))
        for _ in range(10):
            rx, ry = rng.uniform(-2.3, 2.3), rng.uniform(-2.3, 2.3)
            add_icosphere(bm_detail, Vector((rx, ry, 0.65 + rng.uniform(0, 0.35))), (0.35, 0.28, 0.10), 1, 0.22, rng)
        objs = [make_obj("RockSurface", bm_top, m_top, False), make_obj("SlateBase", bm_base, m_base), make_obj("Lichen", bm_detail, m_det)]

    elif tid == "05_snow_tundra":
        m_top = make_mat("FreshSnow", "#F0F4F8", roughness=0.45, specular=0.5)
        m_base = make_mat("FrozenSoil", "#546E7A", roughness=0.92)
        m_det = make_mat("IceCrystal", "#80DEEA", roughness=0.16, specular=0.7)
        add_terrain_slab(bm_top, bm_base, 6.0, 0.55, 16,
                         lambda x, y, u, v: 0.24 * math.cos(x * 0.75) * math.sin(y * 0.8 + 0.4) + 0.08 * math.sin(x * 1.9))
        for _ in range(10):
            ix, iy = rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5)
            add_icosphere(bm_detail, Vector((ix, iy, 0.62)), (rng.uniform(0.22, 0.45), rng.uniform(0.2, 0.4), 0.14), 1, 0.16, rng)
        objs = [make_obj("SnowSurface", bm_top, m_top, True), make_obj("FrozenBase", bm_base, m_base), make_obj("IceShards", bm_detail, m_det)]

    elif tid == "06_volcanic_lava":
        m_top = make_mat("BasaltCrust", "#212121", roughness=0.92)
        m_base = make_mat("ObsidianBase", "#141414", roughness=0.85)
        m_det = make_mat("MoltenLava", "#FF5722", roughness=0.25, emission_hex="#FF6D00", emission_strength=3.2)
        add_box(bm_base, Vector((0, 0, 0.22)), (6.0, 6.0, 0.44))
        # Glowing lava floor beneath cracked basalt plates
        add_box(bm_detail, Vector((0, 0, 0.46)), (5.92, 5.92, 0.08))
        # Floating polygonal basalt islands
        for r in range(3):
            for c in range(3):
                cx = (c - 1) * 1.92 + rng.uniform(-0.18, 0.18)
                cy = (r - 1) * 1.92 + rng.uniform(-0.18, 0.18)
                add_box(bm_top, Vector((cx, cy, 0.56)), (rng.uniform(1.38, 1.62), rng.uniform(1.38, 1.62), 0.18), rng.uniform(-0.15, 0.15))
        objs = [make_obj("BasaltPlates", bm_top, m_top), make_obj("ObsidianBase", bm_base, m_base), make_obj("LavaVeins", bm_detail, m_det)]

    elif tid == "07_forest_dirt":
        m_top = make_mat("ForestSoil", "#795548", roughness=0.94)
        m_base = make_mat("DeepEarth", "#4E342E", roughness=0.98)
        m_det = make_mat("PebbleStone", "#9E9E9E", roughness=0.88)
        add_terrain_slab(bm_top, bm_base, 6.0, 0.55, 16,
                         lambda x, y, u, v: 0.14 * math.sin(x * 1.1) * math.sin(y * 1.1) + 0.04 * math.cos(x * 2.8))
        for _ in range(20):
            px, py = rng.uniform(-2.6, 2.6), rng.uniform(-2.6, 2.6)
            add_icosphere(bm_detail, Vector((px, py, 0.58)), (rng.uniform(0.1, 0.24), rng.uniform(0.08, 0.2), 0.09), 1, 0.2, rng)
        objs = [make_obj("DirtSurface", bm_top, m_top, True), make_obj("DeepEarth", bm_base, m_base), make_obj("Stones", bm_detail, m_det)]

    elif tid == "08_cobblestone_plaza":
        m_top = make_mat("CobbleStone", "#9E9E9E", roughness=0.84)
        m_base = make_mat("MortarBed", "#5D5A58", roughness=0.96)
        m_det = make_mat("CobbleWarm", "#B0A89F", roughness=0.84)
        add_box(bm_base, Vector((0, 0, 0.26)), (6.0, 6.0, 0.52))
        rows, cols = 6, 6
        step = 0.96
        for r in range(rows):
            offset = 0.45 if r % 2 == 1 else 0.0
            for c in range(cols):
                cx = -2.4 + c * step + offset * 0.42
                cy = -2.4 + r * step
                if abs(cx) > 2.65:
                    continue
                target = bm_top if (r + c) % 2 == 0 else bm_detail
                add_box(target, Vector((cx, cy, 0.56 + rng.uniform(-0.015, 0.02))),
                        (0.84 + rng.uniform(-0.04, 0.02), 0.82 + rng.uniform(-0.04, 0.02), 0.12),
                        rng.uniform(-0.04, 0.04))
        objs = [make_obj("CobblesA", bm_top, m_top), make_obj("MortarBed", bm_base, m_base), make_obj("CobblesB", bm_detail, m_det)]

    elif tid == "09_shallow_water":
        m_top = make_mat("WaterRipples", "#00BCD4", roughness=0.08, specular=0.85)
        m_base = make_mat("SeaBedSand", "#D7B484", roughness=0.92)
        m_det = make_mat("FoamCrest", "#E0F7FA", roughness=0.35)
        add_box(bm_base, Vector((0, 0, 0.18)), (6.0, 6.0, 0.36))
        add_terrain_slab(bm_top, bm_detail, 6.0, 0.48, 18,
                         lambda x, y, u, v: 0.12 * math.sin(x * 1.45 + y * 0.8) * math.cos(y * 1.25))
        # Trim hidden base inside water slab
        bmesh.ops.delete(bm_detail, geom=bm_detail.verts[:], context="VERTS")
        for k in range(8):
            fx = -2.2 + k * 0.62
            fy = math.sin(k * 1.3) * 1.4
            add_box(bm_detail, Vector((fx, fy, 0.56)), (0.55, 0.10, 0.03), 0.35)
        objs = [make_obj("WaterSurface", bm_top, m_top, True), make_obj("SeaBed", bm_base, m_base), make_obj("WaveFoam", bm_detail, m_det)]

    elif tid == "10_terracotta_tiles":
        m_top = make_mat("Terracotta", "#D86A42", roughness=0.68)
        m_base = make_mat("GroutClay", "#8D6E63", roughness=0.92)
        m_det = make_mat("TerracottaLight", "#E68A5C", roughness=0.64)
        add_box(bm_base, Vector((0, 0, 0.25)), (6.0, 6.0, 0.50))
        for r in range(4):
            for c in range(4):
                cx = -2.22 + c * 1.48
                cy = -2.22 + r * 1.48
                target = bm_top if (r + c) % 2 == 0 else bm_detail
                add_box(target, Vector((cx, cy, 0.54)), (1.38, 1.38, 0.10))
        objs = [make_obj("TerracottaA", bm_top, m_top), make_obj("Grout", bm_base, m_base), make_obj("TerracottaB", bm_detail, m_det)]

    return objs


# ---------------------------------------------------------------------------
# 8 Concrete & City Road Builders
# ---------------------------------------------------------------------------

def build_road(spec):
    clear_scene()
    rng = random.Random(spec["seed"])
    rid = spec["id"]

    m_conc = make_mat("ConcreteRoad", "#9EA4AA", roughness=0.82)
    m_asph = make_mat("Asphalt", "#343A40", roughness=0.88)
    m_curb = make_mat("SidewalkConcrete", "#CFD4DA", roughness=0.78)
    m_paint = make_mat("RoadPaint", "#F8F9FA", roughness=0.55)
    m_yellow = make_mat("YellowPaint", "#FFC107", roughness=0.55)

    bm_road = bmesh.new()
    bm_curb = bmesh.new()
    bm_paint = bmesh.new()
    bm_extra = bmesh.new()

    if rid == "01_straight_concrete_2lane":
        add_box(bm_road, Vector((0, 0, 0.12)), (6.0, 6.0, 0.24))
        # Sidewalks left/right
        add_box(bm_curb, Vector((-2.4, 0, 0.22)), (1.2, 6.0, 0.34))
        add_box(bm_curb, Vector((2.4, 0, 0.22)), (1.2, 6.0, 0.34))
        # Dashed center line
        for y in (-2.0, 0.0, 2.0):
            add_box(bm_extra, Vector((0, y, 0.248)), (0.14, 1.15, 0.016))
        # Edge white lines
        add_box(bm_paint, Vector((-1.62, 0, 0.248)), (0.10, 5.95, 0.016))
        add_box(bm_paint, Vector((1.62, 0, 0.248)), (0.10, 5.95, 0.016))
        return [make_obj("RoadDeck", bm_road, m_conc), make_obj("Sidewalks", bm_curb, m_curb),
                make_obj("WhiteLines", bm_paint, m_paint), make_obj("CenterStripe", bm_extra, m_yellow)]

    elif rid == "02_concrete_crosswalk":
        add_box(bm_road, Vector((0, 0, 0.12)), (6.0, 6.0, 0.24))
        add_box(bm_curb, Vector((-2.4, 0, 0.22)), (1.2, 6.0, 0.34))
        add_box(bm_curb, Vector((2.4, 0, 0.22)), (1.2, 6.0, 0.34))
        # Zebra stripes
        for i in range(6):
            x = -1.4 + i * 0.56
            add_box(bm_paint, Vector((x, 0, 0.248)), (0.34, 2.2, 0.018))
        # Stop bars
        add_box(bm_paint, Vector((0, -1.65, 0.248)), (3.4, 0.20, 0.018))
        add_box(bm_paint, Vector((0, 1.65, 0.248)), (3.4, 0.20, 0.018))
        return [make_obj("RoadDeck", bm_road, m_conc), make_obj("Sidewalks", bm_curb, m_curb),
                make_obj("ZebraStripes", bm_paint, m_paint)]

    elif rid == "03_concrete_curved_90":
        origin = Vector((-3.0, -3.0, 0.0))
        add_box(bm_curb, Vector((0, 0, 0.08)), (6.0, 6.0, 0.16))
        add_arc_ring(bm_road, 1.2, 4.8, 0.0, 0.24, segs=22, origin=origin)
        add_arc_ring(bm_curb, 0.05, 1.2, 0.0, 0.38, segs=18, origin=origin)
        add_arc_ring(bm_curb, 4.8, 6.0, 0.0, 0.38, segs=24, origin=origin)
        # Center dashed arc markings
        for k in range(4):
            a0 = 0.12 + k * 0.37
            a1 = a0 + 0.20
            add_arc_ring(bm_extra, 2.93, 3.07, 0.24, 0.258, segs=6, ang_start=a0, ang_end=a1, origin=origin)
        return [make_obj("CurvedRoad", bm_road, m_conc), make_obj("CurvedCurbs", bm_curb, m_curb),
                make_obj("CenterArc", bm_extra, m_yellow)]

    elif rid == "04_concrete_t_junction":
        add_box(bm_road, Vector((0, 0, 0.12)), (6.0, 6.0, 0.24))
        # Continuous sidewalk on left edge, corner pads on right edge
        add_box(bm_curb, Vector((-2.4, 0, 0.22)), (1.2, 6.0, 0.34))
        add_box(bm_curb, Vector((2.4, -2.4, 0.22)), (1.2, 1.2, 0.34))
        add_box(bm_curb, Vector((2.4, 2.4, 0.22)), (1.2, 1.2, 0.34))
        # Center stripes along main axis + side turn
        add_box(bm_extra, Vector((0, -2.0, 0.248)), (0.14, 1.2, 0.016))
        add_box(bm_extra, Vector((0, 2.0, 0.248)), (0.14, 1.2, 0.016))
        add_box(bm_extra, Vector((2.0, 0, 0.248)), (1.2, 0.14, 0.016))
        # Crosswalk on branch
        for i in range(5):
            y = -1.2 + i * 0.6
            add_box(bm_paint, Vector((1.65, y, 0.248)), (0.75, 0.28, 0.016))
        return [make_obj("TJunctionDeck", bm_road, m_conc), make_obj("CornerSidewalks", bm_curb, m_curb),
                make_obj("WhiteCross", bm_paint, m_paint), make_obj("CenterYellow", bm_extra, m_yellow)]

    elif rid == "05_concrete_4way_intersection":
        add_box(bm_road, Vector((0, 0, 0.12)), (6.0, 6.0, 0.24))
        # 4 corner sidewalks
        for sx in (-2.4, 2.4):
            for sy in (-2.4, 2.4):
                add_box(bm_curb, Vector((sx, sy, 0.22)), (1.2, 1.2, 0.34))
        # Crosswalks on all 4 sides
        for s in (-1.65, 1.65):
            for i in range(4):
                off = -0.95 + i * 0.63
                add_box(bm_paint, Vector((off, s, 0.248)), (0.32, 0.72, 0.016))
                add_box(bm_paint, Vector((s, off, 0.248)), (0.72, 0.32, 0.016))
        return [make_obj("IntersectionDeck", bm_road, m_conc), make_obj("CornerPads", bm_curb, m_curb),
                make_obj("Crosswalks", bm_paint, m_paint)]

    elif rid == "06_highway_asphalt_divider":
        add_box(bm_road, Vector((0, 0, 0.12)), (6.0, 6.0, 0.24))
        # Concrete Jersey center barrier
        add_box(bm_curb, Vector((0, 0, 0.36)), (0.42, 6.0, 0.34))
        add_box(bm_curb, Vector((0, 0, 0.64)), (0.24, 6.0, 0.36))
        # Side shoulder curbs
        add_box(bm_curb, Vector((-2.8, 0, 0.22)), (0.4, 6.0, 0.30))
        add_box(bm_curb, Vector((2.8, 0, 0.22)), (0.4, 6.0, 0.30))
        # Lane stripes
        for lx in (-1.4, 1.4):
            for ly in (-1.9, 0.0, 1.9):
                add_box(bm_paint, Vector((lx, ly, 0.248)), (0.11, 1.0, 0.016))
        # Yellow edge lines near barrier
        add_box(bm_extra, Vector((-0.36, 0, 0.248)), (0.09, 5.95, 0.016))
        add_box(bm_extra, Vector((0.36, 0, 0.248)), (0.09, 5.95, 0.016))
        return [make_obj("HighwayAsphalt", bm_road, m_asph), make_obj("ConcreteDivider", bm_curb, m_curb),
                make_obj("LaneStripes", bm_paint, m_paint), make_obj("YellowEdges", bm_extra, m_yellow)]

    elif rid == "07_cracked_old_concrete":
        m_old = make_mat("AgedConcrete", "#8E918B", roughness=0.92)
        m_crack = make_mat("TarCrack", "#3B3E3B", roughness=0.96)
        add_box(bm_extra, Vector((0, 0, 0.11)), (6.0, 6.0, 0.22))
        # Weathered slab blocks with expansion joints
        for r in range(3):
            for c in range(2):
                cx = -1.45 + c * 2.90 + rng.uniform(-0.04, 0.04)
                cy = -1.96 + r * 1.96 + rng.uniform(-0.04, 0.04)
                add_box(bm_road, Vector((cx, cy, 0.24 + rng.uniform(-0.015, 0.015))),
                        (2.80, 1.86, 0.10), rng.uniform(-0.012, 0.012))
        # Cracked curbs
        add_box(bm_curb, Vector((-2.65, 0, 0.28)), (0.7, 5.9, 0.30))
        add_box(bm_curb, Vector((2.65, 0, 0.28)), (0.7, 5.9, 0.30))
        # Worn faded yellow center
        for y in (-1.8, 0.2, 2.0):
            add_box(bm_paint, Vector((0, y, 0.302)), (0.12, 0.85, 0.014))
        return [make_obj("OldSlabs", bm_road, m_old), make_obj("AgedCurbs", bm_curb, m_curb),
                make_obj("Joints", bm_extra, m_crack), make_obj("FadedStripe", bm_paint, m_yellow)]

    elif rid == "08_cobble_street_curb":
        m_stone = make_mat("StreetCobble", "#7A7D80", roughness=0.86)
        add_box(bm_extra, Vector((0, 0, 0.10)), (6.0, 6.0, 0.20))
        # Concrete raised sidewalks
        add_box(bm_curb, Vector((-2.35, 0, 0.24)), (1.3, 6.0, 0.36))
        add_box(bm_curb, Vector((2.35, 0, 0.24)), (1.3, 6.0, 0.36))
        # Cobble bricks down the roadbed
        for r in range(8):
            off = 0.28 if r % 2 else 0.0
            for c in range(5):
                cx = -1.32 + c * 0.66 + off * 0.35
                cy = -2.55 + r * 0.72
                if abs(cx) > 1.52:
                    continue
                add_box(bm_road, Vector((cx, cy, 0.22 + rng.uniform(-0.01, 0.012))), (0.58, 0.62, 0.09))
        return [make_obj("StreetCobbles", bm_road, m_stone), make_obj("ConcreteSidewalks", bm_curb, m_curb),
                make_obj("MortarBase", bm_extra, m_asph)]


# ---------------------------------------------------------------------------
# 6 Environment Props Builders
# ---------------------------------------------------------------------------

def build_prop(spec):
    clear_scene()
    rng = random.Random(spec["seed"])
    pid = spec["id"]

    if pid == "01_granite_boulder":
        m_rock = make_mat("Granite", "#78909C", roughness=0.90)
        m_moss = make_mat("BoulderMoss", "#558B2F", roughness=0.85)
        bm_r, bm_m = bmesh.new(), bmesh.new()
        add_icosphere(bm_r, Vector((0, 0, 0.75)), (1.25, 0.98, 0.85), 2, 0.22, rng)
        add_icosphere(bm_r, Vector((0.88, 0.35, 0.42)), (0.62, 0.55, 0.46), 2, 0.22, rng)
        add_icosphere(bm_m, Vector((-0.15, -0.05, 1.48)), (0.68, 0.55, 0.16), 1, 0.2, rng)
        return [make_obj("Boulder", bm_r, m_rock), make_obj("MossCap", bm_m, m_moss)]

    elif pid == "02_park_bench":
        m_wood = make_mat("BenchWood", "#A1662F", roughness=0.72)
        m_iron = make_mat("CastIron", "#2B3036", roughness=0.45, metallic=0.75)
        bm_w, bm_i = bmesh.new(), bmesh.new()
        # Seat slats
        for s in range(4):
            add_box(bm_w, Vector((0, -0.24 + s * 0.16, 0.48)), (2.15, 0.12, 0.055))
        # Backrest slats
        for s in range(3):
            add_box(bm_w, Vector((0, -0.38 - s * 0.04, 0.72 + s * 0.16)), (2.15, 0.05, 0.12))
        # Iron legs & armrests
        for sx in (-0.88, 0.88):
            add_box(bm_i, Vector((sx, -0.22, 0.24)), (0.08, 0.08, 0.48))
            add_box(bm_i, Vector((sx, 0.22, 0.24)), (0.08, 0.08, 0.48))
            add_box(bm_i, Vector((sx, -0.38, 0.76)), (0.08, 0.08, 0.68))
            add_box(bm_i, Vector((sx, 0.0, 0.66)), (0.08, 0.56, 0.05))
        return [make_obj("BenchWood", bm_w, m_wood), make_obj("BenchFrame", bm_i, m_iron)]

    elif pid == "03_street_lamp":
        m_pole = make_mat("LampMetal", "#263238", roughness=0.38, metallic=0.82)
        m_glow = make_mat("LampGlow", "#FFF3C4", roughness=0.15, emission_hex="#FFD54F", emission_strength=3.5)
        bm_p, bm_g = bmesh.new(), bmesh.new()
        add_cylinder(bm_p, Vector((0, 0, 0.18)), 0.28, 0.36, 10)
        add_cylinder(bm_p, Vector((0, 0, 2.25)), 0.09, 4.1, 10)
        add_box(bm_p, Vector((0.45, 0, 4.25)), (0.95, 0.12, 0.10))
        add_box(bm_p, Vector((0.88, 0, 4.18)), (0.48, 0.28, 0.10))
        add_box(bm_g, Vector((0.88, 0, 4.10)), (0.36, 0.20, 0.08))
        return [make_obj("LampPole", bm_p, m_pole), make_obj("LampLight", bm_g, m_glow)]

    elif pid == "04_wooden_fence":
        m_wood = make_mat("CedarFence", "#8D5A34", roughness=0.82)
        m_cap = make_mat("FenceCap", "#6E4323", roughness=0.88)
        bm_w, bm_c = bmesh.new(), bmesh.new()
        for x in (-2.0, 0.0, 2.0):
            add_box(bm_w, Vector((x, 0, 0.72)), (0.18, 0.18, 1.44))
            add_box(bm_c, Vector((x, 0, 1.48)), (0.24, 0.24, 0.09))
        for z in (0.45, 0.92, 1.24):
            add_box(bm_w, Vector((0, 0, z)), (4.1, 0.07, 0.14))
        return [make_obj("FenceRails", bm_w, m_wood), make_obj("FenceCaps", bm_c, m_cap)]

    elif pid == "05_concrete_barrier":
        m_conc = make_mat("BarrierConcrete", "#B8BEC4", roughness=0.82)
        m_stripe = make_mat("HazardOrange", "#FF6D00", roughness=0.55)
        bm_c, bm_s = bmesh.new(), bmesh.new()
        add_box(bm_c, Vector((0, 0, 0.18)), (3.2, 0.68, 0.36))
        add_box(bm_c, Vector((0, 0, 0.62)), (3.2, 0.42, 0.56))
        add_box(bm_c, Vector((0, 0, 1.02)), (3.2, 0.26, 0.30))
        for x in (-1.0, 0.0, 1.0):
            add_box(bm_s, Vector((x, 0, 1.02)), (0.34, 0.29, 0.18))
        return [make_obj("ConcreteBarrier", bm_c, m_conc), make_obj("HazardStripes", bm_s, m_stripe)]

    elif pid == "06_flower_planter":
        m_conc = make_mat("PlanterStone", "#CFD4DA", roughness=0.76)
        m_soil = make_mat("PlanterSoil", "#5D4037", roughness=0.95)
        m_leaf = make_mat("PlanterLeaf", "#388E3C", roughness=0.72)
        m_flw = make_mat("PlanterBloom", "#EC407A", roughness=0.58)
        bm_c, bm_s, bm_l, bm_f = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
        add_cylinder(bm_c, Vector((0, 0, 0.42)), 1.05, 0.84, 8)
        add_cylinder(bm_s, Vector((0, 0, 0.81)), 0.86, 0.12, 8)
        for i in range(6):
            a = 2 * math.pi * i / 6
            pos = Vector((math.cos(a) * 0.42, math.sin(a) * 0.42, 0.96))
            add_icosphere(bm_l, pos, (0.28, 0.24, 0.22), 1, 0.2, rng)
            add_icosphere(bm_f, pos + Vector((0, 0, 0.18)), (0.14, 0.14, 0.12), 1, 0.15, rng)
        add_icosphere(bm_l, Vector((0, 0, 1.05)), (0.36, 0.34, 0.28), 1, 0.18, rng)
        add_icosphere(bm_f, Vector((0, 0, 1.28)), (0.18, 0.18, 0.14), 1, 0.12, rng)
        return [make_obj("PlanterBox", bm_c, m_conc), make_obj("Soil", bm_s, m_soil),
                make_obj("Leaves", bm_l, m_leaf), make_obj("Blooms", bm_f, m_flw)]


# ---------------------------------------------------------------------------
# Catalog Specs
# ---------------------------------------------------------------------------

TERRAINS = [
    {"id": "01_lush_grass", "name": "Lush Grass Field", "category": "Terrain", "colors": ["#4CAF50", "#7CB342", "#6D4C41"], "seed": 201},
    {"id": "02_white_marble", "name": "White Marble Tiles", "category": "Terrain", "colors": ["#F5F5F7", "#90A4AE", "#CFD8DC"], "seed": 202},
    {"id": "03_desert_sand", "name": "Desert Sand Dunes", "category": "Terrain", "colors": ["#E9C46A", "#D4A373", "#B88B4A"], "seed": 203},
    {"id": "04_mountain_rock", "name": "Mountain Granite Rock", "category": "Terrain", "colors": ["#607D8B", "#37474F", "#558B2F"], "seed": 204},
    {"id": "05_snow_tundra", "name": "Snow Tundra Ice", "category": "Terrain", "colors": ["#F0F4F8", "#80DEEA", "#546E7A"], "seed": 205},
    {"id": "06_volcanic_lava", "name": "Volcanic Lava Basalt", "category": "Terrain", "colors": ["#212121", "#FF5722", "#FF6D00"], "seed": 206},
    {"id": "07_forest_dirt", "name": "Forest Dirt Soil", "category": "Terrain", "colors": ["#795548", "#4E342E", "#9E9E9E"], "seed": 207},
    {"id": "08_cobblestone_plaza", "name": "Cobblestone Plaza", "category": "Terrain", "colors": ["#9E9E9E", "#B0A89F", "#5D5A58"], "seed": 208},
    {"id": "09_shallow_water", "name": "Shallow Rippled Water", "category": "Terrain", "colors": ["#00BCD4", "#E0F7FA", "#D7B484"], "seed": 209},
    {"id": "10_terracotta_tiles", "name": "Terracotta Clay Tiles", "category": "Terrain", "colors": ["#D86A42", "#E68A5C", "#8D6E63"], "seed": 210},
]

ROADS = [
    {"id": "01_straight_concrete_2lane", "name": "Straight Concrete 2-Lane", "category": "Road", "colors": ["#9EA4AA", "#CFD4DA", "#FFC107"], "seed": 301},
    {"id": "02_concrete_crosswalk", "name": "Concrete Crosswalk", "category": "Road", "colors": ["#9EA4AA", "#F8F9FA", "#CFD4DA"], "seed": 302},
    {"id": "03_concrete_curved_90", "name": "Curved Concrete 90°", "category": "Road", "colors": ["#9EA4AA", "#CFD4DA", "#FFC107"], "seed": 303},
    {"id": "04_concrete_t_junction", "name": "Concrete T-Junction", "category": "Road", "colors": ["#9EA4AA", "#FFC107", "#F8F9FA"], "seed": 304},
    {"id": "05_concrete_4way_intersection", "name": "Concrete 4-Way Crossroads", "category": "Road", "colors": ["#9EA4AA", "#F8F9FA", "#CFD4DA"], "seed": 305},
    {"id": "06_highway_asphalt_divider", "name": "Highway Asphalt + Divider", "category": "Road", "colors": ["#343A40", "#CFD4DA", "#FFC107"], "seed": 306},
    {"id": "07_cracked_old_concrete", "name": "Aged Cracked Concrete", "category": "Road", "colors": ["#8E918B", "#3B3E3B", "#FFC107"], "seed": 307},
    {"id": "08_cobble_street_curb", "name": "Cobble Street + Curb", "category": "Road", "colors": ["#7A7D80", "#CFD4DA", "#343A40"], "seed": 308},
]

PROPS = [
    {"id": "01_granite_boulder", "name": "Mossy Granite Boulder", "category": "Prop", "colors": ["#78909C", "#558B2F"], "seed": 401},
    {"id": "02_park_bench", "name": "Wooden Park Bench", "category": "Prop", "colors": ["#A1662F", "#2B3036"], "seed": 402},
    {"id": "03_street_lamp", "name": "Modern Street Lamp", "category": "Prop", "colors": ["#263238", "#FFD54F"], "seed": 403},
    {"id": "04_wooden_fence", "name": "Cedar Wooden Fence", "category": "Prop", "colors": ["#8D5A34", "#6E4323"], "seed": 404},
    {"id": "05_concrete_barrier", "name": "Concrete Highway Barrier", "category": "Prop", "colors": ["#B8BEC4", "#FF6D00"], "seed": 405},
    {"id": "06_flower_planter", "name": "Concrete Flower Planter", "category": "Prop", "colors": ["#CFD4DA", "#388E3C", "#EC407A"], "seed": 406},
]


def compute_stats(objs):
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    tv = tf = 0
    for obj in objs:
        m = obj.data
        tv += len(m.vertices)
        tf += len(m.polygons)
        for v in m.vertices:
            co = obj.matrix_world @ v.co
            min_v.x, min_v.y, min_v.z = min(min_v.x, co.x), min(min_v.y, co.y), min(min_v.z, co.z)
            max_v.x, max_v.y, max_v.z = max(max_v.x, co.x), max(max_v.y, co.y), max(max_v.z, co.z)
    dims = max_v - min_v
    return {"vertices": tv, "faces": tf, "dimensions_m": [round(dims.x, 3), round(dims.y, 3), round(dims.z, 3)]}


def export_group(group_name, specs, builder_fn):
    out_entries = []
    group_dir = os.path.join(SCRIPT_DIR, group_name)
    os.makedirs(group_dir, exist_ok=True)
    for i, spec in enumerate(specs, start=1):
        objs = builder_fn(spec)
        folder = os.path.join(group_dir, spec["id"])
        os.makedirs(folder, exist_ok=True)

        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]

        bpy.ops.export_scene.gltf(filepath=os.path.join(folder, "asset.glb"), export_format="GLB", use_selection=True, export_apply=True)
        bpy.ops.wm.obj_export(filepath=os.path.join(folder, "asset.obj"), export_selected_objects=True, export_materials=True)

        stats = compute_stats(objs)
        meta = {
            "id": spec["id"],
            "path": f"{group_name}/{spec['id']}",
            "name": spec["name"],
            "group": group_name,
            "category": spec["category"],
            "palette": {"primary": spec["colors"]},
            "files": {"glb": "asset.glb", "obj": "asset.obj", "mtl": "asset.mtl"},
            "stats": stats,
        }
        with open(os.path.join(folder, "metadata.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)
        out_entries.append(meta)
        print(f"[{group_name} {i:02d}/{len(specs):02d}] {spec['id']:<30} | {stats['vertices']:>4}v | {stats['faces']:>4}f | {stats['dimensions_m']} m")
    return out_entries


def main():
    t_entries = export_group("terrains", TERRAINS, build_terrain)
    r_entries = export_group("roads", ROADS, build_road)
    p_entries = export_group("props", PROPS, build_prop)

    # Combine with existing 30 trees into unified assets_v2.json
    trees_index = json.load(open(os.path.join(SCRIPT_DIR, "index.json"), encoding="utf-8"))
    tree_entries = []
    for t in trees_index["trees"]:
        tree_entries.append({
            "id": t["id"],
            "path": t["id"],
            "name": t["name"],
            "group": "trees",
            "category": t["category"],
            "palette": {"primary": t["palette"]["foliage"]},
            "files": t["files"],
            "stats": t["stats"],
        })

    manifest = {
        "version": "2.0",
        "counts": {
            "trees": len(tree_entries),
            "terrains": len(t_entries),
            "roads": len(r_entries),
            "props": len(p_entries),
            "total": len(tree_entries) + len(t_entries) + len(r_entries) + len(p_entries),
        },
        "assets": tree_entries + t_entries + r_entries + p_entries,
    }
    with open(os.path.join(SCRIPT_DIR, "assets_v2.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"DONE v2.0: {manifest['counts']}")


if __name__ == "__main__":
    main()
