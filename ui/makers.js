// MAKER theme: restyle the whole panel for the manufacturer of the ship you're in.
// Each style is its own stylesheet in ui/makers/ (drake.css, origin.css, ...): colours, fonts and corner shapes as
// CSS variables on :root[data-maker=KEY], plus its annunciator lamps, power switches and any special touches, all
// scoped to body[data-maker=KEY]. All of them load once; switching style just sets data-maker on <html> and <body>.
// This file only decides which style to show:
//   - the ship from game telemetry (class name prefix: DRAK_Vulture → Drake = its OEM style),
//   - or the choice saved for that ship on the MFD's STYLE page (STYLE button); OEM drops the choice.
// Out of a ship it keeps the last style (no flicker walking around your ship); with no telemetry it starts on the
// last one used. Preview any style with #maker=drak in the URL, or #maker=all to cycle every 4 s.
// To add a style: add a ui/makers/NAME.css (copy one) and a MAKERS entry below.
(() => {
  // key = telemetry class-name prefix (lower case); file = ui/makers/<file>.css
  const MAKERS = [
    {key: "rsi",  name: "Roberts Space Industries", file: "rsi"},
    {key: "aegs", name: "Aegis Dynamics",           file: "aegis"},
    {key: "anvl", name: "Anvil Aerospace",          file: "anvil"},
    {key: "drak", name: "Drake Interplanetary",     file: "drake"},
    {key: "orig", name: "Origin Jumpworks",         file: "origin"},
    {key: "misc", name: "MISC",                     file: "misc"},
    {key: "crus", name: "Crusader Industries",      file: "crusader"},
    {key: "argo", name: "Argo Astronautics",        file: "argo"},
    {key: "cnou", name: "Consolidated Outland",     file: "consolidated-outland"},
    {key: "espr", name: "Esperia",                  file: "esperia"},
    {key: "banu", name: "Banu",                     file: "banu"},
    {key: "xian", name: "Aopoa",                    file: "aopoa"},
    {key: "gama", name: "Gatac Manufacture",        file: "gatac"},
    {key: "krig", name: "Kruger Intergalactic",     file: "kruger"},
    {key: "mrai", name: "Mirai",                    file: "mirai"},
    {key: "grin", name: "Greycat Industrial",       file: "greycat"},
    {key: "tmbl", name: "Tumbril Land Systems",     file: "tumbril"},
    {key: "vncl", name: "Vanduul",                  file: "vanduul"},
    {key: "oldt", name: "Old Terra",                file: "old-terra"},   // the original military look; never an OEM
  ];
  const ALIAS = {xnaa: "xian", aopoa: "xian"};   // other class-name prefixes for the same maker
  const BY = Object.fromEntries(MAKERS.map(m => [m.key, m]));

  // every style sheet, once (shared lamp colours first)
  for (const f of ["_lamps", ...MAKERS.map(m => m.file)]) {
    const l = document.createElement("link"); l.rel = "stylesheet"; l.href = `/makers/${f}.css`; document.head.appendChild(l);
  }

  let cur = null;
  function apply(key, animate = true) {
    if (!BY[key]) key = "rsi";
    if (key === cur) return;
    document.documentElement.dataset.maker = key;
    document.body.dataset.maker = key;
    const tag = document.getElementById("maker"); if (tag) tag.textContent = BY[key].name;
    if (animate && cur) { document.body.classList.remove("maker-swap"); void document.body.offsetWidth; document.body.classList.add("maker-swap"); }
    cur = key;
    localStorage.setItem("scpanel.maker", key);
  }

  // Per-ship choice: scpanel.shipstyle = {DRAK_Cutlass_Black: "orig", ...}. No entry = OEM (the ship's own maker).
  // "*" holds a choice made before any ship was seen; it applies only until telemetry names a ship.
  const CHOICE = "scpanel.shipstyle";
  const choices = JSON.parse(localStorage.getItem(CHOICE) || "{}");
  const saveChoices = () => localStorage.setItem(CHOICE, JSON.stringify(choices));
  let ship = localStorage.getItem("scpanel.lastship") || "";     // class name of the last ship telemetry named
  const idOf = t => (t && t.live && (t.ship || t.seated_in)) || "";
  const oemOf = id => { const p = (id || "").split("_")[0].toLowerCase(); return BY[p] ? p : ALIAS[p] || null; };
  const wanted = () => choices[ship || "*"] || oemOf(ship) || choices["*"] || "rsi";

  const forced = (location.hash.match(/maker=([a-z,]+)/) || [])[1];
  if (forced === "all") {
    const keys = MAKERS.map(m => m.key); let i = 0;
    apply(keys[0], false); setInterval(() => apply(keys[++i % keys.length]), 4000);
  } else if (forced) apply(forced, false);
  else {
    apply(wanted(), false);
    document.addEventListener("tlm", e => {
      const id = idOf(e.detail);
      if (!id || !oemOf(id)) return;          // no telemetry, or out of a ship: keep what's showing
      if (id !== ship) { ship = id; localStorage.setItem("scpanel.lastship", id); }
      apply(wanted());
    });
  }

  // for the MFD's STYLE page (mfd.js)
  window.SC_MAKERS = {
    list: MAKERS.map(({key, name}) => ({key, name})),
    current: () => cur,
    ship: () => ship,                                  // "" until telemetry has named a ship
    oem: () => oemOf(ship),
    chosen: () => choices[ship || "*"] || null,        // null = OEM
    pick(key) { if (!BY[key]) return; choices[ship || "*"] = key; saveChoices(); apply(key); },
    reset() { delete choices[ship || "*"]; saveChoices(); apply(wanted()); },
    titles: Object.fromEntries(MAKERS.map(m => [m.key, m.name])),
  };
})();
