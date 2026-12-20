import { apiBase } from "../config.js";
export const $ = (id) => document.getElementById(id),
  main = $("main"),
  modal = $("modal");
export const esc = (x) =>
  String(x ?? "").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
export const btn = (act, title, key = "", cls = "") =>
  `<button type="button" class="${cls}" data-act="${act}" data-key="${esc(key)}">${esc(title)}</button>`;
export const select = (choices, value) =>
  choices
    .map((x) => {
      const [k, label] = Array.isArray(x) ? x : [x, x];
      return `<option value="${esc(k)}" ${k === value ? "selected" : ""}>${esc(label)}</option>`;
    })
    .join("");
export const pad = (x) => String(x).padStart(2, "0");
export function clock(s) {
  if (s == null) return "Waiting for an update";
  let h = Math.floor(s / 3600) % 24;
  return (
    (h % 12 || 12) +
    ":" +
    pad(Math.floor(s / 60) % 60) +
    (h >= 12 ? " PM" : " AM") +
    (s >= 86400 ? " next day" : "")
  );
}
export const duration = (s) =>
  s == null
    ? "—"
    : (s >= 60 ? Math.floor(s / 60) + " min " : "") +
      (s % 60 || !s ? (s % 60) + " sec" : "");
export const countdown = (s) => {
  s = Math.max(0, Math.floor(s));
  return pad(Math.floor(s / 60)) + ":" + pad(s % 60);
};
export const seconds = (t) => {
  let [h, m] = t.split(":").map(Number);
  return h * 3600 + m * 60;
};
export const units = (r) =>
  Object.values(r.allocations).flat().join(" · ") || "No shared equipment";
export const categories = [
  ["main", "Main"],
  ["side", "Side"],
  ["starter", "Starter"],
  ["dessert", "Dessert"],
  ["optional", "Optional"],
];
export const uid = () => crypto.randomUUID();
export function show(title, body) {
  modal.innerHTML = `<div class=spread><h2 id=dialogTitle>${esc(title)}</h2><div class=dialogActions><button type=button class=plain aria-label="Change theme" data-act=theme>◐</button>${btn("close", "Close", "", "plain")}</div></div><div id=issue role=alert hidden></div>${body}`;
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
}
export function message(text) {
  const el = modal.open ? $("issue") : $("notice");
  el.hidden = !text;
  el.textContent = text;
  if (text && modal.open) modal.scrollTop = 0;
}
export async function api(path, payload) {
  let response;
  try {
    response = await fetch(apiBase + "/" + path, {
      ...(payload
        ? {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          }
        : {}),
      signal: AbortSignal.timeout(18000),
    });
  } catch {
    throw Error(
      "Cannot reach the kitchen service. Check your connection and try again.",
    );
  }
  let result;
  try {
    result = await response.json();
  } catch {
    throw Error(
      "The kitchen service did not return a valid response. Please retry.",
    );
  }
  if (!response.ok || !result.success) {
    let detail = result.error?.details?.[0];
    let msg = detail
      ? detail.field.replace(
          /(steps|ingredients)\[(\d+)\]/,
          (_, name, i) => name + " " + (+i + 1),
        ) +
        " — " +
        detail.message
      : result.error?.message;
    throw Error(msg || "Please check your entries and try again.");
  }
  return result.data;
}
export function lookup(recipes) {
  const tasks = new Map();
  for (let r of recipes)
    for (let t of r.steps) tasks.set(r.id + "/" + t.id, { ...t, dish: r.name });
  return tasks;
}
export const line = (a, b) =>
  `<div class="spread line"><span>${esc(a)}</span><strong class=right>${esc(b)}</strong></div>`;
export const hero = (label, title, desc, action) =>
  `<div class="spread hero"><div><div class=label>${label}</div><h1>${title}</h1><p>${desc}</p></div>${action}</div>`;
