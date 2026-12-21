import {
  $,
  esc,
  btn,
  units,
  duration,
  countdown,
  line,
  hero,
  lookup,
  show,
  modal,
  api,
  uid,
} from "./common.js";
import { art, hues } from "./art.js";
import {
  now,
  serviceClock,
  breakLog,
  cookStatus,
earlyChoice,reconcile,switchActivity,
  needsDecision,
  recordHistory,
  wallLabel,
  wallSeconds,
} from "./time.js";
import { controls, completion } from "./modes.js";
import { sound } from "./notifications.js";
export const running = (run) =>
  run && ["RUNNING", "PAUSED"].includes(run.view.state);
const rows = (s) => Object.values(s.accepted).sort((a, b) => a.start - b.start);
const incoming = (s) =>
  rows(s).filter((r) => !s.completed[r.task_id] && !s.active[r.task_id]);
const count = (s) => Object.keys(s.completed).length;
const activities={break:["Take a break","On break","Relax until your next task.","End break"],cleanup:["Quick cleanup","Cleaning","Clean utensils and your workspace.","Finish cleanup"],organise:["Get organised","Getting organised","Gather ingredients or utensils for your next task.","Finish organising"]};
function hasNextTask(s, cook, key) {
  return s.state === "RUNNING" && incoming(s).some((row) =>
    (!key || row.task_id === key) && row.allocations.Cook?.includes(cook)
  );
}
function popup(run,cook){
  const slot = run.early[cook];
  if (!slot?.next || run.view.recovery_required ||
      !hasNextTask(run.view, cook, slot.next) || slot.until <= now(run)) return;
const tasks=lookup(run.recipes),t=tasks.get(slot.task),next=tasks.get(slot.next);
show("You’ve finished early!",`<div data-choice="${cook}"><p>${cook} · ${esc(t.dish)} · ${esc(t.name)} completed</p><h3>You have ${duration(slot.until-now(run)).trim()} available.</h3><p>How would you like to use this time?</p>
${Object.entries(activities).map(([key,[label,,hint]])=>`<div class="line spread wrap">${btn("activity",label,cook+"|"+key,key==="break"?"green":"")}<small>${hint}</small></div>`).join("")}
<p>Next task · ${esc(next.dish)} · ${esc(next.name)}</p><b>Starts in <span data-until="${slot.until}">${countdown(slot.until-now(run))}</span></b></div>`);
}
function waiting(s, cook, tasks, row) {
  if (s.state === "PAUSED") return "Kitchen paused";
  if (
    Object.values(s.interruptions ?? {}).some((x) =>
      Object.values(x.teams).some((ids) => ids.includes(cook)),
    )
  )
    return "Can resume interrupted work · Review changes";
  if (s.recovery_required)
    return "Waiting for recovery or resource availability";
  if (!row) return "All assigned tasks completed";
  const t = tasks.get(row.task_id);
  const parent = t.dependencies
    .map((id) => t.recipe_id + "/" + id)
    .find((key) => !s.completed[key]);
  if (parent) return "Waiting for " + tasks.get(parent).name;
  for (const u of Object.values(row.allocations).flat()) {
    const key = s.resources.occupied[u];
    if (key) return "Waiting for " + u + " · " + tasks.get(key).name;
    if (s.resources.breaks[u] || s.resources.offline.includes(u))
      return "Waiting for " + u;
  }
  return "Waiting for scheduled start";
}
function cookList(run, tasks) {
  const s = run.view;
  return Array.from(
    { length: s.snapshot.plan.inputs.kitchen.cooks },
    (_, i) => {
      const cook = "Cook-" + (i + 1),
        slot=run.early[cook],state = slot?.until?(activities[slot.kind]?.[1]??"Free"):cookStatus(s, cook),
        key = s.resources.occupied[cook];
      const row = incoming(s).find((r) => r.allocations.Cook?.includes(cook));
      const ready =
        row && s.ready.includes(row.task_id) && !s.recovery_required;
      const until = slot?.until ?? (key ? s.active[key].finish : s.resources.breaks[cook]);
      const description = slot?.until ? "Next · "+tasks.get(slot.next).name : key
        ? tasks.get(key).name
        : state === "Available"
          ? waiting(s, cook, tasks, row)
          : "";
      return `<div class="line spread wrap" data-cook="${cook}"><div><b>${cook} · ${state}</b><br><small ${ready ? 'data-opportunity="' + row.start + '"' : ""}>${esc(description)}</small> ${until ? '<small data-until="' + until + '"></small>' : ""}</div>${s.state === "RUNNING" ? btn("cookState", state === "Unavailable" ? "Mark available" : "Mark unavailable", cook, "tiny") : ""}</div>`;
    },
  ).join("");
}
function kitchenCards(run, tasks) {
  const clock = (value) => serviceClock(run, value);
  const s = run.view,
    log = breakLog(s.snapshot.events, s.now);
  const next = incoming(s);
  const ready =
    s.recovery_required || s.state !== "RUNNING"
      ? []
      : next.filter((r) => s.ready.includes(r.task_id));
  const upcoming = (cook) =>
    next.find((r) => r.allocations.Cook?.includes(cook));
  const cards = ready.map((r) => {
      const t = tasks.get(r.task_id);
      return `<article class="box live ready" data-ready="${r.start}"><div class=label>${esc(t.dish)} · Ready</div><h3>${esc(t.name)}</h3><p>${esc(t.description)}</p><p>${duration(r.finish - r.start)} · ${esc(units(r))}</p>${btn("startTask", "Start task", r.task_id, "green")}</article>`;
    })
    .join("");
  const cooks = Array.from(
    { length: s.snapshot.plan.inputs.kitchen.cooks },
    (_, i) => "Cook-" + (i + 1),
  );
  return (
    cards +
    cooks
      .map((cook) => {
        if (s.resources.offline.includes(cook) || s.resources.occupied[cook])
          return "";
        const end = s.resources.breaks[cook];
        const row = upcoming(cook);
        const task = row && tasks.get(row.task_id);
        const info = row
          ? `<p>Up next · ${esc(task.dish)} · ${esc(task.name)} · ${duration(row.finish - row.start)} <span data-wait="${row.start}"></span></p>`
          : "";
        const decision = run.early[cook];
if(decision?.until && s.state==="RUNNING"&&!end){
const activity=activities[decision.kind],t=tasks.get(decision.task);
return `<article class="box live" ${decision.kind==="break"?'data-break="'+cook+'"':""} data-early="${cook}" data-span="${decision.until-(decision.start??decision.finish-decision.saved)}" data-gap="${decision.until}">
<div class=label>${cook} · ${esc(t.dish)} · ${esc(t.name)} completed</div>
<h3>${activity?.[1]??"Free until your next task"}</h3>${activity?"<p>"+activity[2]+"</p>":""}
<div class=timer data-until="${decision.until}"></div><div class=track><i></i></div>${info}
<div class="row controls">${activity?btn("stopActivity",activity[3],cook,"green"):""}${decision.savedGap>=60?btn("choose",activity?"Change activity":"Choose activity",cook):""}</div></article>`;
}
if(!row&&!end)return "";
        if (!end)
          return s.state === "RUNNING" && !s.recovery_required
            ? `<div class="box controls">${esc(cook)} ${btn("takeBreak", "Take a break", cook)}${info}</div>`
            : "";
        return `<article class="box live" data-break="${cook}" data-span="${end - log.open[cook].start}"><div class=label>${cook} · On break</div><div class=timer></div>Back at ${clock(end)}<div class=track><i></i></div>${info}<p>${s.buffer?.delay ? "Estimated delay · " + duration(s.buffer.delay) : s.buffer ? "Still on time" : "Forecast pending"}</p>${s.state === "RUNNING" ? "<div class=row>" + btn("endBreak", "End break", cook, "green") + btn("takeBreak", "Extend break", cook) + "</div>" : ""}</article>`;
      })
      .join("")
  );
}
// Keep the finish page self-contained so it also works with the static build list.
const feastStyles = `
.vFeast.finish{background:transparent;padding:0;border-radius:0}
.vFeast{--paper:#fff;--soft:#e7f3e8;--green:#226647;--muted:#61746b;max-width:1090px;margin:auto;text-align:center;line-height:normal;overflow-wrap:anywhere}
.night .vFeast.finish{background:transparent;padding:0;border-radius:0}
.vFeast{--paper:#1c342d;--soft:#284e3e;--green:#a5e5b7;--muted:#bfd1c5;color:#fff6de}
.vFeast .vfLabel{letter-spacing:.15em;text-transform:uppercase;font-size:11px;font-weight:750;color:var(--green)}
.vFeast h1{font-size:clamp(36px,4.4vw,58px);margin:8px 0;outline:none}
.vFeast .vfCards{display:grid;grid-template-columns:repeat(var(--cols),minmax(0,1fr));margin:clamp(18px,3.6vh,40px) auto 18px;gap:18px}
.vFeast .vfCards[data-size="1"]{max-width:410px}
.vFeast .vfCards[data-size="2"]{max-width:770px}
.vFeast article,.vFeast .vfStats{border:1px solid var(--line);border-radius:20px;background:var(--paper);overflow:hidden;box-shadow:0 6px 18px #382d1306}
.vFeast article{padding-bottom:20px;display:flex;align-items:center;flex-direction:column}
.vFeast .art{cursor:default;width:100%;background:var(--t);height:clamp(132px,23vh,240px)}
.vFeast .art svg{height:clamp(120px,21vh,220px);max-width:100%;filter:drop-shadow(0 7px 5px #3b270f22)}
.vFeast article h2{margin:16px 10px 6px;font-size:clamp(21px,2.15vw,29px);max-width:95%}
.vFeast .vfCaption,.vFeast article p,.vFeast .vfStats p{color:var(--muted);margin:0}
.vFeast article p{font-size:14px;padding-bottom:15px}
.vFeast article b{border-radius:30px;margin-top:auto;padding:6px 16px;font-size:14px;background:var(--soft);color:var(--green)}
.vFeast article.vfPending b{background:var(--line);color:inherit;animation:none;max-width:94%}
.vFeast .vfStats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));padding:20px 0}
.vFeast .vfStats div{padding:0 6px}
.vFeast .vfStats div+div{border-left:1px solid var(--line)}
.vFeast .vfStats strong{display:block;font: bold 27px Georgia,serif;letter-spacing:-.035em;margin-bottom:4px}
.vFeast .vfStats p{font-size:13px}
.vFeast .vfTrack{height:5px;border-radius:9px;background:var(--line);overflow:hidden;margin-bottom:18px}
.vFeast .vfTrack i{display:block;height:100%;background:#429569;transition:width .5s}
.vFeast .vfActions{justify-content:center;margin:20px 0;gap:10px}
.vFeast .vfActions button{font-size:14px;padding:9px 14px}
.vFeast .vfLog{text-align:left;line-height:1.5}
.vFeast .vfLog[hidden]{display:none}
.vFeast .vfRain{position:fixed;inset:0;overflow:hidden;pointer-events:none;z-index:12}
.vFeast .vfRain i{position:absolute;top:-20px;animation:vfFall 2.3s ease-in forwards;width:8px;height:14px;border-radius:3px}
@keyframes vfFall{to{transform:translate(40px,110vh) rotate(640deg)}}
@keyframes vfPop{from{opacity:.1;transform:translateY(7px) scale(.95)}}
@media(prefers-reduced-motion:no-preference){
 .vFeast h1,.vFeast article b{animation:vfPop .48s ease-out}
}
@media(max-width:760px){
 .vFeast .vfCards{grid-template-columns:minmax(0,1fr);gap:10px}
 .vFeast article{display:grid;grid-template-columns:100px minmax(0,1fr);text-align:left;padding:0 6px 0 0;column-gap:13px}
 .vFeast .art{grid-row:1/4;height:100%;min-height:120px}
 .vFeast .art svg{width:98px;height:100px}
 .vFeast article h2{margin:10px 0 0;font-size:19px}
 .vFeast article p{padding:3px 0;font-size:13px}
 .vFeast article b{justify-self:start;margin:0 0 8px;font-size:12px;padding:6px 10px}
 .vFeast .vfStats{grid-template-columns:1fr 1fr;row-gap:16px}
 .vFeast .vfStats div:nth-child(3){border:0}
 .vFeast .vfStats strong{font-size:23px}
}`;

