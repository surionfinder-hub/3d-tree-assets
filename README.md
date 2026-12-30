# 3D Assets Pack v2.0 (54 Assets)

[![Live 3D Viewer](https://img.shields.io/badge/Live_3D_Viewer-GitHub_Pages-3fb950?style=for-the-badge)](https://surionfinder-hub.github.io/3d-tree-assets/)
[![Version](https://img.shields.io/badge/Version-v2.0-orange?style=for-the-badge)](https://github.com/surionfinder-hub/3d-tree-assets/releases/tag/v2.0)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](./LICENSE)
[![Formats](https://img.shields.io/badge/Formats-GLB_%7C_OBJ_%7C_MTL-purple?style=for-the-badge)](#folder-structure)

A free, open-source collection of **54 stylized, colorful 3D assets** procedurally generated in **Blender 4.0.2** (`bpy`, `bmesh`, `mathutils`) — organized cleanly into **`trees/`**, **`terrains/`**, **`roads/`**, and **`props/`**. Ready for **Three.js**, **Godot**, **Unity**, **Unreal Engine**, and **Blender**.

👉 **[Open Live Interactive 3D Viewer (All 54 Assets)](https://surionfinder-hub.github.io/3d-tree-assets/)**

---

## Previews

### v2.0 New Assets — 10 Terrains · 8 Concrete & City Roads · 6 Props
![v2.0 Terrains, Roads & Props Preview](./v2_preview.png)

### 30 Trees Collection
![30 Procedural 3D Tree Assets Preview](./catalog_preview.png)

---

## Folder Structure
```text
3d-tree-assets/
├── trees/        # 30 unique 3D trees (tree.glb, tree.obj, tree.mtl, metadata.json)
├── terrains/     # 10 3D terrain tiles (asset.glb, asset.obj, asset.mtl, metadata.json)
├── roads/        # 8 modular 3D concrete/asphalt roads (asset.glb, asset.obj, asset.mtl, metadata.json)
├── props/        # 6 3D environment props (asset.glb, asset.obj, asset.mtl, metadata.json)
├── index.html    # Live interactive Three.js viewer (v2.0 with category tabs + grid view + GLB download)
├── assets_v2.json
├── generate_trees.py
└── generate_v2_assets.py
```

---

## Quick Usage (Three.js)
```javascript
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const loader = new GLTFLoader();
// Tree
loader.load('https://surionfinder-hub.github.io/3d-tree-assets/trees/09_sakura_cherry/tree.glb', g => scene.add(g.scene));
// Terrain
loader.load('https://surionfinder-hub.github.io/3d-tree-assets/terrains/02_white_marble/asset.glb', g => scene.add(g.scene));
// Concrete Road
loader.load('https://surionfinder-hub.github.io/3d-tree-assets/roads/01_straight_concrete_2lane/asset.glb', g => scene.add(g.scene));
```

### Run Viewer Locally
```bash
git clone https://github.com/surionfinder-hub/3d-tree-assets.git
cd 3d-tree-assets
python3 -m http.server 8765
# Open http://localhost:8765
```

---

## 1. Terrains (`terrains/` — 10 Assets)
| # | Folder | Name | Category | Verts | Faces | Size (W × D × H m) | Colors |
|---|---|---|---|---:|---:|---|---|
| 01 | [`terrains/01_lush_grass/`](./terrains/01_lush_grass) | Lush Grass Field | Terrain | 521 | 430 | 6.0 × 6.0 × 1.03 | `#4CAF50` `#7CB342` `#6D4C41` |
| 02 | [`terrains/02_white_marble/`](./terrains/02_white_marble) | White Marble Tiles | Terrain | 152 | 114 | 6.0 × 6.0 × 0.556 | `#F5F5F7` `#90A4AE` `#CFD8DC` |
| 03 | [`terrains/03_desert_sand/`](./terrains/03_desert_sand) | Desert Sand Dunes | Terrain | 537 | 610 | 6.0 × 6.0 × 0.912 | `#E9C46A` `#D4A373` `#B88B4A` |
| 04 | [`terrains/04_mountain_rock/`](./terrains/04_mountain_rock) | Mountain Granite Rock | Terrain | 353 | 402 | 6.0 × 6.0 × 1.392 | `#607D8B` `#37474F` `#558B2F` |
| 05 | [`terrains/05_snow_tundra/`](./terrains/05_snow_tundra) | Snow Tundra Ice | Terrain | 417 | 462 | 6.0 × 6.0 × 0.853 | `#F0F4F8` `#80DEEA` `#546E7A` |
| 06 | [`terrains/06_volcanic_lava/`](./terrains/06_volcanic_lava) | Volcanic Lava Basalt | Terrain | 88 | 66 | 6.0 × 6.0 × 0.65 | `#212121` `#FF5722` `#FF6D00` |
| 07 | [`terrains/07_forest_dirt/`](./terrains/07_forest_dirt) | Forest Dirt Soil | Terrain | 537 | 662 | 6.0 × 6.0 × 0.714 | `#795548` `#4E342E` `#9E9E9E` |
| 08 | [`terrains/08_cobblestone_plaza/`](./terrains/08_cobblestone_plaza) | Cobblestone Plaza | Terrain | 296 | 222 | 6.024 × 6.0 × 0.638 | `#9E9E9E` `#B0A89F` `#5D5A58` |
| 09 | [`terrains/09_shallow_water/`](./terrains/09_shallow_water) | Shallow Rippled Water | Terrain | 433 | 378 | 6.0 × 6.0 × 0.599 | `#00BCD4` `#E0F7FA` `#D7B484` |
| 10 | [`terrains/10_terracotta_tiles/`](./terrains/10_terracotta_tiles) | Terracotta Clay Tiles | Terrain | 136 | 102 | 6.0 × 6.0 × 0.59 | `#D86A42` `#E68A5C` `#8D6E63` |

## 2. Concrete & City Roads (`roads/` — 8 Assets)
| # | Folder | Name | Category | Verts | Faces | Size (W × D × H m) | Colors |
|---|---|---|---|---:|---:|---|---|
| 01 | [`roads/01_straight_concrete_2lane/`](./roads/01_straight_concrete_2lane) | Straight Concrete 2-Lane | Road | 64 | 48 | 6.0 × 6.0 × 0.39 | `#9EA4AA` `#CFD4DA` `#FFC107` |
| 02 | [`roads/02_concrete_crosswalk/`](./roads/02_concrete_crosswalk) | Concrete Crosswalk | Road | 88 | 66 | 6.0 × 6.0 × 0.39 | `#9EA4AA` `#F8F9FA` `#CFD4DA` |
| 03 | [`roads/03_concrete_curved_90/`](./roads/03_concrete_curved_90) | Curved Concrete 90° | Road | 388 | 372 | 6.0 × 6.0 × 0.38 | `#9EA4AA` `#CFD4DA` `#FFC107` |
| 04 | [`roads/04_concrete_t_junction/`](./roads/04_concrete_t_junction) | Concrete T-Junction | Road | 96 | 72 | 6.0 × 6.0 × 0.39 | `#9EA4AA` `#FFC107` `#F8F9FA` |
| 05 | [`roads/05_concrete_4way_intersection/`](./roads/05_concrete_4way_intersection) | Concrete 4-Way Crossroads | Road | 168 | 126 | 6.0 × 6.0 × 0.39 | `#9EA4AA` `#F8F9FA` `#CFD4DA` |
| 06 | [`roads/06_highway_asphalt_divider/`](./roads/06_highway_asphalt_divider) | Highway Asphalt + Divider | Road | 104 | 78 | 6.0 × 6.0 × 0.82 | `#343A40` `#CFD4DA` `#FFC107` |
| 07 | [`roads/07_cracked_old_concrete/`](./roads/07_cracked_old_concrete) | Aged Cracked Concrete | Road | 96 | 72 | 6.0 × 6.0 × 0.43 | `#8E918B` `#3B3E3B` `#FFC107` |
| 08 | [`roads/08_cobble_street_curb/`](./roads/08_cobble_street_curb) | Cobble Street + Curb | Road | 344 | 258 | 6.0 × 6.0 × 0.42 | `#7A7D80` `#CFD4DA` `#343A40` |

## 3. Environment Props (`props/` — 6 Assets)
| # | Folder | Name | Category | Verts | Faces | Size (W × D × H m) | Colors |
|---|---|---|---|---:|---:|---|---|
| 01 | [`props/01_granite_boulder/`](./props/01_granite_boulder) | Mossy Granite Boulder | Prop | 96 | 180 | 2.844 × 2.142 × 1.89 | `#78909C` `#558B2F` |
| 02 | [`props/02_park_bench/`](./props/02_park_bench) | Wooden Park Bench | Prop | 120 | 90 | 2.15 × 0.785 × 1.1 | `#A1662F` `#2B3036` |
| 03 | [`props/03_street_lamp/`](./props/03_street_lamp) | Modern Street Lamp | Prop | 64 | 42 | 1.386 × 0.56 × 4.3 | `#263238` `#FFD54F` |
| 04 | [`props/04_wooden_fence/`](./props/04_wooden_fence) | Cedar Wooden Fence | Prop | 72 | 54 | 4.24 × 0.24 × 1.525 | `#8D5A34` `#6E4323` |
| 05 | [`props/05_concrete_barrier/`](./props/05_concrete_barrier) | Concrete Highway Barrier | Prop | 48 | 36 | 3.2 × 0.68 × 1.17 | `#B8BEC4` `#FF6D00` |
| 06 | [`props/06_flower_planter/`](./props/06_flower_planter) | Concrete Flower Planter | Prop | 200 | 300 | 2.1 × 2.1 × 1.42 | `#CFD4DA` `#388E3C` `#EC407A` |

## 4. Trees (`trees/` — 30 Assets)
| # | Folder | Name | Category | Verts | Faces | Size (W × D × H m) | Colors |
|---|---|---|---|---:|---:|---|---|
| 01 | [`trees/01_royal_oak/`](./trees/01_royal_oak) | Royal Oak | Deciduous | 1260 | 1879 | 4.703 × 5.447 × 6.445 | `#2E7D32` `#388E3C` `#66BB6A` |
| 02 | [`trees/02_japanese_maple/`](./trees/02_japanese_maple) | Japanese Maple | Deciduous | 1260 | 1879 | 4.181 × 4.391 × 5.12 | `#B71C1C` `#D32F2F` `#FF5722` |
| 03 | [`trees/03_silver_birch/`](./trees/03_silver_birch) | Silver Birch | Deciduous | 1163 | 1596 | 3.455 × 4.055 × 6.802 | `#F9A825` `#FBC02D` `#FFF176` |
| 04 | [`trees/04_weeping_willow/`](./trees/04_weeping_willow) | Weeping Willow | Deciduous | 3528 | 3792 | 4.611 × 5.558 × 4.793 | `#558B2F` `#7CB342` `#AED581` |
| 05 | [`trees/05_golden_aspen/`](./trees/05_golden_aspen) | Golden Aspen | Deciduous | 1096 | 1611 | 4.566 × 5.329 × 7.226 | `#FFB300` `#FFCA28` `#FFE082` |
| 06 | [`trees/06_autumn_elm/`](./trees/06_autumn_elm) | Autumn Elm | Deciduous | 1260 | 1879 | 4.933 × 4.563 × 6.368 | `#BF360C` `#E64A19` `#FF8A65` |
| 07 | [`trees/07_copper_beech/`](./trees/07_copper_beech) | Copper Beech | Deciduous | 1260 | 1879 | 5.2 × 4.671 × 6.56 | `#4A148C` `#6A1B9A` `#8E24AA` |
| 08 | [`trees/08_linden_heartwood/`](./trees/08_linden_heartwood) | Linden Heartwood | Deciduous | 1096 | 1611 | 5.011 × 5.023 × 5.811 | `#689F38` `#8BC34A` `#C5E1A5` |
| 09 | [`trees/09_sakura_cherry/`](./trees/09_sakura_cherry) | Sakura Cherry | Flowering | 1260 | 1879 | 4.761 × 4.471 × 5.875 | `#F48FB1` `#F8BBD0` `#FCE4EC` |
| 10 | [`trees/10_jacaranda_purple/`](./trees/10_jacaranda_purple) | Jacaranda Purple | Flowering | 1260 | 1879 | 5.083 × 4.831 × 6.303 | `#7E57C2` `#9575CD` `#D1C4E9` |
| 11 | [`trees/11_royal_poinciana/`](./trees/11_royal_poinciana) | Royal Poinciana | Flowering | 1424 | 2147 | 5.619 × 6.117 × 5.329 | `#D84315` `#FF5722` `#FFAB91` |
| 12 | [`trees/12_magnolia_blossom/`](./trees/12_magnolia_blossom) | Magnolia Blossom | Flowering | 1096 | 1611 | 4.01 × 3.517 × 5.244 | `#2E7D32` `#FFF8E1` `#F8BBD0` |
| 13 | [`trees/13_wisteria_cascade/`](./trees/13_wisteria_cascade) | Wisteria Cascade | Flowering | 3066 | 3291 | 4.414 × 4.351 × 5.113 | `#7B1FA2` `#BA68C8` `#E1BEE7` |
| 14 | [`trees/14_golden_laburnum/`](./trees/14_golden_laburnum) | Golden Laburnum | Flowering | 3066 | 3291 | 4.142 × 4.156 × 4.519 | `#F57F17` `#FDD835` `#FFF59D` |
| 15 | [`trees/15_alpine_pine/`](./trees/15_alpine_pine) | Alpine Pine | Conifer | 445 | 499 | 4.218 × 4.251 × 7.855 | `#1B5E20` `#2E7D32` `#388E3C` |
| 16 | [`trees/16_blue_spruce/`](./trees/16_blue_spruce) | Blue Spruce | Conifer | 475 | 541 | 3.973 × 3.76 × 8.028 | `#006064` `#00838F` `#4DD0E1` |
| 17 | [`trees/17_giant_sequoia/`](./trees/17_giant_sequoia) | Giant Sequoia | Conifer | 546 | 591 | 4.76 × 4.76 × 10.062 | `#1B5E20` `#2E7D32` `#558B2F` |
| 18 | [`trees/18_italian_cypress/`](./trees/18_italian_cypress) | Italian Cypress | Conifer | 374 | 619 | 2.624 × 2.624 × 8.073 | `#33691E` `#558B2F` `#689F38` |
| 19 | [`trees/19_cedar_of_lebanon/`](./trees/19_cedar_of_lebanon) | Cedar of Lebanon | Conifer | 1494 | 2229 | 5.195 × 5.104 × 7.27 | `#1E4620` `#2E7D32` `#4CAF50` |
| 20 | [`trees/20_frost_fir/`](./trees/20_frost_fir) | Frost Fir | Conifer | 673 | 823 | 3.714 × 4.029 × 7.751 | `#004D40` `#00695C` |
| 21 | [`trees/21_coconut_palm/`](./trees/21_coconut_palm) | Coconut Palm | Tropical | 574 | 459 | 4.462 × 4.782 × 7.652 | `#2E7D32` `#43A047` `#66BB6A` |
| 22 | [`trees/22_date_palm/`](./trees/22_date_palm) | Date Palm | Tropical | 634 | 495 | 4.589 × 4.449 × 7.302 | `#00695C` `#00897B` `#4DB6AC` |
| 23 | [`trees/23_savanna_acacia/`](./trees/23_savanna_acacia) | Savanna Acacia | Tropical | 1260 | 1879 | 6.68 × 6.609 × 5.222 | `#689F38` `#9E9D24` `#C0CA33` |
| 24 | [`trees/24_baobab_giant/`](./trees/24_baobab_giant) | Baobab Giant | Tropical | 1446 | 2123 | 5.9 × 5.376 × 6.732 | `#33691E` `#558B2F` `#8BC34A` |
| 25 | [`trees/25_bamboo_grove/`](./trees/25_bamboo_grove) | Bamboo Grove | Tropical | 1394 | 2135 | 3.422 × 4.158 × 7.964 | `#388E3C` `#66BB6A` `#A5D6A7` |
| 26 | [`trees/26_joshua_yucca/`](./trees/26_joshua_yucca) | Joshua Yucca | Desert | 1474 | 1410 | 3.233 × 3.138 × 4.861 | `#827717` `#AFB42B` `#DCE775` |
| 27 | [`trees/27_dragon_blood_tree/`](./trees/27_dragon_blood_tree) | Dragon Blood Tree | Unique | 598 | 664 | 4.884 × 5.032 × 4.746 | `#1B5E20` `#2E7D32` `#43A047` |
| 28 | [`trees/28_bonsai_zen/`](./trees/28_bonsai_zen) | Bonsai Zen | Stylized | 366 | 425 | 4.041 × 3.192 × 4.146 | `#2E7D32` `#4CAF50` `#81C784` |
| 29 | [`trees/29_crystal_biolum/`](./trees/29_crystal_biolum) | Crystal Biolum | Fantasy | 1405 | 1323 | 4.48 × 4.793 × 5.834 | `#00BCD4` `#26C6DA` `#80DEEA` |
| 30 | [`trees/30_coral_ginkgo/`](./trees/30_coral_ginkgo) | Coral Autumn Ginkgo | Stylized | 1260 | 1879 | 4.217 × 4.319 × 6.134 | `#FF7043` `#FFAB40` `#FFD54F` |

---

## Regenerate with Blender 4.0+
```bash
blender --background --python generate_trees.py
blender --background --python generate_v2_assets.py
```

## License
Released under the [MIT License](./LICENSE). Free for personal, educational, and commercial use.
