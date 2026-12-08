"""The RBFA integration."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .cards import async_register_cards
from .const import entry_title
from .coordinator import MyCoordinator

PLATFORMS = [Platform.CALENDAR, Platform.SENSOR]

type RbfaConfigEntry = ConfigEntry[MyCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: RbfaConfigEntry) -> bool:
    """Set up RBFA from a config entry."""
    await async_register_cards(hass)
    coordinator = MyCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator

    # Entries created before 1.2.5 are titled with the bare team ID. Add the
    # team name, but leave a title the user changed alone.
    if entry.title == coordinator.team:
        title = entry_title(coordinator.team, (coordinator.data or {}).get("team"))
        if title != entry.title:
            hass.config_entries.async_update_entry(entry, title=title)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: RbfaConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_options_updated(hass: HomeAssistant, entry: RbfaConfigEntry) -> None:
    """Reload so changed options (duration, referee, ...) take effect."""
    await hass.config_entries.async_reload(entry.entry_id)
