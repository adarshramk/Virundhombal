import test from "node:test";
import assert from "node:assert/strict";
import {
  now,
  earlyChoice,
  cookStatus,
  breakLog,
  needsDecision,
  wallSeconds,
  dayStart,
  localDate,
  summary,
  recordHistory,
} from "../../frontend/js/time.js";
import {
  signals,
  preferences,
  persist,
  audible,
} from "../../frontend/js/notifications.js";
const run = {
  mode: "real",
  origin: 1000,
  view: {
    now: 100,
    state: "RUNNING",
    active: { a: { start: 100, finish: 200 }, b: { start: 110, finish: 200 } },
  },
};
const prefs = preferences(null);
test("real elapsed follows timestamps regardless of speed or missing ticks", () => {
  assert.equal(now({ ...run }, 161000), 160);
  assert.equal(now(run, 0), 100);
  const date = new Date(2026, 11, 20, 23, 59);
  assert.equal(localDate(date), "2026-12-20");
  assert.equal(wallSeconds(dayStart(date), date.getTime() + 120000), 86460);
});
test("backwards wall adjustment cannot rewind an observed timer", () => {
  const active = structuredClone(run);
  assert.equal(now(active, 251000), 250);
  assert.equal(now(active, 201000), 250);
  assert.equal(now(structuredClone(active), 261000), 260);
});
test("pause freezes until wall time is reconciled", () => {
  const paused = { ...run, view: { ...run.view, state: "PAUSED", now: 220 } };
  assert.equal(now(paused, 500000), 220);
  assert.deepEqual(signals({}, paused.view, 220, 500000, prefs), []);
  paused.view.state = "RUNNING";
  assert.equal(now(paused, 501000), 500);
});
test("break extensions and early returns count only time taken per cook", () => {
  const changes = [
    { kind: "BREAK_STARTED", at: 10, target: "A", seconds: 300 },
    { kind: "BREAK_STARTED", at: 20, target: "B", seconds: 120 },
    { kind: "BREAK_EXTENDED", at: 30, target: "A", seconds: 120 },
    { kind: "BREAK_ENDED", at: 60, target: "B" },
  ];
  const log = breakLog(changes, 320);
  assert.equal(log.open.A.end, 430);
  assert.equal(log.total, 350);
  assert.equal(log.open.B, undefined);
});
test("material delays are compared to accepted impact", () => {
  const p = { completion: 47100, buffers: { delay: 300 } };
  assert(needsDecision(p, 0));
  assert(!needsDecision(p, 300));
  assert(needsDecision(p, 300, true));
});
test("revised break end alerts once and omits stale return", () => {
  const records = {},
    s = { ...run.view, active: {}, resources: { breaks: { cook: 420 } } };
  assert.deepEqual(signals(records, s, 300, 100, prefs), []);
  assert.deepEqual(signals(records, s, 420, 200, prefs), [
    ["breakEnd", ["cook"]],
  ]);
  assert.deepEqual(signals(records, s, 421, 300, prefs), []);
});
test("one-minute and expiry groups are emitted once even after restoration", () => {
  const records = {};
  assert.deepEqual(signals(records, run.view, 140, 100, prefs), [
    ["minute", ["a", "b"]],
  ]);
  assert.deepEqual(signals(records, run.view, 141, 200, prefs), []);
  assert.deepEqual(signals(records, run.view, 200, 300, prefs), [
    ["expiry", ["a", "b"]],
  ]);
  assert.deepEqual(
    signals(structuredClone(records), run.view, 201, 400, prefs),
    [],
  );
});
test("reminders require sixty wall seconds after delayed rendering", () => {
  const r = {};
  signals(r, run.view, 201, 0, prefs);
  assert.deepEqual(signals(r, run.view, 3500, 59999, prefs), []);
  assert.deepEqual(signals(r, run.view, 3800, 60000, prefs), [
    ["reminder", ["a", "b"]],
  ]);
  assert.deepEqual(
    signals(r, run.view, 7600, 120000, { ...prefs, reminders: false }),
    [],
  );
});
test("extension changes only the revised deadline", () => {
  const r = {},
    s = structuredClone(run.view);
  signals(r, s, 201, 100, prefs);
  s.active.a.finish = 501;
  assert.deepEqual(signals(r, s, 202, 200, prefs), []);
  assert.deepEqual(signals(r, s, 501, 5200, prefs), [["expiry", ["a"]]]);
});
test("wake consolidates missed alerts and updates independent state", () => {
  const r = {},
    s = structuredClone(run.view);
  s.active.a.finish = 250;
  assert.deepEqual(signals(r, s, 205, 70000, prefs, true), [
    ["catchup", ["a", "b"]],
  ]);
  assert.deepEqual(signals(r, s, 206, 71000, prefs), []);
});
test("sound gates and volume survive storage round trip", () => {
  const store = {
    setItem(k, v) {
      this[k] = v;
    },
    getItem(k) {
      return this[k];
    },
  };
  persist(store, { ...prefs, volume: 23, enabled: false });
  assert.equal(preferences(store).volume, 23);
  assert.equal(audible(preferences(store), "real"), false);
  assert.equal(audible(prefs), true);
  assert.equal(audible({ ...prefs, volume: 0 }, "real"), false);
});
test("completion totals use actual events and only real meals enter history once", () => {
  const meal = {
    origin: 0,
    mode: "real",
    recipes: [{ name: "Rice", steps: [{ duration: 120 }] }],
    view: {
      session_id: "x",
      now: 270,
      state: "COMPLETED",
      completed: { a: {} },
      buffer: { consumed: 5, delay: 10 },
      snapshot: {
        events: [
          { at: 90 },
          {
            kind: "SCHEDULE_ACCEPTED",
            at: 120,
            request: { cook: "Cook-1", break_until: 150 },
          },
          { kind: "TASK_EXTENDED", seconds: 60 },
        ],
        plan: {
          tasks: [{ start: 100, finish: 220 }],
          inputs: { kitchen: { deadline: 260 } },
        },
      },
    },
  };
  const m = summary(meal);
  assert.deepEqual(
    [
      m.planned,
      m.elapsed,
      m.consumed,
      m.extra,
      m.breaks,
      m.recoveries,
      m.delay,
    ],
    [120, 180, 5, 60, 1, 1, 10],
  );
  const list = recordHistory([], meal);
  assert.equal(recordHistory(list, meal).length, 1);
  assert.equal(recordHistory(list, { ...meal, mode: "simulation" }), list);
});
test("ten-minute estimate and saved interval are independent of deliberation time", () => {
  const row = { task_id: "chop", start: 100, finish: 700 };
  assert.deepEqual(earlyChoice(row, 400), {
    task: "chop",
    finish: 700,
    estimate: 600,
    actual: 300,
    saved: 300,
  });
  assert.equal(earlyChoice(row, 700), null);
});
test("availability comes from current reservations, never historical allocations", () => {
  const s = {
    resources: { offline: [], occupied: {}, breaks: {} },
    completed: { a: { allocations: { Cook: ["Cook-1"] } } },
  };
  assert.equal(cookStatus(s, "Cook-1"), "Available");
  s.resources.occupied["Cook-1"] = "b";
  assert.equal(cookStatus(s, "Cook-1"), "Working");
  s.resources.occupied = {};
  s.resources.breaks["Cook-1"] = 300;
  assert.equal(cookStatus(s, "Cook-1"), "On break");
  s.resources.offline.push("Cook-1");
  assert.equal(cookStatus(s, "Cook-1"), "Unavailable");
});
test("departure closes an intentional break and idle time is excluded", () => {
  const log = breakLog(
    [
      { kind: "BREAK_STARTED", target: "Cook-1", seconds: 300, at: 0 },
      { kind: "COOK_UNAVAILABLE", target: "Cook-1", at: 120 },
      { kind: "COOK_AVAILABLE", target: "Cook-1", at: 170 },
    ],
    500,
  );
  assert.equal(log.total, 120);
  assert.deepEqual(log.open, {});
});
