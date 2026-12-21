"""Set up the integration in a real Home Assistant instance."""
from __future__ import annotations

import logging
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.const import EntityCategory
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from .compat import MockConfigEntry

from custom_components.rbfa.API import RbfaBlockedError, RbfaError
from custom_components.rbfa.cards import async_register_cards
from custom_components.rbfa.const import DOMAIN

from .conftest import COORDINATES, TEAM_ID, load_fixture

# The fixtures hold the 2026-27 season; pin "now" to two days before the
# KFC Turnhout - E. Mechelen a/d Maas match of 7 November 2026.
NOW = "2026-11-05 12:00:00+01:00"


def _entry(**options) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title=TEAM_ID,
        unique_id=TEAM_ID,
        data={"team": TEAM_ID, "duration": 105, "show_ranking": True, "show_referee": True},
        options=options,
    )


async def _setup(hass: HomeAssistant, entry: MockConfigEntry | None = None) -> MockConfigEntry:
    entry = entry or _entry()
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _state(hass: HomeAssistant, unique_id: str):
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, unique_id)
    assert entity_id, f"no entity for {unique_id}"
    return hass.states.get(entity_id)


def _calendar(hass: HomeAssistant) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(
        "calendar", DOMAIN, f"{DOMAIN}_calendar_{TEAM_ID}"
    )
    assert entity_id
    return entity_id


def _integration_problems(caplog: pytest.LogCaptureFixture) -> list[str]:
    """Warnings and errors about this integration, deprecations included."""
    return [
        record.getMessage()
        for record in caplog.records
        if record.levelno >= logging.WARNING
        and "rbfa" in (record.name + record.getMessage()).lower()
        # Logged for every custom integration, not a problem of this one.
        and "has not been tested by home assistant" not in record.getMessage().lower()
    ]


@pytest.mark.usefixtures("enable_all_entities")
async def test_setup_and_sensors(
    hass: HomeAssistant, mock_api, freezer, caplog: pytest.LogCaptureFixture
) -> None:
    """The entry loads, every entity gets a value and nothing is deprecated."""
    freezer.move_to(NOW)
    caplog.set_level(logging.WARNING)
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.LOADED

    state = hass.states.get(_calendar(hass))
    assert state.attributes["message"] == "KFC Turnhout A 2 - E. Mechelen a/d Maas A 2"
    assert "Turnhout" in state.attributes["location"]

    assert _state(hass, f"{DOMAIN}_upcoming_hometeam_{TEAM_ID}").state == "KFC Turnhout A 2"
    away = _state(hass, f"{DOMAIN}_upcoming_awayteam_{TEAM_ID}")
    assert away.state == "E. Mechelen a/d Maas A 2"
    assert away.attributes["id"] == TEAM_ID
    assert away.attributes["entity_picture"].endswith("05384.jpg")
    assert "Turnhout" in _state(hass, f"{DOMAIN}_upcoming_location_{TEAM_ID}").state

    series = _state(hass, f"{DOMAIN}_upcoming_series_{TEAM_ID}")
    assert series.attributes["entity_picture"].endswith("LogoVOETBALVLAANDEREN.svg")
    ranking = series.attributes["ranking"]
    assert len(ranking) == 8
    assert {"position", "team", "id", "logo", "matches", "fairplay"} <= set(ranking[0])
    squad = series.attributes["squads"][TEAM_ID]
    assert squad["players"] and squad["staff"]
    assert {"name", "matches", "goals"} == set(squad["players"][0])

    assert _state(hass, f"{DOMAIN}_lastmatch_hometeam_{TEAM_ID}").state == (
        "E. Mechelen a/d Maas A 2"
    )

    # Every match sensor tells cards which match and field it shows.
    assert away.attributes["baseid"] == TEAM_ID
    assert away.attributes["tag"] == "upcoming"
    assert away.attributes["field"] == "awayteam"
    assert away.attributes["team"]
    assert series.attributes["id"] == "CHP_132623"
    assert _state(hass, f"{DOMAIN}_upcoming_state_{TEAM_ID}").state == "planned"

    assert _integration_problems(caplog) == []


