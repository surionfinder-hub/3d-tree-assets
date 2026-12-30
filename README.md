# 3D Assets Pack v4.0 (76 Assets — High-Quality Smooth Figures)

[![Live 3D Viewer](https://img.shields.io/badge/Live_3D_Viewer-GitHub_Pages-3fb950?style=for-the-badge)](https://surionfinder-hub.github.io/3d-tree-assets/)
[![Version](https://img.shields.io/badge/Version-v4.0-orange?style=for-the-badge)](https://github.com/surionfinder-hub/3d-tree-assets/releases/tag/v4.0)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](./LICENSE)
[![Formats](https://img.shields.io/badge/Formats-GLB_%7C_OBJ_%7C_MTL-purple?style=for-the-badge)](#folder-structure)

A free, open-source collection of **76 stylized, colorful 3D assets** procedurally built with **Blender 4.0.2** — including **22 articulated, animated 3D figures** (`men/`, `women/`, `children/`, `animals/`) with **hierarchical joint rigs**, **embedded glTF animations**, and a reusable JavaScript **`FigureController`**.

👉 **[Open Live Interactive 3D Viewer (All 76 Assets + Live Animations)](https://surionfinder-hub.github.io/3d-tree-assets/)**

---

## Previews

### v4.0 High-Quality Upgrade — Expressive Faces, Layered Hair & Smooth Organic Animals
![v4.0 High-Quality Figures Close-Up](./figures_v4_closeup.png)

### v3.0 Articulated & Animated 3D Figures Overview
![v3.0 Articulated Figures Preview](./figures_preview.png)

### v2.0 — 10 Terrains · 8 Concrete & City Roads · 6 Props
![v2.0 Terrains, Roads & Props Preview](./v2_preview.png)

### v1.0 — 30 Procedural Trees
![30 Procedural 3D Tree Assets Preview](./catalog_preview.png)

---

## Folder Structure
```text
3d-tree-assets/
├── figures/                  # 22 articulated & animated 3D figures
│   ├── men/                  # 4 men (white, indian, black, asian)
│   ├── women/                # 4 women (white, indian, black, asian)
│   ├── children/             # 8 children (4 boys + 4 girls)
│   ├── animals/              # 6 animals (dog, cat, horse, pig, cow, llama)
│   ├── movement_controller.js# Reusable Three.js movement & head-turn controller
│   └── README.md             # Rig joint hierarchy & code snippets
├── trees/                    # 30 unique 3D trees
├── terrains/                 # 10 3D terrain tiles
├── roads/                    # 8 modular concrete/asphalt roads
├── props/                    # 6 environment props
├── index.html / viewer.html  # Live interactive Three.js v3.0 viewer
├── assets_v3.json            # Unified manifest for all 76 assets
├── generate_trees.py
├── generate_v2_assets.py
└── generate_v3_figures.py
```

---

## Animated Figure Movement System (`figures/movement_controller.js`)
Every figure `.glb` contains **named joint pivots** and **3 embedded glTF animation clips**:
- **Humans (`men/`, `women/`, `children/`):** `Idle`, `Walk`, `Wave`
- **Animals (`animals/`):** `Idle`, `Walk`, `HeadTurn`

```javascript
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { FigureController } from 'https://surionfinder-hub.github.io/3d-tree-assets/figures/movement_controller.js';

const loader = new GLTFLoader();
let ctrl;
loader.load('https://surionfinder-hub.github.io/3d-tree-assets/figures/men/02_indian_man/asset.glb', (gltf) => {
  scene.add(gltf.scene);
  ctrl = new FigureController(gltf);
  ctrl.play('Walk');         // 'Idle' | 'Walk' | 'Wave' | 'HeadTurn'
  ctrl.setHeadTurn(25, 0);   // Turn head left/right in degrees
  ctrl.setSpeed(1.2);        // Playback speed multiplier
});
// Inside render loop: ctrl?.update(clock.getDelta());
```

---

## Catalog Summary

### Men (`figures/men/` — 4)
| # | Folder | Name | Verts | Faces | Size (W × D × H m) | Animations |
|---|---|---|---|---:|---|---|
| 01 | [`figures/men/01_white_man/`](./figures/men/01_white_man) | White Man | 2476 | 2684 | 0.568 × 1.039 × 1.803 | Idle, Walk, Wave |
| 02 | [`figures/men/02_indian_man/`](./figures/men/02_indian_man) | Indian Man | 2504 | 2700 | 0.568 × 1.039 × 1.803 | Idle, Walk, Wave |
| 03 | [`figures/men/03_black_man/`](./figures/men/03_black_man) | Black Man | 2476 | 2684 | 0.579 × 1.06 × 1.839 | Idle, Walk, Wave |
| 04 | [`figures/men/04_asian_man/`](./figures/men/04_asian_man) | Asian Man | 2524 | 2714 | 0.562 × 1.029 × 1.814 | Idle, Walk, Wave |

### Women (`figures/women/` — 4)
| # | Folder | Name | Verts | Faces | Size (W × D × H m) | Animations |
|---|---|---|---|---:|---|---|
| 01 | [`figures/women/01_white_woman/`](./figures/women/01_white_woman) | White Woman | 2590 | 2796 | 0.463 × 0.976 × 1.695 | Idle, Walk, Wave |
| 02 | [`figures/women/02_indian_woman/`](./figures/women/02_indian_woman) | Indian Woman | 2580 | 2778 | 0.458 × 0.966 × 1.677 | Idle, Walk, Wave |
| 03 | [`figures/women/03_black_woman/`](./figures/women/03_black_woman) | Black Woman | 2604 | 2824 | 0.467 × 0.987 × 1.765 | Idle, Walk, Wave |
| 04 | [`figures/women/04_asian_woman/`](./figures/women/04_asian_woman) | Asian Woman | 2590 | 2796 | 0.453 × 0.956 × 1.659 | Idle, Walk, Wave |

### Children (`figures/children/` — 8)
| # | Folder | Name | Verts | Faces | Size (W × D × H m) | Animations |
|---|---|---|---|---:|---|---|
| 01 | [`figures/children/01_boy_white/`](./figures/children/01_boy_white) | White Boy | 2524 | 2714 | 0.344 × 0.686 × 1.201 | Idle, Walk, Wave |
| 02 | [`figures/children/02_girl_white/`](./figures/children/02_girl_white) | White Girl | 2648 | 2860 | 0.315 × 0.665 × 1.141 | Idle, Walk, Wave |
| 03 | [`figures/children/03_boy_indian/`](./figures/children/03_boy_indian) | Indian Boy | 2504 | 2700 | 0.344 × 0.686 × 1.177 | Idle, Walk, Wave |
| 04 | [`figures/children/04_girl_indian/`](./figures/children/04_girl_indian) | Indian Girl | 2700 | 2912 | 0.315 × 0.665 × 1.141 | Idle, Walk, Wave |
| 05 | [`figures/children/05_boy_black/`](./figures/children/05_boy_black) | Black Boy | 2476 | 2684 | 0.349 × 0.696 × 1.195 | Idle, Walk, Wave |
| 06 | [`figures/children/06_girl_black/`](./figures/children/06_girl_black) | Black Girl | 2632 | 2840 | 0.319 × 0.675 × 1.204 | Idle, Walk, Wave |
| 07 | [`figures/children/07_boy_asian/`](./figures/children/07_boy_asian) | Asian Boy | 2476 | 2684 | 0.339 × 0.676 × 1.159 | Idle, Walk, Wave |
| 08 | [`figures/children/08_girl_asian/`](./figures/children/08_girl_asian) | Asian Girl | 2576 | 2780 | 0.31 × 0.654 × 1.124 | Idle, Walk, Wave |

### Animals (`figures/animals/` — 6)
| # | Folder | Name | Verts | Faces | Size (W × D × H m) | Animations |
|---|---|---|---|---:|---|---|
| 01 | [`figures/animals/01_dog/`](./figures/animals/01_dog) | Golden Dog | 1480 | 1618 | 0.459 × 1.357 × 1.064 | Idle, Walk, HeadTurn |
| 02 | [`figures/animals/02_cat/`](./figures/animals/02_cat) | Ginger Cat | 1408 | 1538 | 0.306 × 1.029 × 0.77 | Idle, Walk, HeadTurn |
| 03 | [`figures/animals/03_horse/`](./figures/animals/03_horse) | Bay Horse | 1466 | 1602 | 0.743 × 2.39 × 2.178 | Idle, Walk, HeadTurn |
| 04 | [`figures/animals/04_pig/`](./figures/animals/04_pig) | Pink Pig | 1408 | 1538 | 0.633 × 1.311 × 1.031 | Idle, Walk, HeadTurn |
| 05 | [`figures/animals/05_cow/`](./figures/animals/05_cow) | Dairy Cow | 1656 | 1798 | 0.855 × 2.125 × 1.912 | Idle, Walk, HeadTurn |
| 06 | [`figures/animals/06_llama/`](./figures/animals/06_llama) | Cream Llama | 1494 | 1634 | 0.672 × 1.869 × 2.12 | Idle, Walk, HeadTurn |

### Terrains (`terrains/` — 10)
| # | Folder | Name | Verts | Faces | Size (W × D × H m) | Animations |
|---|---|---|---|---:|---|---|
| 01 | [`terrains/01_lush_grass/`](./terrains/01_lush_grass) | Lush Grass Field | 521 | 430 | 6.0 × 6.0 × 1.03 | — |
| 02 | [`terrains/02_white_marble/`](./terrains/02_white_marble) | White Marble Tiles | 152 | 114 | 6.0 × 6.0 × 0.556 | — |
| 03 | [`terrains/03_desert_sand/`](./terrains/03_desert_sand) | Desert Sand Dunes | 537 | 610 | 6.0 × 6.0 × 0.912 | — |
| 04 | [`terrains/04_mountain_rock/`](./terrains/04_mountain_rock) | Mountain Granite Rock | 353 | 402 | 6.0 × 6.0 × 1.392 | — |
| 05 | [`terrains/05_snow_tundra/`](./terrains/05_snow_tundra) | Snow Tundra Ice | 417 | 462 | 6.0 × 6.0 × 0.853 | — |
| 06 | [`terrains/06_volcanic_lava/`](./terrains/06_volcanic_lava) | Volcanic Lava Basalt | 88 | 66 | 6.0 × 6.0 × 0.65 | — |
| 07 | [`terrains/07_forest_dirt/`](./terrains/07_forest_dirt) | Forest Dirt Soil | 537 | 662 | 6.0 × 6.0 × 0.714 | — |
| 08 | [`terrains/08_cobblestone_plaza/`](./terrains/08_cobblestone_plaza) | Cobblestone Plaza | 296 | 222 | 6.024 × 6.0 × 0.638 | — |
| 09 | [`terrains/09_shallow_water/`](./terrains/09_shallow_water) | Shallow Rippled Water | 433 | 378 | 6.0 × 6.0 × 0.599 | — |
| 10 | [`terrains/10_terracotta_tiles/`](./terrains/10_terracotta_tiles) | Terracotta Clay Tiles | 136 | 102 | 6.0 × 6.0 × 0.59 | — |

### Concrete & City Roads (`roads/` — 8)
| # | Folder | Name | Verts | Faces | Size (W × D × H m) | Animations |
|---|---|---|---|---:|---|---|
| 01 | [`roads/01_straight_concrete_2lane/`](./roads/01_straight_concrete_2lane) | Straight Concrete 2-Lane | 64 | 48 | 6.0 × 6.0 × 0.39 | — |
| 02 | [`roads/02_concrete_crosswalk/`](./roads/02_concrete_crosswalk) | Concrete Crosswalk | 88 | 66 | 6.0 × 6.0 × 0.39 | — |
| 03 | [`roads/03_concrete_curved_90/`](./roads/03_concrete_curved_90) | Curved Concrete 90° | 388 | 372 | 6.0 × 6.0 × 0.38 | — |
| 04 | [`roads/04_concrete_t_junction/`](./roads/04_concrete_t_junction) | Concrete T-Junction | 96 | 72 | 6.0 × 6.0 × 0.39 | — |
| 05 | [`roads/05_concrete_4way_intersection/`](./roads/05_concrete_4way_intersection) | Concrete 4-Way Crossroads | 168 | 126 | 6.0 × 6.0 × 0.39 | — |
| 06 | [`roads/06_highway_asphalt_divider/`](./roads/06_highway_asphalt_divider) | Highway Asphalt + Divider | 104 | 78 | 6.0 × 6.0 × 0.82 | — |
| 07 | [`roads/07_cracked_old_concrete/`](./roads/07_cracked_old_concrete) | Aged Cracked Concrete | 96 | 72 | 6.0 × 6.0 × 0.43 | — |
| 08 | [`roads/08_cobble_street_curb/`](./roads/08_cobble_street_curb) | Cobble Street + Curb | 344 | 258 | 6.0 × 6.0 × 0.42 | — |

### Environment Props (`props/` — 6)
| # | Folder | Name | Verts | Faces | Size (W × D × H m) | Animations |
|---|---|---|---|---:|---|---|
| 01 | [`props/01_granite_boulder/`](./props/01_granite_boulder) | Mossy Granite Boulder | 96 | 180 | 2.844 × 2.142 × 1.89 | — |
| 02 | [`props/02_park_bench/`](./props/02_park_bench) | Wooden Park Bench | 120 | 90 | 2.15 × 0.785 × 1.1 | — |
| 03 | [`props/03_street_lamp/`](./props/03_street_lamp) | Modern Street Lamp | 64 | 42 | 1.386 × 0.56 × 4.3 | — |
| 04 | [`props/04_wooden_fence/`](./props/04_wooden_fence) | Cedar Wooden Fence | 72 | 54 | 4.24 × 0.24 × 1.525 | — |
| 05 | [`props/05_concrete_barrier/`](./props/05_concrete_barrier) | Concrete Highway Barrier | 48 | 36 | 3.2 × 0.68 × 1.17 | — |
| 06 | [`props/06_flower_planter/`](./props/06_flower_planter) | Concrete Flower Planter | 200 | 300 | 2.1 × 2.1 × 1.42 | — |

### Trees (`trees/` — 30)
| # | Folder | Name | Verts | Faces | Size (W × D × H m) | Animations |
|---|---|---|---|---:|---|---|
| 01 | [`trees/01_royal_oak/`](./trees/01_royal_oak) | Royal Oak | 1260 | 1879 | 4.703 × 5.447 × 6.445 | — |
| 02 | [`trees/02_japanese_maple/`](./trees/02_japanese_maple) | Japanese Maple | 1260 | 1879 | 4.181 × 4.391 × 5.12 | — |
| 03 | [`trees/03_silver_birch/`](./trees/03_silver_birch) | Silver Birch | 1163 | 1596 | 3.455 × 4.055 × 6.802 | — |
| 04 | [`trees/04_weeping_willow/`](./trees/04_weeping_willow) | Weeping Willow | 3528 | 3792 | 4.611 × 5.558 × 4.793 | — |
| 05 | [`trees/05_golden_aspen/`](./trees/05_golden_aspen) | Golden Aspen | 1096 | 1611 | 4.566 × 5.329 × 7.226 | — |
| 06 | [`trees/06_autumn_elm/`](./trees/06_autumn_elm) | Autumn Elm | 1260 | 1879 | 4.933 × 4.563 × 6.368 | — |
| 07 | [`trees/07_copper_beech/`](./trees/07_copper_beech) | Copper Beech | 1260 | 1879 | 5.2 × 4.671 × 6.56 | — |
| 08 | [`trees/08_linden_heartwood/`](./trees/08_linden_heartwood) | Linden Heartwood | 1096 | 1611 | 5.011 × 5.023 × 5.811 | — |
| 09 | [`trees/09_sakura_cherry/`](./trees/09_sakura_cherry) | Sakura Cherry | 1260 | 1879 | 4.761 × 4.471 × 5.875 | — |
| 10 | [`trees/10_jacaranda_purple/`](./trees/10_jacaranda_purple) | Jacaranda Purple | 1260 | 1879 | 5.083 × 4.831 × 6.303 | — |
| 11 | [`trees/11_royal_poinciana/`](./trees/11_royal_poinciana) | Royal Poinciana | 1424 | 2147 | 5.619 × 6.117 × 5.329 | — |
| 12 | [`trees/12_magnolia_blossom/`](./trees/12_magnolia_blossom) | Magnolia Blossom | 1096 | 1611 | 4.01 × 3.517 × 5.244 | — |
| 13 | [`trees/13_wisteria_cascade/`](./trees/13_wisteria_cascade) | Wisteria Cascade | 3066 | 3291 | 4.414 × 4.351 × 5.113 | — |
| 14 | [`trees/14_golden_laburnum/`](./trees/14_golden_laburnum) | Golden Laburnum | 3066 | 3291 | 4.142 × 4.156 × 4.519 | — |
| 15 | [`trees/15_alpine_pine/`](./trees/15_alpine_pine) | Alpine Pine | 445 | 499 | 4.218 × 4.251 × 7.855 | — |
| 16 | [`trees/16_blue_spruce/`](./trees/16_blue_spruce) | Blue Spruce | 475 | 541 | 3.973 × 3.76 × 8.028 | — |
| 17 | [`trees/17_giant_sequoia/`](./trees/17_giant_sequoia) | Giant Sequoia | 546 | 591 | 4.76 × 4.76 × 10.062 | — |
| 18 | [`trees/18_italian_cypress/`](./trees/18_italian_cypress) | Italian Cypress | 374 | 619 | 2.624 × 2.624 × 8.073 | — |
| 19 | [`trees/19_cedar_of_lebanon/`](./trees/19_cedar_of_lebanon) | Cedar of Lebanon | 1494 | 2229 | 5.195 × 5.104 × 7.27 | — |
| 20 | [`trees/20_frost_fir/`](./trees/20_frost_fir) | Frost Fir | 673 | 823 | 3.714 × 4.029 × 7.751 | — |
| 21 | [`trees/21_coconut_palm/`](./trees/21_coconut_palm) | Coconut Palm | 574 | 459 | 4.462 × 4.782 × 7.652 | — |
| 22 | [`trees/22_date_palm/`](./trees/22_date_palm) | Date Palm | 634 | 495 | 4.589 × 4.449 × 7.302 | — |
| 23 | [`trees/23_savanna_acacia/`](./trees/23_savanna_acacia) | Savanna Acacia | 1260 | 1879 | 6.68 × 6.609 × 5.222 | — |
| 24 | [`trees/24_baobab_giant/`](./trees/24_baobab_giant) | Baobab Giant | 1446 | 2123 | 5.9 × 5.376 × 6.732 | — |
| 25 | [`trees/25_bamboo_grove/`](./trees/25_bamboo_grove) | Bamboo Grove | 1394 | 2135 | 3.422 × 4.158 × 7.964 | — |
| 26 | [`trees/26_joshua_yucca/`](./trees/26_joshua_yucca) | Joshua Yucca | 1474 | 1410 | 3.233 × 3.138 × 4.861 | — |
| 27 | [`trees/27_dragon_blood_tree/`](./trees/27_dragon_blood_tree) | Dragon Blood Tree | 598 | 664 | 4.884 × 5.032 × 4.746 | — |
| 28 | [`trees/28_bonsai_zen/`](./trees/28_bonsai_zen) | Bonsai Zen | 366 | 425 | 4.041 × 3.192 × 4.146 | — |
| 29 | [`trees/29_crystal_biolum/`](./trees/29_crystal_biolum) | Crystal Biolum | 1405 | 1323 | 4.48 × 4.793 × 5.834 | — |
| 30 | [`trees/30_coral_ginkgo/`](./trees/30_coral_ginkgo) | Coral Autumn Ginkgo | 1260 | 1879 | 4.217 × 4.319 × 6.134 | — |

---

## Regenerate with Blender 4.0+
```bash
blender --background --python generate_trees.py
blender --background --python generate_v2_assets.py
blender --background --python generate_v3_figures.py
```

## License
[MIT License](./LICENSE) — free for personal, educational, and commercial use.
