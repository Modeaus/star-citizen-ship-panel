// Shared by every theme: turns the centre column into one MPCD-style MFD (after the F-15E's).
//   A dark bezel with five small square keys on each edge (20 OSBs) and BIT / ON-OFF / BRT / CONT in
//   the corners. What a key does is the short legend on the screen beside it; legends change with the
//   page; an active option is boxed. The bottom row picks the page.
//   FLT    = flight instruments + IFCS assists; keys = coupled/cruise/ESP/G-safe/assists, gear, VTOL, adv HUD, HUD page.
//   HUD    = (from FLT) HUD settings, your body readouts; keys = advanced HUD, light amp, headlights.
//   PWR    = every power system, fuel, boost; keys = power triangle and coolers −/+ (toggles are the left-column switches).
//   WPN    = weapon group, each gun, countermeasures, PIP settings; keys = gimbals, PIP options, decoys/noise.
// Docking/landing keys live in the right column (theme buttons), not on the MFD.
//   SHIP   = plan + profile with the shield faces (tap a face to raise it); keys = lights, VTOL,
//            transform, gear, dock mode, port locks, doors, reset shields. Boxed = on, from game telemetry.
//   CAM    = the 9 named cameras around the ship. Tap a camera = load that view and select it;
//            SAVE = store the game's current view in the selected camera (hold a camera works too).
//            Keys move the camera, FOV, focus, cycle/look back/reset, clear all.
// Uses the theme's drawTop()/drawSide() art (#top, #side) and its fire(), log(), pretty().
// [data-m] anywhere = key held while touched (Look Back in the right column).
(() => {
  const top = document.getElementById("top"), side = document.getElementById("side");
  const views = top && top.closest("section.views");
  if (!views || !side) return;
  const PAGE_KEY = "scpanel.mfdpage", SAVED = "scpanel.camviews", LONG_MS = 600, GUARD_MS = 900;
  const NS = "http://www.w3.org/2000/svg";
  const svgEl = (tag, attrs, parent) => {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    parent.appendChild(n); return n;
  };
  let ACT = {};   // action id -> {label, keys, mode}

  // ---------- pages: five keys per edge, listed left→right (top/bottom) or top→bottom (left/right) ----------
  // a = tap (theme fire), m = held while touched, guard = hold to fire, fn = panel logic, page = switch page
  const BOTTOM = [{page: "flt", label: "FLT"}, {page: "pwr", label: "PWR"}, {page: "ship", label: "SHIP"},
                  {page: "cam", label: "CAM"}, {page: "wpn", label: "WPN"}];
  const PARENT = {hud: "flt"};   // HUD opens from FLT and keeps FLT boxed
  // −/+ pairs: minus on the left edge, plus on the right, same row
  const PAGES = {
    flt: {title: "Flight", art: false,
      top:   [{a: "gear", label: "GEAR"}, {a: "vtol", label: "VTOL"}, {a: "advhud", label: "ADV", sub: "HUD"},
              null, {page: "hud", label: "HUD", sub: "▸"}],
      left:  [{a: "decouple", label: "DECPL"}, {a: "cruise", label: "CRUISE"}, {a: "precision", label: "PREC"},
              {a: "esp", label: "ESP"}, {fn: "gsafe"}],
      right: [{a: "speedlim", label: "SPD", sub: "LIMIT"}, {a: "proxassist", label: "PROX", sub: "ASSIST"},
              {a: "stability", label: "STAB"}, {a: "gravcomp", label: "GRAV", sub: "COMP"}, {a: "windcomp", label: "WIND", sub: "COMP"}]},
    hud: {title: "HUD", art: false,
      top:   [{a: "advhud", label: "ADV", sub: "HUD"}, {a: "nightvision", label: "LT AMP"}, {a: "lights", label: "HDLT"},
              null, {page: "flt", label: "◂ FLT"}],
      left:  [null, null, null, null, null],
      right: [null, null, null, null, null]},
    pwr: {title: "Power", art: false,
      top:   [null, null, {a: "pwr_reset", label: "BAL"}, null, null],
      left:  [{a: "wep_down", label: "WEP −"}, {a: "eng_down", label: "ENG −"}, {a: "shd_down", label: "SHD −"},
              {a: "cool_down", label: "COOL −"}, null],
      right: [{a: "wep_up", label: "WEP +"}, {a: "eng_up", label: "ENG +"}, {a: "shd_up", label: "SHD +"},
              {a: "cool_up", label: "COOL +"}, null]},
    wpn: {title: "Weapons", art: false,
      top:   [{a: "gimbal", label: "GMBL", sub: "LOCK"}, {a: "staggered", label: "STAGR"}, {a: "pipcomb", label: "PIP", sub: "COMB"},
              null, null],
      left:  [{a: "precline", label: "PREC", sub: "LINES"}, {a: "pipfade", label: "PIP", sub: "FADE"},
              {a: "leadlag", label: "LAG", sub: "PIP"}, {a: "decoy_less", label: "BURST −"}, null],
      right: [{a: "decoy", label: "DECOY"}, {a: "noise", label: "NOISE"}, null,
              {a: "decoy_more", label: "BURST +"}, {guard: "decoy_panic", label: "PANIC", sub: "HOLD"}]},
    ship: {title: "Ship",
      top:   [{a: "lights", label: "HDLT"}, {a: "running", label: "RUN LT"}, {a: "cabin", label: "CAB LT"},
              {a: "nightvision", label: "LT AMP"}, null],
      left:  [{a: "vtol", label: "VTOL"}, {a: "transform", label: "XFORM"}, {a: "gear", label: "GEAR"},
              {a: "dock_mode", label: "DOCK"}, {a: "ports", label: "PORT LK"}],
      right: [{a: "doors", label: "DOORS"}, {a: "doorlocks", label: "DR LK"}, null, null,
              {a: "shield_reset", label: "SHLD", sub: "RESET"}]},
    cam: {title: "Camera",
      top:   [{fn: "save"}, {a: "cam_cycle", label: "CYCLE"}, {m: "cam_behind", label: "LOOK", sub: "BACK"},
              {a: "cam_reset", label: "RESET"}, {guard: "cam_clear", label: "CLR ALL", sub: "HOLD", after: () => clearSaved()}],
      left:  [{m: "cam_raise", label: "UP"}, {m: "cam_fwd", label: "FWD"}, {m: "cam_left", label: "LEFT"},
              {m: "cam_fov_out", label: "FOV −"}, {m: "cam_dof_out", label: "FOC −"}],
      right: [{m: "cam_lower", label: "DOWN"}, {m: "cam_back", label: "BACK"}, {m: "cam_right", label: "RIGHT"},
              {m: "cam_fov_in", label: "FOV +"}, {m: "cam_dof_in", label: "FOC +"}]},
  };

  // STYLE page (maker theme only; opened by the footer STYLE button): an alphabetical list of styles on the screen,
  // five per page, each row beside a left and a right key (tap the key or the row). Top keys: ◂ PG / PG ▸ page through,
  // OEM forgets this ship's choice, EXIT returns to the page you were on. The choice is saved per ship (makers.js).
  const MK = window.SC_MAKERS;
  const PER = 5;
  let prevPage = "flt", stylePg = 0;
  const styles = MK && MK.list ? [...MK.list].sort((a, b) => a.name.localeCompare(b.name)) : [];
  const stylePages = () => Math.max(1, Math.ceil(styles.length / PER));
  const rowStyle = i => styles[stylePg * PER + i];
  const pickRow = i => { const m = rowStyle(i); if (!m) return; MK.pick(m.key); renderKeys(); paint(window.TLM); };
  const turn = d => { stylePg = (stylePg + d + stylePages()) % stylePages(); renderKeys(); paint(window.TLM); };
  if (styles.length) {
    const rowKey = (i, arrow) => ({fn: () => pickRow(i), label: arrow, isSel: () => rowStyle(i)?.key === MK.current(), hide: () => !rowStyle(i)});
    PAGES.style = {title: "Style", art: false,
      top: [{fn: () => turn(-1), label: "◂ PG"}, {fn: () => turn(1), label: "PG ▸", sub: () => `${stylePg + 1}/${stylePages()}`}, null,
            {fn: () => { MK.reset(); renderKeys(); paint(window.TLM); }, label: "OEM", sub: "RESET", isSel: () => !MK.chosen()},
            {fn: () => show(prevPage), label: "EXIT"}],
      left: [0, 1, 2, 3, 4].map(i => rowKey(i, "▶")),
      right: [0, 1, 2, 3, 4].map(i => rowKey(i, "◀"))};
  }

  // The 9 saved-view slots, named. where: ring angle (0 = starboard, -90 = nose), "top" = over the ship,
  // "below" = under it on the profile. third: false = framed from the cockpit.
  const FRAME = "3rd person (F4), orbit with Z + mouse · ";
  const CAMS = [
    {n: 5, label: "TOP",     where: "top", tip: "straight overhead looking down, whole hull in frame"},
    {n: 3, label: "GEAR",    where: "below", tip: "underneath, looking up at the belly and landing gear"},
    {n: 2, label: "TAIL",    where: 90,  tip: "Move Back to the stern, look down at the ground behind it"},
    {n: 8, label: "NOSE",    where: -90, tip: "Move Fwd to the bow, look down at the ground ahead of it"},
    {n: 4, label: "PORT",    where: 180, tip: "left side, level with the hull, whole ship in frame"},
    {n: 6, label: "STBD",    where: 0,   tip: "right side, level with the hull, whole ship in frame"},
    {n: 1, label: "CHASE",   where: 135, tip: "behind and a little above, looking forward over the ship"},
    {n: 7, label: "LEAD",    where: -135, tip: "out in front of the nose, looking back at the ship"},
    {n: 9, label: "COCKPIT", where: -45, third: false, tip: "first-person cockpit view (F4 back to it), FOV to taste"},
  ];
  const saved = new Set(JSON.parse(localStorage.getItem(SAVED) || "[]"));
  let page = "flt", selected = null;

  // ---------- styles: the bezel is the same hardware in every theme; the screen keeps the theme's colour ----------
  const css = document.createElement("style");
  css.textContent = `
    :root{--mfdc:var(--mfd-ink,var(--ice,var(--nvg,var(--cyan,#79d4ff))))}
    section.views>.mfd-host{flex:1 1 auto;display:flex;flex-direction:column;min-height:0}
    .mpcd{flex:1;min-height:0;position:relative;display:grid;grid-template-columns:62px 1fr 62px;grid-template-rows:62px 1fr 62px;
      border-radius:16px;padding:2px;
      background:radial-gradient(circle at 14px 14px,#5d6165 0 3px,#0c0d0e 3.5px 4.5px,transparent 5px),
        radial-gradient(circle at calc(100% - 14px) 14px,#5d6165 0 3px,#0c0d0e 3.5px 4.5px,transparent 5px),
        radial-gradient(circle at 14px calc(100% - 14px),#5d6165 0 3px,#0c0d0e 3.5px 4.5px,transparent 5px),
        radial-gradient(circle at calc(100% - 14px) calc(100% - 14px),#5d6165 0 3px,#0c0d0e 3.5px 4.5px,transparent 5px),
        linear-gradient(160deg,var(--bz1,#2a2d30),var(--bz2,#17191b) 40%,var(--bz3,#121314));
      box-shadow:inset 0 1px 0 #ffffff14,inset 0 -2px 4px #000a,0 3px 8px #000c,0 0 0 1px #000}
    .mpcd .strip{display:grid;gap:0}
    .mpcd .strip.t,.mpcd .strip.b{grid-template-columns:repeat(5,1fr)}
    .mpcd .strip.l,.mpcd .strip.r{grid-template-rows:repeat(5,1fr)}
    .mpcd .strip.t{grid-area:1/2} .mpcd .strip.b{grid-area:3/2} .mpcd .strip.l{grid-area:2/1} .mpcd .strip.r{grid-area:2/3}
    .mpcd .cell{position:relative;display:flex;align-items:center;justify-content:center}
    .mpcd .cell::after{content:"";position:absolute;background:#8d9196;opacity:.7}
    .mpcd .t .cell::after{width:1.5px;height:7px;bottom:3px} .mpcd .b .cell::after{width:1.5px;height:7px;top:3px}
    .mpcd .l .cell::after{height:1.5px;width:7px;right:3px} .mpcd .r .cell::after{height:1.5px;width:7px;left:3px}
    .mpcd .osb{all:unset;box-sizing:border-box;display:block;width:40px;height:40px;border-radius:5px;cursor:pointer;
      background:linear-gradient(180deg,var(--osb1,#d3d6da),var(--osb2,#a5a9ae));
      box-shadow:0 0 0 4px var(--bzwell,#0b0c0d),0 0 0 5px var(--bzring,#3a3d40),inset 0 -3px 4px #0005,inset 0 2px 1px #fff8}
    .mpcd .osb.down{background:linear-gradient(180deg,#9ea2a7,#c5c8cc);transform:translateY(1px);
      box-shadow:0 0 0 4px #0b0c0d,0 0 0 5px #3a3d40,inset 0 2px 4px #0007}
    .mpcd .osb::before,.mpcd .osb::after,.mpcd .rock::before,.mpcd .rock::after{content:none!important;display:none!important}
    .mpcd .osb,.mpcd .rock{clip-path:none!important;filter:none}
    .mpcd .osb.blank{filter:brightness(.55)}
    .mpcd .mfd-screen.glass{background:var(--mfd-glass,radial-gradient(ellipse at 50% 40%,#0b1a26,#03070b 75%));
      box-shadow:inset 0 0 0 2px #000,inset 0 0 26px #000,0 0 0 3px #0b0c0d,0 0 0 4px #3a3d40}
    .mpcd .corner{display:flex;align-items:center;justify-content:center;gap:6px;color:var(--bztext,#c4c7cb);
      font:700 10px/1 "B612","DejaVu Sans",sans-serif;letter-spacing:.08em;text-transform:uppercase}
    .mpcd .c-tl{grid-area:1/1} .mpcd .c-tr{grid-area:1/3} .mpcd .c-bl{grid-area:3/1} .mpcd .c-br{grid-area:3/3}
    .mpcd .rock{all:unset;box-sizing:border-box;display:flex;flex-direction:column;width:18px;height:40px;border-radius:9px;
      background:linear-gradient(90deg,#9ea2a7,#d3d6da 50%,#9ea2a7);box-shadow:0 0 0 3px #0b0c0d;overflow:hidden;cursor:pointer}
    .mpcd .rock i{flex:1;display:flex;align-items:center;justify-content:center;font:700 9px/1 sans-serif;color:#2a2c2e;font-style:normal}
    .mpcd .rock i:active{background:#0003}
    .mpcd .mfd-screen{grid-area:2/2;position:relative;display:flex;flex-direction:column;justify-content:center;gap:2px;
      padding:34px 74px;min-height:0;overflow:hidden;border-radius:22px;margin:0}
    .mpcd .mfd-screen>svg{flex:1 1 0;min-height:0;width:100%;height:100%}
    .mfd-legs{position:absolute;inset:0;pointer-events:none;font:700 13px/1.05 var(--mfd-font,"B612 Mono"),"DejaVu Sans Mono",monospace;
      letter-spacing:.02em;color:var(--mfdc);text-transform:uppercase}
    .mfd-legs .lg{position:absolute;display:grid}
    .mfd-legs .lg.t{left:0;right:0;top:5px;height:28px;grid-template-columns:repeat(5,1fr)}
    .mfd-legs .lg.b{left:0;right:0;bottom:5px;height:28px;grid-template-columns:repeat(5,1fr)}
    .mfd-legs .lg.l{top:0;bottom:0;left:5px;width:70px;grid-template-rows:repeat(5,1fr)}
    .mfd-legs .lg.r{top:0;bottom:0;right:5px;width:70px;grid-template-rows:repeat(5,1fr)}
    .mfd-legs .slot{display:flex;align-items:center;justify-content:center}
    .mfd-legs .l .slot{justify-content:flex-start} .mfd-legs .r .slot{justify-content:flex-end}
    .mfd-leg{pointer-events:auto;cursor:pointer;padding:3px 4px;border:1.5px solid transparent;border-radius:1px;
      text-align:center;white-space:nowrap;text-shadow:0 0 4px color-mix(in srgb,var(--mfdc) 60%,transparent)}
    .mfd-leg small{display:block;font-size:10px;opacity:.75}
    .mfd-leg:empty{display:none}
    .mfd-leg.sel{border-color:currentColor}
    .mfd-leg.tm-warn{color:var(--amber,#ffb21e);border-color:currentColor}
    .mfd-leg.flash{background:var(--mfdc);color:#021018;text-shadow:none}
    .mfd-leg.arming{background:color-mix(in srgb,var(--red,#ff4d4d) 55%,transparent);color:#fff}
    body.mfd-data .mfd-screen>svg{display:none}
    body:not(.mfd-data) .mfd-pg{display:none}
    .mfd-pg{flex:1;min-height:0;overflow:hidden;color:var(--mfdc);font:700 13px/1.25 var(--mfd-font,"B612 Mono"),"DejaVu Sans Mono",monospace;
      text-transform:uppercase;letter-spacing:.02em;text-shadow:0 0 4px color-mix(in srgb,var(--mfdc) 50%,transparent)}
    .mfd-pg .ttl{text-align:center;font-size:12px;opacity:.7;letter-spacing:.2em;margin-bottom:6px}
    .mfd-pg .nodata{height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:18px;opacity:.75}
    .mfd-pg .nodata small{font-size:11px;opacity:.7;margin-top:6px;text-transform:none}
    .mfd-pg .big3{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-bottom:10px;text-align:center}
    .mfd-pg .big3>div{border:1.5px solid color-mix(in srgb,var(--mfdc) 45%,transparent);padding:4px 0}
    .mfd-pg .big3 small{display:block;font-size:10px;opacity:.7}
    .mfd-pg .big3 b{font-size:24px}
    .mfd-pg .cols{display:grid;grid-template-columns:1fr 1fr;gap:0 14px}
    .mfd-pg .r{display:flex;justify-content:space-between;align-items:center;gap:6px;padding:1.5px 0;border-bottom:1px solid color-mix(in srgb,var(--mfdc) 14%,transparent);white-space:nowrap}
    .mfd-pg .r>span:first-child{opacity:.8}
    .mfd-pg .tbl .r{display:grid;grid-template-columns:1.3fr .8fr 1.2fr;text-align:left}
    .mfd-pg .tbl.guns .r{grid-template-columns:1fr 44px 40px 34px}
    .mfd-pg .tbl .r>span{overflow:hidden;text-overflow:ellipsis}
    .mfd-pg .r.h{opacity:.6;font-size:10.5px}
    .mfd-pg h4{margin:6px 0 2px;font-size:10.5px;letter-spacing:.2em;opacity:.65}
    .mfd-pg small{font-size:10px;opacity:.7}
    .mfd-pg b.off{opacity:.35} .mfd-pg b.on{color:var(--mfdc)} .mfd-pg b.act{color:#fff;background:color-mix(in srgb,var(--mfdc) 35%,transparent);padding:0 3px}
    .mfd-pg b.warn,.mfd-pg b.an.minor_on,.mfd-pg b.an.minor_flashing{color:var(--amber,#ffb21e)}
    .mfd-pg b.an.major_on,.mfd-pg b.an.major_flashing{color:var(--red,#ff4d4d)}
    .mfd-pg b.an.off{opacity:.4} .mfd-pg b.an[class*=flashing]{animation:tm-blink .5s steps(2,start) infinite}
    .mfd-pg .pb{display:inline-block;width:90px;height:9px;border:1px solid var(--mfdc);vertical-align:middle;padding:1px}
    .mfd-pg .pb i{display:block;height:100%;background:var(--mfdc)}
    .mfd-pg .pb.warn{border-color:var(--amber,#ffb21e)} .mfd-pg .pb.warn i{background:var(--amber,#ffb21e)}
    .mfd-pg .hint{margin-top:8px;font-size:10px;opacity:.55;text-transform:none}
    .mfd-pg .dim{opacity:.5}
    .mfd-pg .slist{position:absolute;top:0;bottom:0;left:78px;right:78px;display:grid;grid-template-rows:repeat(5,1fr);pointer-events:none}
    .mfd-pg .srow{pointer-events:auto;cursor:pointer;align-self:center;display:flex;flex-direction:column;align-items:center;gap:2px;
      padding:6px 4px;border:1.5px solid transparent;font-size:16px;text-align:center}
    .mfd-pg .srow small{font-size:10px;letter-spacing:.18em;opacity:.75;min-height:10px}
    .mfd-pg .srow.cur{border-color:currentColor;background:color-mix(in srgb,var(--mfdc) 10%,transparent)}
    .mfd-pg .srow.empty{pointer-events:none}
    body:not(.mfd-cam) .camsel{display:none}
    body.mfd-cam .shield{display:none}
    .camsel .cam{cursor:pointer}
    .camsel .cam circle{fill:#05101acc;stroke:var(--mfdc);stroke-width:1.4}
    .camsel .cam .glyph{fill:none;stroke:var(--mfdc);stroke-width:1.6;stroke-linejoin:round}
    .camsel .cam text{fill:var(--mfdc);font-weight:700;text-anchor:middle;dominant-baseline:middle;pointer-events:none}
    .camsel .cam text.nm{font-size:12px;letter-spacing:.04em}
    .camsel .cam text.nm.long{font-size:9.5px;letter-spacing:0}
    .camsel .cam.saved circle{fill:color-mix(in srgb,var(--mfdc) 28%,#05101a)}
    .camsel .cam.flash circle{fill:var(--mfdc)}
    .camsel .cam.flash .glyph{stroke:#031420} .camsel .cam.flash text{fill:#031420}
    .camsel .cam.picked circle{stroke-width:3.5;filter:drop-shadow(0 0 6px var(--mfdc))}
    .camsel .ray{stroke:var(--mfdc);stroke-width:1;stroke-dasharray:2 5;opacity:.45}`;
  document.head.appendChild(css);

  // ---------- rebuild the centre column ----------
  const topBox = [...views.children].find(c => c.contains(top));
  const sideBox = [...views.children].find(c => c.contains(side));
  // the theme's own screen element (keeps its glass look); classic has none, so make one
  let screen = top.parentElement;
  if (screen === topBox) { screen = document.createElement("div"); topBox.appendChild(screen); }
  topBox.classList.add("mfd-host");
  for (const s of [top, side]) s.querySelectorAll(".chip,.leader,.dot,.vtitle").forEach(n => n.remove());
  const bezel = document.createElement("div"); bezel.className = "mpcd";
  screen.replaceWith(bezel);
  screen.classList.add("mfd-screen");
  screen.replaceChildren(top, side);
  bezel.appendChild(screen);
  // themes without their own screen look (classic; rsi's is clear glass) get a dark glass
  const bg = getComputedStyle(screen);
  if (bg.backgroundImage === "none" && /rgba\(0, 0, 0, 0\)|transparent/.test(bg.backgroundColor)) screen.classList.add("glass");
  if (sideBox !== topBox) sideBox.remove();
  const pg = document.createElement("div"); pg.className = "mfd-pg"; screen.appendChild(pg);   // data pages
  const legs = document.createElement("div"); legs.className = "mfd-legs"; screen.appendChild(legs);
  const [caption, caption2] = topBox.querySelectorAll(".cap span");

  // corners: BIT, ON/OFF (markings), BRT and CONT rockers (screen brightness / contrast, remembered)
  const corner = (cls, html) => { const d = document.createElement("div"); d.className = "corner " + cls; d.innerHTML = html; bezel.appendChild(d); return d; };
  corner("c-tl", "BIT");
  corner("c-tr", '<span>ON<br><br>OFF</span>');
  const look = {brt: +(localStorage.getItem("scpanel.mfdbrt") || 1), cont: +(localStorage.getItem("scpanel.mfdcont") || 1)};
  const applyLook = () => { screen.style.filter = `brightness(${look.brt}) contrast(${look.cont})`; };
  const rocker = (cls, name, key) => {
    const d = corner(cls, "");
    const r = document.createElement("button"); r.className = "rock"; r.innerHTML = "<i>▲</i><i>▼</i>";
    const t = document.createElement("span"); t.textContent = name;
    cls === "c-bl" ? d.append(r, t) : d.append(t, r);
    r.querySelectorAll("i").forEach((i, k) => i.addEventListener("pointerdown", ev => {
      ev.preventDefault();
      look[key] = Math.min(1.5, Math.max(0.4, Math.round((look[key] + (k ? -0.1 : 0.1)) * 10) / 10));
      localStorage.setItem("scpanel.mfd" + key, look[key]); applyLook();
      log(`${name} ${Math.round(look[key] * 100)}%`);
    }));
  };
  rocker("c-bl", "BRT", "brt"); rocker("c-br", "CONT", "cont");
  applyLook();

  // crop each view to its shield ring (the callout columns are gone), so the art fills the screen
  const ringOf = svg => {
    const bs = [...svg.querySelectorAll(".shield .arc-bg")].map(p => p.getBBox());
    const x0 = Math.min(...bs.map(b => b.x)), x1 = Math.max(...bs.map(b => b.x + b.width));
    const y0 = Math.min(...bs.map(b => b.y)), y1 = Math.max(...bs.map(b => b.y + b.height));
    return {cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, R: (x1 - x0) / 2 + 4, x0, x1, y0, y1, bottom: y1};
  };
  const T = ringOf(top), Sd = ringOf(side);
  const crop = (svg, r, m) => {
    const vb = [r.x0 - m, r.y0 - m, r.x1 - r.x0 + 2 * m, r.y1 - r.y0 + 2 * m];
    svg.setAttribute("viewBox", vb.map(v => v.toFixed(1)).join(" "));
    svg.style.flexGrow = vb[3] / vb[2];
  };
  crop(top, T, 40); crop(side, Sd, 10);

  // ---------- keys + legends ----------
  const slots = [];
  for (const edge of ["t", "l", "r", "b"]) {
    const strip = document.createElement("div"); strip.className = "strip " + edge; bezel.appendChild(strip);
    const lg = document.createElement("div"); lg.className = "lg " + edge; legs.appendChild(lg);
    for (let i = 0; i < 5; i++) {
      const cell = document.createElement("div"); cell.className = "cell"; strip.appendChild(cell);
      const b = document.createElement("button"); b.className = "osb"; cell.appendChild(b);
      const sl = document.createElement("div"); sl.className = "slot"; lg.appendChild(sl);
      const leg = document.createElement("div"); leg.className = "mfd-leg"; sl.appendChild(leg);
      const s = {b, leg, edge, i, def: null};
      slots.push(s);
      for (const n of [b, leg]) wire(n, s);
    }
  }

  const flash = n => { n.classList.add("flash"); setTimeout(() => n.classList.remove("flash"), 220); };
  function wire(n, s) {
    let held = null, guard = null;
    n.addEventListener("pointerdown", async ev => {
      ev.preventDefault(); n.setPointerCapture?.(ev.pointerId);
      s.b.classList.add("down");
      const d = s.def; if (!d) return;
      if (d.a) { flash(s.leg); fire(d.a, s.leg); }
      else if (d.page) { flash(s.leg); show(d.page); }
      else if (d.m) {
        held = d.m; s.leg.classList.add("flash");
        const r = await fetch("/api/down/" + held, {method: "POST"}).catch(e => ({ok: false, text: () => e.message}));
        if (r.ok) log(`${ACT[d.m]?.label || d.m}  ·  ${pretty(ACT[d.m]?.keys || "?")} held`);
        else log("Failed  " + d.m + "  " + await r.text(), true);
      } else if (d.guard) {
        s.leg.classList.add("arming");
        guard = setTimeout(() => { guard = null; s.leg.classList.remove("arming"); flash(s.leg); fire(d.guard, s.leg); d.after?.(); }, GUARD_MS);
      } else if (d.fn) { flash(s.leg); d.fn(); }
    });
    const up = () => {
      s.b.classList.remove("down");
      if (held) { fetch("/api/up/" + held, {method: "POST"}); held = null; s.leg.classList.remove("flash"); }
      if (guard) { clearTimeout(guard); guard = null; s.leg.classList.remove("arming"); }
    };
    ["pointerup", "pointercancel", "lostpointercapture"].forEach(e => n.addEventListener(e, up));
  }

  const FNS = {
    save: () => ({fn: saveSelected, label: "SAVE", sub: selected ? camOf(selected).label : "—"}),
    // one key for G-safe: sends on or off, whichever it isn't now (the game has no toggle)
    gsafe: () => ({fn: () => { const on = window.TLM?.states?.gsafe_on === "on"; fire(on ? "gsafe_off" : "gsafe_on", slotOf("gsafe")); },
                   label: "G-SAFE", tm: "gsafe_on", id: "gsafe_on"}),
  };
  function renderKeys() {
    const p = PAGES[page];
    slots.forEach(s => {
      let d = ({t: p.top, l: p.left, r: p.right, b: p.bottom || BOTTOM})[s.edge][s.i] || null;
      if (d?.fn && FNS[d.fn]) d = FNS[d.fn]();
      if (d?.hide?.()) d = null;
      s.def = d;
      s.leg.className = "mfd-leg";
      s.fnKey = d?.fn ? ({t: p.top, l: p.left, r: p.right, b: p.bottom || BOTTOM})[s.edge][s.i].fn : null;
      if (d?.a || d?.tm) s.leg.dataset.tm = d.tm || d.a; else delete s.leg.dataset.tm;     // telemetry.js boxes these
      if (d?.page && (d.page === page || PARENT[page] === d.page)) s.leg.classList.add("sel");   // current page is boxed
      if (d?.isSel?.()) s.leg.classList.add("sel");
      s.b.classList.toggle("blank", !d);
      s.leg.replaceChildren();
      if (!d) return;
      const id = d.a || d.m || d.guard || d.id;
      s.leg.append(d.label || ACT[id]?.label || id);
      const sub = typeof d.sub === "function" ? d.sub() : d.sub;
      if (sub) { const k = document.createElement("small"); k.textContent = sub; s.leg.appendChild(k); }
      if (id && ACT[id]) s.leg.title = `${ACT[id].label} · ${pretty(ACT[id].keys)}`;
    });
  }

  const slotOf = fn => slots.find(s => s.fnKey === fn)?.leg || document.body;

  // ---------- data pages (FLT / HUD / PWR / WPN), drawn from the telemetry snapshot ----------
  const V = "vehicle.state.", I = V + "flight.instruments.", FS = V + "flight.settings.", AN = V + "annunciators.";
  const esc = x => String(x).replace(/[&<>]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;"}[c]));
  const num = (x, d = 0) => (+(x || 0)).toFixed(d);     // proto3 leaves zeros out: missing = 0
  const bar = (f, cls = "") => `<span class="pb ${cls}"><i style="width:${Math.max(0, Math.min(100, (f || 0) * 100)).toFixed(0)}%"></i></span>`;
  const onoff = (on, extra = "") => `<b class="${on ? "on" : "off"}">${on ? "ON" : "OFF"}</b>${extra}`;
  const ann = s => { s = String(s || "").replace("ANNUNCIATOR_STATE_", ""); return s ? `<b class="an ${s.toLowerCase()}">${s.replace("_", " ")}</b>` : `<b class="off">--</b>`; };
  const row = (k, v) => `<div class="r"><span>${k}</span><span>${v}</span></div>`;
  const avail = (v, k) => { const e = v[FS + k + ".enabled"], a = v[FS + k + ".active"]; return onoff(e, a ? ' <b class="act">ACT</b>' : ""); };
  const RENDER = {
    flt(v) {
      const g = v[I + "g_meter.current"], gm = v[I + "g_meter.max"], hd = v[I + "heading"];
      return `<div class="big3">
          <div><small>SPD m/s</small><b>${num(v[I + "speed"])}</b></div>
          <div><small>HDG</small><b>${String(Math.round(hd || 0) % 360).padStart(3, "0")}°</b></div>
          <div><small>V/S m/s</small><b>${(v[I + "vertical_speed_indicator"] > 0 ? "+" : "") + num(v[I + "vertical_speed_indicator"])}</b></div></div>
        <div class="cols">
          <div>${row("ALT", (v[I + "altitude"] || 0) > 1e30 ? "SPACE" : num(v[I + "altitude"] / 1000, 1) + " km")}
               ${row("R-ALT", (v[I + "radar_altitude"] || 0) > 1e30 ? "---" : num(v[I + "radar_altitude"]) + " m")}
               ${row("G", `${num(g, 1)} <small>/ ${num(gm, 1)}</small>`)}
               ${row("ATMO", num(v[I + "atmospheric_density"], 2))}
               ${row("STATE", v[V + "flight.state.is_landed"] ? "<b class=on>LANDED</b>" : "FLYING")}
               ${row("BOOST", bar(v[I + "boost.reserves"], v[I + "boost.critical"] ? "warn" : "") + (v[I + "boost.engaged"] ? " <b class=act>ON</b>" : ""))}</div>
          <div>${[["COUPLED", "ifcs_coupled"], ["CRUISE", "ifcs_cruise_mode"], ["ESP", "ifcs_esp"], ["G-SAFE", "ifcs_g_safe"],
                  ["SPD LIM", "ifcs_speed_limiter"], ["PROX AST", "ifcs_proximity_assist"], ["PROX LAND", "ifcs_proximity_assist_landing"],
                  ["STAB", "ifcs_stability"], ["GRAV COMP", "ifcs_gravity_compensation"], ["WIND COMP", "ifcs_wind_compensation"],
                  ["CMD", "ifcs_command_behaviour"]].map(([n, k]) => row(n, avail(v, k))).join("")}</div></div>`;
    },
    hud(v) {
      const gauge = k => { const c = v["actor.vitals." + k + ".current"], m = v["actor.vitals." + k + ".max"]; return c == null && m == null ? "---" : bar(m ? (c || 0) / m : 0) + ` ${num(c)}`; };
      const env = "actor.environment.";
      return `<div class="cols">
          <div><h4>HUD</h4>${row("ADV HUD SCM", onoff(v[FS + "advanced_hud_enabled_scm"]))}${row("ADV HUD NAV", onoff(v[FS + "advanced_hud_enabled_nav"]))}
               ${row("LABELS", onoff(v[FS + "advanced_hud_labels"]))}${row("COURSE PRED", onoff(v[FS + "course_prediction"]))}
               ${row("LIGHT AMP", onoff(v[FS + "flight_light_amplification"]))}${row("HEADLIGHTS", onoff(v[V + "lights_enabled"]))}
               <h4>OUTSIDE</h4>${row("TEMP", num(v[env + "external_temperature"]))}${row("RADIATION", num(v[env + "ambient_radiation_rate"], 2))}
               ${row("AIR", v[env + "breathable_atmosphere"] ? "<b class=on>BREATHABLE</b>" : "<b class=warn>NO AIR</b>")}</div>
          <div><h4>YOU</h4>${row("HEALTH", gauge("health"))}${row("OXYGEN", gauge("oxygen"))}${row("HUNGER", gauge("hunger"))}
               ${row("THIRST", gauge("thirst"))}${row("BODY TEMP", gauge("body_temperature"))}${row("HEART", num(v["actor.vitals.heart_rate"]) + " bpm")}
               ${row("G FELT", num(v["actor.vitals.gravity"], 1))}
               <h4>SEAT</h4>${row("ROLE", esc(String(v["actor.state.crew_role"] || "--").replace("ACTOR_CREW_ROLE_", "")))}
               ${row("WALLET", (+(v["actor.state.uec_balance"] || 0)).toLocaleString() + " aUEC")}</div></div>`;
    },
    pwr(v) {
      const P = V + "power.";
      const sys = [["PWR PLANT", "powerplants", "pwr"], ["ENGINES", "engines", "thr"], ["SHLD GEN", "shield_generators", "shld"],
                   ["SHLD EMIT", "shield_emitters"], ["WEAPONS", "weapons", "wpn"], ["COOLERS", "coolers", "cool"],
                   ["LIFE SUP", "life_support"], ["GRAV GEN", "gravity_generators"], ["SENSORS", "sensors", "radr"], ["Q-DRIVE", null, "qdrv"]];
      return `<div class="tbl"><div class="r h"><span>SYSTEM</span><span>POWER</span><span>STATUS</span></div>
          ${sys.map(([n, k, a]) => `<div class="r"><span>${n}</span><span>${k ? onoff(v[P + k]) : ""}</span><span>${a ? ann(v[AN + a]) : ""}</span></div>`).join("")}</div>
        <div class="cols" style="margin-top:10px">
          <div>${row("H₂ FUEL", bar(v[I + "hydrogen_fuel"], v[I + "hydrogen_fuel"] < .25 ? "warn" : "") + ` ${num((v[I + "hydrogen_fuel"] || 0) * 100)}%`)}
               ${row("QT FUEL", v[I + "quantum_fuel"] == null ? "<small>NOT SENT BY GAME</small>" : bar(v[I + "quantum_fuel"], v[I + "quantum_fuel"] < .25 ? "warn" : "") + ` ${num(v[I + "quantum_fuel"] * 100)}%`)}</div>
          <div>${row("BOOST", bar(v[I + "boost.reserves"], v[I + "boost.critical"] ? "warn" : ""))}
               ${row("OUTPUT", num(v[I + "boost.output"], 2))}</div></div>
        <div class="hint">Power triangle (WEP/ENG/SHD): the game doesn't report it, so the keys work blind.</div>`;
    },
    wpn(v) {
      const W = "weapons.", guns = v[W + "weapons"] || [], cms = v[W + "countermeasures"] || [];
      const nm = n => esc(String(n || "?").replace(/_SCItem.*/, "").replace(/_/g, " ")).slice(0, 26);
      return `${row("GROUP", `<b class=on>${esc(v[W + "preset_name"] || "—")}</b> <small>#${v[W + "preset_index"] || 0}</small>`)}
        <div class="tbl guns"><div class="r h"><span>WEAPON</span><span>PWR</span><span>RDY</span><span>GRP</span></div>
          ${guns.length ? guns.map(g => `<div class="r"><span>${nm(g.name)}</span><span>${onoff(g.is_powered)}</span><span>${g.ready_to_fire ? "<b class=on>RDY</b>" : "<b class=off>--</b>"}</span><span>${g.contained_in_preset ? "<b class=on>●</b>" : "<b class=off>○</b>"}</span></div>`).join("")
                       : `<div class="r"><span class="dim">no weapons reported</span></div>`}</div>
        <div class="cols" style="margin-top:8px">
          <div><h4>COUNTERMEASURES</h4>${cms.length ? cms.map(c => row(String(c.type).replace("COUNTERMEASURE_TYPE_", ""), `<b class="${(c.amount || 0) <= 4 ? "warn" : "on"}">${c.amount || 0}</b>`)).join("") : row("—", "")}</div>
          <div><h4>SETTINGS</h4>${[["GIMBALS LK", "gimbals_locked"], ["STAGGERED", "staggered_fire"], ["PREC LINES", "precision_lines"],
               ["LAG PIPS", "use_lag_pips"], ["SINGLE PIP", "use_single_pips"], ["FADING PIP", "use_fading_pips"], ["MAGNIFIED", "magnified_ui"],
               ["CONV FALLBK", "fallback_convergence_distance"]].map(([n, k]) => row(n, onoff(v[W + "settings." + k]))).join("")}</div></div>`;
    },
  };
  let painted = "";
  function styleInfo() {
    const nm = k => esc(k ? MK.titles[k] || k : "—");
    const ship = MK.ship(), cur = MK.current(), oem = MK.oem(), chosen = MK.chosen();
    const rows = [0, 1, 2, 3, 4].map(i => {
      const m = rowStyle(i);
      if (!m) return `<div class="srow empty"></div>`;
      const tags = [m.key === cur ? "IN USE" : "", m.key === oem ? "OEM" : "", m.key === chosen ? "SAVED" : ""].filter(Boolean);
      return `<div class="srow${m.key === cur ? " cur" : ""}" data-row="${i}"><b>${esc(m.name)}</b><small>${tags.join(" · ")}</small></div>`;
    }).join("");
    if (caption2) caption2.textContent = `${ship ? ship.replace(/_/g, " ") : "No ship yet"} · ${chosen ? "saved: " + (MK.titles[chosen] || chosen) : "OEM style"}`;
    return `<div class="slist">${rows}</div>`;
  }
  pg.addEventListener("pointerdown", ev => {
    const r = page === "style" && ev.target.closest(".srow[data-row]");
    if (r) { ev.preventDefault(); pickRow(+r.dataset.row); }
  });
  function paint(t) {
    if (page === "style") {
      const html = styleInfo();
      if (html !== painted) { pg.innerHTML = html; painted = html; }
      return;
    }
    if (!RENDER[page]) return;
    const live = t && t.live, v = (live && t.values) || {};
    const html = !live ? `<div class="nodata">NO TELEMETRY<small>the game isn't streaming</small></div>`
      : !t.ship ? `<div class="nodata">NOT IN A SHIP<small>${esc(String(t.seated_in || "").replace(/_/g, " "))}</small></div>`
      : `<div class="ttl">${esc(PAGES[page].title)} · ${esc(String(v[V + "name"] || t.ship).replace(/_/g, " "))}</div>` + RENDER[page](v);
    if (html !== painted) { pg.innerHTML = html; painted = html; }
  }
  document.addEventListener("tlm", e => paint(e.detail));

  // ---------- CAM page: cameras around the ship ----------
  const sel = svgEl("g", {class: "camsel"}, top), sideG = svgEl("g", {class: "camsel"}, side);
  const ringNodes = {};
  const camOf = n => CAMS.find(c => c.n === n);
  const markSaved = () => { for (const n in ringNodes) ringNodes[n].classList.toggle("saved", saved.has(+n)); };
  const clearSaved = () => { saved.clear(); localStorage.setItem(SAVED, "[]"); markSaved(); };
  const saveSlot = (n, node) => {
    saved.add(+n); localStorage.setItem(SAVED, JSON.stringify([...saved])); markSaved();
    return fire("cam_save_" + n, node);
  };
  function select(n) {
    selected = n;
    for (const k in ringNodes) ringNodes[k].classList.toggle("picked", +k === n);
    renderKeys();
  }
  function saveSelected() {
    if (selected == null) { log("Tap a camera first, then SAVE stores the current view in it", true); return; }
    saveSlot(selected, ringNodes[selected]);
  }
  function viewButton(node, n) {
    let t = null, done = true;
    node.addEventListener("pointerdown", ev => {
      ev.preventDefault(); node.setPointerCapture?.(ev.pointerId);
      done = false;
      t = setTimeout(() => { done = true; select(n); saveSlot(n, node); }, LONG_MS);
    });
    node.addEventListener("pointerup", async () => {
      clearTimeout(t); if (done) return; done = true;
      select(n);
      await fire("cam_load_" + n, node);
      const c = camOf(n);
      log(`${c.label} (${n})${saved.has(n) ? "" : " · not saved yet: " + (c.third === false ? "" : FRAME) + c.tip + ", then SAVE"}`);
    });
    node.addEventListener("pointercancel", () => { clearTimeout(t); done = true; });
  }
  const camAt = (parent, c, x, y, look) => {
    const g = svgEl("g", {class: "cam", transform: `translate(${x.toFixed(1)},${y.toFixed(1)})`}, parent);
    svgEl("circle", {r: 30}, g);
    const gl = svgEl("g", {class: "glyph", transform: `translate(0,-6) scale(1.2) rotate(${look})`}, g);
    svgEl("rect", {x: -10, y: -6, width: 13, height: 12, rx: 2}, gl);
    svgEl("path", {d: "M3,-3 L10,-7 L10,7 L3,3 Z"}, gl);
    svgEl("text", {y: 16, class: c.label.length > 5 ? "nm long" : "nm"}, g).textContent = c.label;
    ringNodes[c.n] = g;
    viewButton(g, c.n);
  };
  for (const c of CAMS) {
    if (c.where === "top") camAt(sel, c, T.cx, T.cy, 90);
    else if (c.where === "below") {
      const y = Sd.bottom - 36;
      svgEl("line", {class: "ray", x1: Sd.cx, y1: y - 32, x2: Sd.cx, y2: y - 62}, sideG);
      camAt(sideG, c, Sd.cx, y, -90);
    } else {
      const r = c.where * Math.PI / 180, x = T.cx + T.R * Math.cos(r), y = T.cy + T.R * Math.sin(r);
      svgEl("line", {class: "ray", x1: x - 32 * Math.cos(r), y1: y - 32 * Math.sin(r),
        x2: T.cx + (T.R - 70) * Math.cos(r), y2: T.cy + (T.R - 70) * Math.sin(r)}, sel);
      camAt(sel, c, x, y, c.where + 180);
    }
  }
  markSaved();

  // ---------- pages ----------
  function show(p) {
    if (!PAGES[p]) p = "flt";
    if (p === "style" && page !== "style") {
      prevPage = page;
      const at = styles.findIndex(m => m.key === MK.current());          // open on the page with the style in use
      stylePg = at < 0 ? 0 : Math.floor(at / PER);
    }
    page = p;
    document.body.classList.toggle("mfd-cam", p === "cam");
    document.body.classList.toggle("mfd-data", PAGES[p].art === false);
    pg.dataset.page = p;
    paint(window.TLM);
    if (caption) caption.textContent = `MFD · ${PAGES[p].title}`;
    if (caption2) caption2.textContent = p === "cam" ? "Tap = view · Save = store" : p === "ship" ? "Tap a face to raise it" : "Live from the game";
    if (p !== "style") localStorage.setItem(PAGE_KEY, p);
    renderKeys();
  }
  window.MFD_SHOW = p => show(p === "toggle-style" ? (page === "style" ? prevPage : "style") : p);

  // ---------- touch-and-hold keys outside the MFD (Look Back) ----------
  const heldBtns = [...document.querySelectorAll("[data-m]")];
  for (const b of heldBtns) {
    const id = b.dataset.m;
    let on = false;
    const up = () => { if (!on) return; on = false; b.classList.remove("flash"); fetch("/api/up/" + id, {method: "POST"}); };
    b.addEventListener("pointerdown", async ev => {
      ev.preventDefault(); b.setPointerCapture(ev.pointerId);
      on = true; b.classList.add("flash");
      const r = await fetch("/api/down/" + id, {method: "POST"}).catch(e => ({ok: false, text: () => e.message}));
      if (r.ok) log(`${ACT[id]?.label || id}  ·  ${pretty(ACT[id]?.keys || "?")} held`);
      else log("Failed  " + id + "  " + await r.text(), true);
    });
    ["pointerup", "pointercancel", "lostpointercapture"].forEach(e => b.addEventListener(e, up));
  }

  fetch("/api/actions").then(r => r.json()).then(A => {
    ACT = A;
    for (const b of heldBtns) if (A[b.dataset.m]) {
      const s = document.createElement("span"); s.className = "k"; s.textContent = pretty(A[b.dataset.m].keys); b.appendChild(s);
    }
    renderKeys();
  });

  const hash = location.hash.slice(1).split("&")[0];   // #flt&maker=drak (preview links) → flt
  const legacy = {select: "cam", keys: "cam", shields: "ship"}[localStorage.getItem("scpanel.campage")];   // old camera.js page
  show({cam: "cam", keys: "cam", select: "cam", camera: "cam", ship: "ship", shields: "ship", flt: "flt", hud: "hud", pwr: "pwr", wpn: "wpn"}[hash]
       || localStorage.getItem(PAGE_KEY) || legacy);
})();