@pytest.mark.usefixtures("enable_all_entities")
async def test_each_half_names_its_match(hass: HomeAssistant, mock_api, freezer) -> None:
    """Every field exists twice, and the names say which match each one is."""
    freezer.move_to(NOW)
    await _setup(hass)
    for key in ("hometeam", "awayteam", "location", "starttime", "endtime",
                "series", "referee", "state", "matchid"):
        upcoming = _state(hass, f"{DOMAIN}_upcoming_{key}_{TEAM_ID}")
        lastmatch = _state(hass, f"{DOMAIN}_lastmatch_{key}_{TEAM_ID}")
        assert "(next match)" in upcoming.attributes["friendly_name"]
        assert "(last match)" in lastmatch.attributes["friendly_name"]


@pytest.mark.usefixtures("enable_all_entities")
async def test_rankings_sensor(hass: HomeAssistant, mock_api, freezer) -> None:
    """Every publicly ranked series of the team, with its general ranking."""
    freezer.move_to(NOW)
    await _setup(hass)
    rankings = _state(hass, f"{DOMAIN}_rankings_{TEAM_ID}")
    # The hidden cup and the series without ranking are left out.
    assert rankings.state == "2"
    assert rankings.attributes["baseid"] == TEAM_ID
    series, youth = rankings.attributes["series"]
    assert series["seriesId"] == "CHP_132623"
    assert series["name"] == "Fairplay"
    assert len(series["ranking"]) == 8
    first = series["ranking"][0]
    assert first["teamId"] == TEAM_ID
    assert {"points", "matchesWon", "goalDifference", "fairplayPercentage"} <= set(first)
    assert "__typename" not in first
    assert series["showRanking"] is True

    # A youth series without public standings keeps its fair play, not its results.
    assert youth["seriesId"] == "CHP_YOUTH"
    assert youth["showRanking"] is False
    assert youth["showFairplay"] is True
    assert youth["ranking"][0]["points"] is None
    assert youth["ranking"][0]["goalDifference"] is None
    assert youth["ranking"][0]["fairplayPercentage"] == 84
    assert youth["ranking"][0]["name"]


@pytest.mark.usefixtures("enable_all_entities")
async def test_members_sensors(hass: HomeAssistant, mock_api, freezer) -> None:
    """Players with their matches and goals, staff with their function."""
    freezer.move_to(NOW)
    await _setup(hass)

    players = _state(hass, f"{DOMAIN}_players_{TEAM_ID}")
    assert players.state == "4"
    assert players.attributes["baseid"] == TEAM_ID
    assert players.attributes["field"] == "players"
    assert players.attributes["team"]
    assert players.attributes["players"][0] == {"name": "Jonas Peeters", "matches": 11, "goals": 3}
    # Missing statistics count as zero.
    assert players.attributes["players"][2] == {"name": "Noah Maes", "matches": 1, "goals": 0}
    assert players.attributes["players"][3] == {"name": "Tim Voorbeeld", "matches": 0, "goals": 0}

    staff = _state(hass, f"{DOMAIN}_staff_{TEAM_ID}")
    assert staff.state == "2"
    assert staff.attributes["staff"] == [
        {"name": "Tom Trainer", "function": "T1"},
        {"name": "Ann Afgevaardigde", "function": "Officiële Team Afgevaardigde"},
    ]
    # The own team is fetched once and shared with the squads of the series.
    called = [c.args[0] for c in mock_api["members"].call_args_list]
    assert called.count(TEAM_ID) == 1


