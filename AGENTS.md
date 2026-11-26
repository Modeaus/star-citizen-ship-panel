# AGENTS.md: implementing the SC ship panel

This file is for AI coding assistants (Claude Code, Codex, Cursor, Copilot, …) and for people. It covers two jobs:

- **A. Install this repo** on another Linux machine.
- **B. Build your own panel** from the ideas here, on a different setup.

**Licence:** PolyForm Noncommercial 1.0.0 (`LICENSE.md`).
- Code copied or adapted from this repo may be used for personal or other noncommercial purposes only.
- It may not go into software that is sold.
- Keep the `Required Notice:` line and the licence with any copy.

Read `README.md` for the full feature list and `docs/telemetry.html` for every field the game sends.

## What it is

A touch screen beside the game shows a cockpit-style panel:

- power switches;
- caution/advisory annunciators;
- fuel gauges;
- an F-15E-style MFD with pages FLT, HUD, PWR, SHIP, CAM and WPN;
- landing/docking and emergency buttons.

Tapping a button sends a real key combo to Star Citizen through a virtual keyboard. Lamps, switches and MFD
readouts come from the game's own local telemetry stream. The look changes with the manufacturer of the ship
you're in, with 18 maker styles plus "Old Terra".

```
 touch screen (QtWebEngine window, never takes focus)
   └─ ui/themes/<theme>.html + ui/*.js + ui/makers/*.css      (the page; 1280x800 logical, scaled)
        │  fetch /api/press/<id>, /api/down|up/<id>             (button → backend)
        │  poll  /api/telemetry every 500 ms                    (backend → lamps, switches, MFD)
   sc_panel.py  HTTP on 127.0.0.1:8099
        ├─ actions.py     action id → SC key combo + tap/hold/double
        ├─ keysender.py   evdev uinput keyboard "sc-ship-panel-kbd" → the game sees normal key presses
        └─ telemetry.py   gRPC client for the game's stream on 127.0.0.1:2942 (read-only in 4.10)
```

## Ground rules (keep them when changing anything)

1. **Never read or write game memory.** Output goes only through key presses. Input comes only from the official
   telemetry stream. This is the anti-cheat-safe line; don't cross it.
2. **Don't commit CIG's data.**
   - `telemetry.desc` (extracted from the exe) and `tools/defaultProfile.*` (extracted from Data.p4k) are
     gitignored.
   - Regenerate them on each machine.
3. **No logos or trademarked art in the styles.** Use colours, fonts and shapes only. Fonts must be OFL, with
   the licence in `ui/fonts/`.
4. **Close the game before writing binds.** `bindings.py` and `tools/migrate_binds.py --write` write into the
   game folder. `migrate_binds --write` backs up first; keep it that way.
5. **No personal data in the repo.**
   - No home paths, user names, hostnames or account names.
   - Configuration goes through the environment variables below, and the paths default to `~`.
6. **Test with `--dry-run` or `--serve-only` before sending keys.** A wrong combo in game can eject you or
   self-destruct the ship. Destructive actions (Exit, Eject, decoy panic, clear cameras) are hold-to-fire.
