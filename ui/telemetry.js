/* Live ship state from the game's telemetry stream (sc_panel.py /api/telemetry), shared by all themes.
   Buttons and diagram callouts whose function the game reports get:
     sel      = on (gear down, lights on, power on, decoupled, gimbals locked…), drawn by the theme
     tm-move  = deploying / retracting (blinks)
     tm-warn  = needs attention (a door open)
     tm-na    = this ship doesn't have it (dimmed)
   Nothing is changed while the game isn't streaming or you're not in a ship, so the panel looks
   as it did before telemetry. Uses the theme's log(). */
(() => {
  const CLS = {on: "sel", move: "tm-move", warn: "tm-warn", na: "tm-na"}, ALL = Object.values(CLS);
  const css = document.createElement("style");
  css.textContent = `:is([data-a],[data-tm]).tm-na{opacity:.38}
    :is([data-a],[data-tm]).tm-move{animation:tm-blink .7s steps(2,start) infinite}
    @keyframes tm-blink{50%{opacity:.35}}`;
  document.head.appendChild(css);

  let wasLive = false, wasShip = "", applied = new Set();
  const nodes = id => document.querySelectorAll(`[data-a="${id}"],[data-tm="${id}"]`);   // data-tm: MFD bezel buttons + labels
  const clear = () => { for (const id of applied) nodes(id).forEach(n => n.classList.remove(...ALL)); applied.clear(); };
  const pretty = s => s.replace(/_/g, " ");

  async function poll() {
    let t;
    try { t = await (await fetch("/api/telemetry", {cache: "no-store"})).json(); } catch { t = {live: false}; }
    handle(t);
  }
  function handle(t) {
    const live = !!t.live, ship = live ? t.ship || "" : "", key = ship || (live ? "~" + (t.seated_in || "") : "");
    if (live !== wasLive || key !== wasShip) {
      if (typeof log === "function")
        log(!live ? "TLM LOST ▸ game not streaming" : ship ? `TLM LINK ▸ ${pretty(ship)}`
            : t.seated_in ? `TLM LINK ▸ ${pretty(t.seated_in)} (sends no ship state)` : "TLM LINK ▸ not in a ship");
      wasLive = live; wasShip = key;
    }
    // the whole snapshot, for the annunciators, power switches and MFD pages (cockpit.js, mfd.js)
    window.TLM = t;
    document.dispatchEvent(new CustomEvent("tlm", {detail: t}));
    if (!live || !ship) { clear(); return; }
    const states = t.states || {};
    for (const id of [...applied]) if (!(id in states)) { nodes(id).forEach(n => n.classList.remove(...ALL)); applied.delete(id); }
    for (const [id, st] of Object.entries(states)) {
      const want = CLS[st];
      nodes(id).forEach(n => {
        // group buttons (operator modes) keep the theme's own "sel"; telemetry doesn't report those
        if (n.dataset.group) return;
        for (const c of ALL) n.classList.toggle(c, c === want);
      });
      applied.add(id);
    }
  }
  setInterval(poll, 500);
  // window.TLM_BOOT: a snapshot embedded in the page (only the screenshot/test server sets it), shown at once
  if (window.TLM_BOOT) handle(window.TLM_BOOT); else poll();
})();