@pytest.mark.usefixtures("enable_all_entities")
async def test_members_keep_last_value(hass: HomeAssistant, mock_api, freezer) -> None:
    """A failed refresh keeps the list; without any list the state is unknown."""
    freezer.move_to(NOW)
    mock_api["members"].side_effect = RbfaError("HTTP 500")
    entry = await _setup(hass)
    assert _state(hass, f"{DOMAIN}_players_{TEAM_ID}").state == "unknown"
    assert _state(hass, f"{DOMAIN}_staff_{TEAM_ID}").attributes["staff"] == []

    mock_api["members"].side_effect = None
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, f"{DOMAIN}_players_{TEAM_ID}").state == "4"

    # After the refresh interval a failing fetch keeps the last list.
    freezer.tick(13 * 3600)
    mock_api["members"].side_effect = RbfaError("HTTP 500")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, f"{DOMAIN}_players_{TEAM_ID}").state == "4"
    assert _state(hass, f"{DOMAIN}_staff_{TEAM_ID}").state == "2"


@pytest.mark.usefixtures("enable_all_entities")
async def test_series_without_ranking_lists_its_teams(
    hass: HomeAssistant, mock_api, freezer
) -> None:
    """A series RBFA does not rank yet keeps its teams, taken from the calendar."""
    freezer.move_to(NOW)
    mock_api["rankings"].return_value = None
    await _setup(hass)

    series = _state(hass, f"{DOMAIN}_upcoming_series_{TEAM_ID}")
    assert "ranking" not in series.attributes
    teams = series.attributes["teams"]
    # Every team of the series plays the own team home and away.
    assert len(teams) == 8
    assert {"position", "team", "id", "logo", "matches", "fairplay"} <= set(teams[0])
    assert TEAM_ID in [team["id"] for team in teams]
    assert all(team["position"] is None for team in teams)
    assert [team["team"] for team in teams] == sorted(
        (team["team"] for team in teams), key=str.casefold
    )
    # The squads of the series are still fetched for the teams it found.
    assert series.attributes["squads"][TEAM_ID]["players"]


@pytest.mark.usefixtures("enable_all_entities")
async def test_series_teams_stay_within_their_series(
    hass: HomeAssistant, mock_api, freezer
) -> None:
    """Only the matches of the series itself count, not the rest of the calendar."""
    # Between two friendlies of series FRN_889, before the competition starts.
    freezer.move_to("2026-08-27 12:00:00+02:00")
    mock_api["rankings"].return_value = None
    await _setup(hass)

    series = _state(hass, f"{DOMAIN}_upcoming_series_{TEAM_ID}")
    assert series.attributes["id"] == "FRN_889"
    # The three FRN_889 friendlies, not the FRN_79 one or the competition.
    assert {team["id"] for team in series.attributes["teams"]} == {
        TEAM_ID,
        "383264",
        "377074",
        "381916",
    }


@pytest.mark.usefixtures("enable_all_entities")
async def test_rankings_keep_last_value_and_option_off(
    hass: HomeAssistant, mock_api, freezer
) -> None:
    """A failed refresh keeps the rankings; without rankings there is no sensor."""
    freezer.move_to(NOW)
    entry = await _setup(hass)
    mock_api["team_rankings"].side_effect = RbfaError("HTTP 500")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, f"{DOMAIN}_rankings_{TEAM_ID}").state == "2"

    hass.config_entries.async_update_entry(entry, options={"show_ranking": False})
    await hass.async_block_till_done()
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{DOMAIN}_rankings_{TEAM_ID}"
    )
    state = hass.states.get(entity_id)
    assert state is None or state.state == "unavailable"


@pytest.mark.usefixtures("enable_all_entities")
async def test_unknown_match_state(hass: HomeAssistant, mock_api, freezer) -> None:
    """A state RBFA adds later shows as unknown instead of breaking the sensor."""
    freezer.move_to(NOW)
    calendar = load_fixture("calendar")
    for item in calendar:
        item["state"] = "SomethingNew"
    mock_api["calendar"].return_value = calendar
    await _setup(hass)
    assert _state(hass, f"{DOMAIN}_upcoming_state_{TEAM_ID}").state == "unknown"


