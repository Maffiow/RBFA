"""Data update coordinator for the RBFA integration."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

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
    MATCH_STATES,
    MAX_DETAIL_FETCHES,
    REQUEST_DELAY,
    SQUAD_REFRESH,
    TZ,
    UPDATE_INTERVAL,
    get_option,
)
from .geocode import Geocoder

_LOGGER = logging.getLogger(__name__)


class MyCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch the calendar, match details and rankings of one team.

    coordinator.data = {
        "team":      team info dict (clubName, name, logo, ...) or None,
        "upcoming":  match dict of the next match, or None,
        "lastmatch": match dict of the previous match, or None,
        "events":    list of calendar event dicts,
        "members":   {"players": [...], "staff": [...]} of the team, or None,
        "rankings":  list of {"seriesId", "name", "ranking": [...]} for every
                     series of the team (empty when rankings are off),
    }
    """

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_TEAM]}",
            update_interval=UPDATE_INTERVAL,
        )
        self.team: str = str(entry.data[CONF_TEAM]).strip()
        self.api = RbfaApi(async_get_clientsession(hass), min_interval=REQUEST_DELAY)
        self._team_info: dict | None = None
        # match id -> {"location", "referee", "geo_query": str | None}
        self._details: dict[str, dict[str, str | None]] = {}
        # Rankings of every series of the team, kept when a refresh fails.
        self._rankings: list[dict] = []
        # team id -> (fetched at, {"players": [...], "staff": [...]})
        self._squads: dict[str, tuple[datetime, dict[str, list[dict]]]] = {}

    @property
    def team_info(self) -> dict | None:
        """Club and team as RBFA returns them, once fetched."""
        return self._team_info

    @property
    def team_name(self) -> str:
        """Name of the team's device: the alternative name, or "club | team"."""
        alt_name = get_option(self.config_entry, CONF_ALT_NAME)
        if alt_name:
            return alt_name
        info = self._team_info or {}
        name = " | ".join(p for p in (info.get("clubName"), info.get("name")) if p)
        return name or f"{DOMAIN} {self.team}"

    @property
    def _issue_id(self) -> str:
        return f"team_not_found_{self.config_entry.entry_id}"

    async def _async_update_data(self) -> dict[str, Any]:
        entry = self.config_entry
        duration = int(get_option(entry, CONF_DURATION, DEFAULT_DURATION))
        show_ranking = get_option(entry, CONF_SHOW_RANKING, True)
        show_referee = get_option(entry, CONF_SHOW_REFEREE, True)
        show_coordinates = get_option(entry, CONF_SHOW_COORDINATES, True)

        try:
            if self._team_info is None:
                self._team_info = await self.api.get_team(self.team)
            calendar = await self.api.get_calendar(self.team)
        except RbfaBlockedError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="blocked",
                translation_placeholders={"error": str(err)},
            ) from err
        except RbfaError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err

        if self._team_info is None and not calendar:
            # Team IDs change every season; tell the user in Repairs how to
            # move to the new one instead of only failing in the log.
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                self._issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.ERROR,
                translation_key="team_not_found",
                translation_placeholders={
                    "team": self.team,
                    "title": self.config_entry.title,
                },
            )
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="team_not_found",
                translation_placeholders={"team": self.team},
            )
        ir.async_delete_issue(self.hass, DOMAIN, self._issue_id)
        calendar = calendar or []

        tz = dt_util.get_time_zone(TZ)
        now = dt_util.utcnow()
        matches = []
        for item in calendar:
            start = datetime.fromisoformat(item["startTime"]).replace(tzinfo=tz)
            matches.append((item, start, start + timedelta(minutes=duration)))
        matches.sort(key=lambda m: m[1])

        upcoming_idx = next(
            (i for i, (_, _, end) in enumerate(matches) if end >= now), None
        )
        if upcoming_idx is None:
            last_idx = len(matches) - 1 if matches else None
        else:
            last_idx = upcoming_idx - 1 if upcoming_idx > 0 else None

        await self._update_details(matches, upcoming_idx, last_idx, now)

        upcoming = (
            self._match_data(*matches[upcoming_idx], show_referee)
            if upcoming_idx is not None
            else None
        )
        lastmatch = (
            self._match_data(*matches[last_idx], show_referee)
            if last_idx is not None
            else None
        )

        members = await self._update_members()
        current = [m for m in (upcoming, lastmatch) if m]
        if show_ranking:
            await self._add_rankings(current, calendar)
            await self._update_team_rankings()
        if show_coordinates:
            await self._add_coordinates(current)

        return {
            "team": self._team_info,
            "upcoming": upcoming,
            "lastmatch": lastmatch,
            "events": [self._event(*m) for m in matches],
            "rankings": self._rankings if show_ranking else [],
            "members": members,
        }

    async def _update_members(self) -> dict[str, list[dict]] | None:
        """Players and staff of the team itself, fetched every SQUAD_REFRESH.

        Shares the squad cache with the opponents in the series; a failure
        keeps the last known list.
        """
        now = dt_util.utcnow()
        cached = self._squads.get(self.team)
        if cached is None or now - cached[0] >= SQUAD_REFRESH:
            try:
                members = await self.api.get_team_members(self.team)
            except RbfaError as err:
                _LOGGER.debug("Members of %s failed: %s", self.team, err)
            else:
                cached = (now, _parse_squad(members))
                self._squads[self.team] = cached
        return cached[1] if cached else None

    async def _update_team_rankings(self) -> None:
        """Rankings of every series the team plays in (league, cup, ...)."""
        try:
            data = await self.api.get_team_rankings(self.team)
        except RbfaError as err:
            _LOGGER.debug("Series rankings of %s failed: %s", self.team, err)
            return
        _LOGGER.debug(
            "Series rankings of %s: %s",
            self.team,
            [
                (
                    s.get("id"),
                    s.get("visibility"),
                    [(r.get("type"), len(r.get("teams") or [])) for r in s.get("rankings") or []],
                )
                for s in (data or {}).get("rankings") or []
            ],
        )
        self._rankings = _parse_team_rankings(data)

    async def _add_coordinates(self, items: list[dict]) -> None:
        """Latitude/longitude of the match locations (OpenStreetMap)."""
        geocoder = Geocoder.get(self.hass)
        for match in items:
            query = self._details.get(match["matchid"], {}).get("geo_query")
            if not query:
                continue
            coordinates = await geocoder.async_resolve(query)
            if coordinates:
                match.update(coordinates)

    async def _update_details(
        self,
        matches: list[tuple[dict, datetime, datetime]],
        upcoming_idx: int | None,
        last_idx: int | None,
        now: datetime,
    ) -> None:
        """Fetch location/referee for a limited number of matches.

        The next match is refreshed every update (referee may still change);
        other matches only once, nearest first, a few per update.
        """
        todo: list[str] = []
        if upcoming_idx is not None:
            todo.append(matches[upcoming_idx][0]["id"])
        if last_idx is not None and matches[last_idx][0]["id"] not in self._details:
            todo.append(matches[last_idx][0]["id"])

        uncached = sorted(
            (m for m in matches if m[0]["id"] not in self._details and m[0]["id"] not in todo),
            key=lambda m: abs(m[1] - now),
        )
        todo.extend(m[0]["id"] for m in uncached[:MAX_DETAIL_FETCHES])

        for match_id in todo:
            try:
                detail = await self.api.get_match_detail(match_id)
            except RbfaBlockedError as err:
                _LOGGER.warning("Stopped fetching match details: %s", err)
                return
            except RbfaError as err:
                _LOGGER.debug("Match detail %s failed: %s", match_id, err)
                continue
            self._details[match_id] = _parse_detail(detail)

    async def _add_rankings(self, items: list[dict], calendar: list[dict]) -> None:
        cache: dict[str, list[dict]] = {}
        for match in items:
            series = match["seriesid"]
            if series not in cache:
                try:
                    cache[series] = _parse_ranking(await self.api.get_rankings(series))
                except RbfaError as err:
                    _LOGGER.debug("Ranking for %s failed: %s", series, err)
                    cache[series] = []
            match["ranking"] = cache[series]
            if not cache[series]:
                # No ranking: a series that has not started yet, or a failed
                # fetch. The calendar still names the teams of the series.
                match["teams"] = _series_teams(calendar, series)
            match["squads"] = await self._squads_for(cache[series] or match["teams"])
            for rank in cache[series]:
                if rank["id"] == match["hometeamid"]:
                    match["hometeamposition"] = rank["position"]
                if rank["id"] == match["awayteamid"]:
                    match["awayteamposition"] = rank["position"]

    async def _squads_for(self, ranking: list[dict]) -> dict[str, dict]:
        """Return players and staff of every team in a series, keyed by team id.

        Cached per team; a stale or missing squad is fetched again, and a
        failure keeps whatever was fetched before.
        """
        now = dt_util.utcnow()
        for rank in ranking:
            team_id = rank.get("id")
            if not team_id:
                continue
            cached = self._squads.get(team_id)
            if cached and now - cached[0] < SQUAD_REFRESH:
                continue
            try:
                members = await self.api.get_team_members(team_id)
            except RbfaBlockedError as err:
                _LOGGER.warning("Stopped fetching squads: %s", err)
                break
            except RbfaError as err:
                _LOGGER.debug("Squad of team %s failed: %s", team_id, err)
                continue
            self._squads[team_id] = (now, _parse_squad(members))

        return {
            rank["id"]: self._squads[rank["id"]][1]
            for rank in ranking
            if rank.get("id") in self._squads
        }

    def _match_data(
        self, item: dict, start: datetime, end: datetime, show_referee: bool
    ) -> dict[str, Any]:
        detail = self._details.get(item["id"], {})
        outcome = item.get("outcome") or {}
        home = item.get("homeTeam") or {}
        away = item.get("awayTeam") or {}
        series = item.get("series") or {}

        referee = None
        if show_referee:
            referee = detail.get("referee") or _calendar_referee(item)

        return {
            "matchid": item["id"],
            "team": self.team,
            "state": _match_state(item.get("state")),
            "latitude": None,
            "longitude": None,
            "channel": item.get("channel") or "",
            "starttime": start,
            "endtime": end,
            "location": detail.get("location"),
            "venue": detail.get("venue"),
            "referee": referee,
            "hometeam": home.get("name"),
            "hometeamid": home.get("id"),
            "hometeamlogo": home.get("logo"),
            "hometeamgoals": outcome.get("homeTeamGoals"),
            "hometeampenalties": outcome.get("homeTeamPenaltiesScored"),
            "hometeamposition": None,
            "awayteam": away.get("name"),
            "awayteamid": away.get("id"),
            "awayteamlogo": away.get("logo"),
            "awayteamgoals": outcome.get("awayTeamGoals"),
            "awayteampenalties": outcome.get("awayTeamPenaltiesScored"),
            "awayteamposition": None,
            "series": series.get("name"),
            "seriesid": series.get("id"),
            "ranking": [],
            "teams": [],
            "squads": {},
        }

    def _event(self, item: dict, start: datetime, end: datetime) -> dict[str, Any]:
        outcome = item.get("outcome") or {}
        series = (item.get("series") or {}).get("name") or ""
        description = f"{series} (state: {item.get('state')})"

        if outcome.get("homeTeamGoals") is not None:
            description += (
                f"; Goals: {outcome['homeTeamGoals']} - {outcome.get('awayTeamGoals')}"
            )
        if outcome.get("homeTeamPenaltiesScored") is not None:
            description += (
                f"; Penalties: {outcome['homeTeamPenaltiesScored']}"
                f" - {outcome.get('awayTeamPenaltiesScored')}"
            )

        return {
            "uid": item["id"],
            "starttime": start,
            "endtime": end,
            "summary": f"{(item.get('homeTeam') or {}).get('name')} - "
            f"{(item.get('awayTeam') or {}).get('name')}",
            "location": self._details.get(item["id"], {}).get("location"),
            "description": description,
        }


