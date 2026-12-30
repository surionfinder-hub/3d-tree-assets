# 3D Tree Assets Pack (30 Unique Trees)

[![Live 3D Viewer](https://img.shields.io/badge/Live_3D_Viewer-GitHub_Pages-3fb950?style=for-the-badge)](https://surionfinder-hub.github.io/3d-tree-assets/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](./LICENSE)
[![Assets](https://img.shields.io/badge/3D_Trees-30_Species-orange?style=for-the-badge)](#30-tree-catalog)
[![Formats](https://img.shields.io/badge/Formats-GLB_%7C_OBJ_%7C_MTL-purple?style=for-the-badge)](#whats-inside-each-folder)

A free, open-source collection of **30 distinct, stylized, colorful 3D tree assets** procedurally generated with **Blender 4.0.2** (`bpy`, `bmesh`, `mathutils`). Ready to drop into **Three.js**, **Godot**, **Unity**, **Unreal Engine**, **Blender**, or any glTF/OBJ pipeline.

![30 Procedural 3D Tree Assets Preview](./catalog_preview.png)

## Live Interactive 3D Viewer
Browse, search, filter by category, toggle wireframe/grid/light mode, switch instantly with arrow keys, or view **all 30 trees at once** in a 3D forest grid:

👉 **[Open Live 3D Tree Viewer](https://surionfinder-hub.github.io/3d-tree-assets/)**

### Viewer Keyboard Shortcuts
- `←` `→` / `↑` `↓` / `J` `K` — Instant switch between trees (auto-preloaded & cached)
- `G` — Toggle **All 30 Trees** forest grid view
- `Space` — Toggle auto-rotate
- `R` — Reset camera view

---

## What's Inside Each Folder
Each of the 30 folders (`01_royal_oak/` … `30_coral_ginkgo/`) contains:
| File | Description |
|---|---|
| `tree.glb` | Self-contained **glTF 2.0 binary** with embedded PBR materials & colors |
| `tree.obj` | **Wavefront OBJ** mesh geometry |
| `tree.mtl` | **Wavefront MTL** material library |
| `metadata.json` | Species name, category, style, hex color palette, dimensions, vertex/face counts |

Top-level files:
- `index.html` / `viewer.html` — Fast interactive Three.js 3D viewer
- `index.json` — Complete machine-readable manifest of all 30 trees
- `generate_trees.py` — Blender 4.0 procedural generator script
- `catalog_preview.png` — 6×5 visual preview sheet

---

## Quick Usage

### Three.js
```javascript
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const loader = new GLTFLoader();
loader.load('https://surionfinder-hub.github.io/3d-tree-assets/09_sakura_cherry/tree.glb', (gltf) => {
  scene.add(gltf.scene);
});
```

### Blender
`File → Import → glTF 2.0 (.glb/.gltf)` → select any folder's `tree.glb`.

### Godot / Unity / Unreal Engine
- **Godot 4:** Drag and drop any `tree.glb` into your project `res://` folder (native glTF 2.0 support).
- **Unity:** Import `tree.glb` using [glTFast](https://docs.unity3d.com/Packages/com.unity.cloud.gltfast@latest) or import `tree.obj` + `tree.mtl`.
- **Unreal Engine 5:** Drag and drop `tree.glb` into the Content Browser.

### Run Viewer Locally
```bash
git clone https://github.com/surionfinder-hub/3d-tree-assets.git
cd 3d-tree-assets
python3 -m http.server 8765
# Open http://localhost:8765
```

---

## 30-Tree Catalog

| # | Folder | Name | Category | Style | Vertices | Faces | Size (W × D × H m) | Foliage Colors |
|---|---|---|---|---|---:|---:|---|---|
| 01 | [`01_royal_oak/`](./01_royal_oak) | Royal Oak | Deciduous | `broadleaf` | 1260 | 1879 | 4.703 × 5.447 × 6.445 | `#2E7D32` `#388E3C` `#66BB6A` |
| 02 | [`02_japanese_maple/`](./02_japanese_maple) | Japanese Maple | Deciduous | `broadleaf` | 1260 | 1879 | 4.181 × 4.391 × 5.12 | `#B71C1C` `#D32F2F` `#FF5722` |
| 03 | [`03_silver_birch/`](./03_silver_birch) | Silver Birch | Deciduous | `birch` | 1163 | 1596 | 3.455 × 4.055 × 6.802 | `#F9A825` `#FBC02D` `#FFF176` |
| 04 | [`04_weeping_willow/`](./04_weeping_willow) | Weeping Willow | Deciduous | `willow` | 3528 | 3792 | 4.611 × 5.558 × 4.793 | `#558B2F` `#7CB342` `#AED581` |
| 05 | [`05_golden_aspen/`](./05_golden_aspen) | Golden Aspen | Deciduous | `broadleaf` | 1096 | 1611 | 4.566 × 5.329 × 7.226 | `#FFB300` `#FFCA28` `#FFE082` |
| 06 | [`06_autumn_elm/`](./06_autumn_elm) | Autumn Elm | Deciduous | `broadleaf` | 1260 | 1879 | 4.933 × 4.563 × 6.368 | `#BF360C` `#E64A19` `#FF8A65` |
| 07 | [`07_copper_beech/`](./07_copper_beech) | Copper Beech | Deciduous | `broadleaf` | 1260 | 1879 | 5.2 × 4.671 × 6.56 | `#4A148C` `#6A1B9A` `#8E24AA` |
| 08 | [`08_linden_heartwood/`](./08_linden_heartwood) | Linden Heartwood | Deciduous | `broadleaf` | 1096 | 1611 | 5.011 × 5.023 × 5.811 | `#689F38` `#8BC34A` `#C5E1A5` |
| 09 | [`09_sakura_cherry/`](./09_sakura_cherry) | Sakura Cherry | Flowering | `broadleaf` | 1260 | 1879 | 4.761 × 4.471 × 5.875 | `#F48FB1` `#F8BBD0` `#FCE4EC` |
| 10 | [`10_jacaranda_purple/`](./10_jacaranda_purple) | Jacaranda Purple | Flowering | `broadleaf` | 1260 | 1879 | 5.083 × 4.831 × 6.303 | `#7E57C2` `#9575CD` `#D1C4E9` |
| 11 | [`11_royal_poinciana/`](./11_royal_poinciana) | Royal Poinciana | Flowering | `umbrella` | 1424 | 2147 | 5.619 × 6.117 × 5.329 | `#D84315` `#FF5722` `#FFAB91` |
| 12 | [`12_magnolia_blossom/`](./12_magnolia_blossom) | Magnolia Blossom | Flowering | `broadleaf` | 1096 | 1611 | 4.01 × 3.517 × 5.244 | `#2E7D32` `#FFF8E1` `#F8BBD0` |
| 13 | [`13_wisteria_cascade/`](./13_wisteria_cascade) | Wisteria Cascade | Flowering | `willow` | 3066 | 3291 | 4.414 × 4.351 × 5.113 | `#7B1FA2` `#BA68C8` `#E1BEE7` |
| 14 | [`14_golden_laburnum/`](./14_golden_laburnum) | Golden Laburnum | Flowering | `willow` | 3066 | 3291 | 4.142 × 4.156 × 4.519 | `#F57F17` `#FDD835` `#FFF59D` |
| 15 | [`15_alpine_pine/`](./15_alpine_pine) | Alpine Pine | Conifer | `conifer` | 445 | 499 | 4.218 × 4.251 × 7.855 | `#1B5E20` `#2E7D32` `#388E3C` |
| 16 | [`16_blue_spruce/`](./16_blue_spruce) | Blue Spruce | Conifer | `conifer` | 475 | 541 | 3.973 × 3.76 × 8.028 | `#006064` `#00838F` `#4DD0E1` |
| 17 | [`17_giant_sequoia/`](./17_giant_sequoia) | Giant Sequoia | Conifer | `sequoia` | 546 | 591 | 4.76 × 4.76 × 10.062 | `#1B5E20` `#2E7D32` `#558B2F` |
| 18 | [`18_italian_cypress/`](./18_italian_cypress) | Italian Cypress | Conifer | `cypress` | 374 | 619 | 2.624 × 2.624 × 8.073 | `#33691E` `#558B2F` `#689F38` |
| 19 | [`19_cedar_of_lebanon/`](./19_cedar_of_lebanon) | Cedar of Lebanon | Conifer | `cedar` | 1494 | 2229 | 5.195 × 5.104 × 7.27 | `#1E4620` `#2E7D32` `#4CAF50` |
| 20 | [`20_frost_fir/`](./20_frost_fir) | Frost Fir | Conifer | `snow_conifer` | 673 | 823 | 3.714 × 4.029 × 7.751 | `#004D40` `#00695C` |
| 21 | [`21_coconut_palm/`](./21_coconut_palm) | Coconut Palm | Tropical | `palm` | 574 | 459 | 4.462 × 4.782 × 7.652 | `#2E7D32` `#43A047` `#66BB6A` |
| 22 | [`22_date_palm/`](./22_date_palm) | Date Palm | Tropical | `palm` | 634 | 495 | 4.589 × 4.449 × 7.302 | `#00695C` `#00897B` `#4DB6AC` |
| 23 | [`23_savanna_acacia/`](./23_savanna_acacia) | Savanna Acacia | Tropical | `umbrella` | 1260 | 1879 | 6.68 × 6.609 × 5.222 | `#689F38` `#9E9D24` `#C0CA33` |
| 24 | [`24_baobab_giant/`](./24_baobab_giant) | Baobab Giant | Tropical | `baobab` | 1446 | 2123 | 5.9 × 5.376 × 6.732 | `#33691E` `#558B2F` `#8BC34A` |
| 25 | [`25_bamboo_grove/`](./25_bamboo_grove) | Bamboo Grove | Tropical | `bamboo` | 1394 | 2135 | 3.422 × 4.158 × 7.964 | `#388E3C` `#66BB6A` `#A5D6A7` |
| 26 | [`26_joshua_yucca/`](./26_joshua_yucca) | Joshua Yucca | Desert | `joshua` | 1474 | 1410 | 3.233 × 3.138 × 4.861 | `#827717` `#AFB42B` `#DCE775` |
| 27 | [`27_dragon_blood_tree/`](./27_dragon_blood_tree) | Dragon Blood Tree | Unique | `dragon` | 598 | 664 | 4.884 × 5.032 × 4.746 | `#1B5E20` `#2E7D32` `#43A047` |
| 28 | [`28_bonsai_zen/`](./28_bonsai_zen) | Bonsai Zen | Stylized | `bonsai` | 366 | 425 | 4.041 × 3.192 × 4.146 | `#2E7D32` `#4CAF50` `#81C784` |
| 29 | [`29_crystal_biolum/`](./29_crystal_biolum) | Crystal Biolum | Fantasy | `crystal` | 1405 | 1323 | 4.48 × 4.793 × 5.834 | `#00BCD4` `#26C6DA` `#80DEEA` |
| 30 | [`30_coral_ginkgo/`](./30_coral_ginkgo) | Coral Autumn Ginkgo | Stylized | `broadleaf` | 1260 | 1879 | 4.217 × 4.319 × 6.134 | `#FF7043` `#FFAB40` `#FFD54F` |

---

## Regenerate or Customize
Requires **Blender 4.0+**:
```bash
blender --background --python generate_trees.py
```
Edit `TREE_SPECS` inside [`generate_trees.py`](./generate_trees.py) to tweak colors, heights, branch counts, canopy shapes, or add new species.

## License
Released under the [MIT License](./LICENSE). Free for personal, educational, and commercial projects.
