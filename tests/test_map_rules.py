"""Captured map-rule types: separate visibility, recognizable badges and calibration."""
from copy import deepcopy
import importlib
import io
import itertools
import json
from pathlib import Path
import sys
from types import ModuleType
import unittest

from PIL import Image, ImageChops


ROOT = Path(__file__).resolve().parents[1]
package = ModuleType("map_rules_integration")
package.__path__ = [str(ROOT / "custom_components/dyson_spot_scrub")]
sys.modules[package.__name__] = package
renderer = importlib.import_module(package.__name__ + ".map_renderer")
constants = importlib.import_module(package.__name__ + ".const")
normalize = importlib.import_module(package.__name__ + ".map_options").map_options
CAPTURE = json.loads((ROOT / "tests/fixtures/map_rules_dec7.json").read_text(encoding="utf-8"))


def floor():
    outline = [{"x": x, "y": y} for x, y in [(-1, -5), (8, -5), (8, 2), (-1, 2)]]
    return {"id": CAPTURE["map_id"], "restrictions": deepcopy(CAPTURE["restrictions"]),
            "zones": [{"id": "10", "name": "Room", "visited": outline,
                       "nameLocation": {"x": 3.5, "y": -1.5},
                       "presentation": [{"start": point, "end": outline[(index + 1) % 4], "type": 0}
                                        for index, point in enumerate(outline)]}]}


HIDDEN = {key: False for key in constants.MAP_VISIBILITY_DEFAULTS}
HIDDEN.update(map_floor_fill=False, map_transparent_background=True, map_glow_width=0)


def render(data=None, options=None, live=None):
    calibration = {}
    png = renderer.render_map(data or floor(), [], live_data=live,
                              options={**HIDDEN, **(options or {})},
                              calibration=calibration, raise_errors=True)
    return Image.open(io.BytesIO(png)).convert("RGBA"), calibration


def transform(calibration):
    return {key: value for key, value in calibration.items() if key != "image_sha256"}


def pixel_for(calibration, x, y):
    return (int((x - calibration["min_x"]) * calibration["pixels_per_metre"] + calibration["padding"]),
            int((calibration["max_y"] - y) * calibration["pixels_per_metre"] + calibration["padding"]))


