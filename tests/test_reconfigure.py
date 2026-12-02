"""Reconfigure flow: move a team to a new team ID (a new season)."""
from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.rbfa.API import RbfaBlockedError, RbfaError
from custom_components.rbfa.const import DOMAIN

from .compat import MockConfigEntry
from .conftest import TEAM_ID

NEW_ID = "412345"
NOW = "2026-11-05 12:00:00+01:00"
TITLE = f"{TEAM_ID} - EENDRACHT MECHELEN A/D MAAS | U10 A"


@pytest.fixture(autouse=True)
def mock_flow_session():
    """The flow's own HTTP session; the API calls themselves are mocked."""
    with patch("custom_components.rbfa.config_flow.async_get_clientsession"):
        yield


async def _setup(hass: HomeAssistant, title: str = TEAM_ID) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=title,
        unique_id=TEAM_ID,
        data={"team": TEAM_ID, "duration": 105, "show_ranking": True, "show_referee": True},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _start(hass: HomeAssistant, entry: MockConfigEntry):
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_RECONFIGURE, "entry_id": entry.entry_id},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    return result


async def test_new_season_keeps_entity_ids(hass: HomeAssistant, mock_api, freezer) -> None:
    """A new team ID moves the entities instead of creating new ones."""
    freezer.move_to(NOW)
    entry = await _setup(hass)
    registry = er.async_get(hass)
    before = {
        e.unique_id: e.entity_id
        for e in er.async_entries_for_config_entry(registry, entry.entry_id)
    }
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert entry.title == TITLE

    result = await _start(hass, entry)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"team": f" {NEW_ID} "}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.unique_id == NEW_ID
    assert entry.data["team"] == NEW_ID
    assert entry.title == f"{NEW_ID} - EENDRACHT MECHELEN A/D MAAS | U10 A"
    after = {
        e.unique_id: e.entity_id
        for e in er.async_entries_for_config_entry(registry, entry.entry_id)
    }
    assert after == {
        unique_id.replace(TEAM_ID, NEW_ID): entity_id
        for unique_id, entity_id in before.items()
    }
    assert [d.id for d in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)] == [
        device.id
    ]


async def test_same_team_and_own_title(hass: HomeAssistant, mock_api, freezer) -> None:
    """Confirming the same ID just reloads; a title the user chose is kept."""
    freezer.move_to(NOW)
    entry = await _setup(hass, title="Tiziano")
    result = await _start(hass, entry)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"team": TEAM_ID}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert entry.title == "Tiziano"
    assert entry.unique_id == TEAM_ID


async def test_team_of_another_entry(hass: HomeAssistant, mock_api, freezer) -> None:
    freezer.move_to(NOW)
    MockConfigEntry(domain=DOMAIN, unique_id=NEW_ID, data={"team": NEW_ID}).add_to_hass(hass)
    entry = await _setup(hass)
    result = await _start(hass, entry)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"team": NEW_ID}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert entry.data["team"] == TEAM_ID


@pytest.mark.parametrize(
    ("side_effect", "return_value", "errors"),
    [
        (RbfaBlockedError("Access Denied"), None, {"base": "blocked"}),
        (RbfaError("HTTP 500"), None, {"base": "cannot_connect"}),
        (None, None, {"team": "invalid_team"}),
    ],
)
async def test_errors_recover(
    hass: HomeAssistant, mock_api, freezer, side_effect, return_value, errors
) -> None:
    """Every error is shown, and the user can finish once it is gone."""
    freezer.move_to(NOW)
    entry = await _setup(hass)
    team_info = mock_api["team"].return_value

    result = await _start(hass, entry)
    mock_api["team"].side_effect = side_effect
    mock_api["team"].return_value = return_value
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"team": NEW_ID}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == errors

    mock_api["team"].side_effect = None
    mock_api["team"].return_value = team_info
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"team": NEW_ID}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert entry.unique_id == NEW_ID
