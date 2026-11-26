# SC Ship Panel

Touch-screen ship manager for Star Citizen on a second (touch) monitor, for Linux (Wine/Proton) with KDE Plasma on Wayland.
The panel reads live ship state from the game's own telemetry stream and restyles itself for the manufacturer of the ship you fly.
Each button sends a real key combo through a virtual uinput keyboard
(`sc-ship-panel-kbd`), so the game just sees keyboard input.

- `sc-panel` start (or bring back) the panel · `sc-panel --toggle` show/hide · footer "Hide" hides it (whatever is under it shows again)
- `sc_panel.py --dry-run` logs keys instead of sending; `--serve-only` = backend at http://127.0.0.1:8099
- KWin rule "SC ship panel - touch screen, never takes focus" (kwinrulesrc) keeps focus on the game when you tap.

## Screenshots
Sample shots from `tools/gallery.py` (dry run with a made-up ship state, 1280×800). All 19 styles × 6 pages: run `python3 tools/gallery.py`, then open `docs/gallery/index.html`.

| | |
|---|---|
| <img src="docs/screenshots/drak-flt.webp" width="420"><br>Drake · FLT page (rocker switches, cage lamps, rust and grime) | <img src="docs/screenshots/orig-hud.webp" width="420"><br>Origin · HUD page |
| <img src="docs/screenshots/oldt-flt.webp" width="420"><br>Old Terra · FLT page (the original military look) | <img src="docs/screenshots/rsi-pwr.webp" width="420"><br>RSI · PWR page |
| <img src="docs/screenshots/aegs-wpn.webp" width="420"><br>Aegis · WPN page | <img src="docs/screenshots/mrai-ship.webp" width="420"><br>Mirai · SHIP page |
| <img src="docs/screenshots/argo-cam.webp" width="420"><br>Argo · CAM page | <img src="docs/screenshots/grin-flt.webp" width="420"><br>Greycat · FLT page |

**Building your own?** See [AGENTS.md](AGENTS.md): how it works and how to implement it on another machine, written for AI coding assistants (and people).

