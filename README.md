# 3D Assets Pack v5.0 (236 Total Assets)

[![Live 3D Viewer](https://img.shields.io/badge/Live_3D_Viewer-GitHub_Pages-3fb950?style=for-the-badge)](https://surionfinder-hub.github.io/3d-tree-assets/)
[![Version](https://img.shields.io/badge/Version-v5.0-orange?style=for-the-badge)](https://github.com/surionfinder-hub/3d-tree-assets/releases/tag/v5.0)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](./LICENSE)
[![Total Assets](https://img.shields.io/badge/3D_Assets-236_Models-purple?style=for-the-badge)](#folder-structure)

A complete, free, open-source **236-asset 3D library** built with **Blender 4.0.2** (`bpy`, `bmesh`, `mathutils`) — ready for **Three.js**, **Godot**, **Unity**, **Unreal Engine**, and **Blender**.

👉 **[Open Live Interactive 3D Viewer (All 236 Assets)](https://surionfinder-hub.github.io/3d-tree-assets/)**

---

## Previews

### v5.0 New — 160 Architectural 3D Buildings (with Lighting Systems)
![v5.0 Buildings Pack Preview](./buildings_preview.png)

### v4.1 Smooth Connected Figures & Animals (Expressive Faces + Animations)
![v4.1 Connected Joints Check](./joints_fixed_check.png)
![v4.0 High-Quality Figures Close-Up](./figures_v4_closeup.png)

### v2.0 Terrains, Concrete Roads & Props
![v2.0 Terrains, Roads & Props Preview](./v2_preview.png)

### v1.0 30 Procedural Trees
![30 Procedural 3D Tree Assets Preview](./catalog_preview.png)

---

## Folder Structure (236 Assets)
```text
3d-tree-assets/
├── buildings/      # 160 lit 3D buildings across 9 subfolders
├── figures/        # 22 smooth articulated & animated figures (men, women, children, animals) + movement_controller.js
├── trees/          # 30 unique colorful 3D trees
├── terrains/       # 10 3D terrain tiles (grass, marble, sand, rock, snow, lava, dirt, cobble, water, terracotta)
├── roads/          # 8 modular concrete & asphalt roads
├── props/          # 6 environment props (boulder, bench, lamp, fence, barrier, planter)
├── index.html      # Live interactive Three.js v5.0 viewer
├── assets_v5.json  # Unified manifest for all 236 assets
└── generate_*.py   # Reproducible Blender 4.0 generators
```

## Buildings Subfolders (`buildings/` — 160 Assets)
| Subfolder | Count | Category |
|---|---:|---|
| [`buildings/houses/`](./buildings/houses) | **25** | Houses |
| [`buildings/countryside/`](./buildings/countryside) | **20** | Countryside |
| [`buildings/apartments/`](./buildings/apartments) | **20** | Apartments |
| [`buildings/skyscrapers/`](./buildings/skyscrapers) | **20** | Skyscrapers |
| [`buildings/commercial/`](./buildings/commercial) | **20** | Commercial |
| [`buildings/emergency_civic/`](./buildings/emergency_civic) | **18** | Emergency Civic |
| [`buildings/towers_lights/`](./buildings/towers_lights) | **15** | Towers Lights |
| [`buildings/military_bases/`](./buildings/military_bases) | **12** | Military Bases |
| [`buildings/airport_transport/`](./buildings/airport_transport) | **10** | Airport Transport |

## Quick Regenerate (Blender 4.0+)
```bash
blender --background --python generate_trees.py
blender --background --python generate_v2_assets.py
blender --background --python generate_v4_figures.py
blender --background --python generate_v5_buildings.py
```

## License
[MIT License](./LICENSE) — free for personal, educational, and commercial use.
