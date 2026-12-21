# RBFA for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![Validate](https://github.com/Maffiow/RBFA/actions/workflows/validate.yaml/badge.svg)](https://github.com/Maffiow/RBFA/actions/workflows/validate.yaml)
[![Tests](https://github.com/Maffiow/RBFA/actions/workflows/tests.yaml/badge.svg)](https://github.com/Maffiow/RBFA/actions/workflows/tests.yaml)
[![Release](https://img.shields.io/github/v/release/Maffiow/RBFA)](https://github.com/Maffiow/RBFA/releases)

**English** · [Nederlands](README.nl.md)

Follow your Belgian football team in Home Assistant: the next and the last match, the match
calendar, and the standings of every series your team plays in. With two dashboard cards
that are ready to use and can be dressed in your club colours.

![RBFA cards](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/rbfa-cards.png)

It works for every team with a page on [rbfa.be](https://www.rbfa.be/) (Voetbal Vlaanderen
and ACFF), from the first team down to the youngest youth teams. No account needed.

- [Installation](#installation)
- [Adding a team](#adding-a-team)
- [The cards](#the-cards): [match card](#match-card) · [ranking card](#ranking-card) · [club colours](#club-colours)
- [Automations](#automations)
- [Entities and attributes](#entities-and-attributes)
- [Good to know](#good-to-know) · [Troubleshooting](#troubleshooting) · [Development](#development)

## Installation

1. Click the button to open the repository in HACS, or add `https://github.com/Maffiow/RBFA`
   as a custom repository of type **Integration** (HACS → ⋮ → **Custom repositories**).

   [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Maffiow&repository=RBFA&category=integration)

2. Click **Download**.
3. Restart Home Assistant.

Requires Home Assistant **2024.12** or newer. The cards come with the integration: there is
no separate dashboard resource to add.

## Adding a team

1. Open the team page on rbfa.be and copy the number after `ploeg` in the URL.
   For `https://www.rbfa.be/nl/club/1932/ploeg/378177/overzicht` that is **378177**.
2. **Settings → Devices & services → Add integration → RBFA**, and enter the number.

   ![Configuration](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/config-dialog.png)

3. Open the team's device and **enable the sensors** you want (they are disabled by default).
   For the cards, enable at least the sensors of the *upcoming* match and the *Rankings*
   sensor.

| Option | |
|---|---|
| Alternative name | Name of the device and calendar (default `club \| team`). |
| Duration | Match length in minutes including the break; sets the end time. |
| Show results and rankings | Fetch standings, fair play and squads. |
| Show referee | Fetch the referee. |
| Look up coordinates | Find the latitude and longitude of the ground via OpenStreetMap, for maps and route buttons. Off: no address leaves Home Assistant. |

Everything except the team can be changed later under **Configure**. To follow several teams,
add the integration once per team.

> **New season, new number.** RBFA gives teams a new number every season. When the old one
> stops working, a message appears under **Settings → Repairs**. Choose **Reconfigure** on the
> integration and enter the new number: entity IDs stay the same, so dashboards and
> automations keep working.

## The cards

All four cards appear in the card picker (**Add card → RBFA match / ranking / squad /
player**) with a visual editor. Everything below also works in YAML.

### Match card

![Match card](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/rbfa-match-card.png)

```yaml
type: custom:rbfa-match-card
entity: sensor.my_team_start      # any match sensor of the team
```

Before the match it shows the kick-off time with a countdown ("tomorrow", "in 3 hours",
"live"); afterwards the score, penalties and a W/D/L badge for your team. Postponed and
forfeited matches are marked. The chips open the route to the ground, show the referee and
link to the match on rbfa.be.

| Option | Default | |
|---|---|---|
| `entity` | | Any RBFA match sensor of the team. The card finds the other sensors itself. |
| `tag` | from `entity` | `upcoming` or `lastmatch`. Two cards with the same entity show both matches. |
| `title` | Next match | Header text. |
| `theme` | `rbfa` | Club theme, see [club colours](#club-colours). |
| `style` | `hero` | `hero` (stadium gradient), `glass` (for dark dashboards) or `ha` (your Home Assistant theme). |
| `language` | your HA language | `nl`, `fr` or `en`. |
| `maps` | `google` | Route via `google`, `apple`, `waze` or `osm`. |
| `compact` | `false` | Smaller logos and text, for a phone or a side column. |
| `show_countdown` | `true` | Countdown before kick-off. |
| `show_position` | `true` | Position of both teams in the table. |
| `show_series` | `true` | Series name in the header. |
| `show_venue` | `true` | Name of the ground on the route chip. |
| `show_route` | `true` | Route button. |
| `show_referee` | `true` | Referee chip. |
| `show_rbfa_link` | `true` | Link to the match on rbfa.be. |
| `highlight_own_team` | `true` | Ring around your own team's logo. |
| `show_header` | `true` | Header with icon and title. |
| `radius` | 28 | Corner radius in pixels. |

### Ranking card

```yaml
type: custom:rbfa-ranking-card
entity: sensor.my_team_rankings
```

All series of the team as tabs (league, cup, autumn and spring rounds), your own team
highlighted and the next opponent marked with a dot. In youth series, where RBFA publishes no
standings, the card shows the teams and the **fair play** table instead.

![Ranking card styles](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/rbfa-ranking-styles.png)

| Option | Default | |
|---|---|---|
| `entity` | | The *Rankings* sensor of the team. The *Series* sensor works too. |
| `series_id` | all, as tabs | Show one series only, e.g. `CHP_132623`. |
| `view` | `auto` | `standings`, `fairplay`, `both`, or `auto`: standings when there are points, otherwise both. |
| `columns` | auto | Any of `played`, `won`, `drawn`, `lost`, `goals`, `diff`, `points`, `fairplay`. |
| `max_rows` | 0 (all) | Show this many standings rows, centred on your own team. |
| `highlight_own_team` | `true` | Highlight your own team. |
| `highlight_next_opponent` | `true` | Mark the next opponent. |
| `show_logos` | `true` | Club logos. |
| `compact` | `false` | Narrow rows, fewer columns. |
| `title`, `theme`, `style`, `language`, `show_header`, `radius` | | As on the match card. |

The won, drawn and lost columns show whenever the series has results. The goals column
needs a wide card, and on a very narrow card (under 360 px) won/drawn/lost are hidden too.

The fair play table has its own options, so it stays complete when you shorten the standings:

| Option | Default | |
|---|---|---|
| `fairplay_rows` | 0 (all) | Show this many fair play rows, centred on your own team. |
| `fairplay_sort` | `percentage` | `percentage`, `position` (official order) or `name`. |
| `fairplay_good` | 90 | Green from this percentage. |
| `fairplay_ok` | 80 | Orange from this percentage, red below. |
| `fairplay_bar` | `true` | Show the bar; without it, the percentage is coloured instead. |
| `fairplay_logos` | `false` | Club logos in the fair play rows. |
| `fairplay_played` | `false` | Matches played. |

```yaml
# Youth team: only the fair play table, with logos
type: custom:rbfa-ranking-card
entity: sensor.my_team_rankings
view: fairplay
fairplay_logos: true
fairplay_played: true
```

### Squad card

Players and staff of your team. The dropdown switches to the other teams in the series.

![Squad cards: own team, another team with goals, and a player card](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/rbfa-squad-cards.png)

```yaml
type: custom:rbfa-squad-card
entity: sensor.my_team_players     # any sensor of the team works
highlight: Jan Janssens             # one name or a list; part of a name is enough
sort: matches
```

| Option | Default | |
|---|---|---|
| `show` | `both` | `players`, `staff` or `both`. |
| `sort` | `name` | Players by `name`, `matches` or `goals`. |
| `layout` | `list` | `list` with a bar per player, or `grid` with tiles. |
| `team_selector` | `true` | Dropdown with the other teams in the series. |
| `team` | own team | Start on this team number. |
| `highlight` | | Highlight these players. |
| `show_stats` | `true` | Summary: number of players and staff, average matches, most played, top scorer. |
| `show_bars` | `true` | Bar per player, relative to the most matches in the team. |
| `show_goals` | `auto` | Goals: `auto` hides them when nobody scored (youth teams). |
| `title`, `theme`, `style`, `language`, colours, `compact`, `show_header` | | As on the match card. |

The players and staff of your own team come from the *Players* and *Staff* sensors. Those of
the other teams come from the `squads` attribute on the *Series* sensor, so enable that one
too, and keep "results and ranking" on in the options.

### Player card

One player: a ring showing the share of the team's matches they played, their rank in the
team and their goals.

![Grid layout, a player card in the ha style and a compact staff list](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/rbfa-squad-variants.png)

```yaml
type: custom:rbfa-player-card
entity: sensor.my_team_players
player: Jan Janssens    # or part of the name
nickname: Jan           # optional, shown large on the card
```

`show_logo`, `show_rank` and `show_goals` (`auto`) switch the parts on or off; `title`,
`theme`, `style`, `language` and the colours work as on the other cards. The team's number of
matches comes from the ranking; when that is lower, the highest number any player played is
used.

### Club colours

![Themes](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/rbfa-themes.png)

Pick a theme: `rbfa` (blue), `red`, `claret`, `green`, `yellow` (yellow-black), `orange`,
`purple`, `sky` or `black`. Or set your own colours, which override the theme:

```yaml
type: custom:rbfa-match-card
entity: sensor.my_team_start
primary_color: "#c8102e"     # main club colour
secondary_color: "#1a0508"   # dark background
accent_color: "#ffd100"      # highlights: logo ring, countdown, own team
```

The visual editor has a colour picker for each of them.

### Ideas

```yaml
# Next and last match side by side, plus the standings
type: grid
columns: 2
square: false
cards:
  - type: custom:rbfa-match-card
    entity: sensor.my_team_start
  - type: custom:rbfa-match-card
    entity: sensor.my_team_start
    tag: lastmatch
    compact: true
  - type: custom:rbfa-ranking-card
    entity: sensor.my_team_rankings
    max_rows: 5
```

- Only show the match card on match day with the card's *visibility* setting, or a
  [conditional card](https://www.home-assistant.io/dashboards/conditional/) on the calendar.
- One dashboard for several children: one match card per team, each in its own club colours.

## Automations

A reminder two hours before kick-off, with the address:

```yaml
alias: Match reminder
triggers:
  - trigger: calendar
    event: start
    entity_id: calendar.my_team   # the team's RBFA calendar
    offset: "-02:00:00"
actions:
  - action: notify.notify
    data:
      title: "⚽ {{ trigger.calendar_event.summary }}"
      message: "Kick-off in 2 hours at {{ trigger.calendar_event.location | replace('\n', ', ') }}"
```

The *Status* sensor makes it easy to warn when a match is postponed:

```yaml
triggers:
  - trigger: state
    entity_id: sensor.my_team_status
    to: postponed
```

## Entities and attributes

Each team is a device with a calendar, two sets of match sensors (**upcoming** and **last**
match), a *Rankings* sensor and *Players* and *Staff* sensors. Entity IDs follow your Home Assistant language and start with
the device name, for example `sensor.eendracht_mechelen_a_d_maas_u10_a_home_team_next_match`.

| Sensor | State | Extra attributes |
|---|---|---|
| Start, End | Kick-off and end time | |
| Home team, Away team | Team name, club logo as picture | `id`, `goals`, `penalties`, `position` |
| Location | Address on three lines | `venue`, `latitude`, `longitude` |
| Series | Series name, organiser logo as picture | `id`, `ranking` or `teams`, `squads` |
| Status | `planned`, `finished`, `postponed`, `forfeitbyoneteam`, `forfeitnopassportsbyoneteam`, `generalforfeit` | |
| Referee | Name | |
| Match ID | RBFA match ID (diagnostic) | |
| Rankings | Number of series | `series` |
| Players | Number of players | `players`: name, matches and goals this season |
| Staff | Number of staff members | `staff`: name and function (T1, T2, team delegate, ...) |
| Calendar | `on` during a match | every match of the season as an event |

All sensors except Rankings, Players and Staff come in an upcoming and a last version,
and each one names its match: *Series (next match)* and *Series (last match)*.
Every match sensor also has `baseid` (your team number), `tag` (`upcoming` or `lastmatch`),
`field` (which sensor this is) and `team` (team name). The cards use these to find each other.

<details>
<summary>Structure of <code>series</code>, <code>ranking</code>, <code>teams</code> and <code>squads</code></summary>

`series` on the Rankings sensor, one entry per series:

```yaml
- seriesId: CHP_132623
  name: U10 Gewestelijk
  ranking:
    - teamId: "378177"
      name: E. Mechelen a/d Maas A 2
      position: 1
      clubId: "1932"
      logo: https://...
      points: 22                # null in youth series
      matchesPlayed: 9
      matchesWon: 7
      matchesDrawn: 1
      matchesLost: 1
      goalsFor: 30
      goalsAgainst: 8
      goalDifference: 22
      fairplayPercentage: 95
```

`ranking` on the Series sensor (kept for existing dashboards): `position`, `team`, `id`,
`logo`, `matches` and `fairplay` per team.

`teams` on the Series sensor, in place of `ranking` as long as RBFA publishes no standings for
the series: a new round, for instance, keeps its old series ranked and the new one empty until
it starts. The same fields per team, in alphabetical order, read from the match calendar
instead, so `position`, `matches` and `fairplay` are empty and the names keep the squad suffix
(`A 2`) the calendar gives them. The ranking card shows those teams as a table without
positions, below a note that the series has not started.

`players` and `staff` on the Players and Staff sensors of your own team:

```yaml
players:
  - { name: Jan Janssens, matches: 8, goals: 0 }
staff:
  - { name: Piet Peeters, function: T1 }
```

`squads` on the Series sensor, the same lists for every team in the series, per team ID:

```yaml
"378177":
  players:
    - { name: Jan Janssens, matches: 8, goals: 0 }
  staff:
    - { name: Piet Peeters, function: T1 }
```

> **Privacy.** Players, staff and squads hold the names RBFA publishes on the public team page;
> for youth teams those are children. These sensors are off by default and their lists are kept
> out of the recorder. Think twice before sharing
> screenshots of it.

</details>

## Good to know

- **Refresh.** Every 30 minutes, with a second between requests (rbfa.be blocks bursts).
  Squads at most every 12 hours. When rbfa.be is unreachable, the last data is kept.
- **No live scores.** RBFA publishes results after the match, often hours later.
- **Youth series.** For the youngest age groups the federations publish no scores and no
  standings, on purpose. `position` is then just RBFA's order and `points` stays empty; the
  fair play percentage *is* published.
  [How fair play is scored](https://voetbalvlaanderensupport.zendesk.com/hc/nl/articles/15311010709917-Hoe-gaat-het-fairplayklassement-in-zijn-werk) (Dutch).
- **Coordinates** come from [OpenStreetMap](https://www.openstreetmap.org/copyright)
  (© OpenStreetMap contributors, ODbL). Each address is looked up once and stored; lookups
  are at least 16 seconds apart, so a new ground can take an update or two to appear.
- **Referee and location** appear a few days before the match, sometimes later.
- **Unofficial API.** rbfa.be does not document its API and changes it now and then; the
  integration is tested against it every week.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Card says *No RBFA sensors found* | Enable the team's sensors (they are disabled by default), at least those of the upcoming match. |
| *Custom element doesn't exist: rbfa-…* | Restart Home Assistant after installing or updating, then reload the browser (on a phone: clear the app's cache). |
| *Team … not found*, or a message under **Repairs** | New season: change the team number with **Reconfigure**. |
| *Request blocked by the RBFA firewall* | rbfa.be blocked the request; the integration retries by itself. Open an [issue](https://github.com/Maffiow/RBFA/issues) if it lasts. |
| Location, referee or coordinates empty | Not published yet, or not looked up yet; filled in on a later update. |

For a bug report, attach the diagnostics (**Settings → Devices & services → RBFA → ⋮ →
Download diagnostics**; names of people are left out) and, if possible, a debug log:

```yaml
logger:
  logs:
    custom_components.rbfa: debug
```

To remove the integration: delete each team under **Settings → Devices & services → RBFA**,
then remove RBFA in HACS and restart.

## Development

- **Release:** bump `version` in `custom_components/rbfa/manifest.json` and push to `main`;
  the *Release* workflow tags it and publishes a GitHub release, which HACS picks up.
- **Tests** run on every push and weekly, on Home Assistant 2024.12 (minimum) and the latest
  release, plus a check of every query against the live API:

  ```bash
  pip install pytest-homeassistant pytest-cov
  pytest
  python scripts/check_rbfa_api.py 378177
  ```

- **Cards** live in `custom_components/rbfa/www/rbfa-cards.js`, plain JavaScript without a
  build step. The integration serves them at `/rbfa_static/rbfa-cards.js` and loads them on
  every dashboard.

## License

[MIT](LICENSE)
