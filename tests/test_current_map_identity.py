"""Keep legacy camera fallback while respecting explicit map identities."""
import unittest
from unittest.mock import AsyncMock, patch
import test_retry_after as retry_tests


class CurrentMapIdentityTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        retry_tests.RetryAfterTests.setUp(self)

    async def test_empty_malformed_or_ambiguous_metadata_does_not_fetch_a_floor(self):
        cases=[[],[None],[{}],[{"id":""}],
               [{"id":"A","isCurrentMap":True},{"id":"B","isCurrentMap":True}]]
        for maps in cases:
            with self.subTest(maps=maps), patch.object(self.api,"get_map_metadata",AsyncMock(return_value=maps)), \
                    patch.object(self.api,"get_map",AsyncMock()) as fetch:
                with self.assertRaises(self.api.DysonApiError):
                    await self.api.get_current_map("token","robot")
                fetch.assert_not_awaited()

    async def test_single_unflagged_map_keeps_legacy_fallback(self):
        for maps in [[{"id": "A"}], [{"id": "A", "isCurrentMap": False}]]:
            with self.subTest(maps=maps), \
                    patch.object(self.api, "get_map_metadata", AsyncMock(return_value=maps)), \
                    patch.object(self.api, "get_map", AsyncMock(return_value={"zones": []})) as fetch:
                self.assertEqual(await self.api.get_current_map("token", "robot"),
                                 ("A", {"zones": []}))
                fetch.assert_awaited_once_with("token", "robot", "A", session=None)

    async def test_models_without_map_selection_keep_first_map_fallback(self):
        session = object()
        for flagged in (False, None):
            maps = [{"id": "A", "isCurrentMap": flagged},
                    {"id": "B", "isCurrentMap": flagged}]
            with self.subTest(flagged=flagged), \
                    patch.object(self.api, "get_map_metadata", AsyncMock(return_value=maps)) as metadata, \
                    patch.object(self.api, "get_map", AsyncMock(return_value={"zones": []})) as fetch:
                self.assertEqual(await self.api.get_current_map("token", "robot", session=session),
                                 ("A", {"zones": []}))
                metadata.assert_awaited_once_with("token", "robot", session=session)
                fetch.assert_awaited_once_with("token", "robot", "A", session=session)

    async def test_explicit_identity_still_wins_when_metadata_has_no_current_flags(self):
        maps = [{"id": "A"}, {"id": "B"}]
        with patch.object(self.api, "get_map_metadata", AsyncMock(return_value=maps)), \
                patch.object(self.api, "get_map", AsyncMock(return_value={"zones": []})) as fetch:
            self.assertEqual(await self.api.get_current_map("token", "robot", expected_map_id="B"),
                             ("B", {"zones": []}))
            fetch.assert_awaited_once_with("token", "robot", "B", session=None)

    async def test_unknown_explicit_identity_cannot_use_the_legacy_fallback(self):
        for maps in [[{"id": "A"}], [{"id": "A"}, {"id": "B"}]]:
            for identity in ("0", "missing", ""):
                with self.subTest(maps=maps, identity=identity), \
                        patch.object(self.api, "get_map_metadata", AsyncMock(return_value=maps)), \
                        patch.object(self.api, "get_map", AsyncMock()) as fetch:
                    with self.assertRaises(self.api.DysonApiError):
                        await self.api.get_current_map("token", "robot", expected_map_id=identity)
                    fetch.assert_not_awaited()

    async def test_one_confirmed_current_map_is_the_only_map_fetched(self):
        maps=[{"id":"A","isCurrentMap":False},{"id":"B","isCurrentMap":True}]
        with patch.object(self.api,"get_map_metadata",AsyncMock(return_value=maps)), \
                patch.object(self.api,"get_map",AsyncMock(return_value={"zones":[]})) as fetch:
            self.assertEqual(await self.api.get_current_map("token","robot"),("B",{"zones":[]}))
            fetch.assert_awaited_once_with("token","robot","B",session=None)

    async def test_reported_map_identity_wins_over_delayed_metadata_flags(self):
        maps=[{"id":"A","isCurrentMap":True},{"id":"B","isCurrentMap":False}]
        with patch.object(self.api,"get_map_metadata",AsyncMock(return_value=maps)), \
                patch.object(self.api,"get_map",AsyncMock(return_value={"zones":[]})) as fetch:
            self.assertEqual(await self.api.get_current_map("token","robot",expected_map_id="B"),
                             ("B",{"zones":[]}))
            fetch.assert_awaited_once_with("token","robot","B",session=None)

    async def test_zero_or_missing_reported_map_cannot_fall_back_to_floor_a(self):
        maps=[{"id":"A","isCurrentMap":True}]
        for identity in ["0","missing",""]:
            with self.subTest(identity=identity), patch.object(self.api,"get_map_metadata",AsyncMock(return_value=maps)), \
                    patch.object(self.api,"get_map",AsyncMock()) as fetch:
                with self.assertRaises(self.api.DysonApiError):
                    await self.api.get_current_map("token","robot",expected_map_id=identity)
                fetch.assert_not_awaited()
