// A single atomic workspace prevents a menu, plan and session drifting apart.
let db,
  version = 0,
  queue = Promise.resolve(),
  failed = false;
function warn(text) {
  let el = document.getElementById("storage");
  el.hidden = false;
  el.textContent = text;
  failed = true;
}
export async function load() {
  try {
    db = await new Promise((ok, no) => {
      let r = indexedDB.open("Virundhombal", 1);
      r.onupgradeneeded = () => r.result.createObjectStore("workspace");
      r.onsuccess = () => ok(r.result);
      r.onerror = r.onblocked = no;
    });
    const saved = await new Promise((ok, no) => {
      let r = db
        .transaction("workspace")
        .objectStore("workspace")
        .get("current");
      r.onsuccess = () => ok(r.result);
      r.onerror = no;
    });
    version = saved?.version || 0;
    return saved?.data;
  } catch {
    warn(
      "Browser storage unavailable. Changes are only in this tab. Keep it open.",
    );
  }
}
export function save(data) {
  if (failed) return;
  const copy = structuredClone(data);
  queue = queue
    .then(
      () =>
        new Promise((ok, no) => {
          if (failed) return ok();
          const tx = db.transaction("workspace", "readwrite"),
            store = tx.objectStore("workspace"),
            r = store.get("current");
          r.onsuccess = () => {
            if ((r.result?.version || 0) !== version) {
              warn(
                "Another tab changed this cookbook. This tab cannot save. Reload before continuing.",
              );
              tx.abort();
              return;
            }
            store.put({ version: version + 1, data: copy }, "current");
          };
          tx.oncomplete = () => {
            version++;
            ok();
          };
          tx.onerror = tx.onabort = no;
        }),
    )
    .catch(() => {
      if (!failed)
        warn(
          "Changes could not be saved. Keep this tab open and check browser storage.",
        );
    });
  return queue;
}
