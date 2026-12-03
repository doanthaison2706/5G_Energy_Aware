// Structural TypeScript counterpart of frame.schema.json.
export type Position = readonly [x: number, y: number, z: number];
export type CellMode = "on" | "waking" | "sleep";

export interface CellFrame {
  id: number;
  pos: Position;
  mode: CellMode;
  tx_dbm: number;
  u_ratio: number;
  n_ue: number;
}

export interface UeFrame {
  id: number;
  pos: Position;
  serving: number;
  rlf: boolean;
  dropped: boolean;
  ho_flash: boolean;
}

export interface Frame {
  t_s: number;
  energy_wh: number;
  power_w: number;
  ho: number;
  drops: number;
  cells: readonly CellFrame[];
  ues: readonly UeFrame[];
}
