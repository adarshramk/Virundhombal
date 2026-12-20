import { test } from "node:test";
import assert from "node:assert/strict";
globalThis.document = { getElementById: () => null };
const { esc, seconds, clock, countdown } =
  await import("../../frontend/js/common.js");
const { payload, defaults } = await import("../../frontend/js/plan.js");
test("clock and countdown", () => {
  assert.equal(seconds("13:00"), 46800);
  assert.equal(clock(46800), "1:00 PM");
  assert.equal(countdown(61), "01:01");
  assert.equal(countdown(-10), "00:00");
});
test("safe text", () =>
  assert.equal(esc("<b>அ</b>"), "&#60;b&#62;அ&#60;/b&#62;"));
test("private information stays local", () => {
  const meal = payload({ config: defaults }, [
    {
      name: "தமிழ்",
      ingredients: [{ notes: "secret note" }],
      steps: [{ equipment: { Mixer: 1 }, description: "secret instructions" }],
    },
  ]);
  assert(!JSON.stringify(meal).includes("secret"));
  assert.equal(meal.kitchen.other.Mixer, 1);
  assert.equal(meal.buffers.transition, 60);
  assert.equal(meal.mode, "BALANCED");
});
test("invalid serving time", () =>
  assert.throws(
    () => payload({ config: { ...defaults, start: "15:00" } }, [{}]),
    /earliest/,
  ));
