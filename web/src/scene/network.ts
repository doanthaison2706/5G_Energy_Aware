import * as T from "three";
import type { SceneFrame } from "../project-frame.ts";
import { createCells } from "./cells.ts";
import { createLinks } from "./links.ts";
import { createPeople } from "./people.ts";
import type { LabelText, ObjectRef, SceneOptions } from "./options.ts";
import { QUALITY } from "./options.ts";

export const BLOOM_LAYER = 1;

export function createNetwork() {
  const root = new T.Group();
  const cells = createCells(root, BLOOM_LAYER);
  const links = createLinks(root, BLOOM_LAYER);
  const people = createPeople(root);
  const projected = new T.Vector3();
  let frame: SceneFrame | undefined;
  let revision = -1;

  return {
    root,
    apply(next: SceneFrame, sequence: number) {
      if (frame?.raw === next.raw && revision === sequence) return;
      const reset = sequence !== revision;
      frame = next;
      revision = sequence;
      cells.apply(next.cells);
      people.apply(next, reset);
      links.apply(next, reset);
    },
    animate(time: number, camera: T.PerspectiveCamera, options: SceneOptions,
      text: LabelText, selected: ObjectRef | null) {
      const quality = QUALITY[options.quality];
      cells.animate(time, camera, options.coverage, options.labels, quality.pulses, text,
        selected?.kind === "cell" ? selected.id : undefined);
      links.animate(time, options.links, quality.particles, options.theme === "dark");
    },
    position(ref: ObjectRef) {
      return (ref.kind === "cell" ? frame?.cells : frame?.ues)?.find(item => item.id === ref.id)?.pos;
    },
    pick(camera: T.PerspectiveCamera, rect: DOMRect, x: number, y: number) {
      if (!frame) return null;
      let best: ObjectRef | null = null;
      let distance = 14;
      for (const kind of ["cell", "ue"] as const) {
        const entries = kind === "cell" ? frame.cells : frame.ues;
        for (const { id, pos } of entries) {
          projected.set(...pos).project(camera);
          if (projected.z < -1 || projected.z > 1) continue;
          const px = (projected.x + 1) * rect.width / 2;
          const py = (1 - projected.y) * rect.height / 2;
          const score = Math.hypot(px - x, py - y);
          if (score < distance) {
            distance = score;
            best = { kind, id };
          }
        }
      }
      return best;
    },
  };
}
