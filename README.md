<p align="center">
  <img src="docs/images/integration-banner.svg" alt="Dyson Spot+Scrub AI — a Home Assistant integration, with R2 Nurovi support" width="1100">
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=UNsync3D&amp;repository=ha-dyson-spot-scrub&amp;category=integration">
    <img src="https://my.home-assistant.io/badges/marketplace_repository.svg" alt="Open in Home Assistant Marketplace">
  </a>
</p>

<p align="center">
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Default-41BDF5" alt="Listed in HACS default"></a>
  <a href="https://github.com/UNsync3D/ha-dyson-spot-scrub/releases/latest"><img src="https://img.shields.io/github/v/release/UNsync3D/ha-dyson-spot-scrub?label=release&amp;color=825fc8" alt="Latest release"></a>
  <a href="https://github.com/UNsync3D/ha-dyson-spot-scrub/actions/workflows/validate.yml"><img src="https://github.com/UNsync3D/ha-dyson-spot-scrub/actions/workflows/validate.yml/badge.svg?branch=main" alt="Validation status on main"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/UNsync3D/ha-dyson-spot-scrub?color=4880d6" alt="MIT licence"></a>
</p>

A custom Home Assistant integration for Dyson's robot vacuums: the **Dyson Spot+Scrub AI**, the **Dyson R2 Nurovi Wash+Dry**, the **Dyson R1 Nurovi Dry** and the **Dyson R3 Nurovi Spot+Scrub UV**. It connects through Dyson's cloud, the same way the MyDyson app does. The robot pushes status updates to Home Assistant over MQTT as they happen, so there's no constant polling. The robot doesn't accept local connections, so an internet connection is required.

### Supported robots

