"""Diagnostics for the RBFA integration."""
from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

# Squads and referees are names of people, often children: keep them out of
# files that users attach to public bug reports.
TO_REDACT = {"squads", "members", "referee"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return the settings and the last data fetched from RBFA."""
    coordinator = entry.runtime_data
    return {
        "entry": {
            "title": entry.title,
            "data": dict(entry.data),
            "options": dict(entry.options),
        },
        "last_update_success": coordinator.last_update_success,
        # str() gives the translated message, with the RBFA error in it.
        "last_exception": str(coordinator.last_exception)
        if coordinator.last_exception
        else None,
        "data": async_redact_data(coordinator.data or {}, TO_REDACT),
    }
