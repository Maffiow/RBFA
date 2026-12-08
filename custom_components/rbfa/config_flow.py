"""Config flow for the RBFA integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import UnitOfTime
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .API import RbfaApi, RbfaBlockedError, RbfaError
from .const import (
    CONF_ALT_NAME,
    CONF_DURATION,
    CONF_SHOW_COORDINATES,
    CONF_SHOW_RANKING,
    CONF_SHOW_REFEREE,
    CONF_TEAM,
    DEFAULT_DURATION,
    DOMAIN,
    entry_title,
    get_option,
)

_LOGGER = logging.getLogger(__name__)

DURATION_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=5,
        max=180,
        step=5,
        mode=selector.NumberSelectorMode.BOX,
        unit_of_measurement=UnitOfTime.MINUTES,
    )
)


class RbfaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config flow for RBFA."""

    VERSION = 1
    MINOR_VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            team = str(user_input[CONF_TEAM]).strip()
            user_input[CONF_TEAM] = team
            await self.async_set_unique_id(team)
            self._abort_if_unique_id_configured()

            api = RbfaApi(async_get_clientsession(self.hass))
            try:
                info = await api.get_team(team)
            except RbfaBlockedError:
                errors["base"] = "blocked"
            except RbfaError as err:
                _LOGGER.debug("Validating team %s failed: %s", team, err)
                errors["base"] = "cannot_connect"
            else:
                if info is None:
                    errors[CONF_TEAM] = "invalid_team"
                else:
                    return self.async_create_entry(
                        title=entry_title(team, info), data=user_input
                    )

        schema = vol.Schema(
            {
                vol.Required(CONF_TEAM): str,
                vol.Optional(CONF_ALT_NAME): str,
                vol.Required(CONF_DURATION, default=DEFAULT_DURATION): DURATION_SELECTOR,
                vol.Required(CONF_SHOW_RANKING, default=True): bool,
                vol.Required(CONF_SHOW_REFEREE, default=True): bool,
                vol.Required(CONF_SHOW_COORDINATES, default=True): bool,
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Move an existing entry to another team ID, e.g. for a new season.

        The entities keep their entity IDs (and so dashboards and automations
        keep working): their unique IDs move to the new team ID.
        """
        entry = self._get_reconfigure_entry()
        old = entry.data[CONF_TEAM]
        errors: dict[str, str] = {}

        if user_input is not None:
            team = str(user_input[CONF_TEAM]).strip()
            if team != old:
                await self.async_set_unique_id(team)
                self._abort_if_unique_id_configured()

            api = RbfaApi(async_get_clientsession(self.hass))
            try:
                info = await api.get_team(team)
            except RbfaBlockedError:
                errors["base"] = "blocked"
            except RbfaError as err:
                _LOGGER.debug("Validating team %s failed: %s", team, err)
                errors["base"] = "cannot_connect"
            else:
                if info is None:
                    errors[CONF_TEAM] = "invalid_team"
                else:
                    if team != old:
                        await _move_entities(self.hass, entry, old, team)
                    # Keep a title the user chose; replace the generated one.
                    title = entry.title
                    if title == old or title.startswith(f"{old} - "):
                        title = entry_title(team, info)
                    return self.async_update_reload_and_abort(
                        entry,
                        unique_id=team,
                        title=title,
                        data_updates={CONF_TEAM: team},
                    )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema({vol.Required(CONF_TEAM, default=old): str}),
            description_placeholders={"team": old},
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Create the options flow."""
        return RbfaOptionsFlow()


async def _move_entities(hass, entry: ConfigEntry, old: str, new: str) -> None:
    """Give the entities of the entry unique IDs with the new team ID."""

    @callback
    def _migrate(entity: er.RegistryEntry) -> dict[str, str] | None:
        suffix = f"_{old}"
        if entity.unique_id.endswith(suffix):
            return {"new_unique_id": entity.unique_id[: -len(suffix)] + f"_{new}"}
        return None

    await er.async_migrate_entries(hass, entry.entry_id, _migrate)


class RbfaOptionsFlow(OptionsFlow):
    """Options for an existing RBFA team."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        entry = self.config_entry
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_ALT_NAME,
                    description={"suggested_value": get_option(entry, CONF_ALT_NAME, "")},
                ): str,
                vol.Required(
                    CONF_DURATION,
                    default=get_option(entry, CONF_DURATION, DEFAULT_DURATION),
                ): DURATION_SELECTOR,
                vol.Required(
                    CONF_SHOW_RANKING, default=get_option(entry, CONF_SHOW_RANKING, True)
                ): bool,
                vol.Required(
                    CONF_SHOW_REFEREE, default=get_option(entry, CONF_SHOW_REFEREE, True)
                ): bool,
                vol.Required(
                    CONF_SHOW_COORDINATES,
                    default=get_option(entry, CONF_SHOW_COORDINATES, True),
                ): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
