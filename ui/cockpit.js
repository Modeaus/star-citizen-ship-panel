// Shared by every theme: the side-column hardware that shows live ship state (game telemetry).
//   [data-cp="power"]  a toggle switch for each power system the panel can switch (plant, engines, shield
//                      generators, weapons; lever up = on), and a green status light for the rest, which
//                      have no key in the game (emitters, coolers, life support, gravity, sensors).
//   [data-cp="fuel"]   hydrogen fuel gauge; QT fuel reads "NOT SENT" (4.10 never sends it).
//   [data-cp="annun"]  annunciator panel: the game's 10 caution lights as the cockpit shows them (dark when
//                      normal, amber minor / red major, flashing when the game flashes, tap to stop), advisories for the
//                      toggles (gear, decoupled…), countermeasures last.
// The theme's own bind() wires the [data-a] switches (they exist before its actions load).
(() => {
  const css = document.createElement("style");
  css.textContent = `
    section.col>.box:first-child{flex:1 1 auto;display:flex;flex-direction:column}
    .cp-pwr{flex:1 1 auto;display:flex;flex-direction:column;margin-top:9px}
    .cp-sw{flex:1 1 auto;display:grid;grid-template-columns:repeat(2,1fr);grid-auto-rows:1fr;gap:7px 6px}
    .cp-sub{margin:10px 0 5px;font:700 8.5px/1 "B612","DejaVu Sans",sans-serif;letter-spacing:.2em;opacity:.7}
    .cp-pl{display:grid;grid-template-columns:repeat(3,1fr);gap:4px}
    .cp-pl .ann{height:38px;font-size:10.5px}
    .tsw{position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;padding:4px 0 5px;cursor:pointer;
      border-radius:3px;background:#0a0b0c66;box-shadow:inset 0 0 0 1px #ffffff10}
    .tsw .pos{font:700 9px/1 "B612","DejaVu Sans",sans-serif;letter-spacing:.12em;color:#9a9ea3}
    .tsw .nut{position:relative;width:44px;height:44px;margin:3px 0;border-radius:50%;
      background:radial-gradient(circle,#2b2e31 0 8px,#7d8186 8.5px 10px,#3c4044 10.5px 16px,#16181a 16.5px 19px,#5a5e62 19.5px 22px);
      box-shadow:0 1px 2px #000}
    .tsw .lever{position:absolute;left:50%;bottom:50%;width:11px;height:30px;margin-left:-5.5px;border-radius:6px 6px 3px 3px;
      background:linear-gradient(90deg,#8e9297,#f1f2f3 45%,#9a9ea3);box-shadow:0 2px 3px #000c;transform-origin:50% 100%;
      transform:rotate(180deg)}
    .tsw.up .lever{transform:rotate(0deg)}
    .tsw .nm{font:700 11px/1.1 "B612","DejaVu Sans",sans-serif;letter-spacing:.06em;text-align:center;margin-top:2px}
    .tsw .lamp{width:7px;height:7px;border-radius:50%;background:#1a1d1f;box-shadow:inset 0 1px 1px #000}
    .tsw.up .lamp{background:#5dff7a;box-shadow:0 0 6px #5dff7a}
    .tsw.nokey{cursor:default}
    .tsw.nokey::after{content:"NO KEY";position:absolute;top:3px;right:3px;font:700 6.5px/1 sans-serif;letter-spacing:.05em;color:#8b8f94;opacity:.8}
    .tsw.na{opacity:.4}
    .tsw.flash{box-shadow:inset 0 0 0 2px var(--mfdc,#79d4ff)}
    .tsw .k{display:none}
    .cp-fuel{display:flex;flex-direction:column;gap:7px}
    .fg{display:grid;grid-template-columns:30px 1fr 64px;align-items:center;gap:6px;font:700 11px/1 "B612 Mono","DejaVu Sans Mono",monospace}
    .fg .bar{height:14px;border-radius:2px;background:#050607;box-shadow:inset 0 0 0 1px #000,0 0 0 1px #ffffff1a;overflow:hidden}
    .fg .bar i{display:block;height:100%;width:0;background:#4fd46a;box-shadow:0 0 6px #4fd46a88}
    .fg.lo .bar i{background:#ffb21e} .fg.crit .bar i{background:#ff3b2f}
    .fg .pct{text-align:right;white-space:nowrap}
    .fg.stale .pct{font-size:8.5px;letter-spacing:.04em}
    .fg.na{opacity:.4}
    .fg.stale .bar i{opacity:.45} .fg.stale .pct{opacity:.6}
    .cp-an{display:grid;grid-template-columns:repeat(3,1fr);gap:4px}
    .cp-an h3{grid-column:1/-1;margin:4px 0 0;font:700 8.5px/1 "B612","DejaVu Sans",sans-serif;letter-spacing:.22em;opacity:.7}
    .cp-an h3:first-child{margin-top:0}
    .ann{height:34px;display:flex;flex-direction:column;align-items:center;justify-content:center;border-radius:2px;
      font:700 11px/1.05 "B612","DejaVu Sans",sans-serif;letter-spacing:.06em;text-align:center;color:#3b4146;
      background:linear-gradient(180deg,#0d0f10,#060707);box-shadow:inset 0 0 0 1px #000,inset 0 2px 4px #000,0 0 0 2px #2c3033}
    .ann small{font-size:9px;letter-spacing:.04em;opacity:.85}
    .ann.wide{grid-column:span 1}
    .ann.g{color:#c9ffd3;background:linear-gradient(180deg,#145a23,#0b3a16);text-shadow:0 0 5px #5dff7a;box-shadow:inset 0 0 0 1px #000,0 0 10px #5dff7a44,0 0 0 2px #2c3033}
    .ann.c{color:#d9f3ff;background:linear-gradient(180deg,#14465a,#0b2c3a);text-shadow:0 0 5px #79d4ff;box-shadow:inset 0 0 0 1px #000,0 0 10px #79d4ff44,0 0 0 2px #2c3033}
    .ann.a{color:#fff1cf;background:linear-gradient(180deg,#6b4a06,#432e03);text-shadow:0 0 5px #ffb21e;box-shadow:inset 0 0 0 1px #000,0 0 10px #ffb21e55,0 0 0 2px #2c3033}
    .ann.r{color:#ffe0dc;background:linear-gradient(180deg,#7a140d,#4a0905);text-shadow:0 0 5px #ff3b2f;box-shadow:inset 0 0 0 1px #000,0 0 12px #ff3b2f66,0 0 0 2px #2c3033}
    .ann.blink{animation:ann-blink .5s steps(2,start) infinite}
    .cp-an .ann.issue{cursor:pointer}
    @keyframes ann-blink{50%{filter:brightness(.25)}}
    .ann.na{opacity:.35}`;
  document.head.appendChild(css);

  const V = "vehicle.state.", P = V + "power.", AN = V + "annunciators.", FS = V + "flight.settings.", I = V + "flight.instruments.";
  const mk = (tag, cls, html) => { const n = document.createElement(tag); if (cls) n.className = cls; if (html != null) n.innerHTML = html; return n; };

  // ---------- power switches ----------
  const POWER = [
    ["powerplants", "PWR PLANT", "power_all"], ["engines", "ENGINES", "pwr_engines"], ["shield_generators", "SHLD GEN", "pwr_shields"],
    ["weapons", "WEAPONS", "pwr_weapons"], ["shield_emitters", "SHLD EMIT"], ["coolers", "COOLERS"],
    ["life_support", "LIFE SUP"], ["gravity_generators", "GRAV GEN"], ["sensors", "SENSORS"]];
  // systems the panel can switch get a toggle switch; the rest (no key in the game) are status lights
  const sw = {}, pl = {};
  document.querySelectorAll('[data-cp="power"]').forEach(host => {
    host.classList.add("cp-pwr");
    const sws = mk("div", "cp-sw"), lts = mk("div", "cp-pl");
    host.append(sws, mk("div", "cp-sub", "STATUS · NO KEY IN GAME"), lts);
    for (const [f, nm, a] of POWER) {
      if (a) {
        const d = mk("div", "tsw",
          '<span class="pos">ON</span><span class="nut"><b class="lever"></b></span><span class="pos">OFF</span><span class="lamp"></span>');
        d.append(mk("span", "nm", nm)); d.dataset.a = a;
        sws.appendChild(d); (sw[f] ||= []).push(d);
      } else {
        const d = mk("div", "ann", nm); d.title = "The game has no key for this; shown from telemetry";
        lts.appendChild(d); (pl[f] ||= []).push(d);
      }
    }
  });

  // ---------- fuel ----------
  const FUEL = [["hydrogen_fuel", "H₂"], ["quantum_fuel", "QT"]];
  // quantum_fuel is in the schema but 4.10 never sends it (checked in a Liberator, SCM, NAV and mid-jump,
  // 2026-11-25). The gauge shows a reading if the game ever starts sending one, otherwise "NOT SENT".
  const fg = {};
  document.querySelectorAll('[data-cp="fuel"]').forEach(host => {
    host.classList.add("cp-fuel");
    for (const [f, nm] of FUEL) {
      const d = mk("div", "fg na", `<span>${nm}</span><span class="bar"><i></i></span><span class="pct">--</span>`);
      host.appendChild(d); (fg[f] ||= []).push(d);
    }
  });

  // ---------- annunciators ----------
  // game lights: OFF = dark, NOMINAL = green, MINOR = amber, MAJOR = red, *_FLASHING blinks
  const GAME = [["misl", "MISL"], ["hit", "HIT"], ["prox", "PROX"], ["pwr", "PWR"], ["thr", "THR"], ["shld", "SHLD"],
                ["wpn", "WPN"], ["cool", "COOL"], ["radr", "RADR"], ["qdrv", "QDRV"], ["#fuel", "FUEL", "LOW H₂"], ["#boost", "BOOST", "CRIT"]];
  // advisories from the toggles (item = panel action state from telemetry.py, or a frame test)
  const ADV = [["#scm", "SCM"], ["#nav", "NAV"], ["#landed", "LANDED"], ["gear", "GEAR", "DOWN"], ["vtol", "VTOL"],
               ["decouple", "DECPL"], ["cruise", "CRUISE"], ["esp", "ESP"], ["gsafe_on", "G-SAFE"], ["speedlim", "SPD LIM"],
               ["#boosting", "BOOST", "ON"], ["gimbal", "GMBL", "LOCK"], ["doors", "DOORS", "OPEN"], ["doorlocks", "DOORS", "LOCKED"], ["lights", "HDLT"]];
  // Caution lights mirror the ship's own cockpit panel: dark when OFF/NOMINAL, amber MINOR, red MAJOR, and they
  // flash only when the game flashes them (e.g. missile lock). Steady MINOR/MAJOR isn't a fault: healthy, fully
  // powered ships show it (Liberator THR in SCM/NAV, Vulture SHLD + RADR; 2026-11-25, cockpit agrees).
  const lamps = [];
  const acked = {};   // caution lamp id -> issue state the pilot has tapped to stop the flashing
  document.querySelectorAll('[data-cp="annun"]').forEach(host => {
    host.classList.add("cp-an");
    const add = (list, kind) => list.forEach(([id, nm, sub]) => {
      const d = mk("div", "ann", nm + (sub ? `<small>${sub}</small>` : ""));
      host.appendChild(d); lamps.push({d, id, kind});
    });
    host.append(mk("h3", "", "CAUTION · WARNING")); add(GAME, "game");
    lamps.filter(l => l.kind === "game").forEach(l => l.d.addEventListener("pointerdown", ev => {
      ev.preventDefault(); if (l.issue) { acked[l.id] = l.issue; l.d.classList.remove("blink"); }
    }));
    host.append(mk("h3", "", "ADVISORY")); add(ADV, "adv");
    host.append(mk("h3", "", "COUNTERMEASURES"));
    for (const t of ["DECOY", "NOISE"]) { const d = mk("div", "ann wide", `${t}<small>--</small>`); host.appendChild(d); lamps.push({d, id: t, kind: "cm"}); }
    const d = mk("div", "ann", "CM<small>LOW</small>"); host.appendChild(d); lamps.push({d, id: "cmlow", kind: "cmlow"});
  });

  const setLamp = (d, col, blink, na) => {
    d.classList.remove("g", "c", "a", "r", "blink", "na");
    if (col) d.classList.add(col);
    if (blink) d.classList.add("blink");
    if (na) d.classList.add("na");
  };

  function update(t) {
    const live = t && t.live && t.ship, v = (live && t.values) || {}, st = (live && t.states) || {};
    const has = !!live;
    // power
    for (const [f, nodes] of Object.entries(sw)) nodes.forEach(n => { n.classList.toggle("up", !!v[P + f]); n.classList.toggle("na", !has); });
    for (const [f, nodes] of Object.entries(pl)) nodes.forEach(n => setLamp(n, has && v[P + f] ? "g" : null, false, !has));
    // fuel
    for (const [f, nodes] of Object.entries(fg)) nodes.forEach(n => {
      let x = v[I + f], stale = false;
      if (f === "quantum_fuel" && has && x == null) stale = true;   // not sent by the game
      else if (x == null && has) x = 0;   // proto3: a missing number is 0
      const pct = x == null ? null : Math.max(0, Math.min(100, x * 100));
      n.classList.toggle("na", !has);
      n.classList.toggle("stale", stale);
      if (stale) { n.querySelector("i").style.width = "0%"; n.querySelector(".pct").textContent = "NOT SENT"; n.title = "The game (4.10) doesn't send quantum fuel"; return; }
      n.classList.toggle("lo", pct != null && pct < 25 && pct >= 10);
      n.classList.toggle("crit", pct != null && pct < 10);
      n.querySelector("i").style.width = (has ? pct || 0 : 0) + "%";
      n.querySelector(".pct").textContent = has ? `${Math.round(pct || 0)}%` : "--";
      n.title = "";
    });
    // annunciators
    const q = String(v[AN + "qdrv"] || "");
    const cms = v["weapons.countermeasures"] || [];
    for (const {d, id, kind} of lamps) {
      if (!has) { setLamp(d, null, false, true); if (kind === "cm") d.querySelector("small").textContent = "--"; continue; }
      if (kind === "game") {
        // dark when all is well (OFF / NOMINAL: the power panel already shows what's running). An issue lights
        // amber (minor) or red (major) and flashes until you tap the lamp; a new or worse issue flashes again.
        let col = null, issue = "";   // issue = flashing until tapped
        if (id === "#fuel") { const h = v[I + "hydrogen_fuel"] ?? 0; col = h < 0.1 ? "r" : h < 0.25 ? "a" : null; issue = h < 0.1 ? "r" : ""; }
        else if (id === "#boost") { col = v[I + "boost.critical"] ? "a" : null; }
        else {
          const s = String(v[AN + id] || "").replace("ANNUNCIATOR_STATE_", "");
          col = s.startsWith("MINOR") ? "a" : s.startsWith("MAJOR") ? "r" : null; issue = s.endsWith("FLASHING") ? s : "";
        }
        const lamp = lamps.find(l => l.d === d); lamp.issue = issue;
        if (!issue) delete acked[id];
        d.classList.toggle("issue", !!issue);
        setLamp(d, col, !!issue && acked[id] !== issue);
      } else if (kind === "adv") {
        if (id === "#scm" || id === "#nav") { const m = t.master; setLamp(d, m === id.slice(1) ? "g" : null, false, !m); continue; }
        if (id === "#landed") { setLamp(d, v[V + "flight.state.is_landed"] ? "g" : null); continue; }
        if (id === "#boosting") { setLamp(d, v[I + "boost.engaged"] ? "c" : null); continue; }
        const s = st[id];
        setLamp(d, s === "on" ? (id === "decouple" ? "a" : "g") : s === "warn" ? "a" : s === "move" ? "a" : null, s === "move", s == null || s === "na");
      } else if (kind === "cm") {
        const c = cms.find(c => String(c.type || "").endsWith(id));
        const n = c ? c.amount || 0 : null;
        d.querySelector("small").textContent = n == null ? "--" : n;
        setLamp(d, n == null ? null : n === 0 ? "r" : n <= 4 ? "a" : "g", false, n == null);
      } else if (kind === "cmlow") {
        const lo = cms.some(c => (c.amount || 0) <= 4);
        setLamp(d, lo ? (cms.some(c => !c.amount) ? "r" : "a") : null, false, !cms.length);
      }
    }
  }
  document.addEventListener("tlm", e => update(e.detail));
  update(null);
})();
