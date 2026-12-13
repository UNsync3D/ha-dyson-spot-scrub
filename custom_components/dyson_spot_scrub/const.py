"""Constants for the Dyson Spot+Scrub AI integration."""

DOMAIN = "dyson_spot_scrub"

# Display defaults preserve the current map, except for mode-specific paths.
MAP_RETENTION_DEFAULTS = {
    "map_retention_minutes": 5,
    "map_keep_last": False,
}
MAP_APPEARANCE_DEFAULTS = {
    # MyDyson app colours: vacuum purple, wash blue. The app's legend has no
    # separate vacuum+mop colour, so it defaults to wash blue.
    "map_vacuum_color": [130, 95, 200],
    "map_mop_color": [72, 128, 214],
    "map_combined_color": [72, 128, 214],
    "map_path_width": 3,
    "map_glow_width": 10,
    # Off = monochrome. On = each room's floor, outline, label and legend
    # swatch get a colour, fixed by map ID and room ID. Walls are white with
    # room colours on; path colours are unaffected.
    "map_room_colors": False,
}
# Walls, doors and floor shading (section "Walls and floors"). Defaults are
# the MyDyson app's look. The default grey wall and door colours switch to
# white when Room colors is on or the floor fill is off, so they stay readable.
# Walls, doors, floor shading and keep-out zones: one options section per
# map element. Defaults are the MyDyson app's look. The default grey wall and
# door colours switch to white when Room colors is on or the floor fill is
# off, so they stay readable.
MAP_WALL_SECTIONS = {
    "outside_walls_section": {           # presentation type 0
        "map_wall_style": "solid",
        "map_wall_thickness_cm": 5,
        "map_wall_color": [147, 147, 147],
    },
    "inner_walls_section": {             # type 2: walls between rooms
        "map_inner_wall_style": "solid",
        "map_inner_wall_thickness_cm": 5,
        "map_inner_wall_color": [147, 147, 147],
    },
    "doors_section": {                   # type 1: doors and other openings
        "map_door_style": "dashed",
        "map_door_thickness_cm": 3,
        "map_door_color": [147, 147, 147],
    },
    "floor_section": {
        # Floor shading on/off lives in Visible elements (map_floor_fill), so
        # it can be turned off while the styling sections are hidden.
        "map_floor_color": [18, 18, 20],     # used only with Room colors off
        "map_room_fill_color": [37, 37, 40], # furniture and unreachable areas
    },
    "keepout_section": {
        # Outline style/thickness/colour; the fill is a faint tint of the
        # same colour. Shown or hidden by map_show_restrictions.
        "map_keepout_style": "dashed",
        "map_keepout_thickness_cm": 1,
        "map_keepout_color": [245, 158, 11],
    },
}
MAP_WALL_DEFAULTS = {key: value for section in MAP_WALL_SECTIONS.values()
                     for key, value in section.items()}
