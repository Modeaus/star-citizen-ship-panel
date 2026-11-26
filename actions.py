"""Panel actions -> Star Citizen key presses.

Every key below is either a 4.8 default bind (read from Data.p4k's
defaultProfile.xml, see tools/) or part of the CUSTOM layer, which
`python3 bindings.py` writes out as an importable SC control profile.

mode:
  tap      press+release quickly (SC 'tap'/'press' actions)
  hold     hold for `ms` (SC 'delayed_press' = 250 ms threshold, 'delayed_press_medium' = 500 ms)
  double   two quick taps (SC 'double_tap')
"""

# Unbound-by-default actions we bind ourselves: (actionmap, action, key)
CUSTOM = [
    ("spaceship_defensive", "v_shield_raise_level_forward", "lalt+np_8"),
    ("spaceship_defensive", "v_shield_raise_level_back",    "lalt+np_2"),
    ("spaceship_defensive", "v_shield_raise_level_left",    "lalt+np_4"),
    ("spaceship_defensive", "v_shield_raise_level_right",   "lalt+np_6"),
    ("spaceship_defensive", "v_shield_raise_level_up",      "lalt+np_9"),
    ("spaceship_defensive", "v_shield_raise_level_down",    "lalt+np_3"),
    ("spaceship_defensive", "v_shield_reset_level",         "lalt+np_0"),
    ("spaceship_movement",  "v_master_mode_set_nav",        "rctrl+np_1"),
    ("spaceship_movement",  "v_master_mode_set_scm",        "rctrl+np_2"),
    ("seat_general",        "v_set_flight_mode",            "rctrl+np_3"),
    ("seat_general",        "v_set_guns_mode",              "rctrl+np_4"),
    ("seat_general",        "v_set_missile_mode",           "rctrl+np_5"),
    ("seat_general",        "v_set_scan_mode",              "rctrl+np_6"),
    ("seat_general",        "v_set_quantum_mode",           "rctrl+np_7"),
    ("seat_general",        "v_set_mining_mode",            "rctrl+np_8"),
    ("seat_general",        "v_set_salvage_mode",           "rctrl+np_9"),
    ("spaceship_general",   "v_toggle_all_doors",           "ralt+np_1"),
    ("spaceship_general",   "v_toggle_all_doorlocks",       "ralt+np_2"),
    ("lights_controller",   "v_toggle_cabin_lights",        "ralt+np_3"),
    ("lights_controller",   "v_toggle_running_lights",      "ralt+np_4"),
    ("spaceship_movement",  "v_ifcs_toggle_esp",            "ralt+np_5"),
    ("spaceship_movement",  "v_ifcs_gsafe_on",              "ralt+np_6"),
    ("spaceship_movement",  "v_ifcs_gsafe_off",             "ralt+np_7"),
    ("spaceship_movement",  "v_auto_precision_mode_toggle", "ralt+np_8"),
    ("spaceship_general",   "v_cooler_throttle_up",         "ralt+np_9"),
    ("spaceship_general",   "v_cooler_throttle_down",       "ralt+np_0"),
    # MFD pages (2026-11-25): flight assists, HUD and weapon display toggles
    ("spaceship_movement",  "v_ifcs_speed_limiter_toggle",        "lctrl+np_1"),
    ("spaceship_movement",  "v_ifcs_proximity_assist_toggle",     "lctrl+np_2"),
    ("spaceship_movement",  "v_ifcs_stability_toggle",            "lctrl+np_3"),
    ("spaceship_movement",  "v_ifcs_gravity_compensation_toggle", "lctrl+np_4"),
    ("spaceship_movement",  "v_ifcs_wind_compensation_toggle",    "lctrl+np_5"),
    ("spaceship_movement",  "v_flight_advanced_hud_toggle",       "lctrl+np_6"),
    ("spaceship_weapons",   "v_weapon_staggered_fire_toggle",     "lctrl+np_7"),
    ("spaceship_weapons",   "v_weapon_pip_prec_line_toggle",      "lctrl+np_8"),
    ("spaceship_weapons",   "v_weapon_pip_fade_toggle",           "lctrl+np_9"),
    ("spaceship_weapons",   "v_weapon_pip_toggle_lead_lag",       "lctrl+np_0"),
    ("spaceship_weapons",   "v_weapon_pip_combination_type_toggle", "lctrl+np_add"),
    ("spaceship_defensive", "v_weapon_countermeasure_decoy_launch_panic", "lctrl+np_subtract"),
]
_custom_key = {a: k for _, a, k in CUSTOM}


