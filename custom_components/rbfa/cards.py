"""Serve the RBFA dashboard cards and load them in the frontend."""
from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

URL_BASE = "/rbfa_static"
CARDS_FILE = "rbfa-cards.js"


async def async_register_cards(hass: HomeAssistant) -> None:
    """Serve www/ and add the cards to every dashboard, once per start.

    Without the http or frontend integration (as in tests) there is nothing to
    register; the sensors work without the cards.
    """
    data = hass.data.setdefault(DOMAIN, {})
    if data.get("cards") or hass.http is None or "frontend" not in hass.config.components:
        return
    data["cards"] = True

    # Imported here: both integrations are optional (after_dependencies).
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    await _async_register_static_paths(
        hass, [StaticPathConfig(URL_BASE, str(Path(__file__).parent / "www"), False)]
    )
    # The version in the URL makes browsers fetch the cards again after an update.
    version = (await async_get_integration(hass, DOMAIN)).version
    add_extra_js_url(hass, f"{URL_BASE}/{CARDS_FILE}?v={version}")
    _LOGGER.debug("RBFA cards registered at %s/%s", URL_BASE, CARDS_FILE)


async def _async_register_static_paths(hass: HomeAssistant, configs: list) -> None:
    await hass.http.async_register_static_paths(configs)
