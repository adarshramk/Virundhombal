import {
  $,
  esc,
  btn,
  clock,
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
import { hues } from "./art.js";
export const now = (run) =>
  run.view.now +
  (run.view.state === "RUNNING"
    ? Math.max(0, Math.floor((Date.now() - run.anchor) / 1000))
    : 0);
export const running = (run) =>
  run && ["RUNNING", "PAUSED"].includes(run.view.state);
const rows = (s) => Object.values(s.accepted).sort((a, b) => a.start - b.start);
const incoming = (s) =>
  rows(s).filter((r) => !s.completed[r.task_id] && !s.active[r.task_id]);
const count = (s) => Object.keys(s.completed).length;
export function liveScreen(run) {
  const s = run.view,
    tasks = lookup(run.recipes),
    complete = s.state === "COMPLETED",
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
      complete ? "Feast complete!" : "Cooking together",
      "",
      btn("book", "← My cookbook"),
    ) +
    `
 <div class=split><section><div class="box stage"><div class=spread><div><small>Kitchen clock</small><h2 id=clock></h2></div><div class=right><b>${n} / ${total} complete</b><br><small>${paused ? "Paused" : complete ? "Finished" : "Running"}</small></div></div>
 <div class=track><i style="width:${(100 * n) / total}%"></i></div>
 <small class=compactForecast>Estimated finish · ${clock(s.expected_completion)} · ${duration(s.buffer?.remaining)} buffer</small>
 <div class=row>${complete ? btn("finish", "Return to cookbook", "", "green") : btn("pause", paused ? "Resume cooking" : "Pause kitchen") + (paused ? "" : btn("equipment", "Equipment") + btn("recover", "Review recovery"))}${complete ? "" : btn("discard", "End session", "", "plain")}</div></div>
 ${complete ? "<div class=finish>All tasks confirmed. Cooking finished at " + clock(s.expected_completion) + ".</div>" : "<h2>Happening now</h2>"}
 ${s.recovery_required ? "<div class=alert>Review your schedule before starting new work. " + (paused ? "Resume to review." : btn("recover", "Review changes")) + "</div>" : ""}
 <div id=late class=alert hidden>Waiting for confirmation. These resources are still reserved. The forecast is conditional.</div>
 ${
   Object.values(s.active)
     .map((r) => {
       const t = tasks.get(r.task_id);
       return `<article class="box live" data-active="${esc(r.task_id)}" style="--c:${hues[run.recipes.findIndex((x) => x.id === t.recipe_id)]}"><div class=label>${esc(t.dish)}</div><h3>${esc(t.name)}</h3>
 ${t.description && t.description !== t.name + "." ? "<p>" + esc(t.description) + "</p>" : ""}<p>${esc(units(r))} · ${t.cooks ? "Hands on" : "Hands-free"}</p>
 <div class="spread controls wrap"><div class=timer></div><small class=due></small></div><div class=track><i></i></div>
 ${paused ? "" : `<div class=row>${btn("done", "Finish early", r.task_id, "green")}${btn("extend", "Need more time", r.task_id)}</div>`}</article>`;
     })
     .join("") || (!complete ? "<p>No tasks in progress.</p>" : "")
 }
 ${
   complete
     ? ""
     : `<div class="box controls"><h3>Coming up</h3>${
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
 <aside><div class="box dark"><div class=label>Serving forecast · ${clock(s.deadline)} target</div><h2>${clock(s.expected_completion)}</h2><p id=remaining></p>${line("Meal buffer", duration(s.buffer?.remaining))}${line("Estimated delay", duration(s.buffer?.delay))}
 ${run.recipes.map((r) => line(r.name, clock(s.dishes[r.id]?.ready))).join("")}
 <small>${s.forecast === "BLOCKED" ? "Blocked · intervention needed" : s.forecast === "CONDITIONAL" ? "Conditional on confirmation" : "Estimated from your current plan"}</small></div>
 <div class=box><h3>Kitchen resources</h3>${
   Object.entries(s.resources.occupied)
     .map(([u, k]) => line(u, tasks.get(k).name))
     .join("") || "<p>No occupied equipment or cooks.</p>"
 }
 ${s.resources.offline.map((u) => line(u, "Unavailable")).join("")}${Object.entries(
   s.resources.breaks,
 )
   .map(([u, t]) => line(u, "Break until " + clock(t)))
   .join("")}</div>
 <div class=box><h3>Completed steps</h3>${
   Object.values(s.completed)
     .map((r) => brief(r, clock(r.finish)))
     .join("") || "<p>Nothing confirmed yet.</p>"
 }</div></aside></div>`
  );
}
export function tick(run) {
  if (!$("clock")) return;
  const time = now(run),
    s = run.view;
  $("clock").textContent = clock(time);
  let late = false;
  for (const el of document.querySelectorAll("[data-active]")) {
    const r = s.active[el.dataset.active],
      left = r.finish - time;
    late ||= left <= 0;
    el.classList.toggle("pending", left <= 0);
    el.querySelector(".timer").textContent = countdown(left);
    el.querySelector(".due").textContent =
      left > 0
        ? "Until " + clock(r.finish)
        : "Confirm done · " + countdown(-left) + " overdue";
    el.querySelector(".track i").style.width =
      Math.min(100, (100 * (time - r.start)) / (r.finish - r.start)) + "%";
    const button = el.querySelector("[data-act=done]");
    if (button) button.textContent = left > 0 ? "Finish early" : "Confirm done";
  }
  $("late").hidden = !late;
  $("remaining").textContent =
    s.state === "COMPLETED"
      ? "Complete"
      : s.expected_completion == null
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
    };
  show(
    "Equipment",
    Object.entries(groups)
      .flatMap(([key, n]) =>
        Array.from({ length: n }, (_, i) => {
          let unit = key + "-" + (i + 1),
            off = s.resources.offline.includes(unit);
          return `<div class="spread line"><span>${esc(unit)} · ${off ? "Offline" : s.resources.occupied[unit] ? "In use" : "Free"}</span>${btn(off ? "restoreUnit" : "fail", off ? "Restore" : "Report failure", unit)}</div>`;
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
export function liveController(d, save, render) {
  let options = [],
    earlyKey = null,
    continuations = [];
  async function post(action, data = {}) {
    const old = d.run;
    const result = await api("sessions/" + action, {
      ...(old && action !== "start" ? { snapshot: old.view.snapshot } : {}),
      ...data,
    });
    if (old !== d.run) throw Error("Kitchen changed. Please refresh.");
    if (
      old &&
      action !== "start" &&
      (result.session_id !== old.view.session_id ||
        result.revision < old.view.revision)
    )
      throw Error("Your kitchen has a newer revision.");
    const anchor =
      !old ||
      action === "start" ||
      old.view.state === "PAUSED" ||
      result.state === "PAUSED"
        ? Date.now()
        : old.anchor + (result.now - old.view.now) * 1000;
    d.run = {
      view: result,
      anchor,
      recipes:
        action === "start" ? structuredClone(d.plannedRecipes) : old.recipes,
    };
    await save(d);
    render();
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
  async function dispatch(approvedAt = null) {
    while (d.run?.view.state === "RUNNING") {
      const s = d.run.view;
      if (s.recovery_required) break;
      const next = incoming(s).find(
        (r) =>
          s.ready.includes(r.task_id) &&
          r.start >= s.now &&
          r.start <= now(d.run),
      );
      if (!next) break;
      // A delayed tab must not invent work that started while it was away.
      if (now(d.run) - next.start > 2 && next.start !== approvedAt) {
        await post("restore", { at: now(d.run) });
        break;
      }
      await event("TASK_STARTED", next.task_id, 0, "", next.start);
    }
  }
  function due() {
    if (
      !d.run ||
      d.run.view.state !== "RUNNING" ||
      d.run.view.recovery_required
    )
      return false;
    const s = d.run.view;
    return incoming(s).some(
      (r) =>
        s.ready.includes(r.task_id) &&
        r.start >= s.now &&
        r.start <= now(d.run),
    );
  }
  async function review(early = "", custom = 300) {
    const s = d.run.view;
    const f = await api("sessions/recovery", {
      snapshot: s.snapshot,
      ...(early ? { early_task: early, custom_seconds: custom } : {}),
    });
    if (s !== d.run.view) return;
    const tasks = lookup(d.run.recipes),
      p = f.proposal;
    earlyKey = early;
    options = [];
    continuations = Object.values(f.independent);
    const choices = early
      ? Object.entries(f.choices).filter(
          ([name]) =>
            !["together", "split dessert", "accelerate"].includes(name),
        )
      : Object.entries(f.choices).filter(
          ([name]) =>
            name !== "split dessert" ||
            d.run.recipes.some((r) => r.course === "dessert"),
        );
    const label = (name) =>
      ({
        together: "Serve together",
        "split dessert": "Serve dessert separately",
        accelerate: "Continue immediately",
        continue: "Continue immediately",
      })[name] ||
      name
        .replace("original", "· break until planned finish")
        .replace("custom", "· custom break");
    const detail = (
      q,
    ) => `<p>Finish ${clock(q.completion)} · Serve ${clock(q.metrics.serve)}<br>Buffer ${duration(q.buffers.remaining)} · Delay ${duration(q.buffers.delay)}</p>
 <details><summary>${q.changed.length} changed · ${q.preserved.length} preserved</summary>${q.changed.map((k) => line(tasks.get(k).name, clock(q.rows[k].start) + " · " + units(q.rows[k]))).join("")}${q.preserved.map((k) => line(tasks.get(k).name, "Preserved")).join("")}</details>`;
    const interrupted = Object.keys(s.timers).filter(
      (k) => s.timers[k].state === "INTERRUPTED",
    );
    show(
      early ? "Finished early" : "Review recovery",
      `<p>Previous estimate ${clock(p.previous)} · ${f.affected.map((id) => esc(d.run.recipes.find((r) => r.id === id).name)).join(", ")}</p>
 <small>Immediate steps count from this preview at ${clock(s.now)}. Other timers keep running.</small>
 ${f.assumptions.length ? "<div class=alert>Conditional estimate. Confirm expired steps before their resources can be reused.</div>" : ""}
 ${
   f.status === "BLOCKED"
     ? `<div class=alert>Cooking is blocked. Review unavailable equipment and interrupted work.</div>${interrupted.map((k) => `<h3>${esc(tasks.get(k).name)}</h3><p>Only resume if appropriate. Check the dish before choosing.</p><label>Remaining minutes <input type=number min=1 max=720 value="${Math.max(1, Math.ceil(s.timers[k].remaining / 60))}"></label><div class="row controls">${btn("resumeTask", "Confirm remaining time", k)}${btn("restartTask", "Restart step", k)}</div>`).join("")}${continuations.length ? '<h3>Independent steps</h3><div class="row controls">' + continuations.map((c, i) => btn("continueStep", "Start " + tasks.get(c.row.task_id).name, i, "green")).join("") + "</div>" : ""}<div class="row controls">${btn("equipment", "Manage equipment")}${btn("close", "Wait for help", "", "plain")}</div>`
     : choices
         .map(([name, q]) => {
           let i = options.push(q) - 1;
           return `<section class=step><h3>${esc(label(name))}</h3>${detail(q)}${q.request.cook ? line("Break until", clock(q.request.break_until)) : ""}${btn("accept", "Accept " + label(name).toLowerCase(), i, "green")}</section>`;
         })
         .join("")
 }
 ${early ? `<label>Custom break (minutes) <input id=custom type=number min=1 max=720 value="${custom / 60}"></label>${btn("custom", "Compare break")}` : ""}
 ${p.completion != null ? btn("reject", "Reject changes", "", "plain") : ""}`,
    );
    options.push(p);
  }
  async function act(a, k) {
    let s = d.run?.view;
    if (a === "start") {
      if (running(d.run)) return;
      await post("start", { plan: d.meal.plan });
      await dispatch();
      return;
    }
    if (a === "restore") {
      await post("restore", { at: now(d.run) });
      await dispatch();
      return;
    }
    if (a === "dispatch") return dispatch();
    if (a === "recover") {
      if (now(d.run) > s.now) await post("restore", { at: now(d.run) });
      return review();
    }
    if (a === "equipment") return equipment(d.run);
    if (a === "extend") return extend(k);
    if (a === "custom") {
      if ($("custom").reportValidity() && +$("custom").value > 0)
        return review(earlyKey, +$("custom").value * 60);
      return;
    }
    if (a === "pause") {
      await event(s.state === "PAUSED" ? "SESSION_RESUMED" : "SESSION_PAUSED");
      return;
    }
    if (a === "done") {
      const early = now(d.run) < s.active[k].finish;
      await event("TASK_COMPLETED", k);
      if (d.run.view.state === "COMPLETED") return;
      if (early || d.run.view.recovery_required) return review(early ? k : "");
      return dispatch();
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
      await event(a === "fail" ? "EQUIPMENT_FAILED" : "EQUIPMENT_RESTORED", k);
    else if (a === "resumeTask" || a === "restartTask") {
      let input = modal
        .querySelector(
          '[data-act=resumeTask][data-key="' + CSS.escape(k) + '"]',
        )
        .parentElement.previousElementSibling.querySelector("input");
      if (a === "resumeTask" && !input.reportValidity()) return;
      await event(
        "TASK_RECOVERY",
        k,
        a === "resumeTask" ? +input.value * 60 : 0,
        a === "resumeTask" ? "resume" : "restart",
      );
    } else if (["accept", "reject", "continueStep"].includes(a)) {
      const q = a === "accept" ? options[+k] : options.at(-1);
      if (!q || q.revision !== s.revision)
        throw Error("This plan changed. Reopen recovery.");
      await post(
        a === "reject" ? "reject" : "accept",
        a === "continueStep"
          ? { continuation: continuations[+k] }
          : { proposal: q },
      );
      modal.close();
      if (a !== "reject") await dispatch(s.now);
      return;
    } else return;
    modal.close();
    await review();
  }
  return { act, due };
}
