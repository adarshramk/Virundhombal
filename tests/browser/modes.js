import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
const browser = await chromium.launch({
  channel: process.env.BROWSER_CHANNEL || "msedge",
});
const p = await browser.newPage({
  viewport: { width: 1440, height: 1000 },
  timezoneId: "Asia/Kolkata",
});
const url = process.env.APP_URL || "http://127.0.0.1:8000/";
const dir = "screenshots/milestone-6/";
await mkdir(dir, { recursive: true });
const errors = [],
  calls = [];
p.setDefaultTimeout(5000);
p.on("pageerror", (e) => errors.push(e.message));
p.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
p.on("dialog", (dialog) => dialog.accept());
p.on("requestfailed", (r) => errors.push(r.url()));
p.on("response", async (r) => {
  if (!r.ok())
    errors.push(
      r.url() + " " + r.status() + " " + (await r.text()).slice(0, 150),
    );
  if (r.url().includes("/api/v1/")) calls.push(r.url());
});
await p.addInitScript(() => {
  window.tones = [];
  window.addEventListener("kitchen-tone", (e) => window.tones.push(e.detail));
});
const l = (s) => p.locator(s),
  wait = (s) => l(s).first().waitFor();
const act = async (name, i = 0) => {
  await l('[data-act="' + name + '"]')
    .nth(i)
    .click();
  await p.waitForFunction(() => document.body.dataset.working !== "true");
};
const text = async (s) => l(s).first().innerText();
const fixed = (seconds) =>
  p.clock.setFixedTime(
    new Date(Date.parse("2026-12-20T12:00:00+05:30") + seconds * 1000),
  );
const shot = async (name) => {
  await p.evaluate(() => {
    scrollTo(0, 0);
    document.querySelector("dialog").scrollTop = 0;
  });
  await p.mouse.move(1, 1);
  await p.screenshot({
    path: dir + name + ".png",
    animations: "disabled",
    fullPage: !(await l("dialog").isVisible()),
  });
};
const timer = (name, t) =>
  p.waitForFunction(
    ([name, t]) =>
      document.querySelector('[data-active="' + name + '/1"] .timer')
        ?.textContent === t,
    [name, t],
  );
const tones = () => p.evaluate(() => window.tones);
const idle = () => p.waitForFunction(() => !document.body.dataset.working);
const click = async (selector) => {
  await l(selector).first().click();
  await idle();
};
const reload = async () => {
  await p.reload();
  await click("#modal [data-act=live]");
  await wait("#clock");
  assert.equal(await l("dialog").isVisible(), false);
};
const read = () =>
  p.evaluate(async () => {
    // Use a separate read-only transaction to avoid disturbing application state.
    return new Promise((resolve) => {
      const db = indexedDB.open("Virundhombal");
      db.onsuccess = () => {
        const req = db.result
          .transaction("workspace")
          .objectStore("workspace")
          .get("current");
        req.onsuccess = () => {
          resolve(req.result.data.run);
          db.result.close();
        };
      };
    });
  });
