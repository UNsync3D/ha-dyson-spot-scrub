# Saved-map selection

Home Assistant selects existing maps on the Spot+Scrub AI (RB05) and, since v2.3.2, the R1 Nurovi (RB07): ithinkihaveacat's R1 capture of 9 December 2026 (#79) showed the same `get_map_list` / `set_cur_map` replies and `prop.get current_map_id`. The R2 Nurovi shares the RB07 prefix but isn't confirmed. Map creation, deletion, renaming and editing remain in MyDyson.

## Home Assistant interface

- Entity: a select on the robot's device, unique ID `<serial>_active_map`.
- Name: Map (translated in English, German, Dutch and French).
- Options: saved map names. Duplicate names gain ID-based labels; identities remain the persistent map IDs.
- State: the option matching the robot's reported `persistentMapId`, not an optimistic selection.
- Attributes: `maps` (objects with string `map_id`, `name`, `option`), `map_id` (current string ID or null), `can_change` (Boolean) and `switching` (Boolean).
- Action: standard `select.select_option`, targeting this select and an option from its current options list.

The Lovelace Cleaning Planner uses this registry identity on the configured robot, and displays a map menu only when the select has at least two valid options. Shrinking the list to one closes the menu and hides the button; another reported map restores the button. The integration select remains present with a single option. The card waits for both the select and vacuum's `map_id` to agree. Older integration builds keep their existing card layout. Local room drafts must be discarded before switching from the card. The temporary map-switch start interlock is a header notice, separate from physical dock activity such as drying.

## Refresh and commands

The integration queries `service.get_map_list` when the select is set up, after reconnect, on reported active-map changes, after observed MyDyson rename/delete/mapping events, and every 60 seconds. Requests are correlated by message ID, including app requests observed on MQTT. A newer applied list supersedes older outstanding replies. A malformed or unsuccessful response keeps the last valid list; a valid empty list is accepted.

Selecting a map sends one `service.set_cur_map` with its numeric `map_id`, waits for a successful acknowledgement/result and the matching robot telemetry, then refreshes the list. Acknowledgement and state each have a 15-second deadline. There are no automatic retries or cleaning-start commands. The existing start lock prevents a new clean from racing this transition; active cleaning, paused/returning/mapping states and blocking dock work reject selection.

Live follow-up on 26 November showed that RB05 reports `prop.post.current_map_id` within a second, while the next legacy `CURRENT-STATE` map ID can lag by 20-24 seconds. Valid JDM map properties (including partial `prop.get` replies) now update the same canonical map identity, confirmation event and room-refresh path. An acknowledgement alone still does not confirm the switch. A sanitized fixture records this ordering.

The camera also binds static-map fetches to the reported identity when map selection is enabled. ID `0` means no selected saved map in this capture; the API never substitutes the first saved floor for an explicit identity, and reported B cannot load A because of delayed REST current-map flags. Models without map selection (including R1/R2) retain the legacy first-map fallback when REST metadata has no current-map flag. This also covers a single unflagged saved map. An explicit unknown/zero identity still blocks fallback even with only one saved map.

The command and list shapes come from RB05 app captures on 25/26 November 2026. The same native room ID can occur on different maps, so room ID alone is not map identity. Deleting selected B in MyDyson was observed to select remaining A automatically; the refreshed list then contains only A.

## Schedules on multiple maps

The 26 November capture shows five schedules on A and zero on B. The robot's `order_total` / `get_order` summary describes the selected map. Comparing that summary with every schedule retained for the robot incorrectly marked empty B as out of sync.

With saved-map selection enabled, Home Assistant now retains all known orders but keeps counts, enabled counts, synchronization status and checksum baselines separately for each map. The Schedules sensor and calendar show the reported active map's entries. Sensor attributes `map_id`, `known`, `on`, `unknown` and `in_sync` describe that map; `known_all_maps` counts all retained orders. Each schedule and individual switch exposes its own `map_id`.

An individual schedule switch is unavailable on another map, during an integration map switch, or when no saved map is reported (ID `0`). This does not turn the stored schedule off. Returning to its map restores the same entity and saved enabled state. Create/edit/toggle/delete actions check map ownership in the coordinator and immediately before MQTT dispatch. Schedule writes share the existing map/start lock. Time conflicts are checked within the selected map.

Every reported map change requests a fresh schedule summary. Observed app queries and integration queries are correlated by message ID and map revision. Replies from a previous selection, before a confirmed schedule edit, after expiry, or older than an applied query are ignored. A combined map/count property report applies its map first. Unsolicited `order_total` messages carry no map ID and use the map reported at receipt; they cannot confirm a checksum. Genuine count/checksum mismatches still require learning the missing or changed schedules in MyDyson.

