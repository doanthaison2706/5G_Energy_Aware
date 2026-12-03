import * as T from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import type { Position } from "../../contract/frame.ts";
import { toWorld } from "../coordinates.ts";
import type { ObjectRef } from "./options.ts";

export function createCamera(canvas: HTMLCanvasElement, [w, d, h]: Position,
  find: (ref: ObjectRef) => Position | undefined) {
  const span = Math.max(w, d, h);
  const camera = new T.PerspectiveCamera(36, 1, 0.08, span * 12);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.1;
  controls.minDistance = 1.3;
  controls.maxDistance = span * 4;
  controls.maxPolarAngle = Math.PI / 2 - 0.045;

  const view = new T.Vector3(0.23, 0.79, 1).normalize();
  const right = new T.Vector3(0, 1, 0).cross(view).normalize();
  const up = view.clone().cross(right);
  const center = new T.Vector3(...toWorld([w / 2, d / 2, h / 2]));
  const viewpoint = new T.Vector3();
  const lookAt = new T.Vector3();
  let focus: ObjectRef | null = null;
  let fitting = true;

  controls.addEventListener("start", () => { fitting = false; });

  function overview() {
    const tanV = Math.tan(T.MathUtils.degToRad(camera.fov / 2));
    let distance = 0;
    for (const x of [0, w]) {
      for (const y of [0, d]) {
        const point = new T.Vector3(...toWorld([x, y, h * 0.5])).sub(center);
        distance = Math.max(distance, point.dot(view) + Math.abs(point.dot(right)) / (tanV * camera.aspect),
          point.dot(view) + Math.abs(point.dot(up)) / tanV);
      }
    }
    lookAt.copy(center);
    viewpoint.copy(center).addScaledVector(view, distance * 1.19 + h);
  }

  function aim() {
    const pos = focus ? find(focus) : undefined;
    if (!pos || !focus) {
      overview();
      return;
    }
    const cell = focus.kind === "cell";
    lookAt.set(pos[0], Math.max(0.8, pos[1] - (cell ? 0.33 : 0.1)), pos[2]);
    viewpoint.copy(lookAt).addScaledVector(view, cell ? 20 : 11.5);
  }

  aim();
  camera.position.copy(viewpoint);
  controls.target.copy(lookAt);
  controls.update();

  return {
    camera,
    resize(width: number, height: number) {
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      if (!focus) overview();
    },
    focus(ref: ObjectRef | null) {
      focus = ref;
      fitting = true;
      aim();
    },
    animate(dt: number) {
      if (fitting) {
        if (focus) aim();
        const ease = 1 - Math.exp(-dt * 8);
        camera.position.lerp(viewpoint, ease);
        controls.target.lerp(lookAt, ease);
      }
      controls.update();
    },
    dispose() { controls.dispose(); },
  };
}
