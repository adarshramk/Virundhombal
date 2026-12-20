import {
  api,
  btn,
  clock,
  duration,
  esc,
  line,
  pad,
  show,
  seconds,
  $,
} from "./common.js";
import {
  civilTime,
  dayStart,
  localDate,
  wallSeconds,
  wallLabel,
  summary,
} from "./time.js";
import { sound } from "./notifications.js";

export function realChoices(d) {
  const today = localDate(),
    time =
      new Date().getHours() * 3600 +
      new Date().getMinutes() * 60 +
      new Date().getSeconds(),
    start = d.meal.recommended_start,
    deadline = d.meal.plan.inputs.kitchen.deadline;
  const early = time < start,
    passed = time >= deadline;
  show(
    passed ? "Update serving time" : "Ready to cook?",
    `<p>${today} · ${esc(Intl.DateTimeFormat().resolvedOptions().timeZone)} · ${clock(time)}</p>
 ${line("Recommended start", clock(start))}${line("Planned service", clock(deadline))}
 <div class=alert>${passed ? "Today’s serving time has passed. Keep today’s deadline to see the delay or choose a new date and time." : early ? "You’re early. Start now to review an adjustment or wait until the planned start." : time === start ? "Right on time." : "The recommended start has passed. Review the impact before accepting a revised schedule."}</div>
 ${line("Time available", duration(Math.max(0, deadline - time)))}
 ${btn("realStart", passed ? "Review immediate plan" : "Start cooking now", "", "gold")}
 ${early ? btn("wait", "Wait until " + clock(start), "", "green controls") : ""}
 <details><summary>Change serving date or time</summary><label>Serve on <input id=serveDate type=date value="${today}" min="${today}" max="${localDate(new Date(new Date().setDate(new Date().getDate() + 1)))}"></label>
 <label>At <input id=serveTime type=time value="${pad(Math.floor(deadline / 3600) % 24)}:${pad(Math.floor(deadline / 60) % 60)}"></label>
 ${btn("realChange", "Review new serving time", "", "green")}</details>${btn("close", "Return to meal plan", "", "plain")}`,
  );
}
export async function realInput(d, change) {
  const origin = dayStart(),
    zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  const at = wallSeconds(origin);
  const original = d.meal.plan.inputs;
  let meal = d.meal;
  const date = change ? $("serveDate").value : localDate();
  const time = change ? $("serveTime").value : d.config.deadline;
  if (!date || !time) throw Error("Choose a valid date and time.");
  function toSeconds(t) {
    const local = new Date(date + "T" + t + ":00");
    if (
      localDate(local) !== date ||
      local.getHours() * 3600 + local.getMinutes() * 60 !== seconds(t)
    )
      throw Error("That local time is unavailable. Choose another time.");
    return wallSeconds(origin, local.getTime());
  }
  const deadline = toSeconds(time);
  const opening = wallSeconds(origin, civilTime(original.kitchen.start));
  if (change && (deadline <= at || deadline > 172800))
    throw Error("Choose a future time within the two-day planning horizon.");
  if (
    change ||
    at < opening ||
    opening !== original.kitchen.start ||
    deadline !== original.kitchen.deadline
  ) {
    const courses = Object.fromEntries(
      Object.entries(original.courses).map(([k, v]) => [
        k,
        toSeconds(
          pad(Math.floor(v / 3600)) + ":" + pad(Math.floor(v / 60) % 60),
        ),
      ]),
    );
    meal = await api("plans", {
      ...original,
      courses,
      preferences: Object.fromEntries(
        Object.entries(original.preferences).map(([id, p]) => [
          id,
          {
            ...p,
            deadline:
              p.deadline == null
                ? null
                : toSeconds(
                    pad(Math.floor(p.deadline / 3600)) +
                      ":" +
                      pad(Math.floor(p.deadline / 60) % 60),
                  ),
          },
        ]),
      ),
      kitchen: { ...original.kitchen, start: Math.min(at, opening), deadline },
    });
    if (meal.status !== "VALID") throw Error(meal.warnings.join(" · "));
  }
  return { mode: "real", origin, zone, meal, recipes: d.plannedRecipes };
}
export function controls(run) {
  return `<div class="row modeTools"><small>${esc(run.zone)}</small>${btn("mute", sound.prefs.enabled ? "Mute" : "Unmute", "", "tiny")}${btn("audio", "Alerts", "", "tiny")}</div>`;
}
export function completion(run) {
  const m = summary(run),
    fmt = (x) => wallLabel(run.origin, x, run.zone);
  return `<div class="finish celebration"><div class=label>Meal summary</div><h2>${m.dishes} dishes · ${m.tasks} steps</h2>
 ${line("Planned duration", duration(m.planned))}${line("Elapsed", duration(m.elapsed))}${line("Planned service", fmt(m.deadline))}${line("Finished", fmt(m.finish))}${line("Buffer used", duration(m.consumed))}${line("Serving delay", duration(m.delay))}${line("Break time across cooks", duration(m.breakTime))}${line("Extensions", m.extensions + " · " + duration(m.extra))}${line("Recoveries accepted", m.recoveries)}
 ${Object.entries(m.cooks).map(([cook,x])=>`<h3>${cook}</h3><p>Cooking ${duration(x.cooking)} · Break ${duration(x.break)} · Cleanup ${duration(x.cleanup)} · Organisation ${duration(x.organise)} · Idle ${duration(x.idle)}</p>`).join("")}
  <div class="row controls">${btn("reviewSteps", "Review activities")}${btn("another", "Plan another meal")}</div></div>`;
}