# Map styling options are switched off for v2.0.0: the map always uses the
# defaults above (the MyDyson-app look agreed with FutuRazor on #28), the
# sections are hidden from the options screen, and any previously saved
# styling values are ignored. Set to True to bring the options back.
MAP_STYLING_ENABLED = False
MAP_LINE_STYLES = ("solid", "dashed")
MAP_CHOICES = {
    "map_wall_style": MAP_LINE_STYLES,
    "map_inner_wall_style": MAP_LINE_STYLES,
    "map_keepout_style": MAP_LINE_STYLES,
    "map_door_style": MAP_LINE_STYLES,
}
MAP_VISIBILITY_DEFAULTS = {
    "map_show_furniture": False,   # the floor fill shows furniture as grey
    "map_show_room_names": True,
    # On (default): in the centre of each room's walls.
    # Off: names sit where the MyDyson app puts them (nameLocation).
    "map_center_room_names": True,
    "map_show_room_areas": False,
    "map_show_legend": False,
    "map_show_status_areas": False,
    "map_show_perimeter": True,
    "map_show_visited_paths": True,
    "map_show_grid": False,
    "map_show_dock": True,
    "map_show_restrictions": False,   # keep-out zones hidden unless switched on
    "map_show_thresholds": False,
    "map_show_mop_only": False,
    "map_show_vacuum_only": False,
    "map_show_rule_icons": True,    # symbols only; rule polygons keep their own switches
    # Like the MyDyson app: reachable floor dark, the rest of each room grey.
    # Off for overlaying the map on your own floor plan (FutuRazor, #37).
    "map_floor_fill": True,
}
# REST restriction behaviors observed on RB05, 7 December 2026. Each rule type
# has its own visibility switch; the existing keep-out option keeps its meaning.
MAP_RULE_VISIBILITY = {
    "keepOut": "map_show_restrictions",
    "climbObstacle": "map_show_thresholds",
    "brushBarOff": "map_show_mop_only",
    "noMop": "map_show_vacuum_only",
}
# Each rule keeps a remembered custom color and a separate standard-color
# switch. These options remain available while legacy wall styling is hidden.
MAP_RULE_COLOR_OPTIONS = {
    "keepOut": ("map_rule_keepout_use_default_color", "map_rule_keepout_color"),
    "climbObstacle": ("map_rule_threshold_use_default_color", "map_rule_threshold_color"),
    "brushBarOff": ("map_rule_mop_only_use_default_color", "map_rule_mop_only_color"),
    "noMop": ("map_rule_vacuum_only_use_default_color", "map_rule_vacuum_only_color"),
}
MAP_RULE_COLOR_DEFAULTS = {
    key: value for use_default, color in MAP_RULE_COLOR_OPTIONS.values()
    for key, value in ((use_default, True), (color, [245, 158, 11]))
}
MAP_DEFAULTS = {
    **MAP_RETENTION_DEFAULTS,
    "map_transparent_background": False,
    **MAP_APPEARANCE_DEFAULTS,
    **MAP_WALL_DEFAULTS,
    **MAP_VISIBILITY_DEFAULTS,
    **MAP_RULE_COLOR_DEFAULTS,
}
MAP_NUMBER_RANGES = {
    "map_retention_minutes": (0, 60),
    "map_path_width": (1, 15),
    "map_glow_width": (0, 25),
    "map_wall_thickness_cm": (1, 30),
    "map_inner_wall_thickness_cm": (1, 30),
    "map_keepout_thickness_cm": (1, 30),
    "map_door_thickness_cm": (1, 30),
}
MAP_PATH_ACTIONS = {
    "VACUUMING": "map_vacuum_color",
    "MOPPING": "map_mop_color",
    "VACUUMING_AND_MOPPING": "map_combined_color",
}
PLATFORMS = ["vacuum", "binary_sensor", "sensor", "select", "button", "switch", "camera",
             "number", "time", "calendar"]

# Config entry keys
CONF_COUNTRY    = "country"
CONF_AUTH_TOKEN = "auth_token"
CONF_SERIAL     = "serial"
CONF_DEVICE_NAME    = "device_name"
CONF_PRODUCT_TYPE   = "product_type"
CONF_EXPERIMENTAL   = "experimental"   # unknown Dyson robot model, set up on request
CONF_MQTT_PREFIX    = "mqtt_prefix"

# Input validation. The serial and MQTT prefix are interpolated into MQTT
# topics ("{prefix}/{serial}/command"), REST URLs and the HA storage key, so
# anything outside this conservative character set is rejected. In particular
# MQTT wildcards (+ #), "/" and ".." must never reach those places.
SERIAL_PATTERN      = r"[A-Z0-9][A-Z0-9-]{2,31}"
MQTT_PREFIX_PATTERN = r"[A-Za-z0-9_-]{1,32}"
COUNTRY_PATTERN     = r"[A-Z]{2}"

# Persisted room names — cached so switch entities survive HA restarts even
# when MQTT hasn't connected yet (e.g. robot is drying or briefly offline).
CONF_CACHED_ROOMS   = "cached_rooms"
CONF_CACHED_ROOMS_MAP_ID = "cached_rooms_map_id"