@pytest.mark.usefixtures("enable_all_entities")
async def test_location_coordinates(
    hass: HomeAssistant, mock_api, mock_geocoder, freezer
) -> None:
    """The location sensor gets coordinates from OpenStreetMap, with credit."""
    freezer.move_to(NOW)
    await _setup(hass)
    location = _state(hass, f"{DOMAIN}_upcoming_location_{TEAM_ID}")
    assert location.attributes["latitude"] == COORDINATES["latitude"]
    assert location.attributes["longitude"] == COORDINATES["longitude"]
    assert "OpenStreetMap" in location.attributes["attribution"]
    assert location.attributes["venue"] == "De Leemshoeve"
    mock_geocoder.assert_any_call("Stwg. Op Merksplas 80, 2300 Turnhout, Belgium")


@pytest.mark.usefixtures("enable_all_entities")
async def test_coordinates_option_off(
    hass: HomeAssistant, mock_api, mock_geocoder, freezer
) -> None:
    """With coordinates switched off, no address leaves Home Assistant."""
    freezer.move_to(NOW)
    await _setup(hass, _entry(show_coordinates=False))
    location = _state(hass, f"{DOMAIN}_upcoming_location_{TEAM_ID}")
    assert "latitude" not in location.attributes
    assert "attribution" not in location.attributes
    mock_geocoder.assert_not_called()


@pytest.mark.usefixtures("enable_all_entities")
async def test_unknown_coordinates(
    hass: HomeAssistant, mock_api, mock_geocoder, freezer
) -> None:
    """An address OpenStreetMap does not know leaves the coordinates out."""
    freezer.move_to(NOW)
    mock_geocoder.return_value = None
    await _setup(hass)
    assert "latitude" not in _state(
        hass, f"{DOMAIN}_upcoming_location_{TEAM_ID}"
    ).attributes


async def test_options_reload_and_unload(hass: HomeAssistant, mock_api, freezer) -> None:
    """Changing the options reloads the entry; the entry unloads cleanly."""
    freezer.move_to(NOW)
    entry = await _setup(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"duration": 60, "show_ranking": False, "show_referee": False},
    )
    await hass.async_block_till_done()
    assert entry.options["duration"] == 60
    assert entry.state is ConfigEntryState.LOADED

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (RbfaBlockedError("Access Denied"), "blocking requests"),
        (RbfaError("GetTeamCalendar: PersistedQueryNotFound"), "PersistedQueryNotFound"),
        (None, "not found on rbfa.be"),
    ],
)
async def test_setup_errors_retry(
    hass: HomeAssistant, mock_api, caplog, error, message
) -> None:
    """Errors on the first refresh leave the entry retrying, with a clear reason."""
    if error:
        mock_api["calendar"].side_effect = error
    else:
        mock_api["calendar"].return_value = []
        mock_api["team"].return_value = None
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert message in (entry.reason or "") + caplog.text


@pytest.mark.usefixtures("enable_all_entities")
async def test_failed_update_makes_entities_unavailable(
    hass: HomeAssistant, mock_api, freezer
) -> None:
    """Entities go unavailable while RBFA fails, and come back afterwards."""
    freezer.move_to(NOW)
    entry = await _setup(hass)
    coordinator = entry.runtime_data
    unique_id = f"{DOMAIN}_upcoming_hometeam_{TEAM_ID}"

    mock_api["calendar"].side_effect = RbfaError("HTTP 503")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, unique_id).state == "unavailable"

    mock_api["calendar"].side_effect = None
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, unique_id).state == "KFC Turnhout A 2"


