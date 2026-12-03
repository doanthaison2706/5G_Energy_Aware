import { Ajv } from "ajv";
import schema from "./frame.schema.json" with { type: "json" };
import type { Frame } from "./frame.ts";

const ajv = new Ajv({ allErrors: true });
export const validateFrame = ajv.compile<Frame>(schema);

export function parseReplay(json: string): Frame[] {
  const value: unknown = JSON.parse(json);
  const frames: unknown[] = Array.isArray(value) ? value : [value];
  if (frames.length === 0) throw new Error("Tệp replay không có frame.");

  let previousTime = -1;
  return frames.map((frame, index) => {
    if (!validateFrame(frame)) {
      throw new Error(`Frame ${index + 1}: ${ajv.errorsText(validateFrame.errors)}`);
    }
    if (frame.t_s <= previousTime) {
      throw new Error(`Frame ${index + 1}: t_s phải tăng nghiêm ngặt.`);
    }
    previousTime = frame.t_s;
    const cellIds = new Set(frame.cells.map(cell => cell.id));
    const ueIds = new Set(frame.ues.map(ue => ue.id));
    if (cellIds.size !== frame.cells.length || ueIds.size !== frame.ues.length) {
      throw new Error(`Frame ${index + 1}: ID cell hoặc UE bị trùng.`);
    }
    if (frame.ues.some(ue => ue.serving !== -1 && !cellIds.has(ue.serving))) {
      throw new Error(`Frame ${index + 1}: serving tham chiếu cell không tồn tại.`);
    }
    return frame;
  });
}
