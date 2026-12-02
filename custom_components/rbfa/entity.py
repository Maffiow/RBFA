"""Base entity for the RBFA integration."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MyCoordinator


class RbfaEntity(CoordinatorEntity[MyCoordinator]):
    """Base class for RBFA entities: every entity belongs to the team's device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: MyCoordinator) -> None:
        super().__init__(coordinator)
        info = coordinator.team_info or {}
        club = info.get("clubId")
        self._attr_device_info = DeviceInfo(
            # The entry ID, not the team ID: team IDs change every season, and
            # the reconfigure flow keeps the same device for the new ID.
            identifiers={(DOMAIN, coordinator.config_entry.entry_id)},
            name=coordinator.team_name,
            manufacturer="RBFA",
            model=info.get("name"),
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=(
                f"https://www.rbfa.be/nl/club/{club}/ploeg/{coordinator.team}/kalender"
                if club
                else None
            ),
        )