function feastScreen(run) {
  const s = run.view;
  const clock = t => serviceClock(run, t);
  const tasks = lookup(run.recipes);
  const n = run.recipes.length;
  const cooks = s.snapshot.plan.inputs.kitchen.cooks;
  const delay = s.buffer?.delay ?? Math.max(0, s.now - s.deadline);
  const subject = n === 1 ? "Your dish is" : n === 3 ? "All three dishes are" : `All ${n} dishes are`;
  const caption = subject + (delay ? " ready to serve." : " ready to serve, right on time.");
  const cards = run.recipes.map(r => {
    const steps = r.steps.map(t => s.completed[r.id + "/" + t.id]).filter(Boolean);
    const finish = s.dishes[r.id]?.ready ?? Math.max(...steps.map(t => t.finish));
    const illustration = run.illustrations?.[r.id] ?? r.illustration ?? r.id;
    return `<article data-finished="${esc(finish)}">
      ${art(illustration)}
      <h2>${esc(r.name)}</h2>
      <p>${steps.length} of ${r.steps.length} ${r.steps.length === 1 ? "step" : "steps"} complete</p>
      <b>✓ Ready · ${esc(clock(finish))}</b>
    </article>`;
  }).join("");
  const stat = (value, label) =>
    `<div><strong>${esc(value)}</strong><p>${esc(label)}</p></div>`;
  const log = Object.values(s.completed).sort((a,b) => a.finish - b.finish).map(row => {
    const t = tasks.get(row.task_id);
    return line(t.dish + " · " + t.name, clock(row.finish));
  }).join("");
  return `<style>${feastStyles}</style>
    <section class="vFeast finish" aria-labelledby="vfTitle">
      <small class="vfLabel">Live kitchen · Complete</small>
      <div aria-live="polite"><h1 id="vfTitle" tabindex="-1">Your feast is ready!</h1>
      <p class="vfCaption">${esc(caption)}</p></div>
      <div class="vfCards" data-size="${n}" style="--cols:${n === 4 ? 2 : Math.min(n,3)}">${cards}</div>
      <div class="vfTrack" aria-hidden="true"><i style="width:100%"></i></div>
      <div class="vfStats">
        ${stat(count(s) + " / " + tasks.size, "Steps completed")}
        ${stat(cooks + (cooks === 1 ? " cook" : " cooks"), cooks === 1 ? "Cooking solo" : "Working together")}
        ${stat(clock(s.deadline), "Planned serving time")}
        ${stat(delay ? duration(delay).trim() + " late" : "On time", delay ? "Serving delay" : "No serving delay")}
      </div>
      <div class="row vfActions">
        ${btn("feastReplay","↻ Replay")}
        <button type="button" data-act="feastDetails" aria-expanded="false" aria-controls="vfLog">Meal summary</button>
        ${btn("finish","Return to cookbook","","green")}
      </div>
      <div id="vfLog" class="vfLog" hidden>${completion(run)}
        <div id="activities" class="box"><h3>Completed steps</h3>${log}</div>
      </div>
    </section>`;
}