def _parse_detail(detail: dict | None) -> dict[str, str | None]:
    if not detail:
        return {"location": None, "referee": None, "geo_query": None, "venue": None}

    location = None
    geo_query = None
    venue = None
    loc = detail.get("location")
    if loc:
        venue = (loc.get("name") or "").strip() or None
        address = (loc.get("address") or "").strip()
        city = (loc.get("city") or "").strip()
        if address and city:
            postal = (loc.get("postalCode") or "").strip()
            geo_query = " ".join(f"{address}, {postal} {city}, Belgium".split())
        location = f"{loc.get('address')}\n{loc.get('postalCode')} {loc.get('city')}\nBelgium"

    referee = None
    for official in detail.get("officials") or []:
        if official.get("function") == "referee":
            referee = f"{official.get('firstName')} {official.get('lastName')}"
            break

    return {
        "location": location,
        "referee": referee,
        "geo_query": geo_query,
        "venue": venue,
    }


def _match_state(state: str | None) -> str | None:
    """RBFA match state as an option of the state sensor, or None if unknown."""
    state = (state or "").lower()
    return state if state in MATCH_STATES else None


def _calendar_referee(item: dict) -> str | None:
    """The calendar lists officials without function; only trust a single one."""
    officials = item.get("officials") or []
    if len(officials) == 1:
        return f"{officials[0].get('firstName')} {officials[0].get('lastName')}"
    return None