7. **Public mirror (maintainer's workflow).**
   - The public repo is a mirror of the private working repo.
   - Changes reach it only after they are tested and approved on the local branch, through
     `tools/publish_public.sh "message"`.
   - That script pushes one squashed commit, with no private history, and first checks for personal data.
   - Never push the working branch to the public remote directly.

## A. Install on another machine (checklist)

Target: Linux, Star Citizen under Wine/Proton (e.g. Lutris), KDE Plasma 6 on Wayland, and a second monitor with
touch.

1. **Packages.** Python 3 (developed on 3.14) with `evdev`, `PySide6` (it includes QtWebEngine; pip's build is fine), `grpcio`
   and `protobuf>=6`. Use pip if the distro's protobuf is older than 6.
2. **uinput access.** The user needs write access to `/dev/uinput`, through the `input` group or a udev rule.
   Test it with `python3 -c "import keysender; keysender.KeySender()"`.
3. **Settings, as environment variables:**
   - `SC_PANEL_DIR`: the repo location. Default `~/Projects/sc-ship-panel`.
   - `SC_PANEL_SCREEN`: the Qt screen name of the touch monitor (e.g. `HDMI-A-1`, `DP-2`). If it's wrong, the
     panel prints the names it can see.
   - `SC_GAME_DIR`: the game's `.../StarCitizen/LIVE` folder.
   - `SC_BIND_PROFILE`: the name for the exported bind layout.
4. **Install files:**
   - `install/sc-panel` → `~/.local/bin/`.
   - `install/sc-ship-panel.desktop` → `~/.local/share/applications/`.
   - Add the KWin rule from `install/kwinrulesrc-snippet.ini` to `~/.config/kwinrulesrc`, then reconfigure
     KWin. The command is in the README.
   - The rule matters: without it, tapping the panel steals focus from the game.
5. **Touch mapping.** Map the touch digitiser to the touch monitor (System Settings → Touchscreen). Otherwise
   touches land on the main screen.
6. **Binds.** Run `python3 bindings.py` with the game closed. It writes the `sc-ship-panel` control profile
   with the extra binds the panel uses (`actions.CUSTOM`, unbound-by-default actions only).
   - Either import that profile in game, or merge it into an existing bind set with
     `tools/migrate_binds.py <your actionmaps.xml copy> --write`.
7. **Telemetry (optional but most of the value):**
   - `python3 tools/telemetry_schema.py` extracts the schema from `StarCitizen.exe`. Re-run it after patches.
   - Set `GRPC_CLIENT_SERVER_ENABLED=true` in the prefix's `HKCU\Environment`, with the game and launcher
     closed. The README has the exact `wine reg add` line.
   - Check: `python3 tools/telemetry_dump.py 5` prints frames while you're in game.
8. **Run.** `sc-panel`. The status line shows `TLM LINK ▸ <ship>` once telemetry is flowing.

Verify each step before the next. In particular, run `sc_panel.py --dry-run` and tap through every page;
the backend logs each key instead of sending it.

## B. Build your own (implementation guide)

Work in this order; each step is usable on its own.

1. **Backend + one button.**
   - A tiny HTTP server on localhost that serves one HTML page.
   - `POST /api/press/<id>` maps the id to a key combo and sends it through a uinput keyboard (Linux).
   - On Windows, use SendInput instead (e.g. `pydirectinput`); the rest of the design carries over.
   - Key facts:
     - SC reads modifiers by side (`lalt` ≠ `ralt`).
     - Hold-type actions need the key held past SC's thresholds: 250 ms `delayed_press`, 500 ms `_medium`.
     - For "lead key" combos like the advanced camera's F4+NumN, hold the lead ~350 ms first, or F4's own tap
       action fires.
2. **A window that never takes focus.**
   - QtWebEngine view with `FramelessWindowHint | WindowDoesNotAcceptFocus | WindowStaysOnTopHint` and
     `WA_ShowWithoutActivating`.
   - On Wayland the compositor decides focus: a KWin window rule (match the app id from
     `setDesktopFileName`) sets "accept focus: no".
   - Other compositors need their own equivalent. Test by tapping while the game has focus: the game must keep
     receiving mouse look.
   - Lay the page out at a fixed logical size (here 1280x800) and zoom the view to the screen.
3. **Touch handling.**
   - Use pointer events (`pointerdown`/`pointerup`) with `setPointerCapture`; not click events.
   - Chromium flags: `--touch-events=enabled --disable-pinch --overscroll-history-navigation=0`.
   - If every touch fires one press late (the previous button fires), add `--disable-gpu`. GPU compositing
     under some KWin/driver combinations holds each touch until the next one. CPU drawing costs almost nothing
     for a page like this.
4. **Binds for unbound actions.**
   - Many useful actions (shield faces, door locks, IFCS toggles, PIP options) have no default key.
   - Pick unused combos (numpad with a modifier works well) and generate a control-profile XML (`bindings.py`).
   - Read SC's default binds from `Data.p4k` → `defaultProfile.xml`, a CryXML binary (`tools/p4k.py`,
     `tools/cryxml.py`), so you never collide with stock keys.
5. **Telemetry.** This is the part that's easy to get wrong:
   - Since 4.10 the game serves `sc.game.telemetry.v1.GameTelemetryService/TelemetryStream` (gRPC,
     server-streaming, plaintext) on `127.0.0.1:2942`, but only if `GRPC_CLIENT_SERVER_ENABLED=true` is in the
     game's environment. In 5.0 it is `server.game.telemetry.enabled=1` in `user.cfg`.
   - The server has no reflection. Recover the schema by scanning the exe for serialized
     `FileDescriptorProto`s named `sc/game/telemetry/*` (`tools/telemetry_schema.py`). Then build messages
     dynamically with `descriptor_pool` + `message_factory`.
   - **Proto3 drops false/0/empty fields.** A missing field inside a section that was sent means off/zero, not
     unknown.
   - ~16 frames/s. Decoding 4/s is plenty and costs under 1% of a core.
   - It is **read-only** in 4.10 (`TriggerGameAction` is planned for 5.0), so buttons still send keys.
   - Known quirks, all observed:
     - `quantum_fuel` is in the schema but never sent.
     - There is no quantum-travel signal: mid-jump, speed stays ~0 and QDRV stays nominal.
     - Altitude in space is 3.4e38 (FLT_MAX): show "SPACE".
     - There's no master-mode field, but the QDRV annunciator is OFF in SCM and NOMINAL in NAV.
     - Ground vehicles send no vehicle state, only the seat name.
     - Healthy ships show steady MINOR/MAJOR annunciators (e.g. THR, SHLD, RADR) exactly as their cockpit does.
       **Only `*_FLASHING` states are alerts.** Don't flash steady ones.
   - Expose one snapshot (`/api/telemetry`: `live`, `ship`, `states`, `values`) and let the page poll it.
     `states` maps panel action ids to `on|off|move|warn|na`; `values` is the flattened raw frame for readouts.
6. **Cockpit widgets** (`ui/cockpit.js`, shared by every theme):
   - Switches only for systems that have a key.
   - Status lights for the rest.
   - Gauges.
   - Annunciators in the order caution/warning → advisories → countermeasures.
   - Widgets fill `data-cp="power|fuel|annun"` placeholders, so each theme only places them.
7. **The MFD** (`ui/mfd.js`):
   - 20 bezel keys with legends that change per page; the bottom row picks the page.
   - Layout rules:
     - −/+ pairs go opposite each other on the same row, minus on the left.
     - The MFD doesn't duplicate controls that exist elsewhere on the panel.
     - Boxed legend = on, from telemetry (`data-tm` ids).
8. **Maker styles** (`ui/makers.js` + `ui/makers/*.css`):
   - The ship's class name prefix picks the maker, e.g. `DRAK_Cutlass_Black` → `drak`.
   - Each maker file sets CSS variables on `:root[data-maker=KEY]` and scopes extra rules to
     `body[data-maker=KEY]`. Switching style only sets `data-maker`.
   - The lamp colour per state is shared (`_lamps.css`), so green/amber/red/blue mean the same everywhere.
   - Per-ship overrides are kept in localStorage and chosen on the MFD's STYLE page.
9. **Screenshot testing** (`tools/gallery.py`):
   - Serve the page in dry-run mode with a synthetic telemetry snapshot embedded as `window.TLM_BOOT`, and
     disable CSS transitions.
   - Shoot with `firefox --headless --screenshot` (one fresh profile per shot).
   - To script taps in a test, dispatch `PointerEvent`s and stub `Element.prototype.setPointerCapture`.

## Where to change what

| Change | Files |
|---|---|
| A new button / action | `actions.py` (keys; add to `CUSTOM` if it needs a new bind), then the theme HTML or the MFD page in `ui/mfd.js` |
| What a lamp/switch shows | `telemetry.py` `button_states()` / `values()`, `ui/cockpit.js` |
| An MFD page | `ui/mfd.js` (`PAGES`, `RENDER`) |
| A maker style | copy a file in `ui/makers/`, change its key, add it to `MAKERS` in `ui/makers.js` |
| A whole-page theme | copy `ui/themes/maker.html`; keep the `data-a` ids, `#theme`/`#hide`, and the script tags |
| Backend routes | `sc_panel.py` `make_handler()` (restart the panel after any backend change) |

## Testing checklist before you call it done

- [ ] `python3 sc_panel.py --dry-run`: every page renders, every button logs the expected combo.
- [ ] `python3 tools/gallery.py drak orig`: the shots look right for at least two styles (or all, no args).
- [ ] In game: telemetry link shows the ship; gear/lights/power toggles light the matching lamps within ~1 s.
- [ ] Tapping the panel never takes focus from the game.
- [ ] No personal paths or names: `git grep -n -i -E "/home/|<your user name>"` finds nothing.
