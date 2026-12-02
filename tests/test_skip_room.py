"""Skip the current room (#74): FutuRazor's Spot+Scrub AI capture, 27 Nov 2026."""
import unittest

import test_drying


class SkipRoomTests(unittest.TestCase):
    setUp = test_drying.DryingTests.setUp

    def test_sends_the_legacy_command_during_a_room_clean(self):
        for state in ("FULL_CLEAN_RUNNING", "FULL_CLEAN_PAUSED"):
            with self.subTest(state):
                self.sent.reset_mock()
                self.client.state = {"state": state, "currentCleaningMode": "zoneConfigured"}
                self.assertTrue(self.client.skip_current_room())
                payload = self.sent.call_args.args[0]
                self.assertEqual((payload["msg"], payload["mode-reason"]),
                                 ("SKIP-CURRENT-ZONE", "RAPP"))
                self.assertEqual(self.sent.call_count, 1)         # no JDM: the cloud adds it

    def test_nothing_is_sent_otherwise(self):
        for state in ({"state": "INACTIVE_CHARGING", "currentCleaningMode": "zoneConfigured"},
                      {"state": "FULL_CLEAN_RUNNING", "currentCleaningMode": "spotZoneConfigured"},
                      {"state": "FULL_CLEAN_RUNNING", "currentCleaningMode": "global"}):
            with self.subTest(state):
                self.client.state = state
                self.assertFalse(self.client.skip_current_room())
        self.client.state = {"state": "FULL_CLEAN_RUNNING", "currentCleaningMode": "zoneConfigured"}
        self.client.connected = False
        self.assertFalse(self.client.skip_current_room())
        self.sent.assert_not_called()


if __name__ == "__main__":
    unittest.main()