@pytest.mark.usefixtures("enable_all_entities")
async def test_failing_details_and_rankings(hass: HomeAssistant, mock_api, freezer) -> None:
    """Failing match details or rankings do not break the update."""
    freezer.move_to(NOW)
    mock_api["detail"].side_effect = RbfaError("detail")
    mock_api["rankings"].side_effect = RbfaError("rankings")
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert "ranking" not in _state(hass, f"{DOMAIN}_upcoming_series_{TEAM_ID}").attributes
    assert _state(hass, f"{DOMAIN}_upcoming_location_{TEAM_ID}").state == "unknown"


@pytest.mark.usefixtures("enable_all_entities")
@pytest.mark.parametrize("error", [RbfaBlockedError("Access Denied"), RbfaError("HTTP 500")])
async def test_blocked_details_and_squads(
    hass: HomeAssistant, mock_api, freezer, error
) -> None:
    """A blocked or failing detail or squad request is skipped, the rest still loads."""
    freezer.move_to(NOW)
    mock_api["detail"].side_effect = error
    mock_api["members"].side_effect = error
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.LOADED
    series = _state(hass, f"{DOMAIN}_upcoming_series_{TEAM_ID}")
    assert len(series.attributes["ranking"]) == 8
    assert "squads" not in series.attributes


@pytest.mark.usefixtures("enable_all_entities")
async def test_scores_referee_and_no_channel(hass: HomeAssistant, mock_api, freezer) -> None:
    """Published scores, penalties and the referee end up in the entities."""
    freezer.move_to(NOW)
    calendar = load_fixture("calendar")
    for match in calendar:
        match.pop("channel", None)
        if match["startTime"].startswith("2026-10-31"):
            match["outcome"].update(
                homeTeamGoals=3,
                awayTeamGoals=3,
                homeTeamPenaltiesScored=4,
                awayTeamPenaltiesScored=2,
            )
    mock_api["calendar"].return_value = calendar
    detail = load_fixture("match_detail")
    detail["officials"] = [
        {"firstName": "An", "lastName": "Assistent", "function": "assistant"},
        {"firstName": "Piet", "lastName": "Fluit", "function": "referee"},
    ]
    mock_api["detail"].return_value = detail
    await _setup(hass)

    assert _state(hass, f"{DOMAIN}_upcoming_referee_{TEAM_ID}").state == "Piet Fluit"
    home = _state(hass, f"{DOMAIN}_lastmatch_hometeam_{TEAM_ID}")
    assert home.attributes["goals"] == 3
    assert home.attributes["penalties"] == 4
    assert home.attributes["position"] == 1
    series = _state(hass, f"{DOMAIN}_upcoming_series_{TEAM_ID}")
    assert "entity_picture" not in series.attributes

    calendar_id = _calendar(hass)
    events = await hass.services.async_call(
        "calendar",
        "get_events",
        {"start_date_time": "2026-10-31T00:00:00+01:00", "duration": {"hours": 24}},
        target={"entity_id": calendar_id},
        blocking=True,
        return_response=True,
    )
    description = events[calendar_id]["events"][0]["description"]
    assert "Goals: 3 - 3" in description
    assert "Penalties: 4 - 2" in description


@pytest.mark.usefixtures("enable_all_entities")
async def test_referee_from_calendar_when_detail_has_none(
    hass: HomeAssistant, mock_api, freezer
) -> None:
    """Without match details, a single official on the calendar is the referee."""
    freezer.move_to(NOW)
    calendar = load_fixture("calendar")
    for match in calendar:
        if match["startTime"].startswith("2026-11-07"):
            match["officials"] = [{"firstName": "Jan", "lastName": "Peeters"}]
    mock_api["calendar"].return_value = calendar
    mock_api["detail"].return_value = None
    await _setup(hass)
    assert _state(hass, f"{DOMAIN}_upcoming_referee_{TEAM_ID}").state == "Jan Peeters"
    assert _state(hass, f"{DOMAIN}_upcoming_location_{TEAM_ID}").state == "unknown"


