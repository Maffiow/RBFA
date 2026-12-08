"""Tests for the OpenStreetMap geocoder."""
from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant

from custom_components.rbfa.const import GEOCODING_URL
from custom_components.rbfa.geocode import Geocoder

from .compat import AiohttpClientMocker

ADDRESS = "Sportlaan 1, 1000 Brussel, Belgium"
RESULT = [{"lat": "50.8467", "lon": "4.3525"}]


@pytest.fixture
def mock_geocoder():
    """Use the real geocoder here (overrides the autouse mock)."""
    yield None


@pytest.fixture
def clock():
    """A monotonic clock the test can move."""
    now = [1000.0]
    with patch("custom_components.rbfa.geocode.monotonic", side_effect=lambda: now[0]):
        yield now


async def test_lookup_and_cache(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, clock
) -> None:
    """An address is looked up once and then served from the cache."""
    aioclient_mock.get(GEOCODING_URL, json=RESULT)
    geocoder = Geocoder.get(hass)
    assert Geocoder.get(hass) is geocoder

    expected = {"latitude": 50.8467, "longitude": 4.3525}
    assert await geocoder.async_resolve(ADDRESS) == expected
    assert await geocoder.async_resolve(f"  {ADDRESS.upper()} ") == expected
    assert geocoder.cached(ADDRESS) == expected
    assert aioclient_mock.call_count == 1

    _, url, _, headers = aioclient_mock.mock_calls[0]
    assert url.query["q"] == ADDRESS
    assert url.query["countrycodes"] == "be"
    assert "RBFA" in headers["User-Agent"]


async def test_lookups_are_spaced(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, clock
) -> None:
    """A second new address waits for a later update instead of blocking."""
    aioclient_mock.get(GEOCODING_URL, json=RESULT)
    geocoder = Geocoder(hass)
    assert await geocoder.async_resolve(ADDRESS)
    assert await geocoder.async_resolve("Kerkstraat 2, 2000 Antwerpen, Belgium") is None
    assert aioclient_mock.call_count == 1

    clock[0] += 20
    assert await geocoder.async_resolve("Kerkstraat 2, 2000 Antwerpen, Belgium")
    assert aioclient_mock.call_count == 2


async def test_unknown_address_is_retried_later(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, clock, freezer
) -> None:
    """An address without result is not asked again until a day later."""
    aioclient_mock.get(GEOCODING_URL, json=[])
    geocoder = Geocoder(hass)
    assert await geocoder.async_resolve(ADDRESS) is None
    clock[0] += 20
    assert await geocoder.async_resolve(ADDRESS) is None
    assert aioclient_mock.call_count == 1

    freezer.tick(25 * 60 * 60)
    assert await geocoder.async_resolve(ADDRESS) is None
    assert aioclient_mock.call_count == 2


@pytest.mark.parametrize(
    "kwargs",
    [
        {"status": 503},
        {"json": {"error": "nope"}},
        {"json": [{"lat": "999", "lon": "4"}]},
        {"json": [{"display_name": "no coordinates"}]},
    ],
)
async def test_errors_back_off(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, clock, kwargs
) -> None:
    """A failing service pauses all lookups for an hour."""
    aioclient_mock.get(GEOCODING_URL, **kwargs)
    geocoder = Geocoder(hass)
    assert await geocoder.async_resolve(ADDRESS) is None
    clock[0] += 20
    assert await geocoder.async_resolve("Kerkstraat 2, 2000 Antwerpen, Belgium") is None
    assert aioclient_mock.call_count == 1
