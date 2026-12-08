"""Coordinates of match locations, looked up with OpenStreetMap Nominatim."""
from __future__ import annotations

import asyncio
import logging
import math
from time import monotonic
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN,
    GEOCODING_BACKOFF,
    GEOCODING_INTERVAL,
    GEOCODING_RETRY,
    GEOCODING_STORE_VERSION,
    GEOCODING_URL,
)

_LOGGER = logging.getLogger(__name__)

TIMEOUT = aiohttp.ClientTimeout(total=10)
# Nominatim's usage policy asks for an identifying User-Agent.
USER_AGENT = "HomeAssistant-RBFA (https://github.com/Maffiow/RBFA)"


class Geocoder:
    """Resolve addresses to coordinates, with a cache shared by all teams.

    Lookups are spaced GEOCODING_INTERVAL seconds apart. An address that has to
    wait is skipped and resolved on a later coordinator update, so an update
    never blocks on geocoding.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(
            hass, GEOCODING_STORE_VERSION, f"{DOMAIN}_geocoding"
        )
        self._cache: dict[str, dict[str, Any]] | None = None
        self._lock = asyncio.Lock()
        self._next_request = 0.0

    @staticmethod
    def get(hass: HomeAssistant) -> Geocoder:
        """The geocoder of this Home Assistant instance."""
        data = hass.data.setdefault(DOMAIN, {})
        if "geocoder" not in data:
            data["geocoder"] = Geocoder(hass)
        return data["geocoder"]

    def cached(self, query: str) -> dict[str, float] | None:
        """Coordinates already known for an address, without a lookup."""
        entry = (self._cache or {}).get(_key(query))
        return dict(entry["coordinates"]) if entry and entry["coordinates"] else None

    async def async_resolve(self, query: str) -> dict[str, float] | None:
        """Coordinates of an address, or None when unknown (for now)."""
        key = _key(query)
        async with self._lock:
            if self._cache is None:
                self._cache = await self._store.async_load() or {}

            now = dt_util.utcnow().timestamp()
            entry = self._cache.get(key)
            if entry is not None:
                if entry["coordinates"]:
                    return dict(entry["coordinates"])
                if now < entry["retry_after"]:
                    return None

            if monotonic() < self._next_request:
                return None
            self._next_request = monotonic() + GEOCODING_INTERVAL

            coordinates: dict[str, float] = {}
            retry_after = now + GEOCODING_RETRY
            try:
                coordinates = await self._lookup(query)
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
                _LOGGER.warning("Could not geocode %r: %s", query, err)
                retry_after = now + GEOCODING_BACKOFF
                self._next_request = monotonic() + GEOCODING_BACKOFF

            self._cache[key] = {"coordinates": coordinates, "retry_after": retry_after}
            cache = self._cache
            self._store.async_delay_save(lambda: cache, 5)
            return dict(coordinates) or None

    async def _lookup(self, query: str) -> dict[str, float]:
        session = async_get_clientsession(self._hass)
        async with session.get(
            GEOCODING_URL,
            params={"q": query, "format": "jsonv2", "limit": 1, "countrycodes": "be"},
            headers={"User-Agent": USER_AGENT},
            timeout=TIMEOUT,
        ) as resp:
            resp.raise_for_status()
            results = await resp.json(content_type=None)

        if not isinstance(results, list):
            raise ValueError("unexpected response")
        if not results:
            return {}
        try:
            latitude = float(results[0]["lat"])
            longitude = float(results[0]["lon"])
        except (KeyError, TypeError) as err:
            raise ValueError("no coordinates in response") from err
        if not (
            math.isfinite(latitude)
            and math.isfinite(longitude)
            and -90 <= latitude <= 90
            and -180 <= longitude <= 180
        ):
            raise ValueError("invalid coordinates")
        return {"latitude": latitude, "longitude": longitude}


def _key(query: str) -> str:
    return " ".join(query.casefold().split())
