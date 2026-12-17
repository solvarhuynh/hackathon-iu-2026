/// <reference types="node" />
import assert from "node:assert/strict";
import { test } from "node:test";
import {
  contains,
  greeting,
  spot,
  hit,
  nextProgress,
  wasteM2,
  tokenOf,
  idsOf,
  keepSnapshot,
  type Sheet,
} from "../src/lib/model";
test("waste follows the received layout and the actual fabric dimensions", () => {
  assert.equal(wasteM2({ L: 6000, W: 1500, util: 0.75 }), 2.25);
  assert.equal(wasteM2({ L: 1200, W: 500, util: 0.5 }), 0.3);
  assert.equal(wasteM2({ L: 500, W: 500, util: 1 }), 0);
});
const fixture = {
  L: 400,
  W: 200,
  n: 2,
  radii: { circle: 5 },
  placements: [
    { set_id: 4, piece_id: "circle", center: [50, 20] },
    {
      set_id: 13,
      piece_id: "A",
      vertices: [
        [0, 0],
        [10, 0],
        [10, 10],
        [5, 10],
        [5, 5],
        [0, 5],
      ],
    },
  ],
  issue: "",
  completed: [],
  revision: 1,
} as unknown as Sheet;
test("QR accepts only a field token. Scanned hosts never select the API server", () => {
  const t = "abcd".repeat(12);
  assert.equal(tokenOf("https://app.example/mobile/#ticket=" + t), t);
  for (const invalid of [
    "https://app.example/mobile/?ticket=" + t,
    "javascript:" + t,
    t + "0",
    "invalid",
  ])
    assert.equal(tokenOf(invalid), "");
});
test("use actual set IDs, allow undo and never count a set twice", () => {
  assert.deepEqual(idsOf(fixture), [4, 13]);
  const next = { ...fixture, ...nextProgress(fixture, 4) };
  assert.deepEqual(next.completed, [4]);
  assert.deepEqual(nextProgress(next, 4).completed, []);
  assert.throws(() => nextProgress(next, 1));
});
test("tap maps both orientations and respects circles and concave outlines", () => {
  assert.equal(hit(fixture, 0.125, 0.9, false)?.set_id, 4);
  assert.equal(hit(fixture, 0.1, 0.125, true)?.set_id, 4);
  assert.equal(hit(fixture, 0.5, 0.5, true), undefined);
  assert(contains(fixture.placements[1], {}, 7, 7));
  assert(!contains(fixture.placements[1], {}, 2, 7));
});

test("welcome follows the device clock at each boundary", () => {
  assert.deepEqual(
    [0, 4, 5, 10, 11, 13, 14, 17, 18, 23].map(greeting),
    [
      "tối",
      "tối",
      "sáng",
      "sáng",
      "trưa",
      "trưa",
      "chiều",
      "chiều",
      "tối",
      "tối",
    ].map((period) => "Chào buổi " + period),
  );
});

test("marking and undoing a set preserves a linked report at index zero", () => {
  const sheet = { ...fixture, issue: "Rách", issueAt: 0 };
  const first = nextProgress(sheet, 4);
  const undone = nextProgress({ ...sheet, ...first }, 4);
  assert.equal(first.issueAt, 0);
  assert.equal(undone.issueAt, 0);
  assert.equal(undone.issue, sheet.issue);
});

test("the reported position maps back to the tapped piece in both orientations", () => {
  for (const vertical of [true, false]) {
    const point = spot(fixture, 0, vertical)!;
    assert.equal(
      hit(fixture, point.x, point.y, vertical),
      fixture.placements[0],
    );
  }
  assert.deepEqual(spot(fixture, 1, false), { x: 5 / 400, y: 1 - 5 / 200 });
  assert.equal(spot(fixture, 2, false), null);
});

test("only a pristine practice sheet follows an updated sample", () => {
  const sample = {
    sheet: { ...fixture, created: 0 },
    ticket: "",
    pending: false,
  };
  assert.equal(keepSnapshot(null), false);
  assert.equal(keepSnapshot(sample), false);
  assert.ok(keepSnapshot({ ...sample, ticket: "abcd".repeat(12) }));
  assert.ok(keepSnapshot({ ...sample, pending: true }));
  for (const patch of [
    { completed: [4] },
    { issue: "Lỗi vải" },
    { issueAt: 0 },
    { created: 123456789 },
  ]) {
    assert.ok(
      keepSnapshot({ ...sample, sheet: { ...sample.sheet, ...patch } }),
    );
  }
});
