"""Restore room discovery at startup without borrowing another floor's cache."""
import importlib
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, PropertyMock, patch

import test_room_preferences as room_tests


class RoomCacheTests(unittest.TestCase):
    publish = room_tests.RoomSettingsTests.publish
    reply = room_tests.RoomSettingsTests.reply

    def setUp(self):
        room_tests.RoomSettingsTests.setUp(self)
        self.module = importlib.import_module("room_test_integration.coordinator")
        self.const = importlib.import_module("room_test_integration.const")
        self.client.maps_enabled = True
        self.client._cached_preference = None

    def coordinator(self, map_id="123", rooms=None):
        data = {self.const.CONF_CACHED_ROOMS: ["Bedroom"] if rooms is None else rooms}
        if map_id is not None:
            data[self.const.CONF_CACHED_ROOMS_MAP_ID] = map_id
        entry = SimpleNamespace(data=data)
        update = Mock(side_effect=lambda entry, *, data: setattr(entry, "data", data))
        c = self.module.DysonCoordinator(
            SimpleNamespace(config_entries=SimpleNamespace(async_update_entry=update)),
            "token", "serial", "RB05", entry)
        c.mqtt = self.client
        c._async_check_mop = Mock()
        c._async_update_current_room = Mock()
        return c, entry, update

    def test_matching_map_restores_rooms_before_preferences_arrive(self):
        c, _, _ = self.coordinator(map_id=123)
        self.assertEqual(c.cached_room_map_id, "123")
        self.assertEqual(c.room_names, ["Bedroom"])
        self.assertEqual(self.client.room_preferences, [])
        self.assertEqual(self.client.room_names, [])

    def test_offline_startup_restores_map_qualified_discovery_without_inventing_state(self):
        c, _, _ = self.coordinator()
        self.client.state = {}
        self.client.robot_online = False
        self.assertEqual(c.room_names, ["Bedroom"])
        self.assertEqual(self.client.state, {})
        self.assertEqual(self.client.room_preferences, [])
        c.mqtt = None
        self.assertEqual(c.room_names, ["Bedroom"])

    def test_other_or_explicitly_invalid_map_never_uses_cached_names(self):
        c, _, _ = self.coordinator()
        for identity in ("456", "0", "invalid", False, -1):
            with self.subTest(identity=identity):
                self.client.state = {"persistentMapId": identity}
                self.assertEqual(c.room_names, [])
        self.client.state = {"persistentMapId": "123"}
        self.assertEqual(c.room_names, ["Bedroom"])

    def test_unqualified_legacy_cache_is_not_assigned_to_a_saved_map(self):
        for identity in (None, "0", "invalid"):
            with self.subTest(identity=identity):
                c, _, _ = self.coordinator(map_id=identity)
                self.assertEqual(c.room_names, [])
                self.client.state = {}
                self.assertEqual(c.room_names, [])
                self.client.state = {"persistentMapId": "123"}

    def test_models_without_map_selection_keep_legacy_fallback(self):
        c, _, _ = self.coordinator(map_id=None)
        self.client.maps_enabled = False
        self.client.state = {}
        self.assertEqual(c.room_names, ["Bedroom"])

    def test_fresh_rooms_take_priority_over_cached_names(self):
        c, _, _ = self.coordinator(map_id="456")
        self.client._cached_preference = self.preferences
        self.assertEqual(c.room_names, ["Flur", "Schlafzimmer"])

    def test_preferences_persist_map_identity_and_survive_restart(self):
        c, entry, update = self.coordinator(map_id=None)
        self.client._cached_preference = self.preferences
        c._async_update_rooms_and_notify()
        update.assert_called_once()
        self.assertEqual(entry.data[self.const.CONF_CACHED_ROOMS_MAP_ID], "123")
        self.assertEqual(entry.data[self.const.CONF_CACHED_ROOMS], ["Flur", "Schlafzimmer"])
        self.client._cached_preference = None
        restored = self.module.DysonCoordinator(SimpleNamespace(), "token", "serial", "RB05", entry)
        restored.mqtt = self.client
        self.assertEqual(restored.room_names, ["Flur", "Schlafzimmer"])

    def test_identical_room_names_on_another_map_still_update_cache_ownership(self):
        c, entry, update = self.coordinator(map_id="456", rooms=["Flur", "Schlafzimmer"])
        self.client._cached_preference = self.preferences
        c._async_update_rooms_and_notify()
        self.assertEqual(c.cached_room_map_id, "123")
        self.assertEqual(entry.data[self.const.CONF_CACHED_ROOMS_MAP_ID], "123")
        c._async_update_rooms_and_notify()
        update.assert_called_once()

    def test_unknown_map_or_empty_preferences_do_not_overwrite_qualified_cache(self):
        c, entry, update = self.coordinator()
        for identity in ("123", "456", "0"):
            self.client.state = {"persistentMapId": identity}
            c._async_update_rooms_and_notify()
        self.client.state = {"persistentMapId": "0"}
        self.client._cached_preference = self.preferences
        c._async_update_rooms_and_notify()
        update.assert_not_called()
        self.assertEqual(entry.data[self.const.CONF_CACHED_ROOMS_MAP_ID], "123")

    def test_map_change_during_room_lookup_does_not_mislabel_the_cache(self):
        c, _, update = self.coordinator()
        def change_map():
            self.client.state = {"persistentMapId": "456"}
            return ["Other room"]
        with patch.object(type(self.client), "room_names", PropertyMock(side_effect=change_map)):
            c._async_update_rooms_and_notify()
        update.assert_not_called()
        self.assertEqual(c.cached_room_names, ["Bedroom"])
