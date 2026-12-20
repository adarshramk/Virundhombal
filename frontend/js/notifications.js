const defaults = {
  enabled: true,
  volume: 32,
  minute: true,
  reminders: true,
  vibrate: false,
};
const storageKey = "virundhombal-alerts";
export function preferences(store) {
  try {
    const stored = JSON.parse(store.getItem(storageKey));
    const value = { ...defaults };
    for (const key of Object.keys(value)) {
      if (key === "volume" && Number.isFinite(stored?.volume))
        value.volume = Math.min(100, Math.max(0, stored.volume));
      else if (key !== "volume" && typeof stored?.[key] === "boolean")
        value[key] = stored[key];
    }
    return value;
  } catch {
    return { ...defaults };
  }
}
export function persist(store, settings) {
  store.setItem(storageKey, JSON.stringify(settings));
}
export function audible(settings) {
  return settings.enabled && settings.volume > 0;
}
// Each notification belongs to a particular task finish. Extensions replace the key.
export function signals(records, view, time, wall, prefs, catchUp = false) {
  if (view.state !== "RUNNING") return [];
  const groups = new Map();
  const ready =
    view.ready?.filter(
      (k) =>
        view.accepted[k].start <= time &&
        !view.recovery_required &&
        !records["ready:" + k],
    ) ?? [];
  if (ready.length) {
    for (const key of ready) records["ready:" + key] = true;
    groups.set("available", ready);
  }
  for (const [cook, end] of Object.entries(view.resources?.breaks ?? {})) {
    if (time < end || records["break:" + cook] === end) continue;
    records["break:" + cook] = end;
    if (!groups.has("breakEnd")) groups.set("breakEnd", []);
    groups.get("breakEnd").push(cook);
  }
  for (const [key, task] of Object.entries(view.active)) {
    let state = records[key];
    if (state?.finish !== task.finish || state.start !== task.start)
      state = records[key] = { finish: task.finish, start: task.start };
    const remaining = task.finish - time;
    let kind;
    if (remaining <= 0) {
      if (!state.expired) {
        state.expired = true;
        state.last = wall;
        kind = "expiry";
      } else if (prefs.reminders && wall - state.last >= 60000) {
        state.last = wall;
        kind = "reminder";
      }
    } else if (remaining <= 60 && !state.minute) {
      state.minute = true;
      if (prefs.minute && task.finish - task.start > 60) kind = "minute";
    }
    if (kind) {
      if (!groups.has(kind)) groups.set(kind, []);
      groups.get(kind).push(key);
    }
  }
  if (catchUp && groups.size) return [["catchup", [...groups.values()].flat()]];
  return [...groups];
}
const melody = {
  breakEnd: [349, 440, 523],
  start: [330, 440, 554],
  available: [392, 494],
  minute: [440, 392],
  expiry: [523, 659, 784],
  reminder: [494, 440, 494],
  disruption: [440, 349, 294],
  accepted: [392, 523],
  complete: [392, 494, 587, 784],
  catchup: [330, 494],
};
const labels = {
  breakEnd: "Break ended",
  start: "Kitchen started",
  available: "New activity",
  minute: "One minute left",
  expiry: "Time to confirm",
  reminder: "Still waiting for confirmation",
  disruption: "Schedule changed",
  accepted: "Recovery accepted",
  complete: "All dishes complete",
  catchup: "Timers updated while away",
};
export function notificationService() {
  let prefs;
  try {
    prefs = preferences(localStorage);
  } catch {
    prefs = { ...defaults };
  }
  let ctx,
    bus,
    next = 0,
    hide,
    blocked = false,
    interacted = false;
  function unlock(test = false) {
    interacted = true;
    if (!prefs.enabled || !prefs.volume) {
      if (test) visual("Enable sound and raise the volume to test.");
      return;
    }
    try {
      if (blocked && !test && !ctx) return;
      if (!ctx) {
        ctx = new AudioContext();
        bus = ctx.createGain();
        bus.connect(ctx.destination);
      }
      if (ctx.state !== "running")
        ctx
          .resume()
          .then(() => {
            blocked = ctx.state !== "running";
            if (test) play("available", [], true);
          })
          .catch(fallback);
      else if (test) play("available", [], true);
    } catch {
      fallback();
    }
  }
  function fallback() {
    blocked = true;
    visual("Sound unavailable. Visual alerts remain on.");
  }
  function visual(text) {
    const el =
      document.getElementById("liveAlert") ||
      document.getElementById("alertText");
    el.textContent = text;
    el.hidden = false;
    clearTimeout(hide);
    hide = setTimeout(() => (el.hidden = true), 4200);
    const status = document.getElementById("soundStatus");
    if (status) status.textContent = text;
  }
  function silence() {
    if (ctx && bus) {
      bus.gain.cancelScheduledValues(ctx.currentTime);
      bus.gain.setTargetAtTime(0, ctx.currentTime, 0.01);
      next = ctx.currentTime;
    }
  }
  function play(kind, names = [], test = false) {
    if (document.hidden) return;
    visual(
      (test ? "Test sound" : labels[kind]) +
        (names.length ? " · " + names.join(", ") : ""),
    );
    if (!interacted || !audible(prefs)) return;
    try {
      if (prefs.vibrate && navigator.vibrate && kind === "expiry")
        navigator.vibrate(120);
      if (!ctx || ctx.state !== "running") {
        if (blocked) fallback();
        return;
      }
      const t = ctx.currentTime;
      if (next > t + 0.8) return;
      const start = Math.max(next, t + 0.015);
      bus.gain.setTargetAtTime((prefs.volume / 100) * 0.17, t, 0.01);
      melody[kind].forEach((hz, i) => {
        const onset = start + i * 0.155;
        const osc = ctx.createOscillator(),
          env = ctx.createGain();
        osc.type = "sine";
        osc.frequency.value = hz;
        env.gain.setValueAtTime(0, onset);
        env.gain.linearRampToValueAtTime(0.8, onset + 0.025);
        env.gain.exponentialRampToValueAtTime(0.001, onset + 0.29);
        osc.connect(env);
        env.connect(bus);
        osc.start(onset);
        osc.stop(onset + 0.31);
        osc.onended = () => {
          osc.disconnect();
          env.disconnect();
        };
      });
      next = start + melody[kind].length * 0.155 + 0.17;
      window.dispatchEvent(
        new CustomEvent("kitchen-tone", {
          detail: { kind, count: names.length },
        }),
      );
    } catch {
      fallback();
    }
  }
  function change(key, value) {
    prefs[key] = value;
    if (!prefs.enabled || !prefs.volume) silence();
    if (key === "volume" && bus && prefs.enabled)
      bus.gain.setTargetAtTime((value / 100) * 0.17, ctx.currentTime, 0.02);
    try {
      persist(localStorage, prefs);
    } catch {
      visual("Sound preferences could not be saved.");
    }
  }
  function settings() {
    let toggle = (key, label) =>
      `<label><input type=checkbox data-pref="${key}" ${prefs[key] ? "checked" : ""}> ${label}</label>`;
    return `<div class=preferences>${toggle("enabled", "Enable sound")}<label>Volume <output id=level>${prefs.volume}%</output><input type=range min=0 max=100 data-pref=volume value="${prefs.volume}"></label>
 <button data-act=testTone>Test sound</button>${toggle("minute", "One-minute warning")}${toggle("reminders", "Confirmation reminder every minute")}${navigator.vibrate ? toggle("vibrate", "Vibrate when a timer expires") : ""}<p id=soundStatus role=status>Visual reminders stay on. Keep this tab open for alerts.</p></div>`;
  }
  return { prefs, play, unlock, change, settings, silence, visual };
}
export const sound = notificationService();
