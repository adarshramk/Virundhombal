import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
const b = await chromium.launch({
  channel: process.env.BROWSER_CHANNEL || "msedge",
});
const p = await b.newPage({ viewport: { width: 1440, height: 1000 } });
p.setDefaultTimeout(5000);
const errors = [],
  failures = [],
  calls = [];
let offline = false,
  plan,
  start;
p.on("pageerror", (e) => errors.push(e.message));
p.on("console", (m) => {
  if (m.type() === "error" && !offline) errors.push(m.text());
});
p.on("requestfailed", (r) => {
  if (!offline) failures.push(r.url());
});
p.on("response", async (r) => {
  if (!r.ok() && !offline) failures.push(r.url() + r.status());
  if (r.url().includes("/api/v1/")) calls.push(r.url().split("/").pop());
  if (r.ok() && r.url().endsWith("/sessions/start"))
    start = (await r.json()).data;
});
p.on("dialog", (d) => d.accept());
const l = (x) => p.locator(x),
  act = (a, root = "") =>
    l(root + ' [data-act="' + a + '"]')
      .first()
      .click(),
  wait = (x) => l(x).first().waitFor(),
  shot = async (name, fullPage = false) => {
    await p.mouse.move(1, 1);
    await p.screenshot({
      path: "screenshots/milestone-6/" + name + ".png",
      fullPage,
      animations: "disabled",
    });
  };
const expectCount = async (sel, n) =>
  p.waitForFunction(
    ([sel, n]) => document.querySelectorAll(sel).length === n,
    [sel, n],
  );