@pytest.mark.usefixtures("enable_all_entities")
@pytest.mark.parametrize(
    ("now", "upcoming", "lastmatch"),
    [
        ("2026-07-01 12:00:00+02:00", "LS LEUT", None),
        ("2027-01-15 12:00:00+01:00", None, "E. Mechelen a/d Maas A 2"),
    ],
)
async def test_before_and_after_the_season(
    hass: HomeAssistant, mock_api, freezer, now, upcoming, lastmatch
) -> None:
    """Without a next or a previous match those sensors are empty, not broken."""
    freezer.move_to(now)
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.LOADED
    for collection, value in (("upcoming", upcoming), ("lastmatch", lastmatch)):
        state = _state(hass, f"{DOMAIN}_{collection}_hometeam_{TEAM_ID}").state
        assert state == (value or "unknown")
    assert hass.states.get(_calendar(hass)).state in ("on", "off")


async def test_alt_name_and_options_skip_requests(
    hass: HomeAssistant, mock_api, freezer
) -> None:
    """The calendar uses the alternative name; options switch off extra requests."""
    freezer.move_to(NOW)
    await _setup(
        hass, _entry(alt_name="Tiziano", show_ranking=False, show_referee=False)
    )
    assert hass.states.get(_calendar(hass)).attributes["friendly_name"] == "Tiziano"
    mock_api["rankings"].assert_not_called()
    mock_api["team_rankings"].assert_not_called()
    # Only the own team's players and staff, no squads of the opponents.
    mock_api["members"].assert_called_once_with(TEAM_ID)
    assert (
        er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{DOMAIN}_upcoming_referee_{TEAM_ID}"
        )
        is None
    )


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        (TEAM_ID, f"{TEAM_ID} - EENDRACHT MECHELEN A/D MAAS | U10 A"),
        ("Tiziano zijn ploeg", "Tiziano zijn ploeg"),
    ],
)
async def test_title_gets_team_name(
    hass: HomeAssistant, mock_api, freezer, title, expected
) -> None:
    """Old entries titled with the bare team ID get the team name; renamed ones do not."""
    freezer.move_to(NOW)
    entry = _entry()
    entry = MockConfigEntry(
        domain=DOMAIN, title=title, unique_id=TEAM_ID, data=dict(entry.data)
    )
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert entry.title == expected


def test_entry_title_without_team_info() -> None:
    from custom_components.rbfa.const import entry_title

    assert entry_title(TEAM_ID, None) == TEAM_ID
    assert entry_title(TEAM_ID, {"clubName": None, "name": None}) == TEAM_ID
    assert entry_title(TEAM_ID, {"name": "U10 A"}) == f"{TEAM_ID} - U10 A"


@pytest.mark.usefixtures("enable_all_entities")
async def test_device(hass: HomeAssistant, mock_api, freezer) -> None:
    """Each team is a service device; the calendar takes its name."""
    freezer.move_to(NOW)
    entry = await _setup(hass)
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert (DOMAIN, entry.entry_id) in device.identifiers
    assert device.name == "EENDRACHT MECHELEN A/D MAAS | U10 A"
    assert device.manufacturer == "RBFA"
    assert device.model == "U10 A"
    assert device.entry_type is dr.DeviceEntryType.SERVICE
    assert device.configuration_url == (
        f"https://www.rbfa.be/nl/club/1932/ploeg/{TEAM_ID}/kalender"
    )
    entities = er.async_entries_for_device(er.async_get(hass), device.id)
    assert len(entities) == 22  # calendar, 9 sensors per match, rankings, players, staff

    calendar = hass.states.get(_calendar(hass))
    assert calendar.attributes["friendly_name"] == "EENDRACHT MECHELEN A/D MAAS | U10 A"
    home = _state(hass, f"{DOMAIN}_upcoming_hometeam_{TEAM_ID}")
    assert home.attributes["friendly_name"].startswith("EENDRACHT MECHELEN A/D MAAS | U10 A ")

    matchid = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{DOMAIN}_upcoming_matchid_{TEAM_ID}"
    )
    assert er.async_get(hass).async_get(matchid).entity_category is EntityCategory.DIAGNOSTIC


