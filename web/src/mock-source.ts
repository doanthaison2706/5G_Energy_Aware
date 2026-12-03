import type { CellMode, Frame, Position, UeFrame } from "../contract/frame.ts";
import type { FrameSource } from "./frame-source.ts";
import { CELL_LAYOUT, EPISODE_S, ROOM, UE_COUNTS } from "./indoor.ts";

export type Policy = "all_on" | "agent";
type Preset = keyof typeof UE_COUNTS;

const PERIOD = 45;
const MOCK_ENERGY_WH = {
  all_on: [0, 41, 83, 125, 168, 210, 254],
  agent: [0, 33, 66, 100, 133, 166, 198],
};

function randomFrom(seed: number) {
  let state = seed >>> 0;
  return () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 2 ** 32;
  };
}

function reflect(value: number, edge: number) {
  const folded = ((value % (2 * edge)) + 2 * edge) % (2 * edge);
  return Math.min(folded, 2 * edge - folded);
}

function modeAt(t: number, id: number, policy: Policy): CellMode {
  if (policy === "all_on") return "on";
  const phase = (t + id * 5) % PERIOD;
  if ([1, 4, 7, 10].includes(id)) {
    if (phase < 18) return "sleep";
    if (phase < 23) return "waking";
  }
  if (id === 8 && phase >= 12 && phase < 16) return "waking";
  return "on";
}

function eventsSince(t: number, first: number, period: number) {
  return t < first ? 0 : 1 + Math.floor((t - first) / period);
}

export class MockSource implements FrameSource {
  readonly startTime = 0;
  readonly endTime = EPISODE_S;
  private time = 0;
  private readonly policy: Policy;
  private readonly movements;

  constructor(seed: number, policy: Policy, preset: Preset = "train") {
    this.policy = policy;
    const rand = randomFrom(seed);
    this.movements = Array.from({ length: UE_COUNTS[preset] }, () => {
      const x = rand() * ROOM[0];
      const y = rand() * ROOM[1];
      const angle = rand() * 2 * Math.PI;
      const speed = 0.55 + rand() * 0.72;
      return { x, y, dx: speed * Math.cos(angle), dy: speed * Math.sin(angle) };
    });
  }

  next(dt: number) {
    return this.seek(this.time + dt);
  }

  reset() {
    return this.seek(this.startTime);
  }

  seek(t: number): Frame {
    this.time = Math.min(this.endTime, Math.max(this.startTime, t));
    const time = this.time;
    const modes = CELL_LAYOUT.map((_, id) => modeAt(time, id, this.policy));
    const agent = this.policy === "agent";
    const load = CELL_LAYOUT.map(() => 0);
    let ho = 0;
    let drops = 0;

    // All cell assignments, counters and KPI values below are scripted demo data.
    const ues: UeFrame[] = this.movements.map(({ x, y, dx, dy }, id) => {
      const period = (agent ? 28 : 32) + id % 9;
      const firstHo = 1.5 + (id * 1.37) % 24;
      const firstDrop = id % 8 === 0 ? 0.2 + id % 11 : Infinity;
      const hoCount = eventsSince(time, firstHo, period);
      const dropPeriod = agent ? 30 : 34;
      const dropCount = eventsSince(time, firstDrop, dropPeriod);
      const dropAge = dropCount ? time - firstDrop - (dropCount - 1) * dropPeriod : Infinity;
      const hoAge = hoCount ? time - firstHo - (hoCount - 1) * period : Infinity;
      const scriptedCell = (id + hoCount + (agent ? 2 : 0)) % modes.length;
      const dropped = dropAge < 1.15;
      const serving = dropped || id % 37 === 0 || modes[scriptedCell] !== "on" ? -1 : scriptedCell;
      if (serving >= 0) load[serving] += 1;
      ho += hoCount;
      drops += dropCount;
      return {
        id, serving, dropped, ho_flash: serving >= 0 && hoAge < 1.25,
        rlf: serving >= 0 && (time + id * 1.25) % 37 > 35.5,
        pos: [reflect(x + dx * time, ROOM[0]), reflect(y + dy * time, ROOM[1]), 1.2],
      };
    });
    const energy = MOCK_ENERGY_WH[this.policy];
    const keyTime = time / (EPISODE_S / (energy.length - 1));
    const key = Math.min(energy.length - 2, Math.floor(keyTime));
    const mix = keyTime - key;
    return {
      t_s: time,
      energy_wh: energy[key] * (1 - mix) + energy[key + 1] * mix,
      power_w: this.policy === "all_on"
        ? 1505 + 39 * Math.sin(time / 8)
        : 1180 + 80 * Math.sin(time / 11),
      ho,
      drops,
      cells: CELL_LAYOUT.map((pos: Position, id) => ({
        id, pos, mode: modes[id], tx_dbm: modes[id] === "sleep" ? 0 : 20 + (id % 4) * 1.5,
        u_ratio: modes[id] === "on" ? 0.54 + 0.26 * Math.sin(time / 8 + id * 0.8) : 0,
        n_ue: load[id],
      })),
      ues,
    };
  }
}
