import type { Frame } from "../contract/frame.ts";
import { parseReplay } from "../contract/validate.ts";

// A future LiveSource can feed public snapshots through the same viewer boundary.
export interface FrameSource {
  readonly startTime: number;
  readonly endTime: number;
  next(dt: number): Frame;
  seek(t: number): Frame;
  reset(): Frame;
}

export class ReplaySource implements FrameSource {
  readonly startTime: number;
  readonly endTime: number;
  private readonly frames: Frame[];
  private time: number;

  constructor(json: string) {
    this.frames = parseReplay(json);
    this.startTime = this.frames[0].t_s;
    this.endTime = this.frames[this.frames.length - 1].t_s;
    this.time = this.startTime;
  }

  next(dt: number) {
    return this.seek(this.time + dt);
  }

  reset() {
    return this.seek(this.startTime);
  }

  seek(t: number) {
    this.time = Math.min(this.endTime, Math.max(this.startTime, t));
    let lo = 0;
    let hi = this.frames.length;
    while (lo + 1 < hi) {
      const mid = Math.floor((lo + hi) / 2);
      if (this.frames[mid].t_s <= this.time) lo = mid;
      else hi = mid;
    }
    return this.frames[lo];
  }
}
