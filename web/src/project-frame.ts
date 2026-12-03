import type { CellMode, Frame, Position } from "../contract/frame.ts";
import { toWorld } from "./coordinates.ts";

export { toWorld } from "./coordinates.ts";

export const CELL_COLORS: Record<CellMode, number> = {
  on: 0x008eab, waking: 0xe49a12, sleep: 0x47515a,
};
export const UE_COLORS = {
  connected: 0x2c81a5, disconnected: 0x465866, handover: 0xffb600,
  rlf: 0x9a4ddb, drop: 0xe83f50,
};

export function projectFrame(frame: Frame) {
  const totals = { on: 0, waking: 0, sleep: 0 };
  const byId = new Map<number, Position>();
  const cells = frame.cells.map(cell => {
    const pos = toWorld(cell.pos);
    totals[cell.mode] += 1;
    byId.set(cell.id, pos);
    return {
      ...cell, pos, uRatio: cell.u_ratio,
      // Decorative radius in metres, scaled by the tx_dbm field for display.
      radius: Math.max(2, Math.min(21, 0.58 * (cell.tx_dbm + 2))),
    };
  });
  const ues = frame.ues.map(ue => ({
    ...ue,
    pos: toWorld(ue.pos),
    color: ue.dropped ? UE_COLORS.drop
      : ue.ho_flash ? UE_COLORS.handover
        : ue.rlf ? UE_COLORS.rlf
          : ue.serving < 0 ? UE_COLORS.disconnected : UE_COLORS.connected,
    target: byId.get(ue.serving),
  }));
  return {
    raw: frame, cells, ues, totals,
    t: frame.t_s, power: frame.power_w, energy: frame.energy_wh, ho: frame.ho, drops: frame.drops,
  };
}

export type SceneFrame = ReturnType<typeof projectFrame>;

export function observedHandover(before: SceneFrame["ues"][number] | undefined,
  after: SceneFrame["ues"][number]) {
  if (!after.ho_flash || !before?.target || !after.target || before.serving === after.serving) {
    return undefined;
  }
  return { from: before.target, to: after.target };
}