Existing stored orders are preserved on upgrade. An old global checksum is not assigned to any map; the first fresh map-specific summary establishes its baseline. Per-map baselines and observed pending-baseline changes survive restart. Models without saved-map selection retain the legacy schedule interface.

The Lovelace card filters by persistent map ID, including list rows, enabled badge and countdown, and uses only a matching sensor summary. It closes obsolete editors and never interprets a row disappearing on map change as successful deletion. Confirmed empty maps show an empty-map message instead of an instruction to synchronize schedules.

Automated regressions cover empty B, schedules on both maps with equal counts, independent checksums, genuine missing/changed orders, old storage, restart, delayed/reordered replies, unknown map ID, retained switch identities/states and write interlocks. On 26 November 2026, the maintainer confirmed successful live acceptance after installing the update: schedules and availability follow map changes cleanly in both the integration and Lovelace card. Further app edits/missing schedules after reconnect and actual scheduled execution remain separate checks.

## Stationless-map camera bounds

On 26 November the maintainer reported a tiny floor in the camera image's bottom-left corner and a zone badge of approximately 112,433 x 112,378 cm, only on B without a station. The renderer previously included any `dockLocation` in the canvas bounds. A synthetic 4 x 3 m room with a dock at (10,000, 10,000) reproduces the same visual failure: a 4096-square canvas with the floor almost invisible. The actual raw dock value on B has not been captured, so a stationless placeholder is a hypothesis rather than a confirmed protocol sentinel.

The renderer now validates dock points using the existing room locator's geometry and dock reach rule. A remote point outside every room is omitted from both bounds and drawing; a dock at zero, within a room or just outside its wall remains valid. Invalid/nonfinite points are skipped, and an invalid live dock can fall back to a valid static dock on that floor. The check is relative to the floor, so large translated map origins remain supported. In the synthetic reproduction, the corrected image is 450 x 370 pixels at 80 pixels/metre.

The camera correction passed the 440-test suite at implementation, including six dock/bounds regressions. The maintainer subsequently confirmed that the corrected B camera looks good. This establishes live visual acceptance; the original raw dock value remains uncaptured. Navigation and Home commands are unchanged. The suite passed 449 tests after the subsequent discovery/readiness work; the current validation total is recorded below.

## Fresh room discovery and stationless follow-up (26 November)

The maintainer confirmed that deleting B removes the Lovelace switch button when only A remains, and creating a new B restores the button. They also reported that the new room's entities appeared only after a first clean, with A's list visible in the meantime. The supplied `home-assistant_dyson_spot_scrub_2026-11-26T04-19-58.659Z.log` already starts with new B (`1795665600`, room Essbereich). It includes a B preference reply at 05:08:39.715, before the first START at 05:08:54.345, but not creation itself or an HA registry snapshot; the exact entity-discovery delay cannot be reconstructed from this export.

The integration now refreshes current-map preferences and REST inventory after mapping completion, room rename/map-change events, changed catalogues and catalogue polls while current preferences are still missing. Room names from that map's metadata can create entities before settings arrive; no preference rows/settings are invented. Metadata changes notify discovery listeners. With saved-map selection enabled, neither the coordinator nor the vacuum borrows another map's cached names: an unresolved current room list is published explicitly as `rooms: []`, so the card cannot restore A's last list. These changes do not create, edit or start a map/cleaning job. Live creation-before-first-clean acceptance remains required.

Four stationless runs were annotated by the maintainer (start origin is their observation):

| Run | Start origin | Start | Pause before Home | Home | Reported outcome |
| --- | --- | --- | --- | --- | --- |
| 1 | MyDyson | 05:08:54 | No | 05:09:57 | Parked at placement point |
| 2 | Lovelace | 05:10:40 | No | 05:11:18 | Parked at placement point |
| 3 | Lovelace | 05:11:38 | 05:12:17 | 05:12:26 | Searched/localized without a station |
| 4 | MyDyson | 05:17:15 | 05:18:19 | 05:18:29 | Searched/localized without a station |

All four use legacy `ABORT` followed by `service.start_recharge`; MyDyson includes additional state/mode fields in ABORT while HA uses its existing minimal payload. Runs 1/2 report inactive discharging at 05:10:08 / 05:11:26. Runs 3/4 report JDM map ID `0` at 05:12:36.229 / 05:18:36.865 and later restore B. This correlates the differing behavior with a prior pause, not the start origin, but does not prove the robot's internal navigation rule. Home/Pause/Stop commands remain unchanged.

