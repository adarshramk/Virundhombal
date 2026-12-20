import {
  $,
  esc,
  btn,
  select,
  categories,
  main,
  modal,
  message,
  api,
  lookup,
  hero,
  show,
  duration,
  clock,
} from "./common.js";
import { load, save } from "./storage.js";
import { dishes, art } from "./art.js";
import { edit } from "./editor.js";
import {
  defaults,
  payload,
  setup,
  estimate,
  planScreen,
  taskInfo,
  timeline,
  insights,
} from "./plan.js";
import { liveController, liveScreen, tick, running } from "./live.js";
function theme(dark) {
  document.body.classList.toggle("night", dark);
  $("theme").textContent = dark ? "☀ Light" : "☾ Dark";
  $("theme").setAttribute(
    "aria-label",
    dark ? "Switch to light theme" : "Switch to dark theme",
  );
  try {
    localStorage.setItem("virundhombal-theme", dark ? "dark" : "light");
  } catch {
    message("Theme preference cannot be saved.");
  }
}
theme(document.body.classList.contains("night"));
const d = (await load()) || {
  menu: dishes.slice(0, 3),
  custom: [],
  config: { ...defaults },
  meal: null,
  run: null,
  recent: [],
};
let page = "book",
  q = "",
  filter = "",
  cards = [],
  view = "dish",
  locked = false,
  advanced = false,
  epoch = 0,
  job = null,
  delay,
  planError = "",
  auto = true,
  resuming = !!d.run;