# Whether the robot has a mop, learnt from its first full CURRENT-STATE and
# saved so entities are right from start-up (#49). Missing = assume a mop.
# The Dyson R1 Nurovi Dry shares the R2's prefix (RB07) and product type (914),
# so only what the robot reports tells them apart.
CONF_HAS_MOP        = "has_mop"
# CURRENT-STATE fields only robots with a mop report (Spot+Scrub AI and R2 always do).
MOP_STATE_FIELDS = ("hotWaterMop", "hotWaterSwitch", "washMopBeforeClean",
                    "airDryFrequency", "backWashType", "detergent")
MOP_CONSUMABLES = frozenset({"mopRoller", "mopPad", "cleaningSolution"})

# Cleaning mode names (displayed in HA)
# "Room settings" leaves each room's own saved mode alone (no override).
MODE_ROOM_SETTINGS   = "Room settings"
MODE_VACUUM          = "Vacuum"
MODE_VACUUM_AND_MOP  = "Vacuum and Mop"
MODE_MOP             = "Mop"
MODE_VACUUM_THEN_MOP = "Vacuum then Mop"

CLEANING_MODES = [MODE_ROOM_SETTINGS, MODE_VACUUM, MODE_VACUUM_AND_MOP, MODE_MOP,
                  MODE_VACUUM_THEN_MOP]
# For a robot without a mop (Dyson R1 Nurovi Dry, #49).
CLEANING_MODES_NO_MOP = [MODE_ROOM_SETTINGS, MODE_VACUUM]

MODE_TO_INT: dict[str, int] = {
    MODE_VACUUM:          0,
    MODE_VACUUM_AND_MOP:  1,
    MODE_MOP:             2,
    MODE_VACUUM_THEN_MOP: 3,
}

# Default: use each room's saved mode. MODE_TO_INT has no entry for it, so
# MODE_TO_INT.get(mode) gives None, which the start code treats as "don't change".
DEFAULT_MODE = MODE_ROOM_SETTINGS

# Dyson robot product type prefixes / exact codes.
# "804" = Spot+Scrub AI (confirmed from live manifest, Aug 2026)
# "RB0" = other robot vacuum family
# "276", "277" = older robot models
# "914" = Dyson R2 Nurovi Wash+Dry (model RB07-CC, MQTT prefix RB07), from an
#         owner's manifest in thoukydides/matterbridge-dyson-robot#50. Listed so
#         setup finds it; R2 support is not confirmed yet (issue #32).
ROBOT_PRODUCT_PREFIXES = ("RB0", "276", "277", "804", "914")
# Every Dyson robot vacuum so far uses an MQTT prefix "RB" + two digits
# (RB01 360 Eye, RB03 360 Vis Nav, RB05 Spot+Scrub AI, RB07 R2 Nurovi). A device
# with such a prefix but an unknown product type (e.g. an R1 or R3 Nurovi) is
# offered as an experimental robot, so owners can try it and share logs.
EXPERIMENTAL_ROBOT_PREFIX = r"RB\d{2}"
ISSUES_URL = "https://github.com/UNsync3D/ha-dyson-spot-scrub/issues"

# Dock states during which a new station action (empty bin / wash mop) must
# not be sent — the dock is already running one.
DOCK_BUSY_STATES: frozenset[str] = frozenset({"COLLECTING_DUST", "WASHING_MOP", "DRYING_MOP"})


# ── Fault code mapping (hardware-verified, FutuRazor Oct 2026) ─────────────────────
#
# Codes appear in activeFaults[*].faultCode on current firmware. Older captures
# and firmware may use activeFaults[*].faultId instead.
# main /status topic.  Ghost-data codes (2108/2109) that leaked from app
# polling cycles on /status/jdm are intentionally excluded.
#
# 2105 is the normal dock-idle baseline (LOG_ONLY) — excluded from has_fault()
# and active_fault_code() so it never triggers VacuumActivity.ERROR.
# 2103 is informational (dock maintenance log) — not a robot-stopping error.