async def test_team_name_fallbacks(hass: HomeAssistant, mock_api, freezer) -> None:
    """Without team info the device is named after the team ID."""
    freezer.move_to(NOW)
    entry = await _setup(hass)
    coordinator = entry.runtime_data
    assert coordinator.team_name == "EENDRACHT MECHELEN A/D MAAS | U10 A"
    coordinator._team_info = None
    assert coordinator.team_name == f"{DOMAIN} {TEAM_ID}"

    entity = hass.data["entity_components"]["calendar"].get_entity(_calendar(hass))
    coordinator.data = {**coordinator.data, "upcoming": None}
    assert entity.event is None


async def test_repair_issue_for_unknown_team(hass: HomeAssistant, mock_api, freezer) -> None:
    """An unknown team (a new season) raises a repair issue, which goes away once fixed."""
    freezer.move_to(NOW)
    mock_api["team"].return_value = None
    mock_api["calendar"].return_value = []
    entry = await _setup(hass)
    issue_id = f"team_not_found_{entry.entry_id}"
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.translation_key == "team_not_found"
    assert issue.translation_placeholders["team"] == TEAM_ID

    mock_api["team"].return_value = load_fixture("team")
    mock_api["calendar"].return_value = load_fixture("calendar")
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None


async def test_diagnostics(hass: HomeAssistant, mock_api, freezer) -> None:
    """Diagnostics hold the settings and data, without names of people."""
    from custom_components.rbfa.diagnostics import async_get_config_entry_diagnostics

    freezer.move_to(NOW)
    detail = load_fixture("match_detail")
    detail["officials"] = [{"firstName": "Piet", "lastName": "Fluit", "function": "referee"}]
    mock_api["detail"].return_value = detail
    entry = await _setup(hass)

    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["entry"]["data"]["team"] == TEAM_ID
    assert result["last_update_success"] is True
    assert result["last_exception"] is None
    upcoming = result["data"]["upcoming"]
    assert upcoming["hometeam"] == "KFC Turnhout A 2"
    assert upcoming["squads"] == "**REDACTED**"
    assert result["data"]["members"] == "**REDACTED**"
    assert "Peeters" not in str(result)
    assert upcoming["referee"] == "**REDACTED**"
    assert "Fluit" not in str(result)

    mock_api["calendar"].side_effect = RbfaError("HTTP 503")
    await entry.runtime_data.async_refresh()
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["last_update_success"] is False
    assert "HTTP 503" in result["last_exception"]


async def test_cards_are_served(hass: HomeAssistant, mock_api, freezer) -> None:
    """With the frontend running, the cards are served and loaded once."""
    frontend = pytest.importorskip("homeassistant.components.frontend")
    freezer.move_to(NOW)
    hass.config.components.add("frontend")
    with (
        patch.object(hass, "http", MagicMock()),
        patch(
            "custom_components.rbfa.cards._async_register_static_paths", AsyncMock()
        ) as register,
        patch.object(frontend, "add_extra_js_url") as add_js,
    ):
        await _setup(hass)
        # A second team (or a reload) does not register the cards again.
        await async_register_cards(hass)

    register.assert_awaited_once()
    (config,) = register.call_args.args[1]
    assert config.url_path == "/rbfa_static"
    assert config.path.endswith("www")
    add_js.assert_called_once()
    assert add_js.call_args.args[1].startswith("/rbfa_static/rbfa-cards.js?v=")


async def test_static_paths_go_to_http() -> None:
    """The static path helper hands the paths to the http integration."""
    from custom_components.rbfa.cards import _async_register_static_paths

    hass = MagicMock()
    hass.http.async_register_static_paths = AsyncMock()
    await _async_register_static_paths(hass, ["config"])
    hass.http.async_register_static_paths.assert_awaited_once_with(["config"])
