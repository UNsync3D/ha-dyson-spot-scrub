"""Fault messages in the user's language, and the last fault kept for a while (#74)."""
import importlib
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

import test_room_preferences

ROOT = Path(__file__).resolve().parents[1] / "custom_components/dyson_spot_scrub"
LANGS = {p.stem: json.loads(p.read_text()) for p in (ROOT / "translations").glob("*.json")}


def options(lang):
    return LANGS[lang]["selector"]["fault"]["options"]


class TranslationTests(unittest.TestCase):
    def test_every_fault_has_a_message_in_every_language(self):
        text = (ROOT / "const.py").read_text()
        block = text[text.index("FAULT_CODE_MESSAGES"):]
        block = block[:block.index("\n}")]
        import re
        english = dict(re.findall(r'^\s+(\d+): "([^"]*)"', block, re.M))
        self.assertEqual(len(english), 71)
        self.assertEqual({k: v for k, v in options("en").items() if k != "unknown"}, english)
        for lang in LANGS:
            with self.subTest(lang):
                self.assertEqual(set(options(lang)), set(english) | {"unknown"})
                self.assertIn("{code}", options(lang)["unknown"])
        self.assertEqual(options("de")["597"], "Staubbehälter des Roboters kann nicht geleert werden")


class CoordinatorTests(unittest.TestCase):
    publish = test_room_preferences.RoomSettingsTests.publish
    reply = test_room_preferences.RoomSettingsTests.reply

    def setUp(self):
        test_room_preferences.RoomSettingsTests.setUp(self)
        module = importlib.import_module("room_test_integration.coordinator")
        self.c = module.DysonCoordinator(SimpleNamespace(), "token", "serial", "RB05",
                                         SimpleNamespace(data={}))
        self.seconds = module.LAST_FAULT_SECONDS

    def test_messages_follow_the_language(self):
        self.assertEqual(self.c.fault_message(597), "Unable to empty robot's bin")
        self.c.fault_names = {k: v for k, v in options("de").items()}
        self.assertEqual(self.c.fault_message(597), "Staubbehälter des Roboters kann nicht geleert werden")
        self.assertEqual(self.c.fault_message(1234), "Störung 1234")
        self.c.fault_names = {}
        self.assertEqual(self.c.fault_message(1234), "Fault 1234")

    def test_597_is_kept_after_the_robot_replaces_it(self):
        """FutuRazor's log: 597 USER_CONTINUE, then 2103 LOG_ONLY five seconds later."""
        def state(code, action):
            return {"state": "INACTIVE_CHARGING",
                    "activeFaults": [{"faultCode": code, "nextActionRequired": action}]}
        self.c._note_fault(state("597", "USER_CONTINUE"), now=100.0)
        self.c._note_fault(state("2103", "LOG_ONLY"), now=105.0)
        kept = self.c.last_fault(now=106.0)
        self.assertEqual((kept["code"], kept["message"]), (597, "Unable to empty robot's bin"))
        self.assertIn("T", kept["time"])
        self.assertIsNone(self.c.last_fault(now=100.0 + self.seconds + 1))
        self.assertIsNone(self.c.last_fault(now=0.0 + 10 ** 9))


if __name__ == "__main__":
    unittest.main()