FAULT_CODE_INFORMATIONAL: frozenset[int] = frozenset({2103, 2105})

# Full verified dictionary from FutuRazor MQTT captures, Oct 2026.
FAULT_CODE_MESSAGES: dict[int, str] = {
    # ── 3-digit codes ─────────────────────────────────────────────────────────────────
    500: "LiDAR sensor obstructed",
    501: "Wheels lifted",
    502: "Battery is low",
    503: "Robot's bin not detected",
    504: "Gyroscopic sensor error",
    507: "Unable to determine position",
    508: "Unable to climb slope",
    509: "Drop sensor obstructed",
    510: "Collision sensor obstructed",
    511: "Unable to return to dock",
    513: "Robot stuck",
    514: "Robot stuck",
    516: "Battery temperature high",
    518: "Battery is low",
    521: "Dock's clean water tank not detected",
    522: "Wet roller not detected",
    560: "Side sweeper stuck",
    561: "Camera obstructed",
    562: "Wall follow sensor obstructed",
    563: "Robot's bin not detected",
    566: "Robot's dirty water tank not detected",
    567: "Brush bar error",
    568: "Left wheel stuck",
    569: "Right wheel stuck",
    570: "Brush bar error",
    572: "Robot stuck",
    581: "Dock's clean water tank empty",
    582: "Dock's dirty water tank full",
    583: "Dock's clean water tank not detected",
    584: "Dock's dirty water tank not detected",
    586: "Robot's dirty water tank full",
    587: "Communication failure",
    591: "Dock's bin full",
    592: "Dock's filter error",
    594: "Unable to empty robot's bin",
    595: "Communication failure",
    596: "Unable to empty robot's bin",
    597: "Unable to empty robot's bin",
    611: "Mapping failed",
    612: "Mapping failed",
    620: "Dock's cleaning solution empty",
    627: "Something went wrong",
    629: "Wet roller not detected",
    630: "Wet roller stuck",
    634: "Unable to return to dock",
    636: "Robot stuck",
    637: "Dock's clean water tank not detected",
    639: "Wet roller not detected",
    645: "Wet roller not detected",
    646: "Wet roller error",
    650: "Robot's dirty water tank not detected",
    # ── 4-digit codes ─────────────────────────────────────────────────────────────────
    2000: "Dock's bin full",
    2003: "Unable to start scheduled clean",
    2007: "Mapping failed",
    2012: "Unable to reach area",
    2103: "Self-cleaning finished — check dock",   # informational; see FAULT_CODE_INFORMATIONAL
    2119: "Unable to start scheduled clean",
    2123: "Dock's clean water pump error",
    2124: "Dock's dirty water pump error",
    2125: "Robot not charging",
    2126: "Robot not charging",
    2131: "Battery temperature too low",
    2132: "Battery temperature too high",
    2133: "Battery temperature too low",
    # Spot+Scrub app messages confirmed by FutuRazor, 26 Nov 2026.
    2509: "Robot is not level. Place it on a level surface before continuing.",
    2510: "Robot lifted. Place it on the floor before continuing.",
    # R1 Nurovi Dry, ithinkihaveacat's capture with the robot's messages (#79, 9 Dec 2026).
    4205: "Robot in restricted area. Move it to another location to continue.",
    4206: "Unable to reach area",
    5007: "Unable to find dock, returning to starting point",
    # 5005: the R1 Nurovi Dry stopped off the dock after heading back to it,
    # twice in one run (Fonsos's capture on #31, 14 Nov 2026). USER_CONTINUE.
    5005: "Couldn't return to the dock",
    # ── 5-digit codes (R2 Nurovi) ─────────────────────────────────────────────────────
    # 22011: raised when a mopping clean starts with the dock's clean-water
    # tank removed (nordlead3's R2 capture, Nov 2026). USER_CONTINUE.
    22011: "Dock's clean water tank not detected",
}