class CapturedRuleTests(unittest.TestCase):
    def test_capture_contains_two_keepouts_and_one_of_each_other_behavior(self):
        self.assertEqual([rule["behavior"] for rule in CAPTURE["restrictions"]],
                         ["keepOut", "keepOut", "climbObstacle", "brushBarOff", "noMop"])
        self.assertTrue(all(len(rule["points"]) == 4 for rule in CAPTURE["restrictions"]))

    def test_all_thirty_two_rule_and_icon_visibility_combinations(self):
        keys = [*constants.MAP_RULE_VISIBILITY.values(), "map_show_rule_icons"]
        hidden, baseline = render()
        self.assertEqual(hidden.getchannel("A").getextrema(), (0, 0))
        for flags in itertools.product((False, True), repeat=5):
            options = dict(zip(keys, flags))
            with self.subTest(options=options):
                image, calibration = render(options=options)
                self.assertEqual(transform(calibration), transform(baseline))
                for rule in CAPTURE["restrictions"]:
                    x = sum(point["x"] for point in rule["points"]) / 4
                    y = sum(point["y"] for point in rule["points"]) / 4
                    alpha = image.getpixel(pixel_for(calibration, x, y))[3]
                    visible = options[constants.MAP_RULE_VISIBILITY[rule["behavior"]]]
                    self.assertEqual(alpha > 0, visible, rule)
                    edge_x, edge_y = pixel_for(calibration, x, min(point["y"] for point in rule["points"]))
                    badge_alpha = image.getpixel((edge_x, edge_y + 9))[3]
                    self.assertEqual(badge_alpha > 0, visible and options["map_show_rule_icons"], rule)

    def test_rectangles_use_the_same_real_coordinates_and_scale(self):
        image, calibration = render(options={key: True for key in constants.MAP_RULE_VISIBILITY.values()})
        self.assertEqual(calibration["pixels_per_metre"], 80)
        self.assertAlmostEqual(calibration["min_x"], -1.3)
        self.assertAlmostEqual(calibration["max_y"], 2.3)
        for rule in CAPTURE["restrictions"]:
            points = [pixel_for(calibration, point["x"], point["y"]) for point in rule["points"]]
            measured = (max(x for x, _ in points) - min(x for x, _ in points),
                        max(y for _, y in points) - min(y for _, y in points))
            expected = 40 if rule["id"] in ("1", "2") else 96
            for side in measured:
                self.assertLessEqual(abs(side - expected), 1)
            self.assertTrue(all(0 <= x < image.width and 0 <= y < image.height for x, y in points))

    def test_hidden_rules_outside_the_floor_still_preserve_alignment(self):
        data = floor()
        data["restrictions"] = [{"behavior": "brushBarOff", "points": [[10, 0], [11, 0], [11, 1], [10, 1]]}]
        hidden, a = render(data)
        visible, b = render(data, {"map_show_mop_only": True})
        self.assertEqual(hidden.size, visible.size)
        self.assertEqual(transform(a), transform(b))
        self.assertEqual(a["pixels_per_metre"], renderer.SCALE)

    def test_live_rules_are_used_and_missing_live_rules_keep_static_rules(self):
        data = floor()
        live = {"restrictions": [deepcopy(CAPTURE["restrictions"][3])]}
        self.assertEqual([r["behavior"] for r in renderer._get_restrictions(data, live)], ["brushBarOff"])
        for snapshot in (None, {}, {"restrictions": []}):
            self.assertEqual(renderer._get_restrictions(data, snapshot), data["restrictions"])

    def test_rendering_never_mutates_static_live_or_option_data(self):
        data = floor()
        live = {"restrictions": deepcopy(data["restrictions"]), "cleanPath": [[0, 0], [1, 1]]}
        options = {key: True for key in constants.MAP_RULE_VISIBILITY.values()}
        before = deepcopy((data, live, options))
        render(data, options, live)
        self.assertEqual((data, live, options), before)

    def test_malformed_and_unknown_rules_do_not_hide_the_floor_or_expand_bounds(self):
        data = floor()
        data["restrictions"] = []
        baseline, baseline_calibration = render(data)
        bad = [None, "invalid", {}, {"behavior": "future", "points": [[1000, 0], [1001, 0], [1001, 1]]},
               {"behavior": ["keepOut"], "points": [[0, 0], [1, 0], [1, 1]]},
               {"behavior": "noMop", "points": [[0, 0], [1, 1]]},
               {"behavior": "brushBarOff", "points": [{"x": 1}, [1, 2], [3, 4]]},
               {"behavior": "climbObstacle", "points": [[0, 0], [1, 0], [float("nan"), 1]]},
               {"behavior": "keepOut", "points": [[0, 0], [1, 0], [float("inf"), 1]]}]
        for value in (bad, {"unexpected": "object"}):
            with self.subTest(value=value):
                data["restrictions"] = value
                image, calibration = render(data, {key: True for key in constants.MAP_RULE_VISIBILITY.values()})
                self.assertEqual(image.tobytes(), baseline.tobytes())
                self.assertEqual(calibration, baseline_calibration)

    def test_legacy_boundary_and_missing_behavior_keep_the_keepout_switch(self):
        data = floor()
        data["restrictions"] = [{"boundary": [[0, 0], [1, 0], [1, 1], [0, 1]]}]
        hidden, _ = render(data, {"map_show_mop_only": True})
        visible, _ = render(data, {"map_show_restrictions": True})
        self.assertEqual(hidden.getchannel("A").getextrema(), (0, 0))
        self.assertGreater(visible.getchannel("A").getextrema()[1], 0)

    def test_four_symbols_are_distinct_readable_and_fit_their_markers(self):
        for size in (18, 32):
            badges = [renderer._rule_badge(behavior, (245, 158, 11), size)
                      for behavior in constants.MAP_RULE_VISIBILITY]
            self.assertEqual(len({badge.tobytes() for badge in badges}), 4)
            for badge in badges:
                self.assertEqual(badge.size, (size, size))
                self.assertEqual(badge.mode, "RGBA")
                self.assertEqual(badge.getpixel((0, 0))[3], 0)
                pixels = (badge.getpixel((x, y)) for y in range(size) for x in range(size))
                dark = sum(1 for r, g, b, a in pixels if a > 240 and max(r, g, b) < 70)
                self.assertGreater(dark, 10)

    def test_each_visible_polygon_gets_a_badge_on_its_bottom_edge(self):
        image, calibration = render(options={**{key: True for key in constants.MAP_RULE_VISIBILITY.values()},
                                             "map_show_rule_icons": True})
        for rule in CAPTURE["restrictions"]:
            xs = [point["x"] for point in rule["points"]]
            ys = [point["y"] for point in rule["points"]]
            x, y = pixel_for(calibration, (min(xs) + max(xs)) / 2, min(ys))
            # The opaque circular background extends outside the polygon.
            self.assertEqual(image.getpixel((x, y + 9))[3], 255)

    def test_icon_switch_changes_only_badge_regions_and_preserves_polygons(self):
        options = {key: True for key in constants.MAP_RULE_VISIBILITY.values()}
        with_icons, calibration = render(options={**options, "map_show_rule_icons": True})
        without_icons, hidden_calibration = render(options={**options, "map_show_rule_icons": False})
        self.assertEqual(transform(calibration), transform(hidden_calibration))
        difference = ImageChops.difference(with_icons, without_icons)
        self.assertIsNotNone(difference.getbbox())
        for rule in CAPTURE["restrictions"]:
            xs = [point["x"] for point in rule["points"]]
            ys = [point["y"] for point in rule["points"]]
            x, y = pixel_for(calibration, (min(xs) + max(xs)) / 2, min(ys))
            difference.paste((0, 0, 0, 0), (x - 18, y - 18, x + 19, y + 19))
        self.assertIsNone(difference.getbbox(), "polygon fills, outlines and all other pixels stay unchanged")

    def test_rule_icons_default_on_and_accept_only_boolean_values(self):
        key = "map_show_rule_icons"
        self.assertTrue(normalize()[key])
        for value in (True, False):
            self.assertIs(normalize({key: value})[key], value)
        for value in ("false", 0, 1, None):
            self.assertIs(normalize({key: value})[key], True)

    def test_new_switches_are_independent_validated_booleans_and_default_hidden(self):
        normalized = normalize({"map_show_restrictions": True})
        self.assertTrue(normalized["map_show_restrictions"])
        for key in ("map_show_thresholds", "map_show_mop_only", "map_show_vacuum_only"):
            self.assertFalse(normalized[key])
            for value in (True, False):
                self.assertIs(normalize({key: value})[key], value)
            for invalid in ("true", 1, 0, None):
                self.assertIs(normalize({key: invalid})[key], False)

    def test_all_rule_options_have_labels_in_all_existing_languages(self):
        for language in ("en", "de", "fr", "nl"):
            data = json.loads((ROOT / f"custom_components/dyson_spot_scrub/translations/{language}.json").read_text(encoding="utf-8"))
            labels = data["options"]["step"]["init"]["sections"]["visibility_settings_section"]["data"]
            for key in [*constants.MAP_RULE_VISIBILITY.values(), "map_show_rule_icons"]:
                self.assertTrue(labels[key].strip())


if __name__ == "__main__":
    unittest.main()
