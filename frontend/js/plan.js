import {
  esc,
  clock,
  duration,
  units,
  line,
  hero,
  btn,
  lookup,
  select,
  show,
  seconds,
  categories,
  api,
} from "./common.js";
import { hues } from "./art.js";
export const defaults = {
  deadline: "13:00",
  start: "09:00",
  cooks: 2,
  burners: 2,
  ovens: 0,
  pressure_cookers: 1,
  mode: "BALANCED",
  transition: 60,
  buffer: "auto",
  manual: 10,
};
const modes = [
  ["BALANCED", "Balanced"],
  ["FASTEST", "Fastest"],
  ["FRESHNESS_FIRST", "Freshness first"],
];
export const modeName = (m) => modes.find((x) => x[0] === m)?.[1];
export function extras(entries) {
  return [
    ...new Set(
      entries.flatMap((r) => r.steps.flatMap((t) => Object.keys(t.equipment))),
    ),
  ].filter((k) => !["Burner", "PressureCooker", "Oven"].includes(k));
}
export function shortages(c, entries) {
  const keys = {
    Cook: "cooks",
    Burner: "burners",
    PressureCooker: "pressure_cookers",
    Oven: "ovens",
  };
  const missing = new Set();
  for (const recipe of entries)
    for (const step of recipe.steps) {
      for (const [kind, n] of Object.entries({
        ...step.equipment,
        Cook: step.cooks,
      })) {
        if (n > (c[keys[kind] ?? "unit:" + kind] ?? 1))
          missing.add(
            recipe.name +
              " needs " +
              n +
              " × " +
              (kind === "PressureCooker" ? "pressure cooker" : kind) +
              ".",
          );
      }
    }
  return [...missing].join(" ");
}
export function payload(d, entries) {
  let c = d.config;
  if (!entries.length) throw Error("Select at least one dish.");
  if (!c.start || !c.deadline || seconds(c.start) >= seconds(c.deadline))
    throw Error("Choose an earliest start before the serving time.");
  if (c.transition === "" || (c.buffer === "manual" && c.manual === ""))
    throw Error("Enter your buffer settings.");
  const missing = shortages(c, entries);
  if (missing) throw Error(missing + " Update kitchen quantities above.");
  return {
    recipes: entries.map((r) => ({
      recipe: {
        ...r,
        ingredients: [],
        steps: r.steps.map((t) => ({ ...t, description: "" })),
      },
    })),
    kitchen: {
      start: seconds(c.start),
      deadline: seconds(c.deadline),
      cooks: c.cooks,
      burners: c.burners,
      ovens: c.ovens,
      pressure_cookers: c.pressure_cookers,
      other: Object.fromEntries(
        extras(entries).map((k) => [k, c["unit:" + k] ?? 1]),
      ),
    },
    mode: c.mode,
    buffers: {
      transition: c.transition,
      enabled: c.buffer !== "off",
      override: c.buffer === "manual" ? c.manual * 60 : null,
    },
    courses: Object.fromEntries(
      categories
        .filter(([key]) => c[key + "Time"])
        .map(([key]) => [key, seconds(c[key + "Time"])]),
    ),
  };
}
export function setup(d, entries, open) {
  let c = d.config;
  const count = (name, key, min = 0) =>
    `<label>${esc(name)}<select data-config="${esc(key)}" data-number>${select(
      Array.from({ length: 9 - min }, (_, i) => i + min),
      c[key] ?? 1,
    )}</select></label>`;
  const time = (name, key) =>
    `<label>${name}<input type=time data-config="${key}" value="${esc(c[key])}"></label>`;
  return `<div class="box dark" id=kitchen><div class=label>Kitchen setup</div><h2>${entries.length} dish${entries.length === 1 ? "" : "es"} selected</h2>
 ${time("Serve at", "deadline")}<div class=settings>${count("Available cooks", "cooks", 1)}${count("Stove burners", "burners")}${count("Pressure cookers", "pressure_cookers")}${count("Ovens", "ovens")}</div>
 <details id=advanced ${open || (extras(entries).length && shortages(c, entries)) ? "open" : ""}><summary>Advanced settings · ${modeName(c.mode)}</summary>
 <div class="settings">${extras(entries)
   .map((k) => count(k, "unit:" + k))
   .join("")}${time("Earliest start", "start")}
 <label>Schedule<select data-config=mode>${select(modes, c.mode)}</select></label>
 <label>Meal buffer<select data-config=buffer>${select(
   [
     ["auto", "Adaptive"],
     ["manual", "Manual"],
     ["off", "None"],
   ],
   c.buffer,
 )}</select></label>
 ${c.buffer === "manual" ? `<label>Buffer (min)<input data-config=manual type=number min=0 max=1440 value="${c.manual}"></label>` : ""}
 <label>Transition (sec)<input data-config=transition type=number min=0 max=3600 value="${c.transition}"></label></div>
 <small>Balanced considers freshness and workload. Fastest favors a shorter cooking span. Freshness first reduces dish waiting.</small>
 <details><summary>Separate course times</summary><div class=settings>${categories.map(([key, name]) => time(name, key + "Time")).join("")}</div></details></details>
 <div id=estimate>${estimate(d)}</div></div>
 <div class=box><h3>On your menu</h3>${entries.map((r, i) => `<div class="spread line"><span><i class=dot style="background:${hues[i]}"></i>${esc(r.name)}</span><button class=plain aria-label="Remove ${esc(r.name)}" data-act=toggle data-key="${esc(r.id)}">×</button></div>`).join("") || "<p>Choose a recipe to begin.</p>"}<p><small>Personal recipes stay in this browser.</small></p></div>`;
}
export function estimate(d, error = "") {
  const p = d.meal;
  return `<div class="rule spread"><div><small>Start cooking</small><h3>${p ? clock(p.recommended_start) : "—"}</h3></div><div class=right><small>Cooking time</small><h3>${p ? duration(p.span) : "—"}</h3></div></div>
 <small>${esc(error || (p ? `Includes ${duration(p.available_buffer)} of available buffer before serving.` : d.menu.length ? "Calculating your plan…" : "Select dishes to see your start time."))}</small>
 ${d.menu.length ? btn("review", p ? "Review meal plan   →" : error ? "Retry plan" : "Generate meal plan", "", "gold") : ""}`;
}
const keys = (r) => r.allocations.Cook || [];
export function timeline(p, tasks, view) {
  const rows = p.plan.tasks,
    groups = new Map(),
    colors = new Map(
      p.plan.inputs.recipes.map(({ recipe: r }, i) => [r.id, hues[i]]),
    );
  for (let row of rows) {
    let t = tasks.get(row.task_id);
    let labels =
      view === "dish"
        ? [t.dish]
        : view === "cook"
          ? keys(row)
          : unitsArray(row);
    if (!labels.length)
      labels = [view === "cook" ? "Hands-free" : "No equipment"];
    for (let label of labels) {
      if (!groups.has(label)) groups.set(label, []);
      groups.get(label).push(row);
    }
  }
  const lanes = [];
  for (let [label, group] of groups) {
    let tracks = [];
    for (let r of group) {
      let track = tracks.find((l) => l.at(-1).finish <= r.start);
      if (track) track.push(r);
      else tracks.push([r]);
    }
    tracks.forEach((rows, i) => lanes.push([i ? "" : label, rows]));
  }
  const pos = (t) => (100 * (t - p.recommended_start)) / p.span;
  return `<div class=scroll tabindex=0 aria-label="Scrollable cooking timeline"><div class=chart><div class=timeline><small>Time</small><div class=spread><small>${clock(p.recommended_start)}</small><small>${clock(p.recommended_start + p.span / 2)}</small><small>${clock(p.completion)}</small></div></div>${lanes
    .map(
      ([label, group]) =>
        `<div class=timeline><span>${esc(label)}</span><div class=rail>${group
          .map((r) => {
            let t = tasks.get(r.task_id),
              title = esc(
                t.dish +
                  " · " +
                  t.name +
                  " · " +
                  clock(r.start) +
                  " – " +
                  clock(r.finish),
              );
            return `<button type=button class="bar ${t.cooks ? "" : "passive"}" data-act=task data-key="${esc(r.task_id)}" aria-label="${title}" title="${title}" style="left:${pos(r.start)}%;width:${(100 * (r.finish - r.start)) / p.span}%;background-color:${colors.get(t.recipe_id)}"></button>`;
          })
          .join("")}</div></div>`,
    )
    .join(
      "",
    )}</div></div><p><small>Striped bars are hands-free. Gaps are unscheduled time. Choose a bar for step details.</small></p>`;
}
const unitsArray = (r) =>
  Object.entries(r.allocations)
    .filter(([k]) => k !== "Cook")
    .flatMap(([, v]) => v);