| Robot | Status |
|---|---|
| **Dyson Spot+Scrub AI** | Supported and tested on hardware |
| **Dyson R2 Nurovi Wash+Dry** | Supported, built from real R2 logs; owner testing welcome ([#32](https://github.com/UNsync3D/ha-dyson-spot-scrub/issues/32)) |
| **Dyson R1 Nurovi Dry** | Supported as a vacuum-only robot, built from real R1 logs and tested by an owner ([#31](https://github.com/UNsync3D/ha-dyson-spot-scrub/issues/31)) |
| **Dyson R3 Nurovi Spot+Scrub UV** | Supported: the same model as the Spot+Scrub AI (804), confirmed by an owner in the US ([#33](https://github.com/UNsync3D/ha-dyson-spot-scrub/issues/33)) |

Other Dyson robots can still be added as **experimental** during setup. To help support one, open a new issue with a debug log from one clean; [these steps](https://github.com/UNsync3D/ha-dyson-spot-scrub/issues/30) show how to capture it.

A robot without a mop is recognised from its first status report. Home Assistant then reloads the integration once and hides the mop controls: station settings, Wash Mop and Dry Mop, the mop consumable, mop drying, and each room's Water Level. The cleaning modes become **Room settings** and **Vacuum**.

---

## Screenshots

<table>
  <tr>
    <td align="center" width="42%"><img src="docs/images/floor-map.png" alt="Floor Map camera: a kitchen being washed (blue, with a glow) after the living room was vacuumed (purple), with the robot marker and centred room names" width="360"><br>The live floor map, in the MyDyson app's style</td>
    <td align="center" width="58%"><img src="docs/images/planner-wide.png" alt="Dyson Cleaning Planner Card, Modern layout: numbered room order beside each room's cleaning settings" width="460"><br>Planning a clean with FutuRazor's card</td>
  </tr>
</table>

<table>
  <tr>
    <td align="center"><img src="docs/images/planner-narrow.png" alt="The planner card on a phone, with settings expanded inside a room" width="170"><br>On a phone</td>
    <td align="center"><img src="docs/images/station-settings.png" alt="Station switches, preferences and the Empty, Wash and Dry dock buttons" width="330"><br>Station settings</td>
    <td align="center"><img src="docs/images/consumables.png" alt="Consumable remaining-life bars and cleaning solution status" width="330"><br>Consumables</td>
  </tr>
</table>

<sub>Card screenshots by <a href="https://github.com/FutuRazor">@FutuRazor</a>, from the <a href="https://github.com/FutuRazor/dyson-cleaning-planner-card">Dyson Cleaning Planner Card</a>. The floor map shows an example clean.</sub>

---

## Dashboard card: Dyson Cleaning Planner Card

This integration and **[FutuRazor's Dyson Cleaning Planner Card](https://github.com/FutuRazor/dyson-cleaning-planner-card)** are designed to work together. The integration connects Home Assistant to your robot and provides its entities and actions; the card turns them into one dashboard view built for the Spot+Scrub AI:

- **Plan a clean:** pick rooms, choose each room's settings and start, all in one place.
- **Clean a zone:** draw a rectangle on the map, move, resize or rotate it, and clean just that area (Spot+Scrub AI).
- **Follow the session:** see the cleaning status, the selected rooms and the live map.
- **No YAML needed:** select your Dyson vacuum in the card editor, and its rooms and supported controls are detected automatically.

The card needs **v1.5.0 or newer** of this integration, and zone cleaning (card v1.4.0) needs **v2.1.0 or newer**. It's in the HACS default list: on Home Assistant 2026.11 or newer, go to **Settings → Marketplace** and search for **Dyson Cleaning Planner Card**; on older versions, search for it in **HACS**. No custom repository or link is needed. The [card's README](https://github.com/FutuRazor/dyson-cleaning-planner-card#installation) has the details. You can also [try the interactive preview](https://futurazor.github.io/dyson-cleaning-planner-card/preview/index.html), which uses simulated data.

The card is developed and maintained by **[@FutuRazor](https://github.com/FutuRazor)**, who has also contributed much of this integration: zone cleaning, the station controls, consumable sensors, mop drying controls, start readiness checks, map display options and card actions, along with extensive hardware testing, MQTT captures (including the robot settings) and code reviews. Thank you, FutuRazor! Please report card issues in the [card's repository](https://github.com/FutuRazor/dyson-cleaning-planner-card/issues).

---

## Features

**Robot**

| Entity | Type | Notes |
|---|---|---|
| Robot vacuum | `vacuum` | Start (whole home), pause, resume, stop, return to dock, suction power |
| Vacuum Mode | `select` | Room settings (default), or one mode for every room: Vacuum, Vacuum and Mop, Mop, or Vacuum then Mop. See [Cleaning modes](#cleaning-modes) |
| Vacuum Start | `button` | Cleans the rooms selected with the room switches, one at a time, returning to the dock between rooms. With none selected, cleans the whole home |
| Clean Whole Home | `button` | **Experimental.** The same clean as the button on the robot (Spot+Scrub AI). See [Actions](#actions) |
| Floor Map | `camera` | Live map of rooms, the cleaned path and the robot |
| Battery | `sensor` | Battery percentage |
| Current room | `sensor` | The room the robot is in, Docked on the dock (state `docked`). See [Current room](#current-room) |
| Docked, Charging, Fault | `binary_sensor` | Robot on the dock, battery charging, error reported |

**Rooms** (one set per room on the current map)

| Entity | Type | Notes |
|---|---|---|
| *Room name* | `switch` | Chooses whether the next **Start** cleans this room. Nothing is sent to the robot until you start |
| *Room name* Cleaning Mode, Cleaning Strategy, Water Level, Clean Repetitions | `select` | The room's saved settings, as in the MyDyson app |

**Dock and station** (robots with a mop: not the R1)

| Entity | Type | Notes |
|---|---|---|
| Empty Bin, Wash Mop, Dry Mop | `button` | Dock actions. Available only while the robot is on the dock between cleans and the dock is idle |
| Hot water mopping, Hot water self-cleaning, Extended roller preparation, Cleaning solution | `switch` | Station settings (no cleaning solution on the R2) |
| Self-cleaning frequency, Roller drying duration | `select` | Station settings (drying: 3–5 hours on the Spot+Scrub AI, 2–4 hours on the R2) |
| Mop drying time remaining | `sensor` | Countdown while the mop is drying |
| Consumable usage, Cleaning solution | `sensor` | See [Consumables](#consumables) |

**Robot settings** (every model, including the R1)

| Entity | Type | Notes |
|---|---|---|
| Voice prompts, Child lock, Do not disturb | `switch` | As in the MyDyson app's robot settings |
| Volume | `number` | Voice and sound volume, 0–100 % in steps of 10 |
| Do not disturb start, Do not disturb end | `time` | Quiet hours. Changing one keeps the other and the on/off setting |

**Schedules** (the cleaning schedules saved on the robot, see [Schedules](#schedules))

| Entity | Type | Notes |
|---|---|---|
| Schedule *time days* | `switch` | One per schedule, e.g. *Schedule 10:00 Tue, Thu*: turns it on or off, as in the MyDyson app (Spot+Scrub AI) |
| Schedules | `sensor` | How many schedules the robot has, with the details of each in its `schedules` attribute |
| Cleaning schedule | `calendar` | Each schedule that is on, as a weekly event |

### When a clean can start

A new clean only starts when the robot is ready: not while it's cleaning or paused, on its way back, mapping, or while the dock is washing the mop or emptying the bin. Mop drying is the exception: starting a clean stops the drying first, as the MyDyson app does. Start on a paused clean resumes it.

### Consumables

The usage sensors show how much of each part's life is **used** (the MyDyson app shows what's **left**, so 2% here is 98% in the app):

- **Spot+Scrub AI:** brush bar, mop roller, side brushes, robot filter and dock filter, plus **Cleaning solution** (OK or Refill required).
- **R2 Nurovi Wash+Dry:** brush bar, **mop pad**, side brushes, robot filter and dock filter. The R2 has no cleaning solution.
- **R1 Nurovi Dry:** brush bar, side brushes, robot filter and dock filter.

### Mop drying

While the dock dries the mop, **Mop drying time remaining** counts down, using times reported by the robot about once a minute. The `dyson_spot_scrub.cancel_drying` action, or the card's Cancel drying button, stops it.

### Current room

The robot doesn't report which room it's in, so the integration works it out from its position on the map and the room outlines. The **Current room** sensor shows the room's name, as on the room entities, while the robot is off the dock, and **Docked** on the dock, in your language (the state itself is `docked`; it was `Docked` in v2.1.0, so update any automation that checks for it). It updates about once a second while the robot moves, and the vacuum has the same value as its `current_room` attribute.

Right after leaving the dock, while the robot is still finding its position, it shows the room the dock is in. Near a doorway it keeps the room the robot was in until the robot is properly inside the next one, so it doesn't flicker. It needs the map's room outlines: it fetches the map once if the Floor Map hasn't already.

For example, to light the room the robot is cleaning:

```yaml
automation:
  - alias: "Light the room the robot is in"
    triggers:
      - trigger: state
        entity_id: sensor.dyson_robot_current_room   # use your Current room sensor
        to: "Kitchen"
    actions:
      - action: light.turn_on
        target:
          entity_id: light.kitchen
```

### Schedules

Schedules made in the MyDyson app are saved on the robot, and it starts them itself, even when Home Assistant is off. Home Assistant shows them and, on the Spot+Scrub AI, can turn them on and off, create, change and delete them.

**How Home Assistant knows them:** the robot only says how many schedules it has, not what they are. Home Assistant learns each schedule when it sees the MyDyson app (or Home Assistant itself) save it, and keeps a copy. So a schedule made **before you installed v2.2.0**, or while Home Assistant was off, isn't known yet: the **Schedules** sensor then shows `in_sync: false` and how many are `unknown`. To fix it, open each schedule in the MyDyson app and save it once (or turn it off and on again).

The **Schedules** sensor's `schedules` attribute lists each known schedule: `schedule_id`, `enabled`, `days` (`mon` to `sun`), `time`, `room_ids` and `rooms` in the order they're cleaned, and `room_settings`: each of those rooms' settings in this schedule, keyed by room ID, with the same labels `set_schedule` takes. Each schedule keeps its own room settings, separate from the rooms' settings in Home Assistant and the app.

With saved-map selection, the Schedules sensor and calendar follow the selected map. Counts and synchronization checks are maintained per map, while orders for other maps remain stored. The sensor exposes the active `map_id` and `known_all_maps`; individual schedule switches also expose `map_id` and become unavailable on another map without changing their stored on/off state. Select a schedule's map before creating or changing it. See [map selection and schedules](docs/MAP_SWITCHING.md#schedules-on-multiple-maps).

The calendar shows each clean as an hour long, since the robot doesn't say how long a clean will take. Like the app, Home Assistant won't save two schedules that are on and start at the same time on the same day within the selected map.

Creating, changing and deleting are captured from the app on the Spot+Scrub AI only. On the R1 and R2 Nurovi, schedules are shown but can't be changed from Home Assistant yet: a debug log of the app saving a schedule would let us add them ([#67](https://github.com/UNsync3D/ha-dyson-spot-scrub/issues/67)).

### Saved-map selection

The Spot+Scrub AI and the R1 Nurovi have a **Map** select for displaying and switching existing saved maps (the R1 from an owner's capture, #79; the R2 shares its protocol but isn't confirmed yet). The list follows changes made in MyDyson and refreshes after reconnect and periodically. Switches wait for robot confirmation; creation, editing and deletion remain in MyDyson. Existing room entities stay in place during normal switches. See [saved-map selection](docs/MAP_SWITCHING.md) for the HA/card interface, commands, tests and remaining live checks. Cleanup of room entities belonging to deleted maps is a separate follow-up.

The Lovelace card shows its switch button only with at least two valid options; the integration select remains present with one map. Room data is refreshed after mapping. A map with unresolved room data reports an empty list instead of the previous map's rooms, and metadata can establish room names/entities before their cleaning settings arrive.

### Floor Map

The Floor Map camera entity draws a live PNG in the style of the MyDyson app:

- **Rooms:** walls, doors and room dividers from your Dyson map, with the floor the robot can reach shaded dark and the rest of each room grey.
- **Cleaned path:** smooth lines, purple for vacuuming and blue with a soft glow for mopping. Travel between areas isn't drawn.
- **Robot:** seen from above, with a green beam showing which way it's heading. Its front bumper shows what it's doing: the path colour while vacuuming or mopping, light grey when paused or between areas, and red when it reports a fault.
- **Dock and room names:** names are centred in each room by default.

The map refreshes about every 5 seconds while the robot is cleaning, and every 60 seconds otherwise. After a clean, the last map is kept for 5 minutes by default.

**Map options** (the integration's **Configure** dialog):

- **Retention:** how long the finished map stays (0–60 minutes), or keep the last map until the next clean.
- **Transparent background:** for laying the map over your own floor plan.
- **Appearance:** path colours for vacuum, mop and vacuum-and-mop, path and glow width, and per-room colours.
- **Visible elements:** furniture, room names (and **Center room names**, or Dyson's positions), room areas, legend, cleaning status, walls, floor outlines, grid, dock, keep-out zones, threshold crossing rules, wash-only zones, vacuum-only zones, and **Show floor shading**.

Map rules have four independent visibility switches. Each visible rule has a
tinted polygon, a dashed outline and a matching symbol: a ban symbol for keep
out, a robot on a ramp for threshold crossing, a water drop for wash only, and
a crossed-out mop roller for vacuum only. The existing keep-out switch still
controls only keep-out zones. All four rule types default to hidden; existing
saved keep-out visibility is preserved. Hidden rules still contribute to the
map extent, so switching their visibility does not move the image or change
the pixel-to-metre calibration. These controls affect the camera image only.

**Show rule icons**, immediately below the four rule visibility switches, controls the
symbols independently of their polygons. It is enabled by default. Turn it
off to keep visible rule areas and outlines while hiding all rule symbols.

The separate, initially collapsed **Rule colors** section contains **Use default
color** and a native RGB picker for each type. Standard mode is on initially and preserves the existing
amber appearance. To customize a type, turn its standard-color switch off,
choose a color and save. The outline, fill tint and symbol background use
that color. Enable standard mode to restore the usual appearance; the custom
choice remains saved for later. Other rule types keep their own settings.
Symbols use light or dark ink to stay readable on the selected background.
The visibility switches remain in **Visible elements**. Moving the color
fields into their own section preserves all previously saved option values.

### Cleaning modes

The **Vacuum Mode** select decides the mode for cleans started from Home Assistant (the vacuum's Start, the Vacuum Start button and the `clean_room` / `clean_rooms` actions):

- **Room settings** (the default): each room is cleaned with the mode saved for it in the MyDyson app.
- **Any other mode**: every room being cleaned uses that mode, and it's saved as the room's mode, as when you change it in the app.

The choice resets to Room settings when Home Assistant restarts. The [Dyson Cleaning Planner Card](#dashboard-card-dyson-cleaning-planner-card) and `start_rooms_with_settings` always use the room settings they send.

| Mode | What the robot does |
|---|---|
| Room settings | Each room's own saved mode |
| Vacuum | Suction only |
| Vacuum and Mop | Both simultaneously |
| Mop | Wet mopping only |
| Vacuum then Mop | Full vacuum pass, then full mop pass |

### Actions

| Action | What it does |
|---|---|
| `dyson_spot_scrub.clean_room` | Cleans one room, by name, using the Vacuum Mode |
| `dyson_spot_scrub.clean_rooms` | Cleans several rooms one at a time, using the Vacuum Mode |
| `dyson_spot_scrub.save_room_settings` | Saves several rooms' settings at once, without starting |
| `dyson_spot_scrub.start_rooms_with_settings` | Starts the given rooms with the given settings (each room keeps its own mode) |
| `dyson_spot_scrub.clean_zone` | Cleans one rectangle on the map with its own settings (Spot+Scrub AI) |
| `dyson_spot_scrub.clean_whole_home` | **Experimental.** Starts the same clean as the button on the robot (Spot+Scrub AI) |
| `dyson_spot_scrub.cancel_drying` | Stops mop drying |
| `dyson_spot_scrub.skip_current_room` | Skips the room being cleaned, as the MyDyson app's "Skip current room"; skipping the last room ends the clean (confirmed on the Spot+Scrub AI) |
| `dyson_spot_scrub.set_schedule` | Creates a cleaning schedule on the robot, or changes one (Spot+Scrub AI) |
| `dyson_spot_scrub.delete_schedule` | Deletes a cleaning schedule from the robot (Spot+Scrub AI) |

The room select entities save each change straight away. `save_room_settings` saves a batch in one go, using stable room IDs and the same option labels as the select entities:

```yaml
action: dyson_spot_scrub.save_room_settings
data:
  entity_id: vacuum.dyson_spot_scrub
  room_settings:
    "12":
      cleaning_mode: Vacuum then Mop
      cleaning_strategy: Auto
      water_level: Medium
      mop_repetitions: Two Passes
```

`mop_repetitions` sets the room's **Clean Repetitions** select (one or two passes). Despite its field name, the second pass also applies to vacuum-only cleans.

`start_rooms_with_settings` saves the supplied settings, then starts the rooms in one clean. The rooms are sent in the order given, but Dyson's protocol calls this list `unorderedZones`, so the robot may choose its own order.

```yaml
action: dyson_spot_scrub.start_rooms_with_settings
data:
  entity_id: vacuum.dyson_spot_scrub
  room_ids: ["12", "10"]
  room_settings:
    "12":
      cleaning_mode: Vacuum then Mop
```

`clean_zone` cleans one rectangle, like the MyDyson app's **Target** mode: the [Dyson Cleaning Planner Card](https://github.com/FutuRazor/dyson-cleaning-planner-card) lets you draw it on the map. The rectangle is in robot coordinates (metres), on the map the robot is using now. Optional settings are `clean_type` (`vacuum`, `vacuumAndMop`, `mop`, `vacuumThenMop`), `cleaning_strategy` (`auto`, `boost`, `quiet`, `quick`), `water_level` (`veryLow`, `low`, `medium`, `high`) and `mop_passes` (1 or 2; 2 repeats the clean for every cleaning mode). Room settings aren't changed. See [zone cleaning](docs/ZONE_CLEANING.md) for the details and the map calibration the card uses.

```yaml
action: dyson_spot_scrub.clean_zone
data:
  entity_id: vacuum.dyson_spot_scrub
  map_id: "1234567890"
  rectangle: [-1.5, 0.5, 1.0, 2.5]
  clean_type: vacuumAndMop
  water_level: medium
```

`clean_whole_home` is **experimental**. It starts the same clean as pressing the button on the robot, and the robot reports it the same way. It doesn't change any room settings. What that clean covers isn't confirmed yet: it may clean every room with its saved settings, or repeat the last clean the robot ran. Until that's tested, use **Vacuum Start** with no rooms selected to be sure every room is cleaned. It's also available as the **Clean Whole Home** button, on the Spot+Scrub AI only; on the Dyson R2 Nurovi Wash+Dry it isn't offered yet.

```yaml
action: dyson_spot_scrub.clean_whole_home
data:
  entity_id: vacuum.dyson_spot_scrub
```

`set_schedule` creates a schedule when there's no `schedule_id`: it needs `days`, a `time` and `room_ids` (in cleaning order), and starts from the rooms' current settings, with any `room_settings` you give for this schedule only. With a `schedule_id` it changes that schedule, and anything you leave out stays as it is. It returns the schedule, including its new `schedule_id`. `enabled: false` saves it switched off.

```yaml
action: dyson_spot_scrub.set_schedule
data:
  entity_id: vacuum.dyson_spot_scrub
  days: [mon, wed, fri]
  time: "10:00"
  room_ids: ["12", "13"]
  room_settings:
    "13":
      cleaning_mode: Vacuum then Mop
response_variable: result
```

```yaml
action: dyson_spot_scrub.delete_schedule
data:
  entity_id: vacuum.dyson_spot_scrub
  schedule_id: 1585487491
```

### For dashboard card developers

The vacuum entity's `fault` is in Home Assistant's language, with `fault_code` for automations, and `last_fault` (`code`, `message`, `time`) keeps the latest real fault for ten minutes after the robot stops reporting it, so a brief one, like the dock failing to empty the bin, isn't missed. The vacuum entity exposes `ready_to_start` (true/false) and `start_block_reason` (a reason code, or `null` when ready), so a card can disable Start and say why; Home Assistant enforces the same rule. While drying, it also exposes `drying_total_seconds`, `drying_remaining_seconds` and `drying_updated_at` (when the last timing report arrived), so a card can show progress as `(total - remaining) / total`. The dock state, not a zero countdown, decides whether drying is active. The Floor Map camera exposes `robot_bumper_color` (for example `"#825fc8"`): the robot's bumper colour on the map, so a card drawing its own robot can match it, and `cleaning_path_colors`: the path colour for each cleaning action (`VACUUMING`, `MOPPING`, `VACUUMING_AND_MOPPING`), from the map options, also while idle. It also has `room_areas` for the active map: `map_id`, `unit` (`m²`) and `rooms`, each room's floor area keyed by room ID, with the robot's own precision, for cleaning-time estimates. More detail: [start readiness](docs/START_READINESS.md) and [consumable sensors](docs/CONSUMABLES.md).

For schedules, the **Schedules** sensor's `schedules` attribute lists each known schedule (see [Schedules](#schedules)), `in_sync` and `unknown` say whether the robot has any Home Assistant hasn't seen, and `can_change` whether this model can save them. `set_schedule` returns the saved schedule, so a card can save the current room selection and settings as a new schedule and learn its `schedule_id`.

### Languages

The integration follows your Home Assistant language in **English**, **Dutch**, **German** and **French**: setup and options screens, error messages, action descriptions and entity names (for example *Huidige kamer*, *Aktueller Raum* or *Pièce actuelle* for Current room).

- **Option labels stay in English**, such as *Vacuum* or *Two Passes*. Automations, the dashboard card and the actions use them as values.
- **Room names** come from the MyDyson app. A room given one of the app's standard types (Kitchen, Living Room, Bedroom…) is stored by Dyson in English, so entity names show it in your language, as the app does: *Keuken*, *Keuken waterniveau*. Rooms you named yourself keep your name. Actions, automations and the dashboard card still use the room's English name (`Kitchen`), which is what the vacuum's `rooms` attribute lists.
- **Room entities are named after the room** (*Kitchen*, *Kitchen Water Level*), and the robot and station settings (child lock, voice prompts, Do Not Disturb, hot water, drying, self-cleaning) are under **Configuration** on the device page, so the rooms stay together under **Controls**. Before v2.1.1 room names started with *Room*. Configuration entities aren't added to auto-generated dashboards; add any you use by hand.
- **Entity IDs don't change** on an existing install. On a **new** install, Home Assistant creates entity IDs from the names in your language, so a Dutch install gets IDs like `sensor.dyson_huidige_kamer`. The examples in this README use English IDs: use yours instead.

---

## Requirements

- Home Assistant **2025.1** or newer
- The robot already registered in the **Dyson app**
- Your **Dyson account email and password**, with access to the email inbox for a one-time code — or, alternatively, a Dyson **bearer token** (see [Getting a bearer token](#getting-a-bearer-token))
- Your Dyson account's **country code** (see [Country codes](#country-codes)); the token method also needs the robot's **serial number**

---

## Installation

The integration is listed in HACS, so there's no repository to add by hand.

### Option A — Marketplace (Home Assistant 2026.11 or newer, recommended)

1. Go to **Settings → Marketplace**, or select the **Open in Home Assistant Marketplace** button at the top of this page.
2. Search for **Dyson Spot+Scrub AI**, open it and select **Install**.
3. Restart Home Assistant, then continue with [Setup](#setup).

### Option B — HACS (Home Assistant 2026.10 or older)

1. Open **HACS** and search for **Dyson Spot+Scrub AI**.
2. Open it and select **Download**.
3. Restart Home Assistant, then continue with [Setup](#setup).

> **Already installed it from a custom repository or link?** You don't need to do anything: updates keep arriving as before.

### Option C — Manual

Copy the `custom_components/dyson_spot_scrub/` folder into your HA config directory:

```
<config>/custom_components/dyson_spot_scrub/
```

Restart Home Assistant.

---

## Setup

1. Go to **Settings → Devices & Services → Add Integration**
2. Search for **Dyson Spot+Scrub AI**
3. Choose how to sign in:
   - **Log in with Dyson account (email + OTP)** — see [Email login](#email-login) below
   - **Enter a bearer token directly** — see [Getting a bearer token](#getting-a-bearer-token)
4. The integration finds the robot(s) on your account and creates their entities

### Country codes

Enter the two-letter code of the country your Dyson account was created in, which is usually where you bought the robot. It must match the account, or sign-in fails. Setup suggests your Home Assistant country.

| Region | Codes |
|---|---|
| Oceania | `AU` Australia, `NZ` New Zealand |
| UK and Ireland | `GB` United Kingdom (not `UK`), `IE` Ireland |
| North America | `US` United States, `CA` Canada, `MX` Mexico |
| Western Europe | `DE` Germany, `AT` Austria, `CH` Switzerland, `FR` France, `BE` Belgium, `NL` Netherlands, `LU` Luxembourg, `IT` Italy, `ES` Spain, `PT` Portugal |
| Northern and Eastern Europe | `SE` Sweden, `NO` Norway, `DK` Denmark, `FI` Finland, `PL` Poland, `CZ` Czechia |
| Asia | `JP` Japan, `KR` South Korea, `SG` Singapore, `MY` Malaysia, `HK` Hong Kong, `TW` Taiwan, `IN` India |
| Middle East | `AE` United Arab Emirates, `SA` Saudi Arabia, `IL` Israel |

Any other two-letter country code works too. Accounts in mainland China (`CN`) use a separate Dyson service and haven't been tested.

### Email login

The integration signs in the same way the MyDyson iOS app does:

1. Enter your Dyson account **email**, **password** and **country code**.
2. The integration checks that your account is active and uses email codes, then Dyson emails you a **6-digit code**. If the account isn't reported as active, it stops here and no code is requested.
3. Enter the code. Dyson checks your **password and the code together** at this step, then the integration fetches your robots and sets them up.

Your password is only used for this sign-in and is not stored; Home Assistant keeps only the resulting token, as with the token method.

**If the code is rejected:**

- **Check your password first.** Dyson only checks the password at the last step, after the code has been emailed, and it gives the same rejection for a wrong password, a wrong code and a locked account.
- The code screen then shows a **password** field. Correct the password there and resubmit the **same code** — no new email is needed. Leave the field blank to keep the password you entered before.
- **After two rejections in a row, stop.** The integration pauses sign-in attempts for that email for 15 minutes, because repeated attempts can get a Dyson account temporarily locked. If codes keep being rejected with the right password, wait several hours or contact Dyson support rather than retrying.

Logging in here doesn't sign you out of the MyDyson app: each login gets its own token. Questions and reports: [issue #25](https://github.com/UNsync3D/ha-dyson-spot-scrub/issues/25).

---

## Getting a bearer token

Only needed if you choose the token method instead of [Email login](#email-login). The easiest way to get your Dyson bearer token is to intercept the Dyson app's network traffic using **Proxyman** on a Mac with your iPhone on the same Wi-Fi network. This takes about 5 minutes.

<details>
<summary>Show the Proxyman steps</summary>

### Step 1 — Install Proxyman on your Mac

Download and install [Proxyman](https://proxyman.io) (free tier is sufficient). Launch it.

### Step 2 — Install the Proxyman certificate on your iPhone

1. In Proxyman, go to **Certificate → Install Certificate on iOS → Physical Device**
2. Follow the on-screen instructions — this involves visiting a URL on your iPhone and installing a profile
3. On your iPhone, go to **Settings → General → VPN & Device Management** and trust the Proxyman certificate
4. Then go to **Settings → General → About → Certificate Trust Settings** and toggle the Proxyman root CA to fully trusted

### Step 3 — Configure your iPhone's proxy

1. On your iPhone, go to **Settings → Wi-Fi** and tap the ℹ️ next to your current network
2. Scroll down to **HTTP Proxy** → **Configure Proxy → Manual**
3. Set **Server** to your Mac's IP address (shown in Proxyman's title bar) and **Port** to `9090`

### Step 4 — Capture the token

1. Open the **Dyson app** on your iPhone and log in (or pull down to refresh if already logged in)
2. In Proxyman on your Mac, look for requests to `appapi.cp.dyson.com`
3. Click on any of those requests and open the **Request** tab
4. Find the **Authorization** header — its value will look like:

   ```
   Bearer XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX-1
   ```

5. Copy everything **after** the word `Bearer ` (including the long hex string and the `-1` suffix)

### Step 5 — Paste into Home Assistant

Use this token in the **Enter a bearer token directly** step of the integration setup. Tokens are long-lived — you should only need to do this once.

> **After setup:** Remove the proxy from your iPhone's Wi-Fi settings so normal traffic isn't routed through your Mac.

</details>

---

## How it works

1. **Authenticate**: email login or a pasted token gives a bearer token, which is stored in HA's config entry — your Dyson password is never stored.
2. **IoT credentials**: when it starts or reconnects, the integration fetches short-lived MQTT credentials for your robot from Dyson's cloud.
3. **MQTT**: the integration then connects to Dyson's cloud MQTT broker over a WebSocket, as the MyDyson app does. Commands go out and status updates arrive over this connection as they happen. The floor map comes from Dyson's cloud separately: about every 5 seconds while cleaning, and every 60 seconds otherwise.
4. **Auto-recovery**: if the MQTT connection drops, the integration automatically fetches fresh credentials and reconnects with exponential backoff (15 s → 30 s → 60 s → 120 s).

---

## Troubleshooting

### Integration not found after install
Restart Home Assistant after installing. For a manual install, make sure the folder is named exactly `dyson_spot_scrub` inside `custom_components/`.

### Can't find it when searching in HACS or the Marketplace
New listings can take a few hours to appear. In HACS, select **⋮ → Update information** and search again.

### Bearer token is rejected
- Make sure you copied the full token value — it should be 65+ characters ending in `-1` or similar
- If a token stops working, sign in again with [Email login](#email-login), or capture a fresh token with Proxyman

### Floor map is blank or shows an error
- The map needs a saved floor map: let the robot map your home in the MyDyson app first
- Check the HA logs for `dyson_spot_scrub` errors — the map entity logs rendering failures at `WARNING` level

### Search continues after Pause → Home on a map without a station

On a saved map without a charging station, **cleaning → Pause → Home** can leave the robot repeatedly trying to locate itself or find a station. This is known Dyson behavior also observed in the original MyDyson app.

To end the search:

1. Pause the robot.
2. Place it manually on the charging station.

The maintainer confirmed that this ends the search. See [stationless-map troubleshooting](docs/MAP_SWITCHING.md#stationless-home-troubleshooting) for the tested sequence.

### Placement warnings 2509 and 2510 remain after putting the robot down

| Code | Meaning and action |
| --- | --- |
| 2509 | Robot is not level: place it on a level surface before continuing. |
| 2510 | Robot lifted: place it on the floor before continuing. |

The updated development branch supplies these descriptions and permits a new request for a retained `USER_CONTINUE` placement warning while the robot reports an idle state, including off the dock. The warning remains visible until the robot clears it. Active cleaning, return, pause and other fault/state checks still apply. See [placement-fault readiness](docs/START_READINESS.md#retained-placement-faults-on-a-stationless-floor).

### Robot shows as Unavailable
Either the connection to Dyson's cloud dropped, or Dyson reports the robot itself as offline (for example, it's off Wi-Fi or switched off). The integration recovers from both on its own: it reconnects automatically, and while the robot is offline it asks for its status once a minute. If the robot shows as online in the MyDyson app but stays unavailable here, reload the integration from **Settings → Devices & Services**.

### Email login code is rejected
See [Email login](#email-login): check the password first, correct it on the code screen and resubmit the same code, and stop after two rejections.

### "Cannot connect" during setup
Dyson's cloud API may be temporarily unavailable. Wait a few minutes and try again.

### Reporting a problem
Open an [issue](https://github.com/UNsync3D/ha-dyson-spot-scrub/issues) with a debug log: go to **Settings → Devices & services → Dyson Spot+Scrub AI → ⋮ → Enable debug logging**, reproduce the problem, then **Disable debug logging** to download the log. Remove your robot's serial number before posting. Passwords, tokens and the robot's local password are already hidden.

---

## Development

```bash
# Clone
git clone https://github.com/UNsync3D/ha-dyson-spot-scrub
cd ha-dyson-spot-scrub

# Symlink into your local HA dev instance
ln -s $PWD/custom_components/dyson_spot_scrub \
      ~/.homeassistant/custom_components/dyson_spot_scrub
```

Run the tests with `python -m unittest discover -s tests`. Pull requests are welcome; please open an issue before starting significant work so we can coordinate.

---

---

## Licence

MIT
