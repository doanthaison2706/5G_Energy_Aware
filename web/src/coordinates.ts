import type { Position } from "../contract/frame.ts";

// Simulator x/right, y/forward, z/up -> Three.js x/right, y/up, -z/forward.
export function toWorld([x, y, z]: Position): Position {
  return [x, z, y === 0 ? 0 : -y];
}