export function planScreen(p, tasks, view, session) {
  let k = p.plan.inputs.kitchen;
  return (
    hero(
      "Festive lunch &nbsp; / &nbsp; 02 &nbsp; Schedule",
      "Your cooking plan",
      "Follow each step or adjust your kitchen before starting.",
      btn("book", "← Edit menu"),
    ) +
    `
 <div class=split><section><div class=box id=timeline><div class="spread wrap"><h2>Cooking timeline</h2><select id=view aria-label="Timeline view">${select(
   [
     ["dish", "By dish"],
     ["cook", "By cook"],
     ["equipment", "By equipment"],
   ],
   view,
 )}</select></div><div id=rails>${timeline(p, tasks, view)}</div></div>
 <div class=box><h2>Step by step</h2>${p.plan.tasks
   .map((r) => {
     let t = tasks.get(r.task_id);
     return `<button class="plain line stepRow" data-act=task data-key="${esc(r.task_id)}"><b>${clock(r.start)}</b><span>${esc(t.dish)} · ${esc(t.name)}<br><small>${duration(r.finish - r.start)} · ${esc(units(r))}</small></span></button>`;
   })
   .join("")}</div></section>
 <aside><div class="box dark"><div class=label>${modeName(p.plan.inputs.mode)} · Serve at ${clock(k.deadline)}</div><h2>Start at ${clock(p.recommended_start)}</h2>
 ${line("Ready by", clock(p.completion))}${line("Cooking time", duration(p.span))}${line("Meal buffer", duration(p.available_buffer))}${line("Sequential time", duration(p.sequential))}${line(p.sequential >= p.span ? "Time saved" : "Extra time including gaps", duration(Math.abs(p.sequential - p.span)))}
 ${p.delay ? "<p>Estimated delay " + duration(p.delay) + "</p>" : ""}
 ${btn(session ? "live" : "start", session ? "Return to live kitchen" : "Start cooking   →", "", "gold")}</div>
 <div class=box><h3>Dish readiness</h3>${p.plan.inputs.recipes.map(({ recipe: r }) => line(r.name, clock(p.dishes[r.id].ready))).join("")}
 <div class="row controls">${btn("insights", "Kitchen insights", "", "green")}${btn("configure", "Modify kitchen")}${btn("regen", "Regenerate")}</div></div></aside></div>`
  );
}
export function taskInfo(p, tasks, key) {
  let r = p.plan.tasks.find((t) => t.task_id === key),
    t = tasks.get(key);
  show(
    t.name,
    `<p>${esc(t.dish)} · ${clock(r.start)} – ${clock(r.finish)}</p><p>${esc(t.description)}</p>${line("Duration", duration(t.duration))}${line("Assigned", units(r))}${line("Finish first", t.dependencies.map((id) => tasks.get(t.recipe_id + "/" + id).name).join(", ") || "Nothing")}${line("Attention", t.cooks ? "Hands on" : "Hands-free")}<h3>Why this time?</h3>${
      p.explanations
        .filter((e) => e.task === key)
        .map(
          (e) =>
            "<p>" +
            esc(e.message.replace(/\b\d{5}\b(?!s)/g, (x) => clock(+x))) +
            "</p>",
        )
        .join("") ||
      "<p>Assigned resources are available for this interval.</p>"
    }`,
  );
}
export async function insights(p) {
  const { recipes, kitchen: k } = p.plan.inputs;
  const pairs = [
    [k.cooks + 1, k.burners],
    [k.cooks, k.burners + 1],
  ].filter((x) => Math.max(...x) <= 8);
  const rows = await api("insights", {
    recipes,
    kitchen: k,
    alternatives: pairs,
  });
  const bar = (name, percent) =>
    line(name, Math.round(percent) + "%") +
    `<progress value="${percent}" max=100 aria-label="${esc(name)}"></progress>`;
  show(
    "Kitchen insights",
    `<h3>Workload & use</h3>${Object.entries(p.workload)
      .map(([u, x]) =>
        bar(u + " · " + duration(x.active) + " active", x.utilization),
      )
      .join("")}${Object.entries(p.utilization)
      .filter(([u]) => u.startsWith("Burner-"))
      .map(([u, x]) => bar(u, x * 100))
      .join("")}
 <h3>What would help?</h3><p>Comparing cooking time without buffers or breaks. Baseline ${duration(rows[0].duration)}.</p>
 ${rows
   .slice(1)
   .map((r) =>
     line(
       r.cooks > k.cooks ? "One more cook" : "One more burner",
       r.saved > 0 ? "Saves " + duration(r.saved) : "No improvement",
     ),
   )
   .join("")}
 <p>${rows[0].likely_limit.length ? "Possible constraint · " + esc(rows[0].likely_limit.join(" and ")) : "No clear bottleneck in these comparisons."}</p>
 <h3>Beyond preferred wait</h3>${recipes.map(({ recipe: r }) => line(r.name, duration(p.dishes[r.id].penalty))).join("")}`,
  );
}
