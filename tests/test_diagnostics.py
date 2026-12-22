"""Tests for diagnostics download — checks redaction and lookups."""
from __future__ import annotations

import pytest

pytest.importorskip("pytest_homeassistant")

from datetime import timedelta  # noqa: E402
from unittest.mock import AsyncMock, MagicMock  # noqa: E402

from homeassistant.const import CONF_EMAIL, CONF_TOKEN  # noqa: E402
from homeassistant.helpers import device_registry as dr  # noqa: E402
from pytest_homeassistant.common import MockConfigEntry  # noqa: E402

from custom_components.georide_ha import diagnostics  # noqa: E402
from custom_components.georide_ha.api import GeoRideError  # noqa: E402
from custom_components.georide_ha.const import DOMAIN  # noqa: E402


def _mock_coordinator(trackers):
    coord = MagicMock()
    coord.data = {t["trackerId"]: t for t in trackers}
    coord.last_update_success = True
    coord.update_interval = timedelta(seconds=60)
    coord.client._unsupported = {"/v1/trackers/tracker_5634qxjxee9aab8ajreg/manual-lock", "/v1/subscriptions/axusub_7fj3k29dkq"}
    coord.client._skipped = set()
    coord.client.get_session_expiry = AsyncMock(return_value="2027-02-20T17:28:02.117Z")
    coord.client.get_accessories = AsyncMock(return_value={
        "live_wheels": [{"id": "wheel_1", "name": "Ma moto", "front": {"macAddress": "AA:BB:CC:DD:EE:FF", "pressure": 2.4}}],
        "live_detects": [],
        "live_alarm": None,
    })
    return coord


SAMPLE_TRACKER = {
    "trackerId": 999,
    "trackerName": "Test bike",
    "latitude": 45.7,
    "longitude": 4.8,
    "lockedLatitude": 45.7,
    "lockedLongitude": 4.8,
    "altitude": 250,
    "odometer": 12345,
    "isLocked": True,
}


class TestEntryDiagnostics:
    async def test_redacts_token_email_and_unique_id(self, hass):
        entry = MockConfigEntry(
            domain=DOMAIN,
            title="bike@example.com",
            unique_id="bike@example.com",
            data={CONF_EMAIL: "bike@example.com", CONF_TOKEN: "very-secret"},
        )
        entry.add_to_hass(hass)
        entry.runtime_data = _mock_coordinator([SAMPLE_TRACKER])

        result = await diagnostics.async_get_config_entry_diagnostics(hass, entry)

        # Sensitive entry fields are masked.
        assert "very-secret" not in str(result)
        assert "bike@example.com" not in str(result)
        assert result["entry"]["data"][CONF_TOKEN] == "**REDACTED**"
        assert result["entry"]["data"][CONF_EMAIL] == "**REDACTED**"

    async def test_redacts_tracker_coordinates(self, hass):
        entry = MockConfigEntry(
            domain=DOMAIN,
            unique_id="bike@example.com",
            data={CONF_EMAIL: "bike@example.com", CONF_TOKEN: "t"},
        )
        entry.add_to_hass(hass)
        entry.runtime_data = _mock_coordinator([SAMPLE_TRACKER])

        result = await diagnostics.async_get_config_entry_diagnostics(hass, entry)
        tracker = result["trackers"][0]
        # GPS lat/lon and lockedLat/lon must be redacted.
        for key in ("latitude", "longitude", "lockedLatitude", "lockedLongitude", "altitude"):
            assert tracker[key] == "**REDACTED**", key
        # Non-sensitive fields stay.
        assert tracker["trackerName"] == "Test bike"
        assert tracker["odometer"] == 12345

    async def test_includes_coordinator_meta(self, hass):
        entry = MockConfigEntry(
            domain=DOMAIN,
            unique_id="bike@example.com",
            data={CONF_EMAIL: "x", CONF_TOKEN: "t"},
        )
        entry.add_to_hass(hass)
        entry.runtime_data = _mock_coordinator([SAMPLE_TRACKER])

        result = await diagnostics.async_get_config_entry_diagnostics(hass, entry)
        assert result["update_interval_seconds"] == 60.0
        assert result["last_update_success"] is True
        # Paths keep their shape, account identifiers are masked.
        assert result["unsupported_paths"] == ["/v1/subscriptions/axusub_…", "/v1/trackers/tracker_…/manual-lock"]
        assert result["skipped_vehicles"] == 0
        assert result["session_expires"] == "2027-02-20T17:28:02.117Z"

    async def test_accessories_keep_values_and_hide_identity(self, hass):
        coord = _mock_coordinator([SAMPLE_TRACKER])
        wheel = (await diagnostics._accessories(coord, 999))["live_wheels"][0]
        assert wheel["front"] == {"macAddress": "**REDACTED**", "pressure": 2.4}
        assert wheel["id"] == wheel["name"] == "**REDACTED**"

    async def test_accessories_error_does_not_break_the_download(self, hass):
        coord = _mock_coordinator([SAMPLE_TRACKER])
        coord.client.get_accessories.side_effect = GeoRideError("GET /v1/trackers/tracker_5634qxjxee9a failed")
        assert await diagnostics._accessories(coord, 999) == {"error": "GET /v1/trackers/tracker_… failed"}


class TestDeviceDiagnostics:
    async def test_returns_redacted_tracker_payload(self, hass):
        entry = MockConfigEntry(
            domain=DOMAIN,
            unique_id="bike@example.com",
            data={CONF_EMAIL: "x", CONF_TOKEN: "t"},
        )
        entry.add_to_hass(hass)
        entry.runtime_data = _mock_coordinator([SAMPLE_TRACKER])

        # Register the device in the device registry so async_get_device works.
        device_registry = dr.async_get(hass)
        device = device_registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, "999")},
            name="Test bike",
        )

        result = await diagnostics.async_get_device_diagnostics(hass, entry, device)
        assert "tracker" in result
        assert result["accessories"]["live_wheels"][0]["front"]["pressure"] == 2.4
        assert result["tracker"]["latitude"] == "**REDACTED**"
        assert result["tracker"]["trackerName"] == "Test bike"

    async def test_unknown_tracker_returns_error(self, hass):
        entry = MockConfigEntry(
            domain=DOMAIN,
            unique_id="bike@example.com",
            data={CONF_EMAIL: "x", CONF_TOKEN: "t"},
        )
        entry.add_to_hass(hass)
        entry.runtime_data = _mock_coordinator([])  # empty snapshot

        # Build a device with an identifier the coordinator doesn't know.
        device_registry = dr.async_get(hass)
        device = device_registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, "404")},
            name="Phantom",
        )

        result = await diagnostics.async_get_device_diagnostics(hass, entry, device)
        assert "error" in result

    async def test_no_georide_identifier_returns_error(self, hass):
        entry = MockConfigEntry(
            domain=DOMAIN,
            unique_id="bike@example.com",
            data={CONF_EMAIL: "x", CONF_TOKEN: "t"},
        )
        entry.add_to_hass(hass)
        entry.runtime_data = _mock_coordinator([SAMPLE_TRACKER])

        # Device with only a non-georide identifier (would be a HA bug if ever
        # happened, but the diagnostics code guards against it).
        device_registry = dr.async_get(hass)
        device = device_registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={("other_domain", "x")},
            name="Foreign",
        )

        result = await diagnostics.async_get_device_diagnostics(hass, entry, device)
        assert "error" in result
