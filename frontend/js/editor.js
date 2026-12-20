import { $, modal, show, esc, select, uid, categories, api } from "./common.js";
import { dishes } from "./art.js";
const v = { schema_version: 1 };
const input = (name, value, extra = "") =>
  `<input name="${name}" value="${esc(value)}" ${extra}>`;
const number = (name, n, max = 8, min = 1) =>
  input(name, n, `type=number min=${min} max=${max} required`);
const button = (act, text) =>
  `<button type=button class=tiny data-edit="${act}">${text}</button>`;
function ingredient(i = {}) {
  return `<div class="row ingredient">${input("ingredient", i.name, 'placeholder="Ingredient" aria-label="Ingredient name" required class=fill maxlength=120')}${input("quantity", i.quantity, 'type=number min=0.001 step=any placeholder="Qty" aria-label="Quantity" required')}${input("unit", i.unit, 'placeholder="Unit" aria-label="Unit" required maxlength=30')}${button("remove", "Remove")}<input type=hidden name=notes value="${esc(i.notes)}"></div>`;
}
function equipment(k = "Burner", n = 1) {
  return `<div class="row requirement"><input list=tools aria-label="Equipment" name=tool required maxlength=48 value="${esc(k)}" class=fill><label>Units ${number("units", n)}</label>${button("remove", "Remove")}</div>`;
}
function step(t = {}) {
  return `<section class=step data-id="${esc(t.id || uid())}"><div class=spread><strong class=index></strong><div class=row>${button("up", "↑ Move")}${button("down", "↓ Move")}${button("drop", "Remove step")}</div></div>
 <div class=row><label class=fill>Step name${input("title", t.name, "required maxlength=160")}</label><label>Minutes${input("minutes", t.duration ? t.duration / 60 : 5, "type=number min=0.016 max=720 step=any required")}</label></div>
 <label>Instructions (optional)<textarea name=instruction rows=2 maxlength=1500>${esc(t.description)}</textarea></label>
 <label>Does this step need your attention?<select name=attention>${select(
   [
     ["active", "Yes, hands on"],
     ["passive", "No, I can do something else"],
   ],
   t.attention,
 )}</select></label>
 <label class=cooks ${t.attention === "passive" ? "hidden" : ""}>Cooks ${number("cooks", t.cooks || 1)}</label>
 <div class=equipment>${Object.entries(t.equipment || {})
   .map(([k, n]) => equipment(k, n))
   .join("")}</div>${button("tool", "＋ Equipment")}
 <details><summary>Timing & prerequisites</summary><label><input type=checkbox name=interruptible ${t.interruptible ? "checked" : ""}> Can be interrupted</label><p>What needs to be finished first?</p><div class=parents></div></details></section>`;
}
export function edit(entry, copy, commit) {
  const original = entry?.recipe,
    personal = entry?.personal && !copy,
    id = personal ? original.id : uid();
  const r = original || {
    name: "",
    steps: [],
    course: "main",
    ingredients: [],
  };
  const links = new Map(r.steps.map((t) => [t.id, new Set(t.dependencies)]));
  const sequential = r.steps.every(
    (t, i) => t.dependencies.join() === (i ? r.steps[i - 1].id : ""),
  );
  show(
    personal
      ? "Edit recipe"
      : original
        ? "Save a personal copy"
        : "New family recipe",
    `
 <form id=editor><label>Recipe name${input("name", r.name + (copy ? " (copy)" : ""), "required maxlength=120")}</label>
 <label>Short description${input("description", entry?.description, "maxlength=400")}</label>
 <div class=row><label>Category<select name=course>${select(categories, r.course)}</select></label><label class=fill>Base servings${number("servings", r.base_servings || 4, 1000)}</label></div>
 <label>Illustration<select name=art>${select(
   dishes.map((x) => [x, x.replaceAll("-", " ")]),
   entry?.illustration,
 )}</select></label>
 <h3>Ingredients</h3><div id=ingredients>${r.ingredients.map(ingredient).join("")}</div>${button("ingredient", "＋ Ingredient")}
 <h3>Cooking steps</h3><p>Use a hands-free step for resting or soaking.</p>
 <label><input type=checkbox id=linear ${sequential ? "checked" : ""}> Follow steps in order</label>
 <datalist id=tools><option>Burner</option><option>PressureCooker</option><option>Oven</option><option>Mixer</option></datalist>
 <div id=steps>${r.steps.length ? r.steps.map(step).join("") : step()}</div>${button("step", "＋ Step")}
 <details><summary>Serving preferences</summary><label>Preferred maximum wait in minutes (blank to disable)${input("window", r.freshness_window == null ? "" : r.freshness_window / 60, "type=number min=0 max=2880 step=any")}</label><label>Course priority (higher goes first)${number("priority", r.priority ?? 1, 100, 0)}</label></details>
 <button class=gold>${personal ? "Save changes" : "Save recipe"}</button></form>`,
  );
  const form = $("editor"),
    list = $("steps"),
    steps = () => [...list.children],
    linear = $("linear");
  const value = (el, name) =>
    el.querySelector('[name="' + name + '"]').value.trim();
  function sync() {
    const all = steps();
    all.forEach((el, i) => {
      const key = el.dataset.id;
      el.querySelector(".index").textContent = "Step " + (i + 1);
      if (linear.checked || !links.has(key))
        links.set(key, new Set(i ? [all[i - 1].dataset.id] : []));
      el.querySelector(".parents").innerHTML = linear.checked
        ? "Uncheck “Follow steps in order” to choose."
        : all
            .filter((x) => x !== el)
            .map(
              (x) =>
                `<label><input type=checkbox data-parent="${esc(x.dataset.id)}" ${links.get(key).has(x.dataset.id) ? "checked" : ""}>${esc(value(x, "title") || x.querySelector(".index").textContent)}</label>`,
            )
            .join("") || "No other steps";
    });
  }
  sync();
  form.onchange = (e) => {
    const el = e.target,
      s = el.closest(".step");
    if (el.name === "attention")
      s.querySelector(".cooks").hidden = el.value === "passive";
    if (el.hasAttribute("data-parent"))
      links.get(s.dataset.id)[el.checked ? "add" : "delete"](el.dataset.parent);
    if (el === linear || el.name === "title") sync();
  };
  form.onclick = (e) => {
    let a = e.target.dataset.edit,
      s = e.target.closest(".step");
    if (!a) return;
    if (a === "ingredient")
      $("ingredients").insertAdjacentHTML("beforeend", ingredient());
    if (a === "remove") e.target.parentElement.remove();
    if (a === "tool")
      s.querySelector(".equipment").insertAdjacentHTML(
        "beforeend",
        equipment(),
      );
    if (a === "step" && steps().length < 80)
      list.insertAdjacentHTML("beforeend", step());
    if (a === "up" && s.previousElementSibling)
      s.previousElementSibling.before(s);
    if (a === "down" && s.nextElementSibling) s.nextElementSibling.after(s);
    if (a === "drop") {
      if (steps().length === 1) return alert("Keep at least one step.");
      let affected = steps()
        .filter((x) => links.get(x.dataset.id).has(s.dataset.id))
        .map((x) => value(x, "title") || x.querySelector(".index").textContent);
      if (
        affected.length &&
        !confirm(
          "Remove this step? Review the prerequisites for " +
            affected.join(", "),
        )
      )
        return;
      for (let set of links.values()) set.delete(s.dataset.id);
      s.remove();
    }
    sync();
  };
  form.onsubmit = async (e) => {
    e.preventDefault();
    if (form.dataset.saving) return;
    form.dataset.saving = "yes";
    const submit = form.querySelector(".gold");
    submit.disabled = true;
    try {
      const ingredients = [...form.querySelectorAll(".ingredient")].map(
        (x) => ({
          ...v,
          name: value(x, "ingredient"),
          quantity: +value(x, "quantity"),
          unit: value(x, "unit"),
          notes: value(x, "notes"),
        }),
      );
      const rows = steps().map((x) => {
        const attention = value(x, "attention"),
          equipment = Object.create(null);
        for (let line of x.querySelectorAll(".requirement")) {
          const k = value(line, "tool");
          if (!k || Object.hasOwn(equipment, k) || k === "Cook")
            throw Error(
              "Choose each equipment type once. Use Cooks for human attention.",
            );
          equipment[k] = +value(line, "units");
        }
        return {
          ...v,
          id: x.dataset.id,
          recipe_id: id,
          name: value(x, "title"),
          description: value(x, "instruction"),
          duration: Math.round(value(x, "minutes") * 60),
          equipment,
          dependencies: [...links.get(x.dataset.id)],
          attention,
          cooks: attention === "active" ? +value(x, "cooks") : 0,
          interruptible: x.querySelector("[name=interruptible]").checked,
        };
      });
      const recipe = {
        ...v,
        id,
        name: value(form, "name"),
        course: value(form, "course"),
        ingredients,
        base_servings: +value(form, "servings"),
        steps: rows,
        freshness_window:
          value(form, "window") === ""
            ? null
            : Math.round(value(form, "window") * 60),
        priority: +value(form, "priority"),
      };
      if (ingredients.length > 100) throw Error("Use up to 100 ingredients.");
      if (ingredients.some((i) => !i.name || !i.unit))
        throw Error("Enter each ingredient name and unit.");
      await api("recipes/validate", {
        recipe: {
          ...recipe,
          ingredients: [],
          steps: rows.map((t) => ({ ...t, description: "" })),
        },
      });
      if (modal.open && form.isConnected) {
        await commit(
          {
            personal: true,
            recipe,
            description: value(form, "description"),
            illustration: value(form, "art"),
            tamil: entry?.tamil || "",
          },
          !personal && !copy ? original?.id : null,
        );
        if(form.isConnected) modal.close();
      }
    } catch (error) {
      $("issue").hidden = false;
      $("issue").textContent = error.message.replace(
        "Circular dependencies",
        "Two or more steps wait for each other. Review what must finish first.",
      );
      modal.scrollTop = 0;
    } finally {
      delete form.dataset.saving;
      submit.disabled = false;
    }
  };
}
