import assert from "node:assert/strict";
import test from "node:test";
import type { Frame } from "../contract/frame.ts";
import { parseReplay, validateFrame } from "../contract/validate.ts";
import { ReplaySource } from "../src/frame-source.ts";
import { ROOM } from "../src/indoor.ts";
import { MockSource } from "../src/mock-source.ts";
import { toWorld, projectFrame, observedHandover, UE_COLORS } from "../src/project-frame.ts";
import { concourseLayout } from "../src/scene/environment-layout.ts";

const frame = {
  t_s: 0,
  energy_wh: 1.5,
  power_w: 150,
  ho: 5,
  drops: 1,
  cells: [{ id: 9, pos: [10, 15, 3], mode: "on", tx_dbm: 24, u_ratio: 0.6, n_ue: 1 }],
  ues: [{ id: 16, pos: [6, 18, 1], serving: 9, rlf: false, dropped: false, ho_flash: true }],
} satisfies Frame;

test("contract accepts a frame and rejects malformed fields", () => {
  assert.equal(validateFrame(frame), true);
  assert.equal(validateFrame({ ...frame, power_w: "150" }), false);
  assert.equal(validateFrame({ ...frame, extra: 5 }), false);
  assert.equal(validateFrame({ ...frame, cells: [{ ...frame.cells[0], mode: "off" }] }), false);
  assert.equal(validateFrame({ ...frame, cells: [{ ...frame.cells[0], u_ratio: 1.1 }] }), false);
  assert.equal(validateFrame({ ...frame, ues: [{ ...frame.ues[0], pos: [3, 2] }] }), false);
  assert.throws(() => parseReplay(JSON.stringify([frame, frame])), /t_s/);
  assert.throws(() => parseReplay(JSON.stringify({ ...frame, cells: [] })), /serving/);
  assert.throws(() => parseReplay(JSON.stringify({ ...frame, ues: [...frame.ues, ...frame.ues] })), /trùng/);
});

test("simulator XYZ maps to Three.js Y-up and links use cell IDs", () => {
  assert.deepEqual(toWorld([0, 0, 0]), [0, 0, 0]);
  assert.deepEqual(toWorld([10, 35, 3]), [10, 3, -35]);
  assert.deepEqual(toWorld(ROOM), [120, 3, -50]);
  const projected = projectFrame(frame);
  assert.deepEqual(projected.ues[0].pos, [6, 1, -18]);
  assert.deepEqual(projected.ues[0].target, projected.cells[0].pos);
  assert.equal(projected.ues[0].color, UE_COLORS.handover);
});

test("viewer projection is identical for MockSource and ReplaySource with equal frames", () => {
  for (const policy of ["all_on", "agent"] as const) {
    const mock = new MockSource(42, policy);
    const times = [0, 6, 22, 80, 600];
    const sampled = times.map(t => mock.seek(t));
    assert(sampled.every(snapshot => validateFrame(snapshot)));
    const replay = new ReplaySource(JSON.stringify(sampled));
    for (const t of times) {
      assert.deepEqual(projectFrame(replay.seek(t)), projectFrame(mock.seek(t)));
    }
    assert.equal(replay.reset().t_s, 0);
    assert.equal(replay.next(5).t_s, 0);
    assert.equal(replay.next(1).t_s, 6);
    assert.equal(replay.seek(700).t_s, 600);
  }
});

test("paired mock sources share trajectories and respect room boundaries", () => {
  const train = new MockSource(42, "all_on");
  const control = new MockSource(42, "all_on", "test1");
  const agent = new MockSource(42, "agent", "test1");
  for (const t of [0, 16, 55, 600]) {
    assert.equal(train.seek(t).ues.length, 120);
    const left = control.seek(t);
    const right = agent.seek(t);
    assert.equal(left.ues.length, 132);
    assert.deepEqual(left.ues.map(ue => ue.pos), right.ues.map(ue => ue.pos));
    assert(left.ues.every(ue => ue.pos.every((coordinate, axis) =>
      coordinate >= 0 && coordinate <= ROOM[axis])));
    assert(left.cells.every(cell => cell.mode === "on"));
    assert(right.cells.some(cell => cell.mode !== "on"));
  }
});

test("handover art needs a live flag and both observed endpoints", () => {
  const first = projectFrame(frame);
  const secondFrame = {
    ...frame, t_s: 1,
    cells: [...frame.cells, { ...frame.cells[0], id: 10, pos: [30, 15, 3] }],
    ues: [{ ...frame.ues[0], serving: 10 }],
  } satisfies Frame;
  const second = projectFrame(secondFrame);
  assert.deepEqual(observedHandover(first.ues[0], second.ues[0]), {
    from: [10, 3, -15], to: [30, 3, -15],
  });
  assert.equal(observedHandover(undefined, second.ues[0]), undefined);
  assert.equal(observedHandover(first.ues[0], { ...second.ues[0], ho_flash: false }), undefined);
  const replay = new ReplaySource(JSON.stringify([frame, secondFrame]));
  const replayFirst = projectFrame(replay.reset());
  const replaySecond = projectFrame(replay.next(1));
  assert.deepEqual(observedHandover(replayFirst.ues[0], replaySecond.ues[0]),
    observedHandover(first.ues[0], second.ues[0]));
});

test("replacing or adding an environment leaves the network projection unchanged", () => {
  const original = structuredClone(frame);
  const frozen = JSON.parse(JSON.stringify(frame)) as Frame;
  Object.freeze(frozen.cells[0].pos);
  Object.freeze(frozen.ues[0].pos);
  const firstLayout = concourseLayout(ROOM);
  const firstNetwork = projectFrame(frozen);
  const secondLayout = concourseLayout([92, 45, 4], true);
  assert.notDeepEqual(firstLayout, secondLayout);
  assert.deepEqual(projectFrame(frozen), firstNetwork);
  assert.deepEqual(frozen, original);
});