async function layout() {
  for (const width of [1440, 1280, 768, 390, 360]) {
    await p.setViewportSize({ width, height: 900 });
    assert(
      await p.evaluate(
        () =>
          document.documentElement.scrollWidth <= innerWidth &&
          [...document.querySelectorAll("button")].every(
            (b) => !b.offsetWidth || b.scrollWidth <= b.clientWidth + 2,
          ),
      ),
      String(width),
    );
  }
  await p.setViewportSize({ width: 1440, height: 1000 });
}
async function mobile(name) {
  await p.setViewportSize({ width: 390, height: 844 });
  await shot(name);
  await p.setViewportSize({ width: 1440, height: 1000 });
}
async function fixture(list) {
  await fixed(1800);
  await p.evaluate(async (list) => {
    const { load, save } = await import("/js/storage.js");
    const data = await load();
    data.run = null;
    data.meal = null;
    data.custom = list.map(([id, name, durations, course = "main"]) => ({
      personal: true,
      illustration: "jeera-rice",
      description: "Test fixture",
      recipe: {
        schema_version: 1,
        id,
        name,
        course,
        base_servings: 4,
        ingredients: [],
        priority: 0,
        freshness_window: null,
        steps: durations.map((m, i) => ({
          schema_version: 1,
          id: String(i + 1),
          recipe_id: id,
          name: "Cook " + name + " " + (i + 1),
          description: "",
          equipment: { Burner: 1 },
          duration: m * 60,
          attention: "active",
          cooks: 1,
          interruptible: false,
          dependencies: i ? [String(i)] : [],
        })),
      },
    }));
    data.menu = data.custom.map((x) => x.recipe.id);
    Object.assign(data.config, {
      start: "12:30",
      mode: "FASTEST",
      transition: 0,
      buffer: "off",
      burners: 2,
      cooks: 2,
    });
    await save(data);
  }, list);
  await p.reload();
  await wait(".selected");
  await act("review");
  await act("start");
  await wait("[data-act=startTask]");
}
try {
  await fixed(0);
  await p.goto(url);
  await wait("#estimate .rule h3");
  await p.waitForFunction(() =>
    document.querySelector("#estimate").textContent.includes("Review"),
  );
  assert.doesNotMatch(await text("body"), /simulation|demo|skip to next|60×/i);
  const pressure = l("[data-config=pressure_cookers]");
  assert(await pressure.isVisible());
  assert.equal(await pressure.inputValue(), "1");
  assert.equal(await l("[data-config=ovens]").inputValue(), "0");
  await l("#kitchen").screenshot({ path: dir + "equipment-configuration.png" });
  await pressure.selectOption("0");
  await p.waitForTimeout(450);
  await p.reload();
  await wait(".selected");
  assert.equal(await pressure.inputValue(), "0");
  await act("audio");
  await shot("audio-settings");
  await l("[data-pref=volume]").fill("25");
  await act("testTone");
  await p.waitForFunction(() => window.tones.length > 0);
  await act("close");
  await act("review");
  await act("start");
  await wait("#clock");
  assert.match(await text("#clock"), /12:00 PM/);
  assert.equal(await l("[data-active]").count(), 0);
  await act("startTask");
  await fixed(20);
  await p.waitForFunction(
    () => document.querySelector(".timer").textContent === "03:40",
  );
  await act("pause");
  await fixed(40);
  assert.equal(await text(".timer"), "03:40");
  await act("pause");
  assert.equal(await text(".timer"), "03:20");
  await act("discard");
  await l("[data-config=burners]").selectOption("0");
  await p.waitForFunction(() =>
    document.querySelector("#estimate").textContent.includes("needs"),
  );
  assert.match(await text("#estimate"), /Burner/);
  await l("[data-config=burners]").selectOption("2");
  await fixed(-14400);
  await act("review");
  await act("start");
  await act("wait");
  await wait("#waiting");
  await act("start");
  await act("realStart");
  await wait("#clock");
  assert.equal((await read()).view.now, 28800);
  await act("discard");
  await fixed(60);
  await act("review");
  await act("start");
  assert.equal(await l("dialog").isVisible(), false);
  const late = (await read()).view;
  assert.equal(late.now, 43260);
  assert.equal(late.buffer.delay, 0);
  assert(late.buffer.remaining <= 600);
  await act("discard");
  await fixed(1800);
  await act("review");
  await act("start");
  assert.match(await text("#modal"), /Delay/);
  await fixed(1805);
  await act("accept");
  await act("startTask");
  assert.equal(Object.values((await read()).view.active)[0].start, 45005);
  await act("discard");
  await fixed(39600);
  await act("review");
  await act("start");
  assert.match(await text("#modal"), /has passed/);
  await l("#modal summary").click();
  await l("#serveDate").fill("2026-12-21");
  await l("#serveTime").fill("00:30");
  await act("realChange");
  assert.match(await text("aside"), /next day/i);
  if (await l("dialog").isVisible()) await act("close");
  await act("discard");
  console.log("Clock, midnight, pause, settings and equipment defaults passed");
  await fixture([
    ["a", "Rice", [5]],
    ["b", "Curry", [12]],
  ]);
  await act("startTask");
  await act("startTask");
  await act("audio");
  assert.equal(await l("[data-pref=volume]").inputValue(), "25");
  await fixed(2220);
  await timer("b", "05:00");
  await act("close");
  await timer("a", "00:00");
  assert.match(await text(".pending"), /02:00 overdue/);
  await shot("awaiting-confirmation");
  await click('[data-active="a/1"] [data-act=extend]');
  await act("more", 1);
  await timer("a", "05:00");
  await reload();
  await timer("a", "05:00");
  await act("mute");
  const before = await tones();
  await fixed(2520);
  await timer("a", "00:00");
  await p.waitForTimeout(600);
  assert.deepEqual(await tones(), before);
  await act("mute");
  await fixture([
    ["a", "Rice", [5, 2]],
    ["b", "Curry", [5]],
  ]);
  await act("startTask");
  await act("startTask");
  await p.waitForTimeout(1300);
  await fixed(2098);
  await timer("a", "00:02");
  await p.waitForTimeout(1000);
  await fixed(2100);
  await timer("a", "00:00");
  await p.waitForTimeout(1200);
  assert.deepEqual(
    (await tones()).filter((x) => x.kind === "expiry"),
    [{ kind: "expiry", count: 2 }],
  );
  await fixed(2159);
  await timer("a", "00:00");
  await p.waitForTimeout(650);
  await fixed(2160);
  await p.waitForTimeout(750);
  assert.equal((await tones()).filter((x) => x.kind === "reminder").length, 1);
  await click('[data-active="a/1"] [data-act=done]');
  assert.equal(await l(".pending").count(), 1);
  await act("startTask");
  assert.equal(await l('[data-active="a/2"]').count(), 1);
  await fixture([
    ["paneer", "Paneer curry", [25]],
    ["rice", "Jeera rice", [15], "side"],
    ["sweet", "Paal payasam", [10], "dessert"],
  ]);
  await act("startTask");
  await act("startTask");
  await fixed(2700);
  await click('[data-active="rice/1"] [data-act=done]');
  await act("equipment");
  await act("fail", 1);
  assert.match(await text("#modal"), /5 min earlier/);
  assert.match(
    await text("#modal"),
    /Serve together[\s\S]*1:05 PM[\s\S]*Serve dessert separately[\s\S]*Serve 1:00 PM/,
  );
  await shot("serving-choice");
  await act("accept", 1);
  await reload();
  assert.equal((await read()).resolution.state, "accepted");
  await fixed(3300);
  await act("done");
  await act("startTask");
  await fixed(3900);
  await act("done");
  assert.match(await text(".finish"), /1:05 PM/);
  assert.equal(
    (await read()).view.snapshot.events.filter(
      (e) => e.kind === "SCHEDULE_ACCEPTED",
    ).length,
    1,
  );
  await act("finish");
  console.log(
    "Independent and simultaneous timers, extensions, split service passed",
  );
  // Full personal recipe journey through the editor and real API.
  await fixed(1800);
  for (let i = 0; i < 3; i++) await click(".selected .tick");
  await act("new");
  await l("[name=name]").fill("Family paneer curry");
  for (const [i, name] of [
    "Chop onions",
    "Soften onions",
    "Cook sauce",
    "Fold in paneer",
    "Garnish",
  ].entries()) {
    if (i) await click("[data-edit=step]");
    await l("[name=title]").last().fill(name);
    await l("[name=minutes]")
      .last()
      .fill(i ? "2" : "10");
    await l("[data-edit=tool]").last().click();
  }
  await click("form .gold");
  await wait(".selected");
  await l("[data-config=cooks]").selectOption("1");
  await act("review");
  await act("start");
  await act("startTask");
  await fixed(2100);
  await act("done");
  assert.equal(Object.values((await read()).view.completed)[0].finish, 45300);
  await wait("[data-act=startTask]");
  await shot("next-task");
  await act("takeBreak");
  await l("#custom").fill("25");
  await act("breakMinutes", 4);
  await wait("[data-act=approveBreak]");
  assert.match(await text("#modal"), /serving delay/);
  await act("close");
  assert.deepEqual((await read()).view.resources.breaks, {});
  await act("takeBreak");
  await act("breakMinutes", 1);
  await fixed(2220);
  await p.waitForFunction(
    () =>
      document.querySelector("[data-break] .timer")?.textContent === "03:00",
  );
  await shot("active-break");
  await mobile("mobile-break");
  await reload();
  assert.equal(await text("[data-break] .timer"), "03:00");
  await act("takeBreak");
  await shot("break-extension");
  await act("breakMinutes");
  await reload();
  assert.equal(await text("[data-break] .timer"), "05:00");
  await act("endBreak");
  await wait("[data-act=startTask]");
  await act("takeBreak");
  await act("breakMinutes");
  await fixed(2338);
  await p.waitForTimeout(1200);
  await fixed(2340);
  await wait("[data-act=startTask]");
  assert.equal(await l("[data-break]").count(), 0);
  assert.equal(await l("[data-active]").count(), 0);
  assert.equal((await tones()).filter((x) => x.kind === "breakEnd").length, 2);
  await act("equipment");
  await act("fail");
  assert.equal(await l("dialog").isVisible(), false);
  assert.equal((await read()).resolution.state, "accepted");
  await reload();
  assert.match(await text(".ready:visible"), /Burner-2/);
  await act("startTask");
  await act("equipment");
  await act("fail");
  await wait("[data-act=restartTask]");
  await shot("equipment-recovery");
  await act("close");
  await reload();
  await act("equipment");
  await act("restoreUnit");
  await act("restartTask");
  await reload();
  await wait("[data-act=startTask]");
  await act("startTask");
  await act("extend");
  await l("#extra").fill("20");
  await act("more", 3);
  await wait("#modal [data-act=accept]");
  await act("reject");
  await reload();
  assert.equal((await read()).resolution.state, "rejected");
  await act("recover");
  await act("accept");
  await reload();
  const resolved = (await read()).resolution.id;
  await shot("live-dashboard");
  await layout();
  await act("theme");
  await layout();
  await shot("dark-live");
  await act("theme");
  await mobile("mobile-live");
  for (let i = 0; i < 4; i++) {
    const active = Object.values((await read()).view.active)[0];
    await fixed(active.finish - 43200);
    await act("done");
    assert.equal(await l("dialog").isVisible(), false);
    if (i === 1) await reload();
    if (i < 3) await act("startTask");
  }
  await wait(".finish");
  await shot("meal-completion");
  assert.match(await text(".finish"), /5 steps/);
  assert.equal((await read()).resolution.id, resolved);
  await act("finish");
  await wait("[data-act=history]");
  await act("history");
  assert.match(await text("#modal"), /Family paneer curry/);
  await act("close");
  await p.reload();
  await wait(".card");
  await p.evaluate(() => {
    window.AudioContext = class {
      constructor() {
        throw Error("Unavailable");
      }
    };
  });
  await act("audio");
  await act("testTone");
  assert.match(await text("#soundStatus"), /unavailable/);
  assert.deepEqual(errors, []);
  console.log(
    "Personal cooking and breaks passed.",
    calls.length,
    "API calls. No failed requests or console errors.",
  );
} catch (e) {
  console.error(errors, (await text("body")).slice(-1000));
  throw e;
} finally {
  await browser.close();
}