The same export shows `2510` (`USER_CONTINUE`) persisting off-dock while inactive, followed by a successful app start at 05:17:15.898. `2509` appears at 05:19:04.717 while inactive charging. The app meanings supplied by the maintainer are robot lifted / robot not level. Both now have descriptions; idle off-dock placement retries follow the [readiness rule](START_READINESS.md#retained-placement-faults-on-a-stationless-floor), without hiding warnings or permitting competing active jobs. A sanitized fixture retains the four command sequences and selected fault states. All 449 offline integration tests pass; these discovery/readiness corrections still need live acceptance.

## Stationless Home troubleshooting

**Known Dyson operating edge case:** cleaning on a map without a station, followed by **Pause → Home**, can leave the robot repeatedly searching for its location or a charging station. This also occurs in the original MyDyson app. The maintainer asked to document this case as existing Dyson behavior rather than pursue it as an integration/card defect.

To end the continuing search:

1. Pause the robot.
2. Place it manually on the charging station.

The maintainer confirmed that this ends the search and restores normal operation. Pause/Home/Stop commands remain unchanged.

## Entity retention and remaining validation

Room discovery retains a map-qualified cache across restarts. Fresh names and
their map ID are saved together, including when two floors have identical room
names. While preferences are still pending, a matching reported map can use its
cached names to create room switches/selects. Before the first map report, the
qualified cache can also restore discovery for an offline robot; this does not
restore robot state or cleaning preferences. A different map or an explicit
unknown/zero ID cannot borrow the cache. Legacy caches without a map ID acquire
ownership on the next fresh room update; models without map selection retain
their existing startup fallback.

On 28 November 2026, the maintainer tested an integration reload with the robot's
Internet access blocked in the router and MyDyson already reporting it offline.
The debug export records MQTT cloud connection at 22:41:32.734 CET, creation of
the five cached rooms' select entities at 22:41:32.917 and switches at
22:41:32.933, with no incoming robot room-preference replies in that interval.
The maintainer confirmed that settings became unavailable after reload. Dyson's
explicit `GONE-AWAY` arrived at 22:42:00.698, about 28 seconds after connection.
This confirms cached entity discovery during an offline reload. After Internet
access was restored, the router showed the robot online but MyDyson still could
not connect. Removing the robot from the station and putting it back restored
connectivity in both the original MyDyson app and the integration. The maintainer
reported that integration entities became available as soon as the connection
returned; subsequent settings and cleaning-start checks succeeded. This confirms
integration recovery after connectivity returns,
while the robot required physical intervention to recover its cloud connection
in this run. Cross-map cache isolation remains a separate live check. The R1/R2
camera fallback is covered by automated offline tests, but no R1/R2 hardware is
available to the contributor for live testing. Hardware acceptance therefore
remains open and requires a tester with an affected model.

Before reload, the maintainer also observed available settings reverting to
their prior values immediately after an attempted change. Room selects display
robot-confirmed preferences rather than optimistically accepting a local value;
the export starts after that interaction and does not establish its command
outcome. This availability observation is separate from the startup cache fix.

Normal switches retain existing room entities and use the existing active-room refresh path. Removed map IDs disappear from the map selector. Removing the old room entities and registry entries of a deleted map is a separate follow-up: existing room entities use names, and shared names/room IDs require verified map ownership before cleanup.

Home is unchanged: `vacuum.return_to_base` sends legacy `ABORT`, with Dyson's cloud adding `service.start_recharge`. Stop is a distinct legacy `STOP`. These captures describe Home; other MyDyson cancellation and normal-completion flows are outside their scope. The known stationless Pause → Home case and confirmed manual recovery are documented above.

Run `python -X utf8 -m unittest discover -s tests -v` with the CI dependencies installed. The latest full suite passed 464 tests using mocked MQTT/Home Assistant, including ten startup room-cache regressions and five additional camera/API compatibility regressions added after review. Map switching in both directions, schedule lists/availability, camera rendering and the single-map Lovelace button rule have separate maintainer live confirmations.

Remaining live checks include fresh room discovery before a first clean, corrected idle placement-fault retry from HA/card, the header notice, app edits/reconnect, last-map deletion and settings isolation where names/room IDs are reused. Actual scheduled execution remains a separate check. Removal of entities exclusive to deleted maps is still a follow-up. The stationless Pause → Home search is documented above as known Dyson behavior with confirmed pause/manual-docking recovery, not as a navigation fix to implement.

## Review follow-up scope

In the [28 November review of PR #73](https://github.com/UNsync3D/ha-dyson-spot-scrub/pull/73#pullrequestreview-6099741236),
the maintainer identified the startup room-cache fallback and camera compatibility
as the two changes required before merge. These are implemented in separate
commits, with validation recorded above.

The contributor plans to address the explicitly non-blocking suggestions 3-5
in a follow-up change after this PR merges:

- Increase the periodic map-list recovery poll from 60 seconds to 5-10 minutes,
  retaining event-driven refreshes.
- Distinguish a schedule command blocked by the cleaning-start lock from a
  command that was sent but not confirmed.
- Introduce an explicit `supports_map_selection()` capability helper instead of
  gating the map select through `supports_whole_home()`.

These suggestions are not implemented in this PR. The 2509/2510 descriptions
remain English as accepted in the review.