def _parse_ranking(data: dict | None) -> list[dict]:
    rankings = (data or {}).get("rankings") or []
    if not rankings:
        return []
    return [
        {
            "position": t.get("position"),
            "team": t.get("name"),
            "id": t.get("teamId"),
            "logo": t.get("logo"),
            "matches": t.get("matchesPlayed"),
            "fairplay": t.get("fairplayPercentage"),
        }
        for t in rankings[0].get("teams") or []
    ]


def _series_teams(calendar: list[dict], series_id: str) -> list[dict]:
    """The teams of one series, taken from the team's own calendar.

    RBFA publishes no ranking for a series until it has started, so a new
    series would otherwise have nothing to show. Both teams of every match
    together are its participants, as far as the calendar reaches, without
    their positions. Names keep the squad suffix the calendar gives them
    ("A 2"), which a ranking leaves out.
    """
    teams: dict[str, dict] = {}
    for item in calendar:
        if str((item.get("series") or {}).get("id") or "") != series_id:
            continue
        for side in ("homeTeam", "awayTeam"):
            team = item.get(side) or {}
            team_id = team.get("id")
            if not team_id or team_id in teams:
                continue
            teams[team_id] = {
                "position": None,
                "team": team.get("name"),
                "id": team_id,
                "logo": team.get("logo"),
                "matches": None,
                "fairplay": None,
            }
    return sorted(teams.values(), key=lambda t: (t["team"] or "").casefold())


