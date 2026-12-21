"""Platform for sensor integration."""
from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.config_entries import ConfigEntry

from .const import (
    CONF_SHOW_RANKING,
    CONF_SHOW_REFEREE,
    DOMAIN,
    GEOCODING_ATTRIBUTION,
    MATCH_STATES,
    get_option,
)
from .coordinator import MyCoordinator
from .entity import RbfaEntity

# The coordinator fetches the data, so entity updates need no limit.
PARALLEL_UPDATES = 0

SENSORS = (
    SensorEntityDescription(
        key="starttime",
        translation_key="starttime",
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
    SensorEntityDescription(
        key="endtime",
        translation_key="endtime",
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
    SensorEntityDescription(
        key="hometeam",
        translation_key="hometeam",
    ),
    SensorEntityDescription(
        key="awayteam",
        translation_key="awayteam",
    ),
    SensorEntityDescription(
        key="location",
        translation_key="location",
    ),
    SensorEntityDescription(
        key="series",
        translation_key="series",
    ),
    SensorEntityDescription(
        key="referee",
        translation_key="referee",
    ),
    SensorEntityDescription(
        key="state",
        translation_key="state",
        device_class=SensorDeviceClass.ENUM,
        options=list(MATCH_STATES),
    ),
    SensorEntityDescription(
        key="matchid",
        translation_key="matchid",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RBFA sensors based on a config entry."""
    coordinator: MyCoordinator = entry.runtime_data
    show_referee = get_option(entry, CONF_SHOW_REFEREE, True)

    entities: list[SensorEntity] = [
        RbfaSensor(coordinator, description, collection)
        for description in SENSORS
        if show_referee or description.key != "referee"
        for collection in ("upcoming", "lastmatch")
    ]
    if get_option(entry, CONF_SHOW_RANKING, True):
        entities.append(RbfaRankingsSensor(coordinator))
    entities.extend(RbfaMembersSensor(coordinator, key) for key in ("players", "staff"))
    async_add_entities(entities)


class RbfaSensor(RbfaEntity, SensorEntity):
    """Sensor showing one field of the upcoming or last match."""

    _attr_entity_registry_enabled_default = False
    # Squads are large and rarely change; keep them out of the recorder.
    _unrecorded_attributes = frozenset({"squads"})

    def __init__(
        self,
        coordinator: MyCoordinator,
        description: SensorEntityDescription,
        collection: str,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self.collection = collection
        self.team = coordinator.team
        self._attr_unique_id = f"{DOMAIN}_{collection}_{description.key}_{self.team}"
        # Every field exists twice, for the upcoming and for the last match.
        # Each half has its own name, so a dashboard never shows two entities
        # called "Series"; the unique ID, and with it the entity ID of an
        # existing installation, stays as it was.
        self._attr_translation_key = f"{description.translation_key}_{collection}"

    @property
    def _match(self) -> dict | None:
        return (self.coordinator.data or {}).get(self.collection)

    @property
    def native_value(self):
        match = self._match
        if match is not None:
            return match.get(self.entity_description.key)
        return None

    @property
    def entity_picture(self) -> str | None:
        match = self._match
        if match is None:
            return None

        key = self.entity_description.key
        if key in ("hometeam", "awayteam"):
            return match.get(f"{key}logo")
        if key == "series" and match.get("channel"):
            logo = match["channel"].upper()
            return f"https://www.rbfa.be/assets/img/icons/organisers/Logo{logo}.svg"
        return None

    @property
    def attribution(self) -> str | None:
        """Credit OpenStreetMap when the location carries its coordinates."""
        match = self._match
        if (
            self.entity_description.key == "location"
            and match is not None
            and match.get("latitude") is not None
        ):
            return GEOCODING_ATTRIBUTION
        return None

    @property
    def extra_state_attributes(self):
        """Return attributes for sensor.

        baseid, tag and field identify the sensor, so cards can find the
        other sensors of the same match without knowing entity IDs.
        """
        key = self.entity_description.key
        attributes = {
            "baseid": self.team,
            "tag": self.collection,
            "field": key,
            "team": self.coordinator.team_name,
        }
        match = self._match
        if match is None:
            return attributes

        if key == "location" and match.get("venue"):
            attributes["venue"] = match["venue"]
        if key == "location" and match.get("latitude") is not None:
            attributes["latitude"] = match["latitude"]
            attributes["longitude"] = match["longitude"]

        if key == "series" and match.get("seriesid"):
            attributes["id"] = match["seriesid"]
        if key in ("hometeam", "awayteam"):
            for field in ("id", "goals", "penalties", "position"):
                value = match.get(f"{key}{field}")
                if value is not None:
                    attributes[field] = value

        if key == "series":
            if match.get("ranking"):
                attributes["ranking"] = match["ranking"]
            elif match.get("teams"):
                # No ranking published yet: the teams of the series instead.
                attributes["teams"] = match["teams"]
            if match.get("squads"):
                attributes["squads"] = match["squads"]

        return attributes


class RbfaRankingsSensor(RbfaEntity, SensorEntity):
    """Number of series the team plays in, with every ranking as attribute."""

    _attr_translation_key = "rankings"
    _attr_entity_registry_enabled_default = False
    # Rankings change every match day; history of them is of little use.
    _unrecorded_attributes = frozenset({"series"})

    def __init__(self, coordinator: MyCoordinator) -> None:
        super().__init__(coordinator)
        self.team = coordinator.team
        self._attr_unique_id = f"{DOMAIN}_rankings_{self.team}"

    @property
    def _series(self) -> list[dict]:
        return (self.coordinator.data or {}).get("rankings") or []

    @property
    def native_value(self) -> int:
        return len(self._series)

    @property
    def extra_state_attributes(self):
        return {
            "baseid": self.team,
            "team": self.coordinator.team_name,
            "field": "rankings",
            "series": self._series,
        }


class RbfaMembersSensor(RbfaEntity, SensorEntity):
    """Number of players or staff members of the team, with the list as attribute.

    Players carry their number of matches and goals this season, staff their
    function. Names of (often young) players: disabled by default and kept out
    of the recorder.
    """

    _attr_entity_registry_enabled_default = False
    # Set on the class: Home Assistant reads it when the class is created.
    _unrecorded_attributes = frozenset({"players", "staff"})

    def __init__(self, coordinator: MyCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self.team = coordinator.team
        self._key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{DOMAIN}_{key}_{self.team}"

    @property
    def _members(self) -> list[dict] | None:
        members = (self.coordinator.data or {}).get("members")
        return None if members is None else members.get(self._key) or []

    @property
    def native_value(self) -> int | None:
        members = self._members
        return None if members is None else len(members)

    @property
    def extra_state_attributes(self):
        return {
            "baseid": self.team,
            "team": self.coordinator.team_name,
            "field": self._key,
            self._key: self._members or [],
        }