async function layout(screen) {
  for (let width of [1440, 1280, 768, 390, 360]) {
    await p.setViewportSize({ width, height: width < 500 ? 844 : 1000 });
    let issues = await p.evaluate(() => {
      const problem = [];
      if (document.documentElement.scrollWidth > innerWidth)
        problem.push("viewport");
      for (let el of document.querySelectorAll(
        "button,dialog[open],.box,.card,nav",
      )) {
        if (!el.clientWidth || el.closest(".scroll")) continue;
        if (el.scrollWidth > el.clientWidth + 2)
          problem.push(el.className + " " + el.textContent.slice(0, 28));
      }
      return problem;
    });
    assert.deepEqual(issues, [], screen + " " + width + " " + issues);
  }
  console.log(screen, "widths OK");
  await p.setViewportSize({ width: 1440, height: 1000 });
}
async function mobile(name) {
  await p.setViewportSize({ width: 390, height: 844 });
  await p.evaluate(() => scrollTo(0, 0));
  await shot(name);
  await p.setViewportSize({ width: 1440, height: 1000 });
}
async function close() {
  await act("close", "#modal");
  await l("dialog").waitFor({ state: "hidden" });
}
async function create(name, minutes = "3") {
  await act("new");
  await l("[name=name]").fill(name);
  await l("[name=title]").fill("Mix <b>slowly</b>");
  await l("[name=minutes]").fill("0");
  await l("form .gold").click();
  assert.equal(
    await l("[name=minutes]").evaluate((e) => e.validity.valid),
    false,
  );
  await l("[name=minutes]").fill(minutes);
  await l("[data-edit=ingredient]").click();
  await l("[name=ingredient]").fill("Coconut");
  await l("[name=quantity]").fill("1");
  await l("[name=unit]").fill("cup");
  await l("form .gold").click();
  await l("dialog").waitFor({ state: "hidden" });
  await p.getByText(name, { exact: true }).first().waitFor();
}
try {
  await mkdir("screenshots/milestone-6", { recursive: true });
  await p.goto(process.env.APP_URL || "http://127.0.0.1:8000/");
  await expectCount(".card", 12);
  await wait("#estimate .rule h3");
  await p.waitForFunction(() =>
    document.querySelector("#estimate").textContent.includes("Review"),
  );
  assert.equal(await l(".selected").count(), 3);
  await shot("cookbook-light", true);
  await mobile("mobile-cookbook");
  await layout("Cookbook");
  await act("theme");
  await shot("cookbook-dark", true);
  await p.reload();
  await wait(".night .card");
  await layout("Dark cookbook");
  await act("theme");
  await l("#search").fill("சப்பாத்தி");
  await expectCount(".card", 1);
  await l("#search").fill("nonesuch");
  await expectCount(".card", 0);
  await l("#search").fill("");
  await l("#filter").selectOption("dessert");
  await expectCount(".card", 3);
  await l("#filter").selectOption("");
  await l(".tick").nth(3).click();
  await expectCount(".selected", 4);
  await l(".tick").nth(3).click();
  await l(".card [data-act=options]").first().click();
  await act("copy", "#modal");
  await shot("recipe-editor");
  await layout("Recipe editor");
  await l("form .gold").click();
  await expectCount(".card", 13);
  assert.equal(
    await l(".card h3")
      .getByText("Paneer Butter Masala", { exact: true })
      .count(),
    1,
  );
  await create("Family relish");
  await create("எங்கள் குடும்பத்தின் பண்டிகை சிறப்பு தேங்காய் சட்னி");
  await l(".card [data-act=edit]").first().click();
  await l("[name=name]").fill("தமிழ் சட்னி");
  await l("form .gold").click();
  await l("dialog").waitFor({ state: "hidden" });
  await p.reload();
  await expectCount(".card", 15);
  await wait(".card");
  assert.equal(await l(".card h3").first().textContent(), "தமிழ் சட்னி");
  await layout("Tamil cookbook");
  await p.setViewportSize({ width: 360, height: 844 });
  await act("configure");
  assert(await l("#advanced").evaluate((el) => el.open));
  await p.setViewportSize({ width: 1440, height: 1000 });
  await l("#advanced > summary").click();
  for (let i = 0; i < 3; i++) await l(".tick").nth(i).click();
  await expectCount(".selected", 3);
  await l("#advanced > summary").click();
  await wait("#advanced[open]");
  await p.waitForFunction(() =>
    document.querySelector("#estimate").textContent.includes("Review"),
  );
  await shot("kitchen-configuration");
  const req = p.waitForResponse(
    (r) =>
      r.url().endsWith("/plans") &&
      r.request().postDataJSON().mode === "FASTEST",
  );
  await l("[data-config=mode]").selectOption("FASTEST");
  plan = (await (await req).json()).data;
  await act("review", "#estimate");
  await wait(".chart");
  await shot("meal-plan", true);
  await layout("Plan");
  await l("#view").selectOption("cook");
  await shot("cooking-timeline");
  await l(".bar").first().click();
  await wait("dialog[open]");
  await close();
  await act("insights");
  await wait("dialog progress");
  await shot("kitchen-insights");
  await close();
  offline = true;
  await p.route("**/api/v1/plans", (route) => route.abort());
  await act("regen");
  await wait("#notice:not([hidden])");
  assert(await l(".chart").isVisible());
  await p.unroute("**/api/v1/plans");
  offline = false;
  const setTime = (delta) =>
    p.clock.setFixedTime(
      new Date(2026, 11, 20, 0, 0, plan.recommended_start + delta),
    );
  await setTime(0);
  await act("start");
  await act("startTask");
  await expectCount("[data-active]", 1);
  await act("startTask");
  await expectCount("[data-active]", 2);
  assert.deepEqual(Object.values(start.accepted), plan.plan.tasks);
  await shot("live-kitchen");
  await mobile("mobile-live-kitchen");
  await layout("Live");
  let before = await l(".timer").allTextContents(),
    requests = calls.length;
  await setTime(2);
  await p.waitForTimeout(650);
  let after = await l(".timer").allTextContents();
  assert(before.every((x, i) => x !== after[i]));
  assert.equal(calls.length, requests);
  await act("done");
  await expectCount("[data-active]", 1);
  await p.waitForFunction(() => !document.body.dataset.working);
  assert.equal(await l("dialog").isVisible(), false);
  await shot("early-completion");
  await act("takeBreak");
  await layout("Break dialog");
  await close();
  assert((await l(".stage").innerText()).includes("1 /"));
  const plannedFinish = await l("aside h2").innerText();
  await act("extend");
  await l("#extra").fill("240");
  await l("#modal [data-act=more]").last().click();
  await wait("dialog [data-act=accept]");
  await act("reject", "#modal");
  await l("dialog").waitFor({ state: "hidden" });
  await act("recover");
  await act("accept", "#modal");
  await l("dialog").waitFor({ state: "hidden" });
  assert.notEqual(await l("aside h2").innerText(), plannedFinish);
  await act("equipment");
  await act("fail", "#modal");
  await p.waitForFunction(() => !document.body.dataset.working);
  assert.equal(await l("dialog").isVisible(), false);
  assert.match(await l("aside").innerText(), /Unavailable/);
  await act("equipment");
  await act("restoreUnit", "#modal");
  await p.waitForFunction(() => !document.body.dataset.working);
  if (await l("#modal [data-act=accept]").isVisible())
    await act("accept", "#modal");
  await l("dialog").waitFor({ state: "hidden" });
  await act("pause");
  await wait("button[data-act=pause]");
  await p.waitForFunction(() =>
    document.querySelector("[data-act=pause]").textContent.includes("Resume"),
  );
  await p.reload();
  await wait("dialog[open]");
  await act("live", "#modal");
  await wait(".stage");
  assert((await l(".stage").innerText()).includes("Paused"));
  await act("pause");
  await p.waitForFunction(() =>
    document.querySelector("[data-act=pause]").textContent.includes("Pause"),
  );
  await p.reload();
  await act("live", "#modal");
  await wait(".stage");
  assert((await l(".stage").innerText()).includes("1 /"));
  await act("discard");
  await wait(".card");
  for (let i = 0; i < 3; i++) await l(".selected .tick").first().click();
  await expectCount(".selected", 0);
  const quick = p.waitForResponse(
    (r) =>
      r.url().endsWith("/plans") &&
      r.request().postDataJSON().recipes[0]?.recipe.name === "Quick test",
  );
  await create("Quick test", "0.05");
  plan = (await (await quick).json()).data;
  await act("review", "#estimate");
  await wait(".chart");
  assert.equal(await l(".stepRow b").count(), 1);
  await setTime(0);
  await act("start");
  await act("startTask");
  await wait(".live");
  await setTime(4);
  await p.reload();
  await act("live", "#modal");
  await wait(".pending");
  assert.equal(await l(".timer").textContent(), "00:00");
  assert.equal(await l("[data-act=done]").textContent(), "Mark as completed");
  await act("done");
  await wait(".finish");
  await act("finish");
  await wait(".card");
  await act("options", ".card");
  await act("delete", "#modal");
  await expectCount(".card", 15);
  await act("new");
  await act("theme", "#modal");
  assert(await l("body.night dialog").isVisible());
  await l("[name=name]").fill("Dependency check");
  await l("[name=title]").fill("Prepare");
  await l("[data-edit=step]").click();
  await l("[name=title]").last().fill("Simmer");
  await l("#linear").uncheck();
  await l(".step summary").first().click();
  await l(".parents input").first().check();
  await l("form .gold").click();
  await wait("#issue:not([hidden])");
  assert.match(await l("#issue").textContent(), /wait for each other/);
  assert.equal(await l("[name=name]").inputValue(), "Dependency check");
  await close();
  console.log(
    "HTTP calls",
    calls.length,
    "errors",
    errors,
    "failures",
    failures,
  );
  assert.equal(errors.length, 1);
  assert.match(errors[0], /422/);
  assert.equal(failures.length, 1);
  assert.match(failures[0], /recipes\/validate422$/);
  for (let path of [
    "recipes",
    "validate",
    "plans",
    "insights",
    "start",
    "events",
    "recovery",
    "accept",
    "reject",
    "restore",
  ])
    assert(calls.includes(path), path);
  console.log("Browser journey passed");
} catch (e) {
  console.log(errors, failures, (await l("body").innerText()).slice(-600));
  await shot("diagnostic");
  throw e;
} finally {
  await b.close();
}