// Replay the recorded last steps locally, without changing any session facts.
function replayFeast(run, root) {
  if (!root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const button = root.querySelector('[data-act="feastReplay"]');
  if (button.disabled) return;
  button.disabled = true;
  root.querySelector(".vfRain")?.remove();
  const cards = [...root.querySelectorAll("article")];
  const order = cards.map((card, i) => {
    const r = run.recipes[i];
    const last = r.steps.reduce((a,b) =>
      run.view.completed[r.id + "/" + a.id].finish > run.view.completed[r.id + "/" + b.id].finish ? a : b);
    const badge = card.querySelector("b"), steps = card.querySelector("p");
    const ready = badge.textContent, label = steps.textContent;
    badge.textContent = last.name;
    steps.textContent = label.replace(/^\d+/, String(r.steps.length - 1));
    card.classList.add("vfPending");
    return { at: Number(card.dataset.finished), reveal() {
      card.classList.remove("vfPending");
      badge.textContent = ready;
      steps.textContent = label;
    }};
  }).sort((a,b) => a.at - b.at);
  const title = root.querySelector("h1"), caption = root.querySelector(".vfCaption");
  const progress = root.querySelector(".vfStats strong"), track = root.querySelector(".vfTrack i");
  const original = caption.textContent, total = count(run.view);
  const label = root.querySelector(".vfLabel");
  label.textContent = "Live kitchen · Replay";
  title.textContent = "Finishing up";
  function frame(n) {
    if (!root.isConnected) return;
    if (n) order[n-1].reveal();
    const done = total - order.length + n;
    progress.textContent = done + " / " + total;
    track.style.width = (100 * done / total) + "%";
    if (n === order.length) {
      title.textContent = "Your feast is ready!";
      label.textContent = "Live kitchen · Complete";
      caption.textContent = original;
      button.disabled = false;
      celebrate(root);
      return;
    }
    caption.textContent = n + " of " + order.length + " ready · Serving at " +
      serviceClock(run, run.view.deadline);
    setTimeout(() => frame(n+1), Math.min(1700, 6000 / order.length));
  }
  frame(0);
}

function celebrate(root) {
  if (!root || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  root.querySelector(".vfRain")?.remove();
  const rain = document.createElement("div");
  rain.className = "vfRain";
  rain.setAttribute("aria-hidden","true");
  const colors = ["#e9ad35","#589d70","#cb6944"];
  for (let i = 0; i < 54; i++) {
    const piece = document.createElement("i");
    piece.style.left = Math.random()*98 + "%";
    piece.style.background = colors[i % colors.length];
    piece.style.animationDelay = (Math.random()*650) + "ms";
    rain.append(piece);
  }
  root.append(rain);
  setTimeout(() => rain.remove(), 3100);
}

export function liveScreen(run) {
  if (run.view.state === "COMPLETED") return feastScreen(run);
  const clock = (value) => serviceClock(run, value);
  const s = run.view,
    tasks = lookup(run.recipes),
    paused = s.state === "PAUSED",
    n = count(s),
    total = tasks.size;
  const brief = (r, when) => {
    let t = tasks.get(r.task_id);
    return line(t.dish + " · " + t.name, when);
  };
  return (
    hero(
      "03 &nbsp; / &nbsp; Live kitchen",
      "Cooking together",
      "",
      btn("book", "← My cookbook"),
    ) +
    `
 <div class=split><section><div class="box stage">${controls(run)}<div class=spread><div><small>Kitchen clock</small><h2 id=clock></h2></div><div class=right><b>${n} / ${total} complete</b><br><small>${paused ? "Paused" : "Running"}</small></div></div>
 <div class=track><i style="width:${(100 * n) / total}%"></i></div>
 <small class=compactForecast>Estimated finish · ${clock(s.expected_completion)} · ${duration(s.buffer?.remaining)} buffer</small>
 <div class=row>${btn("pause", paused ? "Resume cooking" : "Pause kitchen") + (paused ? "" : btn("equipment", "Report equipment issue"))}${btn("discard", "End session", "", "plain")}</div><small id=liveAlert role=status></small></div>
 ${s.revision + incoming(s).length * 4 + Object.keys(s.active).length * 2 >= 250 ? `<div class=alert>Long session · ${256 - s.revision} history entries remain. Download a handover with confirmed work, active timers and remaining instructions. If you reach the limit, finish from the checklist and retain this session for reference. ${btn("handover", "Download checklist")}</div>` : ""}
 <h2>Happening now</h2>
 ${s.recovery_required ? `<div class=alert>${run.resolution?.state === "rejected" ? "Changes declined. Revisit the schedule when ready." : "Review your schedule before starting new work."} ` + (paused ? "Resume to review." : btn("recover", "Review changes")) + "</div>" : ""}
 ${paused ? "<div class=alert>Timers paused. Physical cooking equipment keeps running independently.</div>" : ""}<div id=late class=alert hidden>Waiting for confirmation. These resources are still reserved. The forecast is conditional.</div>
 ${Object.values(s.active)
   .map((r) => {
     const t = tasks.get(r.task_id);
     return `<article class="box live" data-active="${esc(r.task_id)}" style="--c:${hues[run.recipes.findIndex((x) => x.id === t.recipe_id)]}"><div class=label>${esc(t.dish)}</div><h3>${esc(t.name)}</h3>
 ${t.description && t.description !== t.name + "." ? "<p>" + esc(t.description) + "</p>" : ""}<p>${esc(units(r))} · ${t.cooks ? "Cooking · hands on" : "Passive waiting · hands-free"}</p>
 <div class="spread controls wrap"><div class=timer></div><small class=due></small></div><div class=track><i></i></div>
 ${paused ? "" : `<div class=row>${btn("done", "Mark as completed", r.task_id, "green")}${btn("extend", "Need more time", r.task_id)}</div>`}</article>`;
   })
   .join("")}
 ${
   kitchenCards(run, tasks) +
       `<div class="box controls"><h3>Coming up</h3>${
         incoming(s)
           .map((r) =>
             brief(
               r,
               s.timers[r.task_id].state === "INTERRUPTED"
                 ? "Interrupted"
                 : s.recovery_required
                   ? "Under review"
                   : clock(r.start),
             ),
           )
           .join("") || "<p>No more steps to start.</p>"
       }</div>`
 }</section>
 <aside><div class="box dark"><div class=label>Serving forecast · ${clock(s.deadline)} target</div><h2>${clock(s.expected_completion)}</h2><p id=remaining></p>${line("Buffer remaining", duration(s.buffer?.remaining))}${line("Estimated delay", duration(s.buffer?.delay))}
 ${run.recipes.map((r) => line(r.name, clock(s.dishes[r.id]?.ready))).join("")}
 <small>${s.forecast === "BLOCKED" ? "Blocked · intervention needed" : s.forecast === "CONDITIONAL" ? "Conditional on confirmation" : "Estimated from your current plan"}</small></div>
 <div class=box><h3>Kitchen resources</h3>${cookList(run, tasks)}${Object.entries(
   s.resources.occupied,
 )
   .filter(([u]) => !u.startsWith("Cook-"))
   .map(([u, k]) =>
     line(
       u,
       (s.interruptions?.[k] ? "Reserved · " : "Occupied · ") +
         tasks.get(k).name,
     ),
   )
   .join("")}
 ${s.resources.offline
   .filter((u) => !u.startsWith("Cook-"))
   .map((u) => line(u, "Unavailable"))
   .join("")}</div>
 <div id=activities class=box><h3>Completed steps</h3>${
   Object.values(s.completed)
     .map((r) => brief(r, clock(r.finish)))
     .join("") || "<p>Nothing confirmed yet.</p>"
 }</div></aside></div>`
  );
}
export function tick(run) {
  if (run.view.state === "COMPLETED" || !$("clock")) return;
  const clock = (value) => serviceClock(run, value);
  const time = now(run),
    s = run.view;
  $("clock").textContent = wallLabel(run.origin, time, run.zone);
  for (const el of document.querySelectorAll("[data-until]"))
    el.textContent = countdown(+el.dataset.until - time);
  for (const el of document.querySelectorAll("[data-opportunity]")) {
    if (time >= +el.dataset.opportunity) el.textContent = "Ready to start";
  }
  for (const el of document.querySelectorAll("[data-ready]"))
    el.hidden = time < +el.dataset.ready;
  for (const el of document.querySelectorAll("[data-wait]"))
    el.textContent =
      time < +el.dataset.wait
        ? " · in " + countdown(el.dataset.wait - time)
        : "";
  for (const el of document.querySelectorAll("[data-break],[data-gap]")) {
    const left = (el.dataset.gap??s.resources.breaks[el.dataset.break]) - time;
    el.querySelector(".timer").textContent =
      left > 0 ? countdown(left) : "Returning…";
    el.querySelector(".track i").style.width =
      Math.max(0, (100 * left) / +el.dataset.span) + "%";
  }
  let late = false;
  for (const el of document.querySelectorAll("[data-active]")) {
    const r = s.active[el.dataset.active];
    if (!r) continue;
    const left = r.finish - time;
    late ||= left <= 0;
    el.classList.toggle("pending", left <= 0);
    el.querySelector(".timer").textContent = countdown(left);
    el.querySelector(".due").textContent =
      left > 0
        ? "Until " + clock(r.finish)
        : left === 0
          ? "Awaiting confirmation"
          : "Awaiting confirmation · " + countdown(-left) + " overdue";
    el.querySelector(".track i").style.width =
      Math.min(100, (100 * (time - r.start)) / (r.finish - r.start)) + "%";
  }
  $("late").hidden = !late;
  const forecast = document.querySelector(".compactForecast");
  forecast.textContent = late
    ? "Waiting for confirmation before updating the forecast."
    : s.buffer?.delay
      ? "Serving may be delayed by " + duration(s.buffer.delay).trim() + "."
      : s.buffer
        ? duration(s.buffer.remaining).trim() + " of buffer remaining."
        : "Forecast pending.";
  $("remaining").textContent =
    s.expected_completion == null
        ? "Recovery needed"
        : countdown(s.expected_completion - time) +
          " remaining" +
          (late ? " · conditional" : "");
}
export function equipment(run) {
  let s = run.view,
    k = s.snapshot.plan.inputs.kitchen,
    groups = {
      Burner: k.burners,
      Oven: k.ovens,
      PressureCooker: k.pressure_cookers,
      ...k.other,
      Cook: k.cooks,
    };
  show(
    "Equipment and cooks",
    Object.entries(groups)
      .flatMap(([key, n]) =>
        Array.from({ length: n }, (_, i) => {
          let unit = key + "-" + (i + 1),
            off = s.resources.offline.includes(unit);
          return `<div class="spread line"><span>${esc(unit)} · ${key === "Cook" ? cookStatus(s, unit) : off ? "Unavailable" : s.resources.occupied[unit] ? "Occupied" : "Available"}</span>${btn(off ? "restoreUnit" : "fail", off ? "Restore" : key === "Cook" ? "Unavailable" : key + " unavailable", unit)}</div>`;
        }),
      )
      .join("") || "<p>No equipment configured.</p>",
  );
}
export function extend(key) {
  show(
    "Need more time?",
    `<p>Other timers keep running.</p><div class="row controls">${[1, 5, 10].map((m) => btn("more", "＋ " + m + " min", key + "|" + m)).join("")}</div><label>Extra minutes<input id=extra type=number min=1 max=720 value=3></label>${btn("more", "Add time", key + "|custom", "gold")}`,
  );
}
function intervention(s, tasks, key) {
  const t = tasks.get(key),
    timer = s.timers[key],
    detail = s.interruptions[key];
  const prefix = `<section class=step><h3>${esc(t.name)} · Interrupted</h3><p>${esc(units(detail.row))} · ${duration(timer.elapsed)} worked · ${duration(timer.remaining)} remaining</p><small>Check the dish and equipment before deciding. ${detail.interruptible ? "Can be interrupted." : "Requires physical intervention."}</small>`;
  const finish = btn(
    "confirmInterrupted",
    "Confirm completed at interruption",
    key,
  );
  const restart = btn("restartTask", "Restart step", key);
  if (detail.held) {
    const teams = Object.entries(detail.teams)
      .map(([id, team]) =>
        btn(
          "resumeWith",
          (team.join() === detail.row.allocations.Cook.join()
            ? "Resume with "
            : "Hand over to ") + team.join(" + "),
          key + "|" + id,
          "green",
        ),
      )
      .join("");
    return (
      prefix +
      `<p>Equipment remains reserved. ${teams ? "Confirm supervision to continue the remaining time." : timer.remaining ? "No eligible team or equipment available." : "Confirm completion or restart after checking the dish."}</p><div class="row controls">${teams}${detail.interruptible && timer.remaining ? btn("pauseTask", "Pause and release equipment", key) : ""}${finish}${restart}</div></section>`
    );
  }
  return (
    prefix +
    `<label>Remaining minutes <input type=number min="0.016" max=720 step=any value="${timer.remaining / 60}"></label><div class="row controls">${btn("resumeTask", "Confirm remaining time", key)}${restart}${finish}</div></section>`
  );
}
export function liveController(d, save, render) {
  const clock = (value) => serviceClock(d.run, value);
  let breakRevision, breakApproval;
  let options = [],
    continuations = [];
  async function post(action, data = {}) {
    const old = d.run;
    if (old.view.revision >= 256)
      throw Error(
        "History is full. Download the kitchen checklist to continue manually.",
      );
    const result = await api("sessions/" + action, {
      snapshot: old.view.snapshot,
      ...data,
    });
    return applyView(old, action, data, result);
  }
  async function applyView(old, action, data, result) {
    if (old !== d.run) throw Error("Kitchen changed. Please refresh.");
    if (
      result.session_id !== old.view.session_id ||
      result.revision <= old.view.revision
    )
      throw Error("Your kitchen has a newer revision.");
    const event = data.events?.[0];
    d.run = { ...old, view: result };
    if (action === "accept" || action === "reject") {
      const q = data.proposal;
      d.run.resolution = {
        id: q?.id,
        revision: old.view.revision,
        state: action === "accept" ? "accepted" : "rejected",
      };
      d.run.pending = null;
      if (action === "accept" && q)
        d.run.agreement = {
          split: q.request.split,
          delay: q.buffers.delay,
          serve: q.metrics.serve,
          gain: old.pending?.gain ?? old.agreement?.gain ?? 0,
        };
    } else if (result.revision !== old.view.revision && d.run.pending) {
      d.run.resolution = { ...d.run.pending, state: "superseded" };
      d.run.pending = null;
    }
    const prompts = [];
    if (event?.kind === "TASK_COMPLETED" && result.state === "RUNNING") {
      const row = old.view.active[event.target];
      const choice = earlyChoice(row, event.at);
      if (choice) {
        for (const cook of row.allocations.Cook ?? []) {
          if (!hasNextTask(result, cook)) continue;
          d.run.early[cook] = { ...choice };
          prompts.push(cook);
        }
      }
    }
    // Finalise any existing activity before recording the meal summary.
    reconcile(d.run, result.now);
    for (const cook of prompts) {
      const slot = d.run.early[cook];
      if (slot) slot.savedGap = slot.until - result.now;
    }
    if (result.state === "COMPLETED") {
      if (modal.open && modal.querySelector("[data-choice]")) modal.close();
      d.recent = recordHistory(d.recent, d.run);
      sound.play("complete");
    } else if (result.state === "PAUSED") sound.silence();
    await save(d);
    render();
    if (result.state === "COMPLETED" && old.view.state !== "COMPLETED") {
      const title = document.querySelector("#vfTitle");
      if (title) {
        celebrate(title.closest(".vFeast"));
        title.focus({ preventScroll: true });
        window.scrollTo(0, 0);
      }
    }
    if (result.state === "RUNNING" && !result.recovery_required) {
      const first = prompts.find(c => d.run.early[c]?.until - now(d.run) >= 60);
      if (first) popup(d.run, first);
    }
    return result;
  }
  async function event(
    kind,
    target = "",
    seconds = 0,
    choice = "",
    at = now(d.run),
  ) {
    const s = d.run.view;
    return post("events", {
      events: [
        {
          schema_version: 1,
          id: uid(),
          revision: s.revision,
          kind,
          target,
          at,
          seconds,
          choice,
          request: null,
        },
      ],
    });
  }
  function due() {
    return (
      d.run?.view.state === "RUNNING" &&
      (Object.values(d.run.early).some(x=>x.until<=now(d.run))||Object.values(d.run.view.resources.breaks).some(
        (end) => end <= now(d.run),
      ))
    );
  }
  async function review(reason = "manual") {
    const run = d.run,
      s = run.view;
    const f = await api("sessions/recovery", {
      snapshot: s.snapshot,
      request: { split: !!run.agreement?.split },
    });
    if (run !== d.run) return;
    const tasks = lookup(run.recipes),
      p = f.proposal;
    options = [];
    continuations = Object.values(f.independent);
    const together = f.choices.together,
      split = f.choices["split dessert"];
    const gain = split ? together.metrics.serve - split.metrics.serve : 0;
    const early =
      reason === "restoreUnit" ||
      (reason === "start" &&
        s.now <
          s.snapshot.plan.tasks.reduce(
            (n, r) => Math.min(n, r.start),
            Infinity,
          ));
    const fast = f.choices.accelerate;
    const preferred = run.agreement?.split && together ? p : together;
    const baseline = run.agreement?.delay ?? 0;
    const useful =
      early &&
      fast &&
      f.freshness_preserved &&
      fast.metrics.idle === 0 &&
      (preferred.metrics.idle > 0 ||
        Object.values(fast.rows).some(
          (r) =>
            r.start === s.now &&
            !s.active[r.task_id] &&
            !s.completed[r.task_id] &&
            preferred.rows[r.task_id].start > s.now,
        )) &&
      fast.buffers.delay <= preferred.buffers.delay;
    const selected =
      useful && (!run.agreement?.split || fast.request.split)
        ? fast
        : preferred;
    const changed = selected && needsDecision(selected, baseline);
    const serviceChoice =
      gain > 0 &&
      (!run.agreement?.gain ||
        preferred.metrics.serve > run.agreement.serve + 30 ||
        gain > run.agreement.gain + 30);
    if (
      ["completed", "early", "expiry"].includes(reason) &&
      ["rejected", "superseded"].includes(run.resolution?.state) &&
      (changed || serviceChoice || !selected)
    )
      return;
    if (reason !== "manual" && selected && !changed && !serviceChoice) {
      if (s.recovery_required || (selected === fast && useful)) {
        await post("accept", { proposal: selected });
        sound.visual(
          selected.buffers.delay
            ? "Forecast updated · " +
                duration(selected.buffers.delay) +
                " delay"
            : "Schedule adjusted. All dishes are still on time.",
        );
      }
      return;
    }
    if (["early", "restoreUnit"].includes(reason) && !s.recovery_required)
      return;
    run.pending = { id: p.id, revision: s.revision, gain };
    await save(d);
    if (reason !== "manual") sound.play("disruption");
    const choices = Object.entries(f.choices).filter(
      ([name, q]) =>
        name === "together" ||
        (name === "split dessert" && gain > 0) ||
        (name === "accelerate" && q.buffers.delay < together.buffers.delay),
    );
    const label = (name) =>
      ({
        together: choices.length === 1 ? "Revised schedule" : "Serve together",
        "split dessert": "Serve dessert separately",
        accelerate: "Earlier finish",
      })[name];
    const detail = (
      q,
    ) => `<p>Finish ${clock(q.completion)} · Serve ${clock(q.metrics.serve)}<br>Buffer ${duration(q.buffers.remaining)} · Delay ${duration(q.buffers.delay)}</p>
 <details><summary>${q.changed.length} changed · ${q.preserved.length} preserved</summary>${q.changed.map((k) => line(tasks.get(k).name, clock(q.rows[k].start) + " · " + units(q.rows[k]))).join("")}${q.preserved.map((k) => line(tasks.get(k).name, "Preserved")).join("")}</details>`;
    const interrupted = Object.keys(s.timers).filter(
      (k) => s.timers[k].state === "INTERRUPTED",
    );
    show(
      "Review recovery",
      `${gain > 0 ? "<div class=alert>Serving dessert separately allows lunch to begin " + duration(gain).trim() + " earlier.</div>" : ""}<p>Previous estimate ${clock(p.previous)} · ${f.affected.map((id) => esc(d.run.recipes.find((r) => r.id === id).name)).join(", ")}</p>
 <small>Schedule preview at ${clock(s.now)}. Other timers keep running.</small>
 ${f.assumptions.length ? "<div class=alert>Conditional estimate. Confirm expired steps before their resources can be reused.</div>" : ""}
 ${
   f.status === "BLOCKED"
     ? `<div class=alert>Cooking is blocked. Check cooks, equipment and interrupted work.</div>${interrupted.map((k) => intervention(s, tasks, k)).join("")}${continuations.length ? '<h3>Independent steps</h3><div class="row controls">' + continuations.map((c, i) => btn("continueStep", "Start " + tasks.get(c.row.task_id).name, i, "green")).join("") + "</div>" : ""}<div class="row controls">${btn("equipment", "Manage equipment")}${btn("close", "Wait for help", "", "plain")}</div>`
     : choices
         .map(([name, q]) => {
           let i = options.push(q) - 1;
           return `<section class=step><h3>${esc(label(name))}</h3>${detail(q)}${Object.entries(
             q.dishes,
           )
             .map(([id, t]) =>
               line(d.run.recipes.find((r) => r.id === id).name, clock(t)),
             )
             .join(
               "",
             )}${q.request.cook ? line("Break until", clock(q.request.break_until)) : ""}${btn("accept", "Accept " + label(name).toLowerCase(), i, "green")}</section>`;
         })
         .join("")
 }
 ${p.completion != null ? btn("reject", "Reject changes", "", "plain") : ""}`,
    );
    options.push(p);
  }
  async function act(a, k) {
    let s = d.run?.view;
    const run = d.run;
    if (a === "handover") {
      const tasks = lookup(run.recipes);
      const checklist = rows(s).map((r) => {
        const key = r.task_id,
          t = tasks.get(key),
          active = s.active[key],
          done = s.completed[key];
        const status = done
          ? "Completed " + clock(done.finish)
          : active
            ? "Confirm after " + clock(active.finish)
            : s.timers[key].state;
        return [
          status,
          t.dish,
          t.name,
          t.description,
          units(active || r),
          duration(r.finish - r.start),
        ].join(" · ");
      });
      const link = document.createElement("a");
      link.download = "kitchen-handover.txt";
      link.href = URL.createObjectURL(
        new Blob(
          [
            [
              new Date().toLocaleString(),
              "Unavailable: " + s.resources.offline.join(", "),
              ...checklist,
              "",
              JSON.stringify(s.snapshot),
            ].join("\n"),
          ],
          { type: "text/plain" },
        ),
      );
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
      return;
    }
    if (a === "feastReplay" && s.state === "COMPLETED") {
      return replayFeast(run, document.querySelector(".vFeast"));
    }
    if (a === "feastDetails" && s.state === "COMPLETED") {
      const log = $("vfLog");
      log.hidden = !log.hidden;
      const button = document.querySelector('[data-act="feastDetails"]');
      button.setAttribute("aria-expanded", String(!log.hidden));
      button.textContent = log.hidden ? "Meal summary" : "Hide summary";
      if (!log.hidden) button.scrollIntoView({ block: "start" });
      return;
    }
    if (a === "reviewSteps")
      return $("activities").scrollIntoView({ block: "center" });
    if (a === "adjust") return review(k);
    if (a === "startTask") {
      if (
        !s.ready.includes(k) ||
        s.recovery_required ||
        s.accepted[k].start > now(run)
      )
        return;
      await event("TASK_STARTED", k, 0, "confirm");
      if (d.run.view.recovery_required) await review("started");
      return;
    }
    if (a === "restore") {
      const restored = await api("sessions/restore", { snapshot: s.snapshot });
      if (
        run !== d.run ||
        restored.revision !== s.revision ||
        restored.session_id !== s.session_id
      )
        throw Error("Cannot restore this kitchen.");
      run.view = restored; reconcile(run,now(run)); await save(d);
      return;
    }
    if (a === "expireBreak") {
      if (!due()) return;
      const time = now(run);
      const choice=modal.querySelector("[data-choice]")?.dataset.choice;
reconcile(run,time);
if(choice&&!run.early[choice])modal.close();
if(!Object.values(s.resources.breaks).some(end=>end<=time)){await save(d);render();return;}
await post("restore", { at: time });
      if (
        d.run.view.recovery_required &&
        !modal.open &&
        !run.pending &&
        run.resolution?.state !== "rejected"
      )
        await review("expiry");
      return;
    }
    if (a === "cookState")
      return act(s.resources.offline.includes(k) ? "restoreUnit" : "fail", k);
if(a==="choose")return popup(run,k);
if(a==="activity"||a==="stopActivity"){
 const [cook,kind]=k.split("|");
 switchActivity(run,cook,kind,now(run));modal.close();await save(d);render();return;
}
    if (a === "takeBreak") {
      breakRevision = s.revision;
      breakApproval = null;
      const adding = s.resources.breaks[k];
      const finish = run.early[k]?.finish ?? run.early[k];
      const original = !adding && finish > now(run);
      show(
        k + (adding ? " · Extend break" : " · Take a break"),
        `<p>Other timers keep running. We’ll check the serving impact before applying a delay.</p>
 <div class="row controls">${[2, 5, 10].map((m) => btn("breakMinutes", (adding ? "Add " : "") + m + " min", k + "|" + m, "green")).join("")}</div>
 ${original ? btn("breakMinutes", "Until originally scheduled finish · " + clock(finish), k + "|original") : ""}
 <label>Custom minutes<input id=custom required type=number min=1 max=720 value=5></label>${btn("breakMinutes", adding ? "Add time" : "Start break", k + "|custom", "gold")}`,
      );
      return;
    }
    if (a === "approveBreak") {
      if (!breakApproval) return;
      return act("breakMinutes", breakApproval.key);
    }
    if (a === "breakMinutes" || a === "endBreak") {
      if (a === "breakMinutes" && breakRevision !== s.revision)
        throw Error("The kitchen changed. Reopen the break controls.");
      const [cook, value] = k.split("|"),
        at = now(run);
      const adding = s.resources.breaks[cook];
      if (value === "custom" && !$("custom").reportValidity()) return;
      const seconds =
        a === "endBreak"
          ? 0
          : value === "original"
            ? (run.early[cook]?.finish ?? run.early[cook]) - at
            : value === "saved"
              ? run.early[cook].saved
              : 60 * (value === "custom" ? +$("custom").value : +value);
      if (adding <= at || seconds < 0 || (value === "original" && !seconds))
        throw Error("The break time has passed. Check the kitchen.");
      const kind =
        a === "endBreak"
          ? "BREAK_ENDED"
          : adding
            ? "BREAK_EXTENDED"
            : "BREAK_STARTED";
      const fact = {
        id: uid(),
        schema_version: 1,
        at,
        revision: s.revision,
        kind,
        target: cook,
        seconds,
        choice: "",
        request: null,
      };
      // Stateless preview. No break fact is saved until the cook agrees to its impact.
      const trial = await api("sessions/events", {
        snapshot: s.snapshot,
        events: [fact],
      });
      const request = {
        split: !!run.agreement?.split,
        accelerated: a === "endBreak",
      };
      const forecast = await api("sessions/recovery", {
        snapshot: trial.snapshot,
        request,
      });
      const q = forecast.proposal;
      if (a !== "endBreak" && needsDecision(q, s.buffer?.delay ?? 0)) {
        const impact =
          q.completion == null
            ? "The forecast is blocked."
            : "Estimated finish " +
              clock(q.completion) +
              " · serving delay " +
              duration(q.buffers.delay) +
              ".";
        if (
          !breakApproval ||
          breakApproval.key !== k ||
          Math.abs(breakApproval.at - at) > 30
        ) {
          breakApproval = {
            key: value === "custom" ? cook + "|" + seconds / 60 : k,
            at,
          };
          show(
            "Check serving time",
            "<p>" +
              esc(impact) +
              "</p>" +
              btn("approveBreak", "Apply break", "", "gold"),
          );
          return;
        }
      }
      await applyView(run, "events", { events: [fact] }, trial);
      modal.close();
      if (q.completion != null) await post("accept", { proposal: q });
      if (a === "endBreak") sound.play("breakEnd", [cook]);
      return;
    }
    if (a === "recover") {
      if (now(d.run) > s.now) await post("restore", { at: now(d.run) });
      return review();
    }
    if (a === "equipment") return equipment(d.run);
    if (a === "extend") return extend(k);
    if (a === "pause") {
      if (s.state === "PAUSED") {
        if (
          !confirm(
            "Physical cooking may have continued. Count elapsed wall time now? Check each dish and confirm or extend its timer as needed. Cancel to stay paused.",
          )
        )
          return;
        await event("SESSION_RESUMED");
        if (due()) await act("expireBreak");
      } else await event("SESSION_PAUSED");
      return;
    }
    if (a === "done") {
      if(!s.active[k])return;
      const at = now(run),
        early = at < s.active[k].finish;
      await event("TASK_COMPLETED", k, 0, early ? "early" : "", at);
      if (d.run.view.state === "COMPLETED") return;
      if (d.run.view.recovery_required) return review("completed");
      return;
    }
    if (a === "more") {
      let i = k.lastIndexOf("|"),
        m = k.slice(i + 1);
      if (m === "custom") {
        if (!$("extra").reportValidity()) return;
        m = $("extra").value;
      }
      if (!+m) throw Error("Enter a positive number of minutes.");
      await event("TASK_EXTENDED", k.slice(0, i), +m * 60);
    } else if (a === "fail" || a === "restoreUnit")
      await event(
        k.startsWith("Cook-")
          ? a === "fail"
            ? "COOK_UNAVAILABLE"
            : "COOK_AVAILABLE"
          : a === "fail"
            ? "EQUIPMENT_FAILED"
            : "EQUIPMENT_RESTORED",
        k,
      );
    else if (a === "resumeWith") {
      const split = k.lastIndexOf("|");
      await event("TASK_RESUMED", k.slice(0, split), 0, k.slice(split + 1));
    } else if (["confirmInterrupted", "pauseTask", "restartTask"].includes(a)) {
      await event(
        "TASK_RECOVERY",
        k,
        0,
        {
          confirmInterrupted: "complete",
          pauseTask: "pause",
          restartTask: "restart",
        }[a],
      );
    } else if (a === "resumeTask") {
      let input = modal
        .querySelector(
          '[data-act=resumeTask][data-key="' + CSS.escape(k) + '"]',
        )
        .parentElement.previousElementSibling.querySelector("input");
      if (!input.reportValidity() || !+input.value) return;
      await event("TASK_RECOVERY", k, Math.round(+input.value * 60), "resume");
    } else if (["accept", "reject", "continueStep"].includes(a)) {
      let q = a === "accept" ? options[+k] : options.at(-1);
      if (!q || q.revision !== s.revision)
        throw Error("This plan changed. Reopen recovery.");
      if (a !== "reject" && now(run) > s.now) {
        const reviewed = run.pending;
        s = await post("restore", { at: now(run) });
        if (a === "continueStep") {
          const fresh = await api("sessions/recovery", {
            snapshot: s.snapshot,
          });
          const selected = continuations[+k].row;
          const next = fresh.independent[selected.task_id];
          if (!next || units(next.row) !== units(selected)) return review();
          continuations[+k] = next;
        } else {
          const updated = (
            await api("sessions/recovery", {
              snapshot: s.snapshot,
              request: q.request,
            })
          ).proposal;
          if (
            Object.keys(updated.blocked).length ||
            Math.abs(updated.completion - q.completion) > 30 ||
            Math.abs(updated.metrics.serve - q.metrics.serve) > 30 ||
            JSON.stringify(updated.changes) !== JSON.stringify(q.changes)
          ) {
            await review();
            sound.visual("The forecast changed. Check the updated choices.");
            return;
          }
          d.run.pending = { ...reviewed, id: updated.id, revision: s.revision };
          q = updated;
        }
      }
      await post(
        a === "reject" ? "reject" : "accept",
        a === "continueStep"
          ? { continuation: continuations[+k] }
          : { proposal: q },
      );
      modal.close();
      options = [];
      continuations = [];
      return;
    } else return;
    modal.close();
    if (d.run.view.state === "COMPLETED") return;
    if (a === "pauseTask") {
      sound.visual("Activity paused. Review changes when ready to continue.");
      return;
    }
    if (a === "restoreUnit")
      sound.visual(
        (k.startsWith("Cook-")
          ? "Cook available · "
          : "Equipment restored · ") + k,
      );
    if (d.run.view.recovery_required || a === "restoreUnit") await review(a);
  }
  async function start({ mode, origin, zone, meal, recipes }) {
    const view = await api("sessions/start", {
      plan: meal.plan,
      at: wallSeconds(origin),
    });
    d.run = {
      mode,
      origin,
      zone,
      recipes: structuredClone(recipes),
      illustrations: Object.fromEntries((d.custom ?? [])
        .filter(entry => recipes.some(r => r.id === entry.recipe.id))
        .map(entry => [entry.recipe.id, entry.illustration])),
      alerts: {},
      early: {},
      view,
    };
    d.wait = null;
    await save(d);
    modal.close();
  }
  return { act, due, start };
}
