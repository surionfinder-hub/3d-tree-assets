/**
 * FigureController — Reusable 3D movement & articulation system for
 * all figures in surionfinder-hub/3d-tree-assets (men, women, children, animals).
 *
 * Works with Three.js AnimationMixer + named hierarchical joint pivots:
 *   Humans:  Root, Hips, Torso, Head, Shoulder_L, Forearm_L, Shoulder_R, Forearm_R, Thigh_L, Shin_L, Thigh_R, Shin_R
 *   Animals: Root, Body, Neck, Head, Tail, Leg_FL, Leg_FR, Leg_BL, Leg_BR
 *
 * Usage:
 *   import { FigureController } from './figures/movement_controller.js';
 *   const ctrl = new FigureController(gltf);
 *   ctrl.play('Walk');
 *   ctrl.setHeadTurn(25, -5); // yaw/pitch in degrees
 *   // inside render loop:
 *   ctrl.update(clock.getDelta());
 */

import * as THREE from 'three';

const DEG2RAD = Math.PI / 180;

export class FigureController {
  constructor(gltf) {
    this.root = gltf.scene;
    this.mixer = new THREE.AnimationMixer(this.root);
    this.actions = new Map();
    this.joints = new Map();
    this.currentAction = null;
    this.currentName = null;
    this.speed = 1.0;

    // Procedural head turn override (degrees)
    this.headYaw = 0;
    this.headPitch = 0;
    this.headOverrideActive = false;

    // Index all named joints/nodes
    this.root.traverse((obj) => {
      if (obj.name) {
        this.joints.set(obj.name, obj);
      }
    });

    // Register embedded glTF animation clips
    (gltf.animations || []).forEach((clip) => {
      const action = this.mixer.clipAction(clip);
      action.setLoop(THREE.LoopRepeat, Infinity);
      this.actions.set(clip.name.toLowerCase(), action);
      this.actions.set(clip.name, action);
    });
  }

  /** Returns list of available animation clip names */
  getAnimations() {
    const seen = new Set();
    for (const [key] of this.actions) {
      seen.add(key);
    }
    return Array.from(seen).filter((k) => k[0] === k[0].toUpperCase());
  }

  /** Play an animation clip ('Idle', 'Walk', 'Wave', 'HeadTurn') */
  play(name, fadeSeconds = 0.25) {
    const action = this.actions.get(name) || this.actions.get((name || '').toLowerCase());
    if (!action) return false;
    if (this.currentAction === action) return true;

    action.reset();
    action.setEffectiveTimeScale(this.speed);
    action.setEffectiveWeight(1.0);
    action.play();

    if (this.currentAction) {
      this.currentAction.crossFadeTo(action, fadeSeconds, true);
    }
    this.currentAction = action;
    this.currentName = name;
    return true;
  }

  /** Stop all animations and return to neutral pose */
  stop() {
    this.mixer.stopAllAction();
    this.currentAction = null;
    this.currentName = null;
  }

  /** Set animation playback speed multiplier (0.2x .. 3.0x) */
  setSpeed(multiplier) {
    this.speed = Math.max(0, multiplier);
    if (this.currentAction) {
      this.currentAction.setEffectiveTimeScale(this.speed);
    }
  }

  /** Turn the figure's head in degrees (yaw left/right, pitch up/down) */
  setHeadTurn(yawDeg = 0, pitchDeg = 0) {
    this.headYaw = yawDeg;
    this.headPitch = pitchDeg;
    this.headOverrideActive = Math.abs(yawDeg) > 0.01 || Math.abs(pitchDeg) > 0.01;
  }

  /** Clear head turn override so animations control the head again */
  resetHeadTurn() {
    this.headYaw = 0;
    this.headPitch = 0;
    this.headOverrideActive = false;
  }

  /** Directly rotate any named joint (radians) for custom limb movements */
  setLimbRotation(jointName, rx = 0, ry = 0, rz = 0) {
    const joint = this.joints.get(jointName);
    if (!joint) return false;
    joint.rotation.set(rx, ry, rz);
    return true;
  }

  /** Call every frame with delta time in seconds */
  update(deltaSeconds) {
    if (this.currentAction) {
      this.mixer.update(deltaSeconds);
    }
    if (this.headOverrideActive) {
      const head = this.joints.get('Head');
      if (head) {
        head.rotation.y = this.headYaw * DEG2RAD;
        head.rotation.x = this.headPitch * DEG2RAD;
      }
    }
  }

  dispose() {
    this.mixer.stopAllAction();
    this.mixer.uncacheRoot(this.root);
  }
}
