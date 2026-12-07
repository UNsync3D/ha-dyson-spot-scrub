# Map rendering options

Built on main commit `595f661332a7ed4205ae67c0f8302a0cfaa2ecfd` (v1.4.5).

The integration's Configure dialog contains retention (0–60 minutes, default 5),
Keep last cleaning map, Transparent background, and collapsed Appearance and
Visible elements sections, plus a separate collapsed Rule colors section.
Settings apply on the next camera refresh, including
to a retained image, without reloading the integration or fetching another map.

Path width is 1–15 source-image pixels. Glow width is its total width, 0–25
pixels; 0 disables it. Only mop and vacuum-and-mop paths glow, like the MyDyson
app. A glow no wider than the path is covered by the path.
Vacuum, mop, and simultaneous cleaning have separate RGB colors. Other existing
rendering defaults are preserved. The optional grid, legend, and cleaning status
fills are disabled by default. Hiding elements does not change image bounds.

Retention remains in RAM. Keep last cleaning map overrides the timer until a new
cleaning, map change, or integration restart. Turning it off evaluates the timer
from the original cleaning finish time. Pauses and vacuum-to-mop transitions do
not start the timer. The presentation storage format remains version 1.

## Path color limitation

Colors use observed MQTT cleaning actions for newly received path edges. Known
prefix colors are preserved during sequential cleaning. Unknown or rewritten
history is gray. Dyson does not provide a verified cleaning action for every
point: delayed batches spanning an unseen action change, or attaching midway
through cleaning, cannot be reconstructed precisely. This does not distinguish
every travel/turning segment from active cleaning.

## Automated checks

Run `python -m unittest discover -s tests -v` with Pillow, aiohttp, and voluptuous
installed. Tests cover retention, option validation and form submission, rendering
pixels and stable bounds, mode history, and existing integration behavior.
Options-flow tests use Home Assistant adapters; they do not replace a live
Home Assistant frontend test.

## Live verification

1. Install the integration files and restart Home Assistant once. Open Configure.
2. Save with switches off and glow 0; reopen and check persisted values.
3. During cleaning, change colors and widths. Check the next camera refresh.
4. Pause/resume, then finish or cancel. Check retention at 0 and a short interval.
5. Enable Keep last cleaning map; start a new cleaning and verify old paths reset.
6. Change appearance while a map is retained, including transparency and layers.
7. Test vacuum then mop and simultaneous vacuum/mop. Check historical path colors.
8. Verify overlay alignment is unchanged when individual layers are hidden.

Robot behavior and the real Home Assistant dialog still require these live tests.

## Map-rule display patch for integration 2.3.1

The 7 December 2026 capture contains five rules on map `1784483068`: two
`keepOut`, one `climbObstacle`, one `brushBarOff` and one `noMop`. They are all
returned under the persistent map's `restrictions` field, including the
threshold rule; the separate `thresholds` field is empty. The fixture retains
only the map ID and rule polygons/behaviors, without the full debug log.

The renderer maps these behaviors to independent visibility controls:

| Behavior | Option | Symbol |
|---|---|---|
| `keepOut` | `map_show_restrictions` | Ban |
| `climbObstacle` | `map_show_thresholds` | Robot and ramp |
| `brushBarOff` | `map_show_mop_only` | Water drop |
| `noMop` | `map_show_vacuum_only` | Crossed-out mop roller |

All rule types default to hidden. The saved keep-out setting retains its
existing meaning. The three new controls are added through the existing
Visible elements section and have English, German, French and Dutch labels.
No protocol commands, rules, cleaning modes or release versions are changed.

The following **Show rule icons** switch (`map_show_rule_icons`) defaults to
on. It hides only the symbols of visible rules, preserving their polygons,
fills, outlines and calibration. The switch follows the four rule visibility controls
and has a label and description in all four languages.

Offline checks cover all thirty-two rule/icon visibility combinations against the captured
five polygons, unchanged image dimensions/calibration, 50 cm and 120 cm
rectangles, separate symbol masks, live/static selection, legacy boundary
polygons, malformed and unknown rules, transparent backgrounds, independent
options persistence, boolean validation and translation coverage. A schematic
preview using the captured coordinates is rendered for visual inspection.
Additional checks verify that disabling icons changes only the badge regions,
that the icon setting accepts only booleans, and that saving/reopening the
form preserves an explicit off value without changing rule visibility.

Maintainer live verification on 7 December 2026: the patch's camera image
shows both keep-out polygons and the threshold, wash-only and vacuum-only
polygons with their corresponding symbols. The maintainer reported that the
display looks correct and that activating the rule types individually works.
Evidence: the supplied screenshot named `Screenshot 2026-12-07 222436.png`
and the accompanying chat confirmation.

The report confirms rendering and individual activation in the real Home
Assistant configuration. Saving/reopening the options, restart persistence
and switching maps A > B > A with this display patch were not separately
reported. Existing one-hour camera map caching is unchanged; switching maps
or restarting HA requests fresh static map data when its image is viewed.

The subsequent icon-only visibility switch has automated rendering and form
coverage; its live Home Assistant toggle is still awaiting confirmation.

### Per-type rule colors

The Rule colors section contains each type's standard-color switch and native
RGB selector. It is collapsed initially; the four visibility switches and the
icon control stay in Visible elements. The options are separate from the
legacy wall-styling controls, which remain hidden. Standard mode defaults to
on and uses the existing rule color; changing to standard retains the stored
custom RGB choice. Custom colors affect the outline, translucent fill and
symbol background. Ink switches to a light color for dark backgrounds.

Coverage verifies all four types independently, saved/reopened values,
restoring one type without changing others, invalid RGB/mode rejection,
outline/fill/icon pixels, symbol contrast, unchanged geometry and independent
area/icon visibility. Both standard preview images (icons on/off) were
compared with the previous version and are pixel-identical.

Live custom-color rendering was confirmed on 8 December 2026 using
`Screenshot 2026-12-07 235910.png`. The initial configuration screenshot showed
raw option keys; the maintainer confirmed that a full frontend reload restored
the readable labels. The translation strings were present in the package.

The new section layout has form tests for default collapse, correct label
paths in all languages, existing flat preferences and saving/reopening.
On 8 December 2026 the maintainer confirmed that the separate color section
looks correct in the live Home Assistant dialog and that its labels are also
correct. The explicit return-to-standard/custom-mode round trip was not
separately reported.

