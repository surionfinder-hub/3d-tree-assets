# Articulated 3D Figures & Movement System (`figures/`)

22 high-quality stylized 3D figures organized into 4 subfolders — every `.glb` includes **named hierarchical joint pivots** AND **embedded glTF keyframe animations** (`Idle`, `Walk`, `Wave` / `HeadTurn`).

## Subfolders
- **`men/` (4):** `01_white_man`, `02_indian_man`, `03_black_man`, `04_asian_man`
- **`women/` (4):** `01_white_woman`, `02_indian_woman`, `03_black_woman`, `04_asian_woman`
- **`children/` (8):** `01_boy_white`, `02_girl_white`, `03_boy_indian`, `04_girl_indian`, `05_boy_black`, `06_girl_black`, `07_boy_asian`, `08_girl_asian`
- **`animals/` (6):** `01_dog`, `02_cat`, `03_horse`, `04_pig`, `05_cow`, `06_llama`

## Joint Hierarchy
- **Humans:** `Root → Hips → Torso → (Head, Shoulder_L → Forearm_L, Shoulder_R → Forearm_R), (Thigh_L → Shin_L, Thigh_R → Shin_R)`
- **Animals:** `Root → Body → (Neck → Head, Tail, Leg_FL, Leg_FR, Leg_BL, Leg_BR)`

## Movement Controller (`movement_controller.js`)
```javascript
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { FigureController } from './figures/movement_controller.js';

const loader = new GLTFLoader();
let controller;

loader.load('./figures/men/02_indian_man/asset.glb', (gltf) => {
  scene.add(gltf.scene);
  controller = new FigureController(gltf);
  controller.play('Walk');      // 'Idle' | 'Walk' | 'Wave' (humans) or 'HeadTurn' (animals)
  controller.setSpeed(1.2);     // playback speed multiplier
  controller.setHeadTurn(25, 0);// head yaw / pitch in degrees
});

// Inside animation loop:
// controller?.update(clock.getDelta());
```