## Themes
Each look is a complete page in `ui/themes/NAME.html`: `classic` (the first blue look), `military`
(grey cockpit panel, lit push-buttons, green MFDs), `rsi` (SC 4.x MFD style) and `maker` (the default since
2026-11-25: restyles itself for the manufacturer of the ship you're flying).

**Manufacturer styles (`maker`).** Each style is its own stylesheet in **`ui/makers/`** (`drake.css`, `origin.css`,
`old-terra.css`, …): its colours, fonts and corner shapes as CSS variables, then its annunciator lamps, power
switches and any special touches, all scoped to that maker. `_lamps.css` holds the lamp colours every style shares.
`ui/makers.js` loads them all once and picks one: it reads the ship's class name from telemetry (`DRAK_Vulture` → Drake;
ground vehicles go by the seat name) and swaps the whole look: colours, fonts, corner shapes, header marks, the MFD
bezel and keys, and the MFD screen. Each look comes from that maker's branding and cockpit displays (colours and
feel only, no logos). There are 18 manufacturer styles, plus Old Terra:
RSI, Aegis, Anvil, Drake, Origin, MISC, Crusader, Argo, Consolidated Outland, Esperia, Banu, Aopoa (`XIAN`/`XNAA`),
Gatac, Kruger, Mirai, Greycat, Tumbril, Vanduul. Out of a ship it keeps the last maker; with no telemetry it
starts on the last one used (RSI the first time). Drake has its own hardware (2026-11-25, by request): glowing red I/O rocker switches like a power strip
instead of toggles, annunciators as caged incandescent inspection lamps (slow filament fade instead of a
blink), a rust-patched MFD frame, and grime over everything. The textures are SVG noise filters inside
`drake.css`, so there are no image files. Every maker has its own annunciator lamps (in each style's file): RSI chamfered holo-glass, Aegis black
units with an LED strip, Anvil Korry capsules, Drake caged inspection lamps, Origin gold-rimmed pills, MISC LED-dot
chips, Crusader airliner text-only, Argo chunky push-buttons (hazard stripes for red), Consolidated Outland candy
domes, Esperia underline glow, Banu glass beads, Aopoa drifting light, Gatac hexagons, Kruger slanted racing bars,
Mirai neon outlines, Greycat dot-matrix with a printed label strip, Tumbril jewel pilot lamps, Vanduul shards. The state colours are the same
for all of them (green, amber, red, blue). Each maker also has its own power-switch mechanism (also in its file): RSI holo slide toggle,
Aegis guarded bat toggle, Anvil split-legend push-switch, Drake lit rocker, Origin pearl pill slider, MISC rotary knob,
Crusader airliner push-button (dark cockpit: OFF lights), Argo hazard-striped slide lever, Consolidated Outland candy
dome, Esperia rail and orb, Banu glowing orb, Aopoa leaf pad that fills with light, Gatac hex crystal, Kruger toggle
under a red flip cover, Mirai neon tube slider, Greycat circuit breaker, Tumbril booted military toggle, Vanduul
claw lever. On is always lever up, lit, or filled. **Choosing a style per ship:** in the `maker` theme, a tap on STYLE (footer) opens the STYLE page on the MFD:
an alphabetical list of every style, five per page. Each row sits between a left and a right key; tap either key
or the row itself. The rows are tagged IN USE, OEM (the ship's own maker) and SAVED. Top keys: ◂ PG / PG ▸ (the page
number is under PG ▸), OEM (forget this ship's choice and use its maker) and EXIT (back to the page you were on). The
caption above the MFD shows the ship and its saved choice. A pick is saved for that ship (its class name, in panel
storage `scpanel.shipstyle`) and comes back every time you sit in it. Picked before telemetry has named any ship,
it applies until one is named. Hold STYLE for 1 s to cycle the whole-page themes (classic, maker, military, rsi).
**Old Terra** is the green military theme rebuilt as a style (`ui/makers/old-terra.css`): bolted grey plates, notched
titles, lit push-buttons with key windows, a night-vision-green MFD, and the original switches and lamps. No ship
has it as OEM; pick it from the list. Preview a style without being in the ship:
`http://127.0.0.1:8099/#flt&maker=drak`, or `#maker=all` to cycle every 4 s. To add one, copy a file in `ui/makers/`, rename its key, and add a line to `MAKERS` in `ui/makers.js`. The extra fonts (Teko,
Jura, Orbitron, Michroma, Share Tech Mono, Oxanium, Exo 2, Quantico, Saira, Audiowide, Cinzel) are OFL, from the
Google Fonts repo, with their licences in `ui/fonts/`. **Gallery:** `python3 tools/gallery.py` screenshots every style on every MFD page (about 7 minutes) into
`docs/gallery/` (open `docs/gallery/index.html`; the images are gitignored, so rebuild after style changes). It uses `librewolf --headless --screenshot` (headless Chrome hung on local pages on the dev machine; Firefox works the same way) (it shoots at page load, before the first telemetry poll).
Switch with the panel's STYLE button (cycles) or `sc-panel --theme NAME`; the choice is saved in
`~/.config/sc-ship-panel/theme`. Fonts (B612, Electrolize, Rajdhani; all OFL) are in `ui/fonts/`.
A new button or action has to be added to each theme file, because each one has its own markup.
To add a theme, copy one and restyle it. It just needs the same `data-a` ids, plus the
`#theme`/`#hide` buttons and `<script src="/theme.js">`.

**Swap sticks** (footer, next to Style) opens the SC console and types `pp_resortdevices joystick 1 2`, then closes it: swaps which stick is joystick 1/2 live (needed when another game controller plugged in at launch shifted the numbering). Press again to swap back. It toggles the console with `` ` ``, so press it with the console closed.

## Layout
- **Left, Power:** Flight Ready, then toggle switches for the systems the panel can switch: power plant (U, whole
  ship), engines, shield generators, weapons (lever up = on, from telemetry). Shield emitters, coolers, life support,
  gravity generators and sensors have no key in the game, so they are green status lights instead.
  Below that are the hydrogen and quantum fuel gauges (amber under 25%, red under 10%). Quantum fuel is in the
  game's schema but 4.10 never sends it (checked 2026-11-25 in a Liberator in SCM, NAV and mid-jump), so QT reads
  "NOT SENT". In space the game sends
  altitude as 3.4e38; the FLT page shows "SPACE".
- **Centre:** the MFD (below).
- **Right, Annunciators:**
  - Caution/warning: the game's own 10 lights (MISL, HIT, PROX, PWR, THR, SHLD, WPN, COOL, RADR, QDRV), shown as
    the ship's cockpit panel shows them: dark when off or normal, amber for minor, red for major, and flashing
    only when the game flashes them (missile lock, for example). Tap a flashing lamp to stop the flashing.
    A steady amber/red light is **not** a fault: healthy, fully powered ships show them (Liberator THR minor in SCM and
    major in NAV; Vulture SHLD and RADR minor; 2026-11-25, the cockpit showed the same). What they track is unknown.
    FUEL (H₂ amber under 25%, red and flashing under 10%) and BOOST CRIT come from the gauges. Quantum travel can't
    be shown: during a jump the stream changes nothing for the ship (speed stays ~0, QDRV stays nominal, no QT field).
  - Advisory: one lamp per state that a panel key changes: SCM/NAV, landed, gear, VTOL, decoupled (amber),
    cruise, ESP, G-safe, speed limiter, boost, gimbal lock, doors open (amber), doors locked, headlights.
  - Countermeasures last: decoy and noise counts (amber at 4 or fewer, red at 0) and a CM LOW lamp.
- **Right, Landing / Docking:** Request Landing, Request Docking, Auto Land, Auto Dock, Dock Cam (kept here by
  request, not on the MFD).
- **Right, Emergency:** Exit and Eject (hold).

Shared by every theme: `ui/cockpit.js` builds the switches, gauges and lamps into `data-cp="power|fuel|annun"`
placeholders; the theme's own `bind()` wires the switches. The Power Dist bars, Master Mode plate, Operator
modes and the right-hand Camera row were removed on 2026-11-25. Operator modes are on the sticks, the power
triangle moved to the PWR page, and the camera keys are on the CAM page.

## MFD (centre screen)

The centre column is one MFD laid out like the F-15E's MPCD. It has a dark bezel with five small square keys on
each edge (20 in all), plus BIT, ON/OFF, BRT and CONT in the corners. Each key's job is the short legend on the
screen beside it, and tapping the legend works too. Legends change with the page, and an active option is boxed.
The bottom row picks the page. BRT / CONT rockers set screen brightness and contrast (remembered).
Shared by every theme: `ui/mfd.js`. It reuses the theme's ship art (`drawTop`/`drawSide`), cropped to the shield
rings, and its `fire()`/`log()`; the bezel hardware looks the same in every theme, and the screen keeps the theme's colour.

Pages (bottom row): **FLT · PWR · SHIP · CAM · WPN**. HUD opens from FLT's top-right key and keeps FLT boxed.
Layout rules: −/+ pairs sit opposite each other, minus on the left edge and plus on the right,
on the same row; no power toggles on the MFD (the left-column switches do that); no docking keys on the MFD.
FLT, HUD, PWR and WPN are live readouts from telemetry ("NO TELEMETRY" when the game isn't streaming).

**FLT**: speed, heading, vertical speed, altitude, radar altitude, G (current/max), atmosphere, landed/airborne/
quantum, boost reserve, and every IFCS assist (ON, plus ACT while it's acting).
Top: GEAR, VTOL, ADV HUD, HUD ▸. Left: DECPL, CRUISE, PREC, ESP, G-SAFE. Right: SPD LIMIT, PROX ASSIST,
STAB, GRAV COMP, WIND COMP. G-SAFE is one key: it sends G-Safe Off when the game says it's on, otherwise On.

**HUD**: HUD settings (advanced HUD per master mode, labels, course prediction, light amp, headlights), outside
(temperature, radiation, breathable air), you (health, oxygen, hunger, thirst, body temperature, heart rate, G),
crew role and wallet. Top: ADV HUD, LT AMP, HDLT, ◂ FLT.

**PWR**: every power system with its on/off and its annunciator state, fuel, boost. Left: WEP −, ENG −, SHD −,
COOL −. Right: WEP +, ENG +, SHD +, COOL +. Top: BAL. The power triangle isn't reported, so those keys work blind.

**WPN**: weapon group, each weapon (powered, ready, in the group), countermeasure counts, PIP/aim settings.
Top: GMBL LOCK, STAGR (staggered fire), PIP COMB. Left: PREC LINES, PIP FADE, LAG PIP, BURST −. Right: DECOY,
NOISE, BURST + (opposite BURST −), PANIC (guarded hold: decoy panic).

**SHIP**: plan and profile with the shield faces (tap a face to raise it).
Top: HDLT, RUN LT, CAB LT, LT AMP. Left: VTOL, XFORM, GEAR, DOCK, PORT LK. Right: DOORS, DR LK, SHLD RESET.
With telemetry on, a legend is boxed when the game says that function is on. Doors open = amber box; a function
the vehicle doesn't have is dimmed (see "Ship state from the game").

**CAM**: the ship with the 9 saved-view cameras around it. Uses SC's advanced camera (`view_director_mode`,
stock keyboard binds): hold F4 + key.
- Tap a camera: loads that view and selects it (highlighted). If it isn't saved yet, the status line says how
  to frame it.
- **SAVE** (top left): stores the game's current view in the selected camera (F4 + hold NumN). Holding a camera
  for 0.6 s saves straight into it.
- Top: SAVE, CYCLE (F4), LOOK BACK (comma, held), RESET (F4+Num*), CLR ALL (guarded hold, F4+Num0).
- Left / right pairs: UP / DOWN (PgUp/PgDn), FWD / BACK and LEFT / RIGHT (arrows), FOV − / + (Num−/+),
  FOC − / + (End/Home). These hold their key while your finger is on them (`/api/down|up/<id>`, auto-release after 10 s).
- Named slots (`CAMS` in ui/mfd.js), drawn where they look from: 1 CHASE, 2 TAIL, 3 GEAR (under the profile),
  4 PORT, 5 TOP, 6 STBD, 7 LEAD (out front looking back), 8 NOSE, 9 COCKPIT. A filled camera = saved from the panel.
  Views are saved inside the game; there is no file on disk to pre-fill.
- keysender holds a lead key (F4) 0.35 s before the last key so F4's own tap (cycle view) doesn't fire.

`http://127.0.0.1:8099/#flt` (or `#hud`, `#pwr`, `#ship`, `#wpn`, `#cam`) opens straight on that page. Panel web storage is persistent
(`~/.local/share/sc-ship-panel/QtWebEngine/`), so page, brightness and saved-camera dots survive restarts.
History: the Cam Keys keypad and the guided Setup walk-through were replaced by the CAM page's SAVE key
(2026-11-24). Master modes and countermeasures were removed from the panel (they're on the sticks); their
actions remain in actions.py.

## Ship state from the game (telemetry)
Since 4.10 the game has a local, read-only telemetry stream (gRPC on `127.0.0.1:2942`, no memory reading). When it's
on, the panel lights the buttons and diagram callouts whose state the game reports, and dims the ones the ship
doesn't have:

| Shown | Buttons |
|---|---|
| on / off | Ship Power, Flight Ready (power plant + engines on), Engines, Shields, Weapons, Headlights, Light Amp, Decoupled, Cruise, ESP, G-Safe On / Off, Gimbals (lit = locked). For the flight settings the game reports "enabled" (switched on) and "active" (acting right now); the panel shows "enabled". |
| on / off / blinking while moving | Landing Gear, VTOL, Transform |
| amber | Doors (open); Door Locks lit = locked |
| SCM / NAV annunciators |  The stream has no master-mode field, but the quantum drive's annunciator follows it: OFF in SCM, nominal in NAV (confirmed in a Liberator, 2026-11-24). Ships without a quantum drive show neither. |
| on / off (MFD legends boxed) | Speed limiter, proximity assist, stability, gravity and wind compensation, advanced HUD (for the current master mode), staggered fire, precision lines, fading/lag/combined PIPs |
| readouts | Annunciators, power switches, fuel, MFD FLT/HUD/PWR/WPN pages: from the raw frame (`values` in `/api/telemetry`) |
| not reported | running/cabin lights, port locks, precision mode, power triangle, operator modes (e.g. salvage, not yet checked), shield faces |

The panel's status line says `TLM LINK ▸ <ship>` while it's connected. Ground vehicles such as the Ursa send no vehicle
state, only the seat. Live (4.10) is **read only**: the game's `TriggerGameAction` arrives with 5.0, so button presses
still go out as keys. `telemetry.py` reads 4 of the ~16 frames per second (about 0.7% of one CPU core) and logs each
switch change to `~/.local/state/sc-ship-panel/telemetry.log`. `python3 tools/telemetry_dump.py 5` prints the raw stream; `python3 tools/telemetry_watch.py 240` logs only switch-like changes, for finding what a control changes.
Every field the game can send, grouped by MFD: `docs/telemetry.html`.

Setup (once):
1. `pip install --user grpcio "protobuf>=6"` (Fedora's own python3-protobuf 3.19 is too old).
2. `python3 tools/telemetry_schema.py`: extracts the schema from `StarCitizen.exe` into `telemetry.desc` (gitignored,
   it's CIG's). The server has no reflection, so this is needed. Re-run after a game patch.
3. Turn the stream on in the game's Wine prefix, **with the game and the RSI Launcher closed**:
   `WINEPREFIX=~/Games/star-citizen ~/Games/star-citizen/runners/<runner>/bin/wine reg add 'HKCU\Environment' /v GRPC_CLIENT_SERVER_ENABLED /t REG_SZ /d true /f`.
   It applies at the next launch. `Game.log` then shows `GameTelemetryService ... 127.0.0.1:2942`. (5.0 uses
   `server.game.telemetry.enabled=1` in `user.cfg` instead.)

Thanks to github.com/Sokren/sc-telemetry-deck for finding the stream and the Wine setup. Its code isn't used (no licence).

## Stream Deck camera row (optional)
Five deck keys can load saved camera views (Chase, Gear, Top, Nose and Tail = numpad slots 1, 3, 5, 8 and 2).
`deck_cam.py` holds the row (`ROW`, an example key layout), draws the icons (`python3 deck_cam.py icons` →
`~/Pictures/StreamDeck/sc-cam-*.png`) and does the press: through this panel's backend if it's running,
otherwise its own uinput keyboard. Showing the icons only while the game runs is up to your deck software.
Load only: save views from the panel (long press) or in game.

## Troubleshooting: panel display freezes
Seen once (2026-11-19, mid-game). The panel stopped redrawing and ignored touches, but its backend on :8099
still answered. The QtWebEngine GPU thread (`Chrome_InProcGp`, inside the `sc_panel.py` process) was stuck
at about 80% CPU for over an hour. Meanwhile Star Citizen had a 12 GB card at about 11 GB of VRAM, so VRAM
pressure is the likely cause. To confirm, run `top -H -p <pid>`.

Fix: restart the panel. Saved camera views, the selected page and the theme all live on disk.
```
kill $(pgrep -x python3 -a | awk '/sc_panel/{print $1}'); setsid -f sc-panel
```
(Don't use `pkill -f sc_panel`: it also matches the shell that runs it.)

**CPU drawing (applied 2026-11-25).** The panel now draws in software (`--disable-gpu` in the Chromium flags in
`sc_panel.py` `main()`), leaving the GPU and its VRAM to the game. It was switched on because, after the
2026-11-25 kernel and KWin 6.8.3 update, GPU drawing held each touch back until the next one: every button fired
one press late. That happened under native Wayland and under XWayland alike, and CPU drawing fixed it at once. It
also rules out the GPU-thread freeze above. Idle cost is near zero; it only uses CPU while redrawing.
To try GPU drawing again (e.g. after a driver update), start the panel with the flag left out:
`QTWEBENGINE_CHROMIUM_FLAGS="--touch-events=enabled --disable-pinch --overscroll-history-navigation=0" sc-panel`.

## Setup on a fresh machine
Needs Python 3.14+ with `evdev` and `PySide6` (QtWebEngine), and write access to `/dev/uinput`. Optional: `grpcio` + `protobuf>=6` for live ship state (see "Ship state from the game").
1. `install/sc-panel` → `~/.local/bin/`, `install/sc-ship-panel.desktop` → `~/.local/share/applications/`.
   The script assumes the repo is at `~/Projects/sc-ship-panel`; set `SC_PANEL_DIR` if it isn't.
   Settings by environment variable: `SC_PANEL_SCREEN` (Qt screen name of the touch monitor, default `HDMI-A-1`;
   the panel prints the names it sees if it's wrong), `SC_GAME_DIR` (the game's `LIVE` folder, default the Lutris
   layout `~/Games/star-citizen/drive_c/Program Files/Roberts Space Industries/StarCitizen/LIVE`).
2. Add `install/kwinrulesrc-snippet.ini` to `~/.config/kwinrulesrc` and append its id to `[General] rules`/`count`,
   then `dbus-send --session --dest=org.kde.KWin --type=method_call /KWin org.kde.KWin.reconfigure`.
3. `python3 bindings.py`, then import the `sc-ship-panel` control profile in game.
4. Optional: a macro key → `~/.local/bin/sc-panel --toggle`.

To refresh the stock binds after a game patch (the output is gitignored because it's the game's own data):
`python3 -I tools/p4k.py <LIVE>/Data.p4k defaultprofile` to find the entry; the extraction snippet is
`p4k.read()` → `tools/cryxml.py defaultProfile.bin > tools/defaultProfile.xml`.

## Personal binds after a patch
`python3 -I tools/migrate_binds.py <backup actionmaps.xml>` checks a saved bind set against the current
`tools/defaultProfile.xml` (re-extract it first), applies the known renames in `RENAMES`, merges the panel binds,
and with `--write` backs up `user/client/0` to `~/.local/share/sc-ship-panel/backups/` and writes the live
`Profiles/default/actionmaps.xml` plus an importable `layout_<name>_exported.xml` (`SC_BIND_PROFILE`, default
your login name). Keep a copy of your own `actionmaps.xml` outside the game folder as the source.
**New panel binds** (added to `actions.CUSTOM`): with the game closed, run `python3 bindings.py`, copy the live
`Profiles/default/actionmaps.xml` somewhere, then `python3 tools/migrate_binds.py <that copy> --write`. It keeps every
bind you have and adds the new ones. "PANEL CONFLICT … skipped" lines for binds that are already there are harmless.
The MFD pages added 12 of them on 2026-11-25 (LCtrl+Num1-0, LCtrl+Num+ and LCtrl+Num−).

## VKB sticks under Wine (all 128 buttons)
Linux's joystick layer only exposes ~80 buttons per VKB, so shifted buttons (80+) never reach the game.
Wine reads the sticks as raw HID instead when both are in place:
- `install/70-vkb-hidraw.rules` → `/etc/udev/rules.d/` (then `udevadm control --reload && udevadm trigger --subsystem-match=hidraw`)
- SC prefix registry: `HKLM\System\CurrentControlSet\Services\winebus` REG_MULTI_SZ `EnableHidraw` = `231D:0200`, `231D:0201`
Test what the sticks send with `tools/stick_test.py` (`--axes` to log axis movement too); jstest/evtest can't see past ~80.
Unplug other game controllers while SC loads, or they can shift the js1/js2 numbering (or use Swap sticks).

## Licence
[PolyForm Noncommercial 1.0.0](LICENSE.md): free to use, change and share for personal, hobby, research and other
noncommercial purposes. Commercial use, including selling it or including it in software that is sold, is not
allowed without the author's permission. Keep the `Required Notice:` line and the licence with any copy.
The fonts in `ui/fonts/` keep their own SIL Open Font Licence (the `OFL-*.txt` files beside them). Star Citizen
and its manufacturer names belong to Cloud Imperium Games; this is an unofficial fan project, and no game data is
included (the tools extract what's needed from your own install).
