import * as T from "three";
import type { SceneFrame } from "../project-frame.ts";
import { CELL_COLORS } from "../project-frame.ts";
import { disposeTree } from "./resources.ts";
import type { LabelText } from "./options.ts";

type Cell = SceneFrame["cells"][number];

function block(size: [number, number, number], color: number, y = 0) {
  const mesh = new T.Mesh(new T.BoxGeometry(...size), new T.MeshStandardMaterial({
    color, roughness: 0.55, metalness: 0.14,
  }));
  mesh.position.y = y;
  return mesh;
}

function makeLabel() {
  const canvas = document.createElement("canvas");
  canvas.width = 256;
  canvas.height = 86;
  const ctx = canvas.getContext("2d")!;
  const texture = new T.CanvasTexture(canvas);
  texture.colorSpace = T.SRGBColorSpace;
  const sprite = new T.Sprite(new T.SpriteMaterial({
    map: texture, depthTest: false, depthWrite: false, toneMapped: false,
  }));
  sprite.position.y = 1.68;
  sprite.scale.set(6.45, 2.17, 1);
  sprite.renderOrder = 10;
  return { sprite, update: (cell: Cell, [title, subtitle]: ReturnType<LabelText>) => {
    ctx.clearRect(0, 0, 256, 86);
    ctx.fillStyle = "#142934";
    ctx.beginPath();
    ctx.roundRect(3, 3, 250, 80, 10);
    ctx.fill();
    ctx.fillStyle = `#${CELL_COLORS[cell.mode].toString(16).padStart(6, "0")}`;
    ctx.fillRect(14, 17, 7, 51);
    ctx.fillStyle = "#f2f7f8";
    ctx.font = "700 24px monospace";
    ctx.fillText(title, 30, 37);
    ctx.fillStyle = "#bacbd2";
    ctx.font = "19px monospace";
    ctx.fillText(subtitle, 30, 64);
    texture.needsUpdate = true;
  } };
}

function makeDevice() {
  const root = new T.Group();
  const device = new T.Group();
  const body = block([1.36, 0.48, 1.03], 0xdde4e8);
  device.add(
    block([1.13, 0.11, 0.83], 0x69777d, 0.38), // mounting plate
    block([0.29, 0.2, 0.27], 0xa9b6ba, 0.27),
    body,
    block([1.21, 0.11, 0.92], 0x644f46, -0.24),
  );
  for (const x of [-0.46, 0.46]) {
    const antenna = block([0.13, 0.41, 0.15], 0x546671, -0.34);
    antenna.position.x = x;
    device.add(antenna);
  }
  const led = new T.Mesh(new T.BoxGeometry(1.12, 0.12, 0.07),
    new T.MeshStandardMaterial({ color: CELL_COLORS.on, emissive: CELL_COLORS.on }));
  led.position.set(0, -0.07, 0.53);
  device.add(led);

  // Tilt the gauge up toward the overview camera. Its fill is the frame's u_ratio.
  const gauge = new T.Group();
  gauge.position.set(0, -0.24, 0.64);
  gauge.rotation.x = -0.46;
  const dialGeometry = () => new T.RingGeometry(0.34, 0.45, 36, 1, Math.PI / 2);
  const dial = new T.Mesh(dialGeometry(), new T.MeshBasicMaterial({ color: 0x263844, side: T.DoubleSide }));
  const needle = new T.Mesh(dialGeometry(), new T.MeshBasicMaterial({ color: CELL_COLORS.on, side: T.DoubleSide }));
  needle.position.z = 0.013;
  gauge.add(dial, needle);
  device.add(gauge);

  const label = makeLabel();
  const volume = new T.Mesh(new T.ConeGeometry(1, 1, 36, 1, true),
    new T.MeshBasicMaterial({ color: CELL_COLORS.on, opacity: 0.105,
      transparent: true, depthWrite: false, side: T.DoubleSide }));
  const ring = new T.Mesh(new T.RingGeometry(0.982, 1, 48), new T.MeshBasicMaterial({
    color: CELL_COLORS.on, transparent: true, opacity: 0.36, depthWrite: false,
  }));
  const pulse = new T.Mesh(new T.RingGeometry(0.91, 1, 48), new T.MeshBasicMaterial({
    color: CELL_COLORS.on, transparent: true, depthWrite: false, blending: T.AdditiveBlending,
  }));
  ring.rotation.x = pulse.rotation.x = -Math.PI / 2;
  root.add(device, label.sprite, volume, ring, pulse);
  return { root, device, body, led, needle, label, volume, ring, pulse, cell: null as Cell | null,
    labelKey: "" };
}

