import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
export async function kitchen(dir) {
  const browser = await chromium.launch({
    channel: process.env.BROWSER_CHANNEL || "msedge",
  });
  const p = await browser.newPage({
    viewport: { width: 1440, height: 1000 },
    timezoneId: "Asia/Kolkata",
  });
  const url = process.env.APP_URL || "http://127.0.0.1:8000/";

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
      data.custom = list.map(
        ([id, name, durations, course = "main", steps = []]) => ({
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
              ...steps[i],
            })),
          },
        }),
      );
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
  return {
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
    timer,
    tones,
    idle,
    click,
    reload,
    read,
    layout,
    mobile,
    fixture,
    url,
  };
}