const cache = new Map();
const live = liveController(d, save, draw);
function entries() {
  return d.menu
    .map(
      (id) =>
        d.custom.find((x) => x.recipe.id === id)?.recipe ||
        cache.get(id)?.recipe,
    )
    .filter(Boolean);
}
async function detail(id) {
  let custom = d.custom.find((x) => x.recipe.id === id);
  if (custom) return custom;
  if (!cache.has(id))
    cache.set(id, await api("recipes/" + encodeURIComponent(id)));
  return cache.get(id);
}
async function hydrate() {
  await Promise.all(d.menu.map(detail));
}
async function catalogue() {
  let res = await api("recipes");
  cards = res.sort((a, b) => dishes.indexOf(a.id) - dishes.indexOf(b.id));
  await hydrate();
  if (
    d.meal &&
    JSON.stringify(entries()) !== JSON.stringify(d.plannedRecipes)
  ) {
    invalidate();
    return;
  }
  draw();
  if (!d.meal && d.menu.length) queuePlan();
}
function queuePlan() {
  clearTimeout(delay);
  delay = setTimeout(() => generate().catch(() => {}), 280);
}
function invalidate() {
  epoch++;
  job = null;
  d.meal = null;
  d.plannedRecipes = [];
  planError = "";
  save(d);
  draw();
  if (d.menu.length) queuePlan();
}
function updateEstimate() {
  if ($("estimate")) $("estimate").innerHTML = estimate(d, planError);
}
async function generate(force = false) {
  clearTimeout(delay);
  if (job) return job;
  if (!force && d.meal) return true;
  const version = epoch;
  planError = "";
  job = (async () => {
    try {
      await hydrate();
      const recipes = entries();
      if (version !== epoch) return false;
      const result = await api("plans", payload(d, recipes));
      if (version !== epoch) return false;
      if (result.status !== "VALID") throw Error(result.warnings.join(" · "));
      d.meal = result;
      d.plannedRecipes = structuredClone(recipes);
      await save(d);
      return version === epoch;
    } catch (error) {
      if (version === epoch) planError = error.message;
      throw error;
    } finally {
      if (version === epoch) {
        job = null;
        updateEstimate();
      }
    }
  })();
  return job;
}
function grid() {
  const personal = d.custom.map((x) => ({
    ...x,
    ...x.recipe,
    category: x.recipe.course,
    steps: x.recipe.steps.length,
    sequential: x.recipe.steps.reduce((a, t) => a + t.duration, 0),
  }));
  const visible = [...personal, ...cards].filter(
    (x) =>
      (!filter ||
        x.category === filter ||
        (filter === "personal" && x.personal) ||
        (filter === "default" && !x.personal)) &&
      [x.name, x.tamil]
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()),
  );
  $("grid").innerHTML =
    visible
      .map((x) => {
        const selected = d.menu.includes(x.id);
        return `<article class="card ${selected ? "selected" : ""}"><div data-act=toggle data-key="${esc(x.id)}">${art(x.illustration)}</div>
 <button class="tick ${selected ? "check" : ""}" data-act=toggle data-key="${esc(x.id)}" aria-pressed="${selected}" aria-label="Select ${esc(x.name)}">${selected ? "✓" : "+"}</button>
 <div class=info><h3>${esc(x.name)}</h3><small>${duration(x.sequential)} · ${x.steps} steps</small><div class="spread cardFoot"><small>${x.personal ? "My recipe" : esc(x.category)}</small>${btn("edit", "Edit ↗", x.id, "plain")}<button class=plain data-act=options data-key="${esc(x.id)}" aria-label="More options for ${esc(x.name)}">•••</button></div></div></article>`;
      })
      .join("") || "<p>No recipes match your search.</p>";
}
function draw() {
  $("tabs").innerHTML = [
    ["book", "My cookbook"],
    ["review", "Meal plan"],
    ["live", "Live kitchen"],
  ]
    .map(
      ([id, label]) =>
        `<button data-act="${id}" class="tab ${page === (id === "review" ? "plan" : id) ? "on" : ""}" ${(id === "live" && !d.run) || (id === "review" && !d.menu.length) ? "disabled" : ""}>${label}</button>`,
    )
    .join("");
  if (page === "live" && d.run) {
    main.innerHTML = liveScreen(d.run);
    tick(d.run);
    return;
  }
  if (page === "plan" && d.meal) {
    main.innerHTML = planScreen(
      d.meal,
      lookup(d.plannedRecipes),
      view,
      running(d.run),
    );
    return;
  }
  main.innerHTML =
    hero(
      "Festive lunch &nbsp; / &nbsp; 01 &nbsp; Cookbook",
      "What’s on the menu?",
      "Pick dishes for your feast or add a family recipe.",
      btn("new", "＋ Add recipe", "", "green"),
    ) +
    (d.run
      ? `<div class="alert spread wrap"><strong>${running(d.run) ? "Cooking session in progress" : "Last session complete"}</strong><div class=row>${btn("live", running(d.run) ? "Resume kitchen" : "View summary", "", "green")}${btn("discard", "Discard", "", "plain")}</div></div>`
      : "") +
    `<button class="mobileKitchen gold" data-act=configure>Kitchen setup · ${d.menu.length} dishes ↓</button>
    <div class=split><section><div class=filters><input id=search type=search placeholder="Search recipes" aria-label="Search recipes" value="${esc(q)}"><select id=filter aria-label="Filter recipes">${select([["", "All recipes"], ["personal", "Personal"], ["default", "Defaults"], ...categories], filter)}</select></div>
 ${cards.length ? "" : btn("retry", "Retry loading recipes")}<div id=grid class=grid></div></section><aside>${setup(d, entries(), advanced)}</aside></div>`;
  grid();
  $("advanced").ontoggle = (e) => {
    if (e.target.isConnected) advanced = e.target.open;
  };
}
function go(screen) {
  page = screen;
  draw();
  window.scrollTo(0, 0);
}
function commit(entry, old) {
  d.custom = [
    entry,
    ...d.custom.filter((x) => x.recipe.id !== entry.recipe.id),
  ];
  const id = entry.recipe.id;
  if (old && d.menu.includes(old))
    d.menu = d.menu.map((k) => (k === old ? id : k));
  else if (!d.menu.includes(id) && d.menu.length < 12) d.menu.push(id);
  q = filter = "";
  invalidate();
}
async function action(a, k) {
  if (a === "close") {
    if ($("editor") && !confirm("Close without saving this recipe?")) return;
    modal.close();
    return;
  }
  if (a === "retry") return catalogue();
  if (a === "book") return go("book");
  if (a === "configure") {
    advanced = true;
    go("book");
    $("kitchen").scrollIntoView({ block: "start" });
    return;
  }
  if (a === "live") {
    if (resuming || page !== "live") {
      await live.act("restore");
      resuming = false;
    }
    modal.close();
    auto = true;
    go("live");
    return;
  }
  if (a === "review" || a === "regen") {
    if (await generate(a === "regen")) go("plan");
    return;
  }
  if (a === "toggle") {
    if (d.menu.includes(k)) d.menu = d.menu.filter((x) => x !== k);
    else {
      if (d.menu.length >= 12) throw Error("Select up to 12 dishes.");
      await detail(k);
      d.menu.push(k);
    }
    invalidate();
    return;
  }
  if (a === "options") {
    const entry = await detail(k);
    show(
      entry.recipe.name,
      `<p>${esc(entry.description)}</p><div class="row controls">${btn("copy", "Duplicate", k, "green")}${btn("edit", entry.personal ? "Edit" : "Customize", k)}${entry.personal ? btn("delete", "Delete", k) : ""}</div>`,
    );
    return;
  }
  if (a === "delete") {
    if (!confirm("Delete this personal recipe from your cookbook?")) return;
    modal.close();
    d.custom = d.custom.filter((x) => x.recipe.id !== k);
    d.menu = d.menu.filter((id) => id !== k);
    invalidate();
    return;
  }
  if (["new", "copy", "edit"].includes(a)) {
    edit(k ? await detail(k) : null, a === "copy", commit);
    return;
  }
  if (a === "task") return taskInfo(d.meal, lookup(d.plannedRecipes), k);
  if (a === "insights") return insights(d.meal);
  if (a === "start") {
    if (!d.meal || running(d.run)) return;
    show(
      "Start cooking?",
      `<p>The kitchen clock will start at ${clock(d.meal.recommended_start)}, the recommended time on this plan. Countdown timers begin immediately in real time.</p>${btn("begin", "Start at " + clock(d.meal.recommended_start), "", "gold")}`,
    );
    return;
  }
  if (a === "begin") {
    if (!d.meal || running(d.run)) return;
    modal.close();
    auto = true;
    resuming = false;
    await live.act("start");
    go("live");
    return;
  }
  if (a === "finish" || a === "discard") {
    if (
      a === "discard" &&
      !confirm("Discard this cooking session and its progress?")
    )
      return;
    if (a === "finish")
      d.recent = [
        {
          at: Date.now(),
          names: d.run.recipes.map((r) => r.name),
          finish: d.run.view.now,
        },
        ...d.recent,
      ].slice(0, 5);
    modal.close();
    d.run = null;
    resuming = false;
    await save(d);
    go("book");
    return;
  }
  auto = true;
  await live.act(a, k);
}
async function perform(a, k = "") {
  if (locked) return;
  locked = true;
  message("");
  const wait = setTimeout(() => {
    $("busy").hidden = false;
  }, 220);
  try {
    await action(a, k);
  } catch (err) {
    if (a === "dispatch") auto = false;
    message(err.message);
  } finally {
    clearTimeout(wait);
    $("busy").hidden = true;
    locked = false;
  }
}
document.addEventListener("click", (e) => {
  const target = e.target.closest("[data-act]");
  if (!target) return;
  if (target.dataset.act === "theme") {
    theme(!document.body.classList.contains("night"));
    return;
  }
  if (e.detail > 1) return;
  perform(target.dataset.act, target.dataset.key);
});
document.addEventListener("input", (e) => {
  if (e.target.id === "search") {
    q = e.target.value;
    grid();
  }
});
document.addEventListener("change", (e) => {
  const t = e.target;
  if (t.id === "filter") {
    filter = t.value;
    grid();
  }
  if (t.id === "view") {
    view = t.value;
    $("rails").innerHTML = timeline(d.meal, lookup(d.plannedRecipes), view);
  }
  if (t.dataset.config) {
    advanced = $("advanced").open;
    d.config[t.dataset.config] =
      t.type === "number"
        ? t.value && t.validity.valid
          ? +t.value
          : ""
        : t.hasAttribute("data-number")
          ? +t.value
          : t.value;
    invalidate();
  }
});
modal.addEventListener("cancel", (e) => {
  if (locked || ($("editor") && !confirm("Close without saving this recipe?")))
    e.preventDefault();
});
setInterval(() => {
  if (!d.run) return;
  tick(d.run);
  if (
    !resuming &&
    page === "live" &&
    !document.hidden &&
    auto &&
    !locked &&
    !modal.open &&
    live.due()
  )
    perform("dispatch");
}, 500);
document.addEventListener("visibilitychange", () => {
  if (
    document.hidden ||
    !running(d.run) ||
    page !== "live" ||
    modal.open ||
    locked
  )
    return;
  perform("restore");
});
try {
  await catalogue();
} catch (err) {
  draw();
  message(err.message);
}
if (resuming)
  show(
    "Welcome back",
    `<p>Your saved kitchen is ready. Resume to check elapsed time and any steps waiting for confirmation.</p><div class="row controls">${btn("live", "Resume kitchen", "", "green")}${btn("discard", "Discard session")}</div>`,
  );
