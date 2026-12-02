# RBFA for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![Validate](https://github.com/Maffiow/RBFA/actions/workflows/validate.yaml/badge.svg)](https://github.com/Maffiow/RBFA/actions/workflows/validate.yaml)
[![Tests](https://github.com/Maffiow/RBFA/actions/workflows/tests.yaml/badge.svg)](https://github.com/Maffiow/RBFA/actions/workflows/tests.yaml)
[![Release](https://img.shields.io/github/v/release/Maffiow/RBFA)](https://github.com/Maffiow/RBFA/releases)

**English** · [Nederlands](README.nl.md)

Follow your Belgian football team in Home Assistant: the match calendar, the next and the
previous match, the series with its ranking and fair play standings, and the squads of every
team in the series. The data comes from the Royal Belgian Football Association
([RBFA](https://www.rbfa.be/)) website, which serves
[Voetbal Vlaanderen](https://www.voetbalvlaanderen.be/) and [ACFF](https://www.acff.be/).

It works for every team that has a page on rbfa.be, from the first team down to the youngest
youth teams.

## Contents

- [What you get](#what-you-get)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Entities](#entities)
- [Attributes](#attributes)
- [How and when data is refreshed](#how-and-when-data-is-refreshed)
- [Youth series: no ranking, but fair play](#youth-series-no-ranking-but-fair-play)
- [Example cards](#example-cards)
- [Use cases](#use-cases)
- [Known limitations](#known-limitations)
- [Removing the integration](#removing-the-integration)
- [Updates](#updates)
- [Troubleshooting](#troubleshooting)
- [Releasing a new version (maintainers)](#releasing-a-new-version-maintainers)

## What you get

| | |
|---|---|
| 📅 **Calendar** | Every match of the season as a calendar event, with location, series and (when published) the score. Usable in the calendar panel, in calendar cards and as an automation trigger. |
| ⏭️ **Next match** | Start and end time, home and away team with club logo, location, series, referee and the RBFA match ID. |
| ⏮️ **Previous match** | The same set of sensors for the last match, including goals and penalties when RBFA publishes them. |
| 🏆 **Ranking** | The ranking of the series as an attribute: position, team, logo and matches played. |
| 🤝 **Fair play** | The fair play percentage of every team in the series. |
| 👥 **Squads** | Players (with matches played and goals) and staff (with their function) of *every* team in the series. |
| 🧑‍⚖️ **Referee** | The referee of the match, when one is assigned. |

Everything is read-only: the integration never changes anything on rbfa.be and needs no account.

## Requirements

- **Home Assistant 2024.12.0 or newer.** Older versions cannot open the integration's options
  (*Configure*); HACS does not offer the integration on them.
- Internet access from Home Assistant to `rbfa.be`.

Every change is tested automatically on the minimum version (2024.12.0) and on the newest
Home Assistant release, and the tests run again every week so a new Home Assistant release
or a change on rbfa.be is noticed quickly. Version 1.2.2 was also verified on a live
Home Assistant 2026.11.0 installation.

## Installation

### HACS (recommended)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Maffiow&repository=RBFA&category=integration)

Or manually:

1. In Home Assistant open **HACS** → menu (⋮) → **Custom repositories**.
2. Repository: `https://github.com/Maffiow/RBFA`, type: **Integration** → **Add**.
3. Search for **RBFA** in HACS, click **Download** and restart Home Assistant.

> Already using another `rbfa` integration? Remove it in HACS first (or delete
> `/config/custom_components/rbfa`), then install this one. Your existing configuration
> and entity IDs are kept.

### Manual

Copy `custom_components/rbfa` to `/config/custom_components/rbfa` and restart Home Assistant.

## Configuration

**Settings → Devices & services → Add integration → RBFA**

![Configuration](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/config-dialog.png)

| Field | Description |
|---|---|
| Team | The number after `ploeg` in the URL of the team page. For `https://www.rbfa.be/nl/club/1932/ploeg/378177/overzicht` that is `378177`. |
| Alternative name | Optional name for the calendar (default: `club \| team`, e.g. `EENDRACHT MECHELEN A/D MAAS \| U10 A`). |
| Duration | Match duration in minutes including the break; used for the end time of calendar events and to decide when a match is over. |
| Show ranking | Fetch the ranking, the fair play standings and the squads of the series. |
| Show referee | Fetch the referee and create the referee sensors. |

All settings except the team can be changed later via **Configure** on the integration.
To follow several teams, add the integration once per team. The integration is listed as
`team ID - club | team`, e.g. `378177 - EENDRACHT MECHELEN A/D MAAS | U10 A`.

### A new season: change the team ID

**Team IDs change every season.** When RBFA no longer knows the team, the integration shows a
message under **Settings → Repairs**. Look up the new ID in the URL of the team page, then go to
**Settings → Devices & services → RBFA**, open the menu (⋮) next to the team and choose
**Reconfigure**. Enter the new ID: the entities keep their entity IDs, so dashboards and
automations keep working.

## Entities

Each configured team is a **device** (a service, named like the calendar) with one calendar and
two sets of sensors: one for the **upcoming** match and one for the **last** match. The device
page links to the team on rbfa.be.

| Entity | State | Notes |
|---|---|---|
| Calendar | `on` while a match is being played | Named `club \| team` or your alternative name. Holds every match of the season. |
| Start time | Kick-off (timestamp) | |
| Finish time | Kick-off + duration (timestamp) | |
| Home team | Team name | Entity picture is the club logo. |
| Away team | Team name | Entity picture is the club logo. |
| Location | Address of the ground, on three lines | Empty until RBFA publishes it. |
| Series | Name of the series | Entity picture is the logo of the organiser. Carries the ranking and the squads. |
| Referee | Name of the referee | Only when *Show referee* is on; `unknown` when none is assigned. |
| Match ID | RBFA match ID | Diagnostic entity. Handy for a link to `https://www.rbfa.be/nl/wedstrijd/<id>`. |

Good to know:

- **Sensors are disabled by default.** Enable the ones you need under
  **Settings → Devices & services → RBFA → entities**.
- **Entity IDs follow your Home Assistant language.** In English you get `sensor.home_team`,
  in Dutch `sensor.thuis`. The examples below use the Dutch IDs. Since 1.3.0 the sensors
  belong to the team's device, so a team added from then on gets IDs that start with the
  device name, like `sensor.eendracht_mechelen_a_d_maas_u10_a_thuis`; teams added earlier keep
  their IDs. You can rename any entity ID in its settings.
- **Two sets, one suffix.** Both sets share the same names, so Home Assistant gives the second
  one a `_2` suffix (`sensor.thuis` and `sensor.thuis_2`). Check the `tag` attribute to see
  which is which: `upcoming` or `lastmatch`.

## Attributes

Every sensor has:

| Attribute | Meaning |
|---|---|
| `baseid` | The team ID you configured. |
| `tag` | `upcoming` or `lastmatch`. |

**Home team** and **Away team** add:

| Attribute | Meaning |
|---|---|
| `id` | RBFA team ID of that team. |
| `goals` | Goals scored, when the score is published. |
| `penalties` | Penalties scored in a shoot-out, when applicable. |
| `position` | Position in the ranking of the series. |
| `entity_picture` | URL of the club logo. |

**Series** adds:

| Attribute | Meaning |
|---|---|
| `ranking` | List with one entry per team: `position`, `team`, `id`, `logo`, `matches` (played) and `fairplay` (percentage). |
| `squads` | Players and staff per team, keyed by team ID (see below). Not stored in the recorder. |

`squads` looks like this:

```yaml
"378177":
  players:
    - name: Jan Janssens
      matches: 8        # matches played according to the match sheets
      goals: 0
  staff:
    - name: Piet Peeters
      function: T1      # T1, T2, Officiële Team Afgevaardigde, ...
```

> **Privacy.** Squads contain the names that RBFA publishes on the public team page, which
> for youth teams are the names of children. The attribute is kept out of the recorder
> database. Think twice before sharing screenshots or exposing it outside your home.

## How and when data is refreshed

- Everything is refreshed **every 30 minutes**.
- Requests are spaced **one second apart**; the RBFA website blocks clients that fire bursts.
- The location and referee of the next match are refreshed on every update. Other matches
  are looked up once, a few per update, nearest first.
- **Squads are refreshed at most every 12 hours**, one request per team in the series.
- If RBFA is unreachable or blocks a request, the previous data is kept and the update is
  retried on the next cycle.

## Youth series: no ranking, but fair play

For the youngest age groups (7 to 12 years in Flanders) the football federations
**deliberately do not publish scores or a ranking**. RBFA still returns the list of teams,
so for those series:

- `position` is simply the order in which RBFA lists the teams, not a real standing;
- `goals` stays empty;
- `fairplay` *is* filled in. After each match the person filling in the match sheet rates
  both teams on five points: players, supporters, coaches, team delegate and fair play
  parent. Teams averaging over 80% receive a fair play certificate.
  [More about the fair play standings](https://voetbalvlaanderensupport.zendesk.com/hc/nl/articles/15311010709917-Hoe-gaat-het-fairplayklassement-in-zijn-werk) (Dutch).

In these series the team names from RBFA also end in a short code such as `A 2`, as in
`E. Mechelen a/d Maas A 2`.

## Example cards

![Example](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/example-cards.png)

All examples are [Markdown cards](https://www.home-assistant.io/dashboards/markdown/) and
need no custom cards. Replace the entity IDs with the ones in your installation.

### Match card

<img src="https://raw.githubusercontent.com/Maffiow/RBFA/main/images/match-card.png" alt="Match card" width="528">

```
<table width="100%">
<tr><th colspan=2>{{ states('sensor.reeks') }}</th></tr>
<tr><th colspan=2>
<a href="https://www.rbfa.be/nl/wedstrijd/{{ states('sensor.wedstrijd_id') }}">{{ as_timestamp(states('sensor.start')) | timestamp_custom('%d-%m-%y om %H:%M uur') }}</a>
</th></tr>
<tr>
<td align="center"><img src="{{ state_attr('sensor.thuis', 'entity_picture') }}" width="64"></td>
<td align="center"><img src="{{ state_attr('sensor.uit', 'entity_picture') }}" width="64"></td>
</tr>
<tr>
<td align="center">{{ states('sensor.thuis') }}</td>
<td align="center">{{ states('sensor.uit') }}</td>
</tr>
<tr><td align="center" colspan="2">{{ states('sensor.locatie') | replace("\n", ", ") }}</td></tr>
<tr><td align="center" colspan="2">Scheidsrechter: {{ states('sensor.scheidsrechter') }}</td></tr>
</table>
```

### Ranking card

<img src="https://raw.githubusercontent.com/Maffiow/RBFA/main/images/ranking-card.png" alt="Ranking" width="528">

Uses the `ranking` attribute of the series sensor and the `baseid` attribute (your team ID)
to print your own team in bold:

```yaml
type: markdown
title: Ranking
content: >-
  {% set sensor = "sensor.reeks" %}
  **{{ states(sensor) }}**

  {% for item in state_attr(sensor, "ranking") or [] %}
  {{ item.position }}. {% if item.id == state_attr(sensor, "baseid") %}**{{ item.team }}**{% else %}{{ item.team }}{% endif %}
  {% endfor %}
```

### Fair play card

<img src="https://raw.githubusercontent.com/Maffiow/RBFA/main/images/fairplay-card.png" alt="Fair play" width="528">

Sorts the teams of the series by fair play percentage:

```yaml
type: markdown
title: Fair play
content: >-
  {% set sensor = "sensor.reeks" %}
  {% for item in (state_attr(sensor, "ranking") or [])
     | selectattr("fairplay", "number")
     | sort(attribute="fairplay", reverse=true) %}
  {{ loop.index }}. {% if item.id == state_attr(sensor, "baseid") %}**{{ item.team }}**{% else %}{{ item.team }}{% endif %} — {{ item.fairplay }}% ({{ item.matches }} matches)
  {% endfor %}
```

### Squad card

Lists the players and staff of your own team. Use another team ID instead of `baseid` to
show an opponent, for example `state_attr('sensor.thuis', 'id')`.

```yaml
type: markdown
title: Squad
content: >-
  {% set sensor = "sensor.reeks" %}
  {% set squad = (state_attr(sensor, "squads") or {}).get(state_attr(sensor, "baseid"), {}) %}
  **Players**

  {% for p in (squad.players or []) | sort(attribute="matches", reverse=true) %}
  - {{ p.name }} — {{ p.matches }} matches{% if p.goals %}, {{ p.goals }} goals{% endif %}

  {% endfor %}
  **Staff**

  {% for s in squad.staff or [] %}
  - {{ s.name }} ({{ s.function }})

  {% endfor %}
```

### Automation: reminder before the match

```yaml
alias: Match reminder
triggers:
  - trigger: calendar
    event: start
    entity_id: calendar.rbfa_378177   # your RBFA calendar
    offset: "-02:00:00"
actions:
  - action: notify.notify
    data:
      title: "⚽ {{ trigger.calendar_event.summary }}"
      message: "Kick-off in 2 hours at {{ trigger.calendar_event.location | replace('\n', ', ') }}"
mode: single
```

## Use cases

- **Never miss a match**: show the next match on a dashboard, with the club logos, the
  kick-off time and a link to the route to the ground (see the [example cards](#example-cards)).
- **Plan the weekend**: the calendar puts every match in the Home Assistant calendar, next to
  family calendars, and can be shown in any calendar card.
- **Reminders**: a notification the evening before or an hour before kick-off, with the
  address (see the [automation](#automation-reminder-before-the-match)).
- **Follow the series**: the ranking and fair play standings of the series, and the squads of
  the opponents, before the match.
- **Several children, several teams**: add the integration once per team; each team is its own
  device.

## Known limitations

- **No live scores.** RBFA publishes results after the match, often hours later; during the
  match the score stays empty. Data is refreshed every 30 minutes.
- **Youth series without a ranking.** RBFA publishes no ranking or scores for the youngest age
  groups; see [Youth series](#youth-series-no-ranking-but-fair-play).
- **The RBFA firewall.** The API sits behind a firewall that can block an IP address that sends
  too many requests, or requests from data centers. The integration keeps its requests low and
  retries on the next update; on a home connection this rarely happens.
- **Team IDs change every season.** Change the ID with **Reconfigure**, see
  [A new season](#a-new-season-change-the-team-id).
- **An unofficial API.** RBFA does not document its API and changes its website from time to
  time; a change can break the integration until an update follows (as in November 2026).
  The integration is tested every week against the live API.
- **Referee and location** are published by RBFA a few days before the match, sometimes later.

## Removing the integration

This integration follows the standard removal of an integration; nothing is left behind
on rbfa.be, since it uses no account.

1. Go to **Settings → Devices & services** and open **RBFA**.
2. Next to the team, open the menu (⋮) and choose **Delete**. Repeat this for every team.
3. To remove the files as well, open **HACS** (or the **Marketplace**), find **RBFA**,
   open the menu (⋮), choose **Remove** and restart Home Assistant.

Dashboards, automations and scripts that use the RBFA entities show them as unavailable
afterwards; remove or change those cards and automations yourself.

## Updates

New versions are published as [GitHub releases](https://github.com/Maffiow/RBFA/releases).
HACS checks for them automatically and shows an update in **Settings → Updates**.

### Install updates automatically

HACS creates an update entity for the integration (e.g. `update.rbfa_update`). This automation
installs new versions at night and restarts Home Assistant:

```yaml
alias: Auto-update RBFA
triggers:
  - trigger: time
    at: "04:00:00"
conditions:
  - condition: state
    entity_id: update.rbfa_update
    state: "on"
actions:
  - action: update.install
    target:
      entity_id: update.rbfa_update
  - delay: "00:01:00"
  - action: homeassistant.restart
mode: single
```

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| *"Team … not found on rbfa.be"*, or a message under **Repairs** | Team IDs change every season. Look up the new ID in the URL of the team page and change it with **Reconfigure**, see [A new season](#a-new-season-change-the-team-id). |
| *"request blocked by the RBFA firewall"* | The RBFA API sits behind a firewall that blocks requests that do not look like they come from the website. The integration sends browser-like requests and limits itself to a few calls per update; it retries automatically. Open an [issue](https://github.com/Maffiow/RBFA/issues) if it keeps happening. |
| *"PersistedQueryNotFound"* or *"Cannot query field …"* | rbfa.be changed its website. Since 1.2.2 the integration no longer depends on the website's internal query IDs, which fixed the *PersistedQueryNotFound* errors of November 2026. Update to the latest version; if the error remains, open an [issue](https://github.com/Maffiow/RBFA/issues). |
| Sensors are missing | They are disabled by default; enable them on the integration page. |
| `position` looks alphabetical, `goals` is empty | That series has no published ranking or scores, see [Youth series](#youth-series-no-ranking-but-fair-play). |
| `squads` or `ranking` is missing | *Show ranking* is off, or the first refresh after a restart is still running (squads take one request per team). |
| Location or referee is empty | RBFA has not published it yet; it is picked up on a later update. |

For a bug report, attach the diagnostics: **Settings → Devices & services → RBFA**, menu (⋮)
next to the team → **Download diagnostics**. The file holds the settings and the data fetched
from RBFA; the squads and the referee are left out, since those are names of people.

Debug logging:

```yaml
logger:
  logs:
    custom_components.rbfa: debug
```

## Releasing a new version (maintainers)

1. Change the code.
2. Bump `version` in `custom_components/rbfa/manifest.json` (e.g. `1.2.0` → `1.2.1`).
3. Push to `main`. The *Release* workflow creates tag `v1.2.1` and a GitHub release with
   generated notes; HACS users then see the update.

### Tests

The *Tests* workflow runs on every push and weekly:

- **Home Assistant 2024.12.0 (minimum)** and **latest**: sets the integration up in a real
  Home Assistant instance with recorded RBFA responses (`tests/fixtures`), and fails on any
  warning or deprecation notice about the integration.
- **Live RBFA API**: runs every query against rbfa.be, to catch changes on the website.

The latest job uses [`pytest-homeassistant`](https://github.com/home-assistant/core/tree/dev/packages/pytest-homeassistant),
the official test package of Home Assistant (2026.12 and newer). The minimum job uses the
community package `pytest-homeassistant-custom-component`, the only one that covers
Home Assistant 2024.12; `tests/compat.py` imports the helpers from whichever is installed.

Run them locally (Linux or macOS; Home Assistant does not run on Windows):

```bash
pip install pytest-homeassistant pytest-cov
pytest
python scripts/check_rbfa_api.py 378177
```

When raising the minimum version, update `homeassistant` in `hacs.json`, the minimum job in
`.github/workflows/tests.yaml` and the [Requirements](#requirements) above.

## License

[MIT](LICENSE)
