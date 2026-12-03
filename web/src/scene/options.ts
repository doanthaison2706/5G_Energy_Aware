import type { CellFrame } from "../../contract/frame.ts";

export type Theme = "light" | "dark";
export type Quality = "low" | "medium" | "high";
export type ObjectRef = { kind: "cell" | "ue"; id: number };
export type LabelText = (cell: CellFrame) => readonly [title: string, subtitle: string];

export interface SceneOptions {
  theme: Theme;
  quality: Quality;
  links: boolean;
  coverage: boolean;
  shell: boolean;
  labels: boolean;
  bloom: boolean;
}

export const QUALITY = {
  low: { dpr: 1, shadow: 0, particles: false, pulses: false, bloom: false },
  medium: { dpr: 1.25, shadow: 1024, particles: true, pulses: true, bloom: false },
  high: { dpr: 1.65, shadow: 2048, particles: true, pulses: true, bloom: true },
} as const;