def A(label, keys, mode="tap", ms=None, sc=None):
    return {"label": label, "keys": keys, "mode": mode, "ms": ms, "sc": sc}


ACTIONS = {
    # --- shields (custom) ---
    "shield_front": A("Front", _custom_key["v_shield_raise_level_forward"], sc="v_shield_raise_level_forward"),
    "shield_back":  A("Rear",  _custom_key["v_shield_raise_level_back"], sc="v_shield_raise_level_back"),
    "shield_left":  A("Left",  _custom_key["v_shield_raise_level_left"], sc="v_shield_raise_level_left"),
    "shield_right": A("Right", _custom_key["v_shield_raise_level_right"], sc="v_shield_raise_level_right"),
    "shield_top":   A("Top",   _custom_key["v_shield_raise_level_up"], sc="v_shield_raise_level_up"),
    "shield_bottom":A("Bottom",_custom_key["v_shield_raise_level_down"], sc="v_shield_raise_level_down"),
    "shield_reset": A("Reset", _custom_key["v_shield_reset_level"], sc="v_shield_reset_level"),

    # --- on-model systems (defaults) ---
    "gear":       A("Landing Gear", "n", sc="v_toggle_landing_system"),
    "vtol":       A("VTOL", "k", sc="v_vtol_toggle"),
    "lights":     A("Headlights", "l", sc="v_lights"),
    "nightvision":A("Light Amp", "ralt+l", sc="v_light_amplification_toggle"),
    "transform":  A("Transform", "lalt+k", sc="v_transform_cycle"),
    "ports":      A("Port Locks", "ralt+k", sc="v_toggle_all_portlocks"),
    "doors":      A("Doors", _custom_key["v_toggle_all_doors"], sc="v_toggle_all_doors"),
    "doorlocks":  A("Door Locks", _custom_key["v_toggle_all_doorlocks"], sc="v_toggle_all_doorlocks"),
    "cabin":      A("Cabin Lights", _custom_key["v_toggle_cabin_lights"], sc="v_toggle_cabin_lights"),
    "running":    A("Running Lights", _custom_key["v_toggle_running_lights"], sc="v_toggle_running_lights"),

    # --- power ---
    "power_all":      A("Ship Power", "u", sc="v_power_toggle"),
    "flight_ready":   A("Flight Ready", "ralt+r", sc="v_flightready"),
    "pwr_engines":    A("Engines", "i", sc="v_power_toggle_thrusters"),
    "pwr_shields":    A("Shields", "o", sc="v_power_toggle_shields"),
    "pwr_weapons":    A("Weapons", "p", sc="v_power_toggle_weapons"),
    "wep_up":   A("Weapons power +", "f5", sc="v_engineering_assignment_weapons_increase"),
    "wep_down": A("Weapons power −", "lalt+f5", sc="v_engineering_assignment_weapons_decrease"),
    "wep_max":  A("Weapons power MAX", "f5", "hold", 450, sc="v_engineering_assignment_weapons_max"),
    "eng_up":   A("Engines power +", "f6", sc="v_engineering_assignment_engine_increase"),
    "eng_down": A("Engines power −", "lalt+f6", sc="v_engineering_assignment_engine_decrease"),
    "eng_max":  A("Engines power MAX", "f6", "hold", 450, sc="v_engineering_assignment_engine_max"),
    "shd_up":   A("Shields power +", "f7", sc="v_engineering_assignment_shields_increase"),
    "shd_down": A("Shields power −", "lalt+f7", sc="v_engineering_assignment_shields_decrease"),
    "shd_max":  A("Shields power MAX", "f7", "hold", 450, sc="v_engineering_assignment_shields_max"),
    "pwr_reset":A("Balance", "f8", sc="v_engineering_assignment_reset"),
    "thr_up":   A("Throttle +", "f10", sc="v_power_throttle_up"),
    "thr_down": A("Throttle −", "f9", sc="v_power_throttle_down"),
    "thr_max":  A("Throttle MAX", "f10", "double", sc="v_power_throttle_max"),
    "thr_min":  A("Throttle MIN", "f9", "double", sc="v_power_throttle_min"),
    "cool_up":  A("Coolers +", _custom_key["v_cooler_throttle_up"], sc="v_cooler_throttle_up"),
    "cool_down":A("Coolers −", _custom_key["v_cooler_throttle_down"], sc="v_cooler_throttle_down"),

    # --- master / operator modes ---
    "mm_nav":   A("NAV", _custom_key["v_master_mode_set_nav"], sc="v_master_mode_set_nav"),
    "mm_scm":   A("SCM", _custom_key["v_master_mode_set_scm"], sc="v_master_mode_set_scm"),
    "mm_cycle": A("Cycle", "b", "hold", 400, sc="v_master_mode_cycle_long"),
    "op_flight": A("Flight",  _custom_key["v_set_flight_mode"], sc="v_set_flight_mode"),
    "op_guns":   A("Guns",    _custom_key["v_set_guns_mode"], sc="v_set_guns_mode"),
    "op_missile":A("Missiles",_custom_key["v_set_missile_mode"], sc="v_set_missile_mode"),
    "op_scan":   A("Scan",    _custom_key["v_set_scan_mode"], sc="v_set_scan_mode"),
    "op_quantum":A("Quantum", _custom_key["v_set_quantum_mode"], sc="v_set_quantum_mode"),
    "op_mining": A("Mining",  _custom_key["v_set_mining_mode"], sc="v_set_mining_mode"),
    "op_salvage":A("Salvage", _custom_key["v_set_salvage_mode"], sc="v_set_salvage_mode"),

    # --- flight systems ---
    "decouple":  A("Decoupled", "c", sc="v_ifcs_vector_decoupling_toggle"),
    "cruise":    A("Cruise", "lalt+c", sc="v_ifcs_throttle_swap_mode"),
    "esp":       A("ESP", _custom_key["v_ifcs_toggle_esp"], sc="v_ifcs_toggle_esp"),
    "gsafe_on":  A("G-Safe On", _custom_key["v_ifcs_gsafe_on"], sc="v_ifcs_gsafe_on"),
    "gsafe_off": A("G-Safe Off", _custom_key["v_ifcs_gsafe_off"], sc="v_ifcs_gsafe_off"),
    "precision": A("Precision", _custom_key["v_auto_precision_mode_toggle"], sc="v_auto_precision_mode_toggle"),
    "gimbal":    A("Gimbals", "g", sc="v_weapon_gimbals_state_toggle"),
    "speedlim":  A("Speed Limiter", _custom_key["v_ifcs_speed_limiter_toggle"], sc="v_ifcs_speed_limiter_toggle"),
    "proxassist":A("Proximity Assist", _custom_key["v_ifcs_proximity_assist_toggle"], sc="v_ifcs_proximity_assist_toggle"),
    "stability": A("Stability Assist", _custom_key["v_ifcs_stability_toggle"], sc="v_ifcs_stability_toggle"),
    "gravcomp":  A("Gravity Compensation", _custom_key["v_ifcs_gravity_compensation_toggle"], sc="v_ifcs_gravity_compensation_toggle"),
    "windcomp":  A("Wind Compensation", _custom_key["v_ifcs_wind_compensation_toggle"], sc="v_ifcs_wind_compensation_toggle"),
    "advhud":    A("Advanced HUD", _custom_key["v_flight_advanced_hud_toggle"], sc="v_flight_advanced_hud_toggle"),
    "staggered": A("Staggered Fire", _custom_key["v_weapon_staggered_fire_toggle"], sc="v_weapon_staggered_fire_toggle"),
    "precline":  A("Precision Lines", _custom_key["v_weapon_pip_prec_line_toggle"], sc="v_weapon_pip_prec_line_toggle"),
    "pipfade":   A("Fading PIPs", _custom_key["v_weapon_pip_fade_toggle"], sc="v_weapon_pip_fade_toggle"),
    "leadlag":   A("Lead / Lag PIP", _custom_key["v_weapon_pip_toggle_lead_lag"], sc="v_weapon_pip_toggle_lead_lag"),
    "pipcomb":   A("Combined PIP", _custom_key["v_weapon_pip_combination_type_toggle"], sc="v_weapon_pip_combination_type_toggle"),

    # --- landing / docking ---
    "atc":       A("Request Landing", "lalt+n", sc="v_atc_request"),
    "dock_req":  A("Request Docking", "ralt+n", sc="v_toggle_docking_request"),
    "autoland":  A("Auto-Land", "n", "hold", 450, sc="v_autoland"),
    # 4.10 removed v_toggle_docking_mode / v_invoke_docking: N tap = landing/docking mode, N hold = auto land/dock
    "dock_mode": A("Docking Mode", "n", sc="v_toggle_landing_system"),
    "dock_go":   A("Auto-Dock", "n", "hold", 1200, sc="v_autoland"),
    "dock_view": A("Dock Cam", "0", "hold", 450, sc="v_dock_toggle_view"),

    # --- defensive ---
    "decoy":     A("Decoy", "h", sc="v_weapon_countermeasure_decoy_launch"),
    "noise":     A("Noise", "j", sc="v_weapon_countermeasure_noise_launch"),
    "decoy_more":A("Decoy Burst +", "ralt+h", sc="v_weapon_countermeasure_decoy_burst_increase"),
    "decoy_less":A("Decoy Burst −", "lalt+h", sc="v_weapon_countermeasure_decoy_burst_decrease"),
    "decoy_panic":A("Decoy Panic", _custom_key["v_weapon_countermeasure_decoy_launch_panic"], sc="v_weapon_countermeasure_decoy_launch_panic"),

    # --- camera (CAM page of the MFD, opened from HUD; ui/mfd.js) ---
    # SC "advanced camera" = view_director_mode: hold F4 + key. keysender holds F4 first (lead key).
    # mode "momentary": the UI holds the key down for as long as the finger is on the button.
    "cam_cycle":    A("Cycle View", "f4", sc="v_view_cycle_fwd"),
    "cam_reset":    A("Reset Cam", "f4+np_multiply", sc="view_restore_defaults"),
    "cam_behind":   A("Look Back", "comma", "momentary", sc="v_view_look_behind"),
    "cam_clear":    A("Clear Views", "f4+np_0", "hold", 700, sc="view_reset_saved"),
    "cam_fov_in":   A("FOV +", "f4+np_add", "momentary", sc="view_fov_in"),
    "cam_fov_out":  A("FOV −", "f4+np_subtract", "momentary", sc="view_fov_out"),
    "cam_dof_in":   A("Focus +", "f4+home", "momentary", sc="view_fstop_in"),
    "cam_dof_out":  A("Focus −", "f4+end", "momentary", sc="view_fstop_out"),
    # offsets per the game's own labels (global.ini): X = left/right, Y = forward/back, Z = up/down
    "cam_left":     A("Left", "f4+left", "momentary", sc="view_move_target_X_neg"),
    "cam_right":    A("Right", "f4+right", "momentary", sc="view_move_target_X_pos"),
    "cam_fwd":      A("Forward", "f4+up", "momentary", sc="view_move_target_Y_pos"),
    "cam_back":     A("Back", "f4+down", "momentary", sc="view_move_target_Y_neg"),
    "cam_raise":    A("Up", "f4+pgup", "momentary", sc="view_move_target_Z_pos"),
    "cam_lower":    A("Down", "f4+pgdn", "momentary", sc="view_move_target_Z_neg"),
    **{f"cam_load_{n}": A(f"View {n}", f"f4+np_{n}", sc=f"view_load_view_{n}") for n in range(1, 10)},
    **{f"cam_save_{n}": A(f"Save View {n}", f"f4+np_{n}", "hold", 700, sc=f"view_save_view_{n}") for n in range(1, 10)},

    # --- guarded (hold-to-confirm in the UI) ---
    "exit_seat": A("Emergency Exit", "lshift+u", sc="v_emergency_exit"),
    "eject":     A("Eject", "ralt+y", sc="v_eject"),
}
