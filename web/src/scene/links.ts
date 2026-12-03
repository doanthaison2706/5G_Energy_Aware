import * as T from "three";
import type { Position } from "../../contract/frame.ts";
import { observedHandover, type SceneFrame } from "../project-frame.ts";

type Curve = { from: Position; to: Position; lift: number };
type HandoverArc = Curve & { t: number };
const SEGMENTS = 9;

function at({ from, to, lift }: Curve, t: number): Position {
  return [
    from[0] + (to[0] - from[0]) * t,
    from[1] + (to[1] - from[1]) * t + 4 * lift * t * (1 - t),
    from[2] + (to[2] - from[2]) * t,
  ];
}

function prepare(geometry: T.BufferGeometry, size: number) {
  const buffer = new T.BufferAttribute(new Float32Array(size * 3), 3);
  buffer.setUsage(T.DynamicDrawUsage);
  geometry.setAttribute("position", buffer);
  return buffer;
}

function write(geometry: T.BufferGeometry, curves: readonly Curve[]) {
  let buffer = geometry.getAttribute("position");
  const total = curves.length * SEGMENTS * 2;
  if (!buffer || buffer.count < total) buffer = prepare(geometry, Math.max(1, total));
  let j = 0;
  for (const curve of curves) {
    let point = curve.from;
    for (let i = 1; i <= SEGMENTS; i++) {
      const next = at(curve, i / SEGMENTS);
      buffer.setXYZ(j++, ...point);
      buffer.setXYZ(j++, ...next);
      point = next;
    }
  }
  geometry.setDrawRange(0, j);
  buffer.needsUpdate = true;
}

export function createLinks(parent: T.Group, bloomLayer: number) {
  const lines = new T.LineSegments(new T.BufferGeometry(),
    new T.LineBasicMaterial({ color: 0x218eaa, transparent: true, opacity: 0.33, depthWrite: false }));
  const handover = new T.LineSegments(new T.BufferGeometry(),
    new T.LineBasicMaterial({ color: 0xffad00, transparent: true, opacity: 0.96, depthWrite: false }));
  const particles = new T.Points(new T.BufferGeometry(),
    new T.PointsMaterial({ color: 0x49c8f2, size: 0.23, transparent: true, opacity: 0.86,
      depthWrite: false }));
  const handoverParticles = new T.Points(new T.BufferGeometry(),
    new T.PointsMaterial({ color: 0xffcc34, size: 0.6, transparent: true, depthWrite: false }));
  for (const object of [lines, handover, particles, handoverParticles]) {
    object.frustumCulled = false;
    parent.add(object);
  }
  for (const object of [lines, handover, particles, handoverParticles]) object.layers.enable(bloomLayer);

  let before: SceneFrame | undefined;
  let curves: Curve[] = [];
  let arcs: HandoverArc[] = [];
  let nowT = 0;

  return {
    apply(frame: SceneFrame, reset: boolean) {
      if (reset || (before && frame.t < before.t)) {
        before = undefined;
        arcs = [];
      }
      if (before && frame.t > before.t && frame.t - before.t <= 2) {
        const last = new Map(before.ues.map(ue => [ue.id, ue]));
        for (const ue of frame.ues) {
          const transition = observedHandover(last.get(ue.id), ue);
          if (transition) arcs.push({ ...transition, t: frame.t, lift: 3.9 });
        }
      }
      before = frame;
      nowT = frame.t;
      arcs = arcs.filter(arc => nowT - arc.t < 1.32);
      curves = frame.ues.flatMap(ue => ue.target ? [
        { from: ue.pos, to: ue.target, lift: 0.65 },
      ] : []);
      write(lines.geometry, curves);
      write(handover.geometry, arcs);
    },
    animate(time: number, linksVisible: boolean, showParticles: boolean, dark: boolean) {
      lines.visible = handover.visible = linksVisible;
      lines.material.color.setHex(dark ? 0x54bce1 : 0x218eaa);
      particles.visible = handoverParticles.visible = linksVisible && showParticles;
      if (!particles.visible) return;
      for (const [object, items] of [[particles, curves], [handoverParticles, arcs]] as const) {
        let buffer = object.geometry.getAttribute("position");
        if (!buffer || buffer.count < items.length) buffer = prepare(object.geometry, Math.max(1, items.length));
        items.forEach((item, i) => {
          const fraction = object === particles ? (time * 0.94 + i * 0.31) % 1
            : Math.min(1, (nowT - (item as HandoverArc).t) / 0.76);
          buffer.setXYZ(i, ...at(item, fraction));
        });
        object.geometry.setDrawRange(0, items.length);
        buffer.needsUpdate = true;
      }
    },
  };
}
