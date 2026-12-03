import type { Position } from "../../contract/frame.ts";
import { toWorld } from "../coordinates.ts";

type Surface = "base" | "trim" | "column" | "glass" | "light" | "bench" | "wood" | "metal";
export type Prop = { surface: Surface; pos: Position; size: Position };

// Isolated art direction. All dimensions in this plan are scaled from the room preset.
export function concourseLayout([w, d, h]: Position, exterior = false): Prop[] {
  const props: Prop[] = [];
  function put(surface: Surface, x: number, y: number, z: number, a: number, b: number, c: number) {
    props.push({ surface, pos: toWorld([x, y, z]), size: [a, c, b] });
  }

  if (exterior) {
    put("base", w / 2, d / 2, -0.85, w + 8, d + 8, 0.7);
    for (const y of [-2, d + 2]) {
      put("trim", w / 2, y, h + 1.2, w + 5, 0.35, 0.3);
      for (let i = 0; i <= 8; i++) {
        put("metal", w * i / 8, y, h * 0.64, 0.3, 0.3, h * 1.55);
      }
    }
    put("glass", w / 2, d + 2, h * 0.64, w, 0.16, h * 1.45);
    return props;
  }

  put("base", w / 2, d / 2, -0.55, w + 0.8, d + 0.8, 0.85);
  put("trim", w / 2, d / 2, -0.14, w + 0.25, d + 0.25, 0.2);
  for (const y of [0.3, d - 0.3]) {
    put("trim", w / 2, y, 0.12, w, 0.36, 0.24);
  }
  for (let i = 0; i < 12; i++) {
    const x = w * (i + 0.5) / 12;
    put("glass", x, d - 0.5, h * 0.46, w / 12 - 0.15, 0.13, h * 0.88);
    put("metal", w * i / 12, d - 0.5, h * 0.47, 0.09, 0.16, h * 0.94);
  }
  for (const wallX of [0.32, w - 0.32]) {
    for (let i = 1; i < 7; i++) {
      const y = d * (i + 0.5) / 7;
      put("glass", wallX, y, h * 0.45, 0.12, d / 7 - 0.15, h * 0.87);
      put("metal", wallX, d * i / 7, h * 0.47, 0.17, 0.09, h * 0.94);
    }
  }
  for (let i = 1; i <= 7; i++) {
    const x = w * i / 8;
    for (const y of [d * 0.12, d * 0.87]) {
      put("column", x, y, h / 2, 0.62, 0.62, h);
      put("trim", x, y, 0.12, 0.88, 0.88, 0.24);
      put("metal", x, y, h - 0.12, 0.81, 0.81, 0.23);
    }
    put("metal", x, d * 0.50, h - 0.08, 0.11, d * 0.68, 0.13);
    for (const y of [d * 0.28, d * 0.5, d * 0.72]) {
      put("trim", x, y, h - 0.12, 2.6, 0.72, 0.16);
      put("light", x, y, h - 0.22, 2.4, 0.58, 0.065);
    }
  }
  for (const [xFraction, yFraction] of [[0.13, 0.79], [0.34, 0.79], [0.63, 0.79], [0.83, 0.79], [0.21, 0.17], [0.67, 0.17]]) {
    const x = w * xFraction;
    const y = d * yFraction;
    put("metal", x, y, 0.28, 4.7, 0.27, 0.19);
    for (const delta of [-1.8, 1.8]) put("metal", x + delta, y, 0.18, 0.15, 0.74, 0.37);
    for (let i = -2; i <= 2; i++) {
      put("bench", x + i * 0.85, y, 0.48, 0.8, 0.69, 0.13);
      put("bench", x + i * 0.85, y + 0.32, 0.75, 0.8, 0.12, 0.46);
    }
  }
  for (const x of [w * 0.45, w * 0.91]) {
    const y = d * 0.84;
    put("wood", x, y, 0.55, 5.8, 1.35, 1.1);
    put("trim", x, y, 1.12, 6.15, 1.60, 0.14);
    put("base", x, y - 0.7, 0.25, 5.25, 0.1, 0.18);
    for (const dx of [-1.5, 1.5]) {
      put("metal", x + dx, y + 0.13, 1.33, 0.12, 0.15, 0.37);
      put("bench", x + dx, y + 0.13, 1.54, 0.53, 0.13, 0.31);
    }
  }
  return props;
}
