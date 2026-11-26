// Shared by every theme: the STYLE button.
//   maker theme: tap = open/close the MFD's STYLE page (per-ship manufacturer style); hold 1 s = next whole theme.
//   other themes: tap = next theme.
(() => {
  const b = document.getElementById("theme");
  if (!b) return;
  fetch("/api/themes").then(r => r.json()).then(t => { b.dataset.cur = t.current; b.title = t.themes.join(" / "); });
  const nextTheme = async () => { await fetch("/api/theme/next", {method: "POST"}); location.reload(); };
  const picker = () => window.MFD_SHOW && window.SC_MAKERS && window.SC_MAKERS.list;
  let t = null, held = false;
  b.addEventListener("pointerdown", ev => {
    ev.preventDefault();
    if (!picker()) { nextTheme(); return; }
    held = false;
    t = setTimeout(() => { held = true; nextTheme(); }, 1000);
  });
  const up = () => {
    if (t == null) return;
    clearTimeout(t); t = null;
    if (!held) window.MFD_SHOW("toggle-style");
  };
  b.addEventListener("pointerup", up);
  b.addEventListener("pointercancel", () => { clearTimeout(t); t = null; });
})();

// SWAP STICKS: types `pp_resortdevices joystick 1 2` into SC's console (fixes swapped left/right stick numbering live)
(() => {
  const b = document.getElementById("sticks");
  if (!b) return;
  b.addEventListener("pointerdown", async ev => {
    ev.preventDefault();
    const log = document.getElementById("log");
    const r = await fetch("/api/console/resort", {method: "POST"}).catch(() => null);
    if (log) log.textContent = r && r.ok ? "sticks swapped" : "swap failed";
  });
})();
