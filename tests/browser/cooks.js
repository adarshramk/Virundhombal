import assert from "node:assert/strict";
import { kitchen } from "./kitchen.js";
const {
  browser,
  p,
  errors,
  calls,
  l,
  wait,
  act,
  text,
  fixed,
  shot,
  click,
  reload,
  read,
  layout,
  mobile,
  fixture,
  url,
} = await kitchen("screenshots/milestone-6.1/");
const change = (n) => click("[data-act=cookState][data-key=Cook-" + n + "]");
const view = async () => (await read()).view;
const pair = [
  ["a", "Curry", [15]],
  ["b", "Rice", [15]],
];
const startSecond = async () => {
  await fixture(pair);
  await click('.ready:visible:has-text("Cook-2") button');
  await fixed(2100);
  await change(2);
  await wait("#modal [data-act=resumeWith]");
  const s = await view(),
    [key] = Object.keys(s.interruptions);
  assert.equal(s.timers[key].elapsed, 300);
  assert.equal(s.timers[key].remaining, 600);
  assert.equal(
    s.resources.occupied[s.interruptions[key].row.allocations.Burner[0]],
    key,
  );
  return key;
};
try {
  await fixed(1800);
  await p.goto(url);
  await p.waitForFunction(() =>
    document.querySelector("#estimate")?.textContent.includes("Review"),
  );
  await fixture([
    [
      "curry",
      "Paneer curry",
      [10, 15],
      "main",
      [{ name: "Chop onions" }, { name: "Prepare masala" }],
    ],
  ]);
  await act("startTask");
  await fixed(2100);
  await act("done");
  await wait("[data-early=Cook-1]");
  assert.match(await text("[data-early]"), /Prepare masala · 15 min/);
  await wait("[data-act=startTask]:visible");
  await reload();
  await wait("[data-early] [data-act=startTask]:visible");
  assert.match(await text("[data-early]"), /Take a 5 min break/);
  await shot("early-choices");
  assert.equal(
    (await view()).snapshot.events.filter((e) => e.kind === "TASK_COMPLETED")
      .length,
    1,
  );
  await act("suggestBreak");
  const initial = await view();
  assert.deepEqual(initial.resources.breaks, { "Cook-1": 45600 });
  assert.equal(initial.break_history[0].duration, 300);
  await fixed(2220);
  await reload();
  assert.equal(await text("[data-break] .timer"), "03:00");
  await shot("active-break");
  await act("theme");
  await shot("dark-break");
  await layout();
  await act("theme");
  await act("endBreak");
  assert.equal((await view()).break_history[0].end, 45420);
  await act("startTask");
  await fixed(3120);
  await act("done");
  assert.match(await text(".finish"), /Break time across cooks\s*2 min/);
  await act("finish");
  await fixture([["a", "Curry", [10, 15]]]);
  await act("startTask");
  await fixed(2100);
  await act("done");
  await click("[data-early] [data-act=startTask]");
  assert.equal((await view()).active["a/2"].start, 45300);
  assert.deepEqual((await read()).early, {});
  assert.deepEqual((await view()).break_history, []);
  console.log("Early completion and recorded break passed");
  await fixture(pair);
  for (let i = 0; i < 3; i++) {
    await change(2);
    const away = await view();
    assert(
      Object.values(away.accepted).every(
        (r) => !r.allocations.Cook.includes("Cook-2"),
      ),
    );
    if (!i) await shot("cook-unavailable");
    await change(2);
    assert.equal((await view()).resources.offline.length, 0);
    assert.equal(await l('.ready:visible:has-text("Cook-2")').count(), 1);
  }
  await reload();
  await shot("cook-restored");
  await layout();
  await mobile("mobile-cook-status");
  await change(2);
  await change(1);
  assert.equal((await view()).forecast, "BLOCKED");
  await act("close");
  await change(1);
  await wait(".ready:visible");
  assert.equal((await view()).resources.offline[0], "Cook-2");
  const key = await startSecond();
  await shot("interrupted-task");
  await act("resumeWith");
  const handed = (await view()).active[key];
  assert.deepEqual(handed.allocations.Cook, ["Cook-1"]);
  assert.equal(handed.finish - handed.start, 600);
  await change(2);
  await reload();
  assert.deepEqual((await view()).active, { [key]: handed });
  await fixed(2700);
  await act("done");
  assert.equal((await view()).timers[key].elapsed, 900);
  const returned = await startSecond();
  await act("close");
  await reload();
  await change(2);
  await click('[data-act=resumeWith]:has-text("Resume with Cook-2")');
  const row = (await view()).active[returned];
  assert.deepEqual(row.allocations.Cook, ["Cook-2"]);
  assert.equal(row.finish - row.start, 600);
  console.log(
    "Repeated restoration, blocked kitchen and both supervised returns passed",
  );
  await fixture([
    ["a", "Rice", [10]],
    ["b", "Curry", [10]],
    [
      "c",
      "Rest dough",
      [20],
      "side",
      [{ equipment: { Mixer: 1 }, attention: "passive", cooks: 0 }],
    ],
  ]);
  for (let i = 0; i < 3; i++) await act("startTask");
  await fixed(2100);
  await click('[data-active="a/1"] [data-act=done]');
  await click('[data-active="b/1"] [data-act=done]');
  assert.equal(await l("[data-early]").count(), 2);
  await act("suggestBreak");
  assert.equal(await l("[data-early]").count(), 1);
  await fixed(2160);
  await act("suggestBreak");
  await reload();
  assert.deepEqual(await l("[data-break] .timer").allTextContents(), [
    "04:00",
    "05:00",
  ]);
  assert.equal((await view()).resources.occupied["Mixer-1"], "c/1");
  await fixed(2400);
  await p.waitForFunction(
    () => document.querySelectorAll("[data-break]").length === 1,
  );
  await reload();
  assert.equal(
    (await view()).break_history.filter((b) => b.end === 45600).length,
    1,
  );
  await change(2);
  assert.deepEqual((await view()).resources.breaks, {});
  await change(2);
  await reload();
  assert.equal(await text("[data-active] .timer"), "10:00");
  await fixed(3000);
  await act("done");
  assert.match(await text(".finish"), /Break time across cooks\s*9 min/);
  assert.deepEqual(errors, []);
  console.log(
    "Overlapping breaks, passive equipment and expiry passed",
    calls.length,
    "API calls",
  );
} catch (e) {
  console.error(errors, (await text("body")).slice(-1200));
  throw e;
} finally {
  await browser.close();
}