export function createCells(parent: T.Group, bloomLayer: number) {
  const entries = new Map<number, ReturnType<typeof makeDevice>>();

  return {
    apply(cells: SceneFrame["cells"]) {
      const active = new Set(cells.map(cell => cell.id));
      for (const [id, model] of entries) {
        if (active.has(id)) continue;
        model.root.removeFromParent();
        disposeTree(model.root);
        entries.delete(id);
      }
      for (const cell of cells) {
        let model = entries.get(cell.id);
        if (!model) {
          model = makeDevice();
          model.led.layers.enable(bloomLayer);
          parent.add(model.root);
          entries.set(cell.id, model);
        }
        model.cell = cell;
        const [x, height, z] = cell.pos;
        const accent = CELL_COLORS[cell.mode];
        model.device.position.set(x, height, z);
        model.label.sprite.position.set(x, height + 1.6, z);
        model.volume.position.set(x, height / 2, z);
        model.volume.scale.set(cell.radius, Math.max(0.025, height), cell.radius);
        model.ring.position.set(x, 0.03, z);
        model.ring.scale.setScalar(cell.radius);
        model.pulse.position.set(x, 0.045, z);
        model.volume.material.color.setHex(accent);
        model.ring.material.color.setHex(accent);
        model.pulse.material.color.setHex(accent);
        model.led.material.color.setHex(accent);
        model.led.material.emissive.setHex(accent);
        model.body.material.color.setHex(cell.mode === "sleep" ? 0x78878c : 0xe3eaed);
        model.needle.material.color.setHex(accent);
        model.needle.geometry.setDrawRange(0, Math.round(cell.uRatio * 36) * 6);

      }
    },
    animate(now: number, camera: T.PerspectiveCamera, coverage: boolean, labels: boolean,
      effects: boolean, text: LabelText, selected?: number) {
      for (const [id, model] of entries) {
        const cell = model.cell!;
        const asleep = cell.mode === "sleep";
        const flicker = cell.mode === "waking" ? 0.3 + 0.7 * (0.5 + 0.5 * Math.sin(now * 8)) : 1;
        const wave = (now * 0.54 + id * 0.17) % 1;
        model.led.material.emissiveIntensity = asleep ? 0 : flicker * 0.89;
        if (!asleep) model.led.layers.enable(bloomLayer);
        else model.led.layers.disable(bloomLayer);
        model.volume.visible = coverage && !asleep;
        model.volume.material.opacity = 0.09 * flicker;
        model.ring.visible = coverage;
        model.ring.material.opacity = asleep ? 0.08 : 0.37 * flicker;
        model.pulse.visible = coverage && effects && cell.mode === "on";
        model.pulse.scale.setScalar(cell.radius * (0.2 + 0.8 * wave));
        model.pulse.material.opacity = 0.63 * (1 - wave);
        model.label.sprite.visible = labels && (id === selected || camera.position.distanceTo(model.device.position) < 45);
        if (model.label.sprite.visible) {
          const strings = text(cell);
          const key = strings.join("/");
          if (model.labelKey !== key) {
            model.labelKey = key;
            model.label.update(cell, strings);
          }
        }
      }
    },
  };
}