# Fields of a team in a ranking, as RBFA names them.
RANKING_FIELDS = (
    "teamId",
    "name",
    "position",
    "clubId",
    "logo",
    "points",
    "matchesPlayed",
    "matchesWon",
    "matchesDrawn",
    "matchesLost",
    "goalsFor",
    "goalsAgainst",
    "goalDifference",
    "fairplayPercentage",
)


# Result fields RBFA hides in series without public standings (youth).
RESULT_FIELDS = frozenset(
    {
        "points",
        "matchesWon",
        "matchesDrawn",
        "matchesLost",
        "goalsFor",
        "goalsAgainst",
        "goalDifference",
    }
)


def _parse_team_rankings(data: dict | None) -> list[dict]:
    """The general ranking of each series, as far as RBFA shows it publicly.

    Youth series have no public standings (showRanking is false) but do show
    the fair play table; those are kept without their results.
    """
    series_list = []
    for series in (data or {}).get("rankings") or []:
        visibility = series.get("visibility") or {}
        show_ranking = visibility.get("showRanking") is not False
        show_fairplay = visibility.get("showFairplay") is not False
        if not (show_ranking or show_fairplay):
            continue
        rankings = series.get("rankings") or []
        general = next(
            (r for r in rankings if r.get("type") == "generalRanking"), None
        ) or next((r for r in rankings if r.get("teams")), None)
        teams = (general or {}).get("teams") or []
        if not teams:
            continue
        series_list.append(
            {
                "seriesId": str(series.get("id")),
                "name": series.get("name"),
                "showRanking": show_ranking,
                "showFairplay": show_fairplay,
                "ranking": [
                    {
                        f: None if (f in RESULT_FIELDS and not show_ranking) else team.get(f)
                        for f in RANKING_FIELDS
                    }
                    for team in teams
                ],
            }
        )
    return series_list


def _person_name(person: dict) -> str:
    """RBFA lists people as upper-case LASTNAME FIRSTNAME; make it readable."""
    first = (person.get("firstName") or "").strip().title()
    last = (person.get("lastName") or "").strip().title()
    return f"{first} {last}".strip()


def _parse_squad(data: dict | None) -> dict[str, list[dict]]:
    data = data or {}
    players = []
    for player in data.get("players") or []:
        stats = player.get("statistics") or {}
        players.append(
            {
                "name": _person_name(player),
                "matches": stats.get("numberOfMatches") or 0,
                "goals": stats.get("numberOfGoals") or 0,
            }
        )

    staff = []
    for member in data.get("staff") or []:
        function = member.get("function") or []
        if isinstance(function, str):
            function = [function]
        staff.append({"name": _person_name(member), "function": ", ".join(function)})

    return {"players": players, "staff": staff}
