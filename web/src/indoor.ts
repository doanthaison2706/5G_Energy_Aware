import type { Position } from "../contract/frame.ts";

export const ROOM: Position = [120, 50, 3];
export const UE_COUNTS = { train: 120, test1: 132 } as const;
export const EPISODE_S = 600;
export const SEED = 42;

export const CELL_LAYOUT = [15, 35].flatMap(y =>
  Array.from({ length: 6 }, (_, column): Position => [10 + column * 20, y, ROOM[2]]),
);
