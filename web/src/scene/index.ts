import * as T from "three";
import type { Position } from "../../contract/frame.ts";
import { toWorld } from "../coordinates.ts";
import type { SceneFrame } from "../project-frame.ts";
import { createBloom } from "./bloom.ts";
import { createCamera } from "./camera.ts";
import { createEnvironment } from "./environment.ts";
import { BLOOM_LAYER, createNetwork } from "./network.ts";
import { QUALITY, type LabelText, type ObjectRef, type SceneOptions } from "./options.ts";
import { disposeTree } from "./resources.ts";

export function createScene(host: HTMLElement, room: Position, events: {
  select: (ref: ObjectRef | null) => void;
  fps: (value: number) => void;
}) {
  const scene = new T.Scene();
  const renderer = new T.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const canvas = renderer.domElement;
  canvas.setAttribute("aria-hidden", "true");
  host.append(canvas);

  const [w, d] = room;
  const side = Math.max(w * 0.59, d * 0.61);
  const sky = new T.HemisphereLight(0xf5f9ff, 0xd6cec0, 1.75);
  const sun = new T.DirectionalLight(0xfff4df, 2.5);
  sun.position.set(...toWorld([w * 0.17, -d * 0.45, side]));
  sun.target.position.set(...toWorld([w / 2, d / 2, 0]));
  sun.castShadow = true;
  sun.layers.enable(BLOOM_LAYER);
  sky.layers.enable(BLOOM_LAYER);
  sun.shadow.bias = -0.00019;
  sun.shadow.normalBias = 0.03;
  sun.shadow.camera.left = -side;
  sun.shadow.camera.right = side;
  sun.shadow.camera.top = side;
  sun.shadow.camera.bottom = -side;
  sun.shadow.camera.far = side * 3.6;
  sun.shadow.camera.updateProjectionMatrix();
  scene.add(sky, sun, sun.target);

  const environment = createEnvironment(room);
  const network = createNetwork();
  scene.add(environment.root, network.root);
  const view = createCamera(canvas, room, network.position);
  let effects: ReturnType<typeof createBloom> | undefined;
  let options: SceneOptions | undefined;
  let label: LabelText;
  let selected: ObjectRef | null = null;
  let size = { width: host.clientWidth || 1, height: host.clientHeight || 1 };

  function resize() {
    const { width, height } = size;
    view.resize(width, height);
    renderer.setSize(width, height, false);
    effects?.resize(width, height);
  }
  const observer = new ResizeObserver(([entry]) => {
    if (entry.contentRect.width && entry.contentRect.height) {
      size = entry.contentRect;
      resize();
    }
  });
  observer.observe(host);

  let down: [number, number] | undefined;
  const onDown = (event: PointerEvent) => { down = [event.clientX, event.clientY]; };
  function onUp(event: PointerEvent) {
    if (!down || event.button !== 0 || Math.hypot(event.clientX - down[0], event.clientY - down[1]) > 5) return;
    const rect = canvas.getBoundingClientRect();
    events.select(network.pick(view.camera, rect, event.clientX - rect.left, event.clientY - rect.top));
  }
  canvas.addEventListener("pointerdown", onDown);
  canvas.addEventListener("pointerup", onUp);

  let last = 0;
  let measureFrom = 0;
  let drawn = 0;
  renderer.setAnimationLoop(now => {
    if (!options) return;
    const dt = last ? Math.min(0.12, (now - last) / 1000) : 1 / 60;
    last = now;
    view.animate(dt);
    network.animate(now / 1000, view.camera, options, label, selected);
    if (effects) effects.render();
    else renderer.render(scene, view.camera);
    if (!measureFrom) measureFrom = now;
    drawn += 1;
    if (now - measureFrom >= 2400) {
      events.fps(Math.round(drawn * 1000 / (now - measureFrom)));
      drawn = 0;
      measureFrom = now;
    }
  });

  return {
    apply(frame: SceneFrame, revision: number) { network.apply(frame, revision); },
    select(ref: ObjectRef | null) { selected = ref; },
    focus(ref: ObjectRef | null) { view.focus(ref); },
    configure(next: SceneOptions, formatLabel: LabelText) {
      const quality = QUALITY[next.quality];
      const dark = next.theme === "dark";
      if (next.theme !== options?.theme || next.shell !== options?.shell) {
        scene.background = new T.Color(dark ? 0x1e2b39 : 0xe6e9e5);
        sky.intensity = dark ? 1.13 : 1.75;
        sun.intensity = dark ? 1.8 : 2.5;
        renderer.toneMappingExposure = dark ? 0.88 : 1.08;
        environment.apply(next.theme, next.shell);
        renderer.shadowMap.needsUpdate = true;
      }
      if (next.quality !== options?.quality) {
        renderer.setPixelRatio(Math.min(devicePixelRatio, quality.dpr));
        renderer.shadowMap.enabled = quality.shadow > 0;
        if (quality.shadow) {
          sun.shadow.map?.dispose();
          sun.shadow.map = null;
          sun.shadow.mapSize.setScalar(quality.shadow);
          renderer.shadowMap.needsUpdate = true;
        }
        resize();
      }
      if (quality.bloom && next.bloom && !effects) {
        effects = createBloom(renderer, scene, view.camera);
        resize();
      } else if ((!quality.bloom || !next.bloom) && effects) {
        effects.dispose();
        effects = undefined;
      }
      label = formatLabel;
      options = next;
    },
    dispose() {
      observer.disconnect();
      renderer.setAnimationLoop(null);
      canvas.removeEventListener("pointerdown", onDown);
      canvas.removeEventListener("pointerup", onUp);
      view.dispose();
      effects?.dispose();
      sun.shadow.dispose();
      environment.dispose();
      disposeTree(scene);
      renderer.dispose();
      canvas.remove();
    },
  };
}
