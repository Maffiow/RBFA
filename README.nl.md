# RBFA voor Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![Validate](https://github.com/Maffiow/RBFA/actions/workflows/validate.yaml/badge.svg)](https://github.com/Maffiow/RBFA/actions/workflows/validate.yaml)
[![Tests](https://github.com/Maffiow/RBFA/actions/workflows/tests.yaml/badge.svg)](https://github.com/Maffiow/RBFA/actions/workflows/tests.yaml)
[![Release](https://img.shields.io/github/v/release/Maffiow/RBFA)](https://github.com/Maffiow/RBFA/releases)

[English](README.md) · **Nederlands**

Volg je Belgische voetbalploeg in Home Assistant: de volgende en de laatste wedstrijd, de
wedstrijdkalender en het klassement van elke reeks waarin je ploeg speelt. Met twee
dashboardkaarten die meteen werken en die je in je clubkleuren zet.

![RBFA-kaarten](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/rbfa-cards.png)

Het werkt voor elke ploeg met een pagina op [rbfa.be](https://www.rbfa.be/) (Voetbal
Vlaanderen en ACFF), van het eerste elftal tot de jongste jeugdploegen. Geen account nodig.

- [Installatie](#installatie)
- [Een ploeg toevoegen](#een-ploeg-toevoegen)
- [De kaarten](#de-kaarten): [wedstrijdkaart](#wedstrijdkaart) · [klassementskaart](#klassementskaart) · [clubkleuren](#clubkleuren)
- [Automatiseringen](#automatiseringen)
- [Entiteiten en attributen](#entiteiten-en-attributen)
- [Goed om te weten](#goed-om-te-weten) · [Problemen oplossen](#problemen-oplossen) · [Ontwikkeling](#ontwikkeling)

## Installatie

1. Klik op de knop om de repository in HACS te openen, of voeg
   `https://github.com/Maffiow/RBFA` toe als aangepaste repository van het type
   **Integratie** (HACS → ⋮ → **Aangepaste repositories**).

   [![Openen in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Maffiow&repository=RBFA&category=integration)

2. Klik op **Downloaden**.
3. Herstart Home Assistant.

Vereist Home Assistant **2024.12** of nieuwer. De kaarten zitten in de integratie: je hoeft
geen aparte dashboardbron toe te voegen.

## Een ploeg toevoegen

1. Open de ploegpagina op rbfa.be en kopieer het getal na `ploeg` in de URL.
   Voor `https://www.rbfa.be/nl/club/1932/ploeg/378177/overzicht` is dat **378177**.
2. **Instellingen → Apparaten & diensten → Integratie toevoegen → RBFA**, en geef het getal in.

   ![Configuratie](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/config-dialog.png)

3. Open het apparaat van de ploeg en **schakel de sensoren in** die je wilt (ze staan
   standaard uit). Voor de kaarten heb je minstens de sensoren van de *eerstvolgende*
   wedstrijd en de sensor *Rangschikkingen* nodig.

| Optie | |
|---|---|
| Alternatieve naam | Naam van het apparaat en de kalender (standaard `club \| ploeg`). |
| Duur | Duur van een wedstrijd in minuten, rust inbegrepen; bepaalt het einduur. |
| Toon uitslagen en rangschikking | Haal klassement, fairplay en spelerslijsten op. |
| Toon scheidsrechter | Haal de scheidsrechter op. |
| Zoek coördinaten op | Zoek breedte- en lengtegraad van het terrein op via OpenStreetMap, voor kaarten en routeknoppen. Uit: er verlaat geen adres Home Assistant. |

Alles behalve de ploeg pas je later aan via **Configureren**. Volg je meerdere ploegen? Voeg
de integratie dan één keer per ploeg toe.

> **Nieuw seizoen, nieuw nummer.** De RBFA geeft ploegen elk seizoen een nieuw nummer. Werkt
> het oude niet meer, dan verschijnt er een melding onder **Instellingen → Reparaties**. Kies
> **Opnieuw configureren** bij de integratie en geef het nieuwe nummer in: de entiteit-ID's
> blijven gelijk, dus dashboards en automatiseringen blijven werken.

## De kaarten

Alle vier kaarten staan in de kaartkiezer (**Kaart toevoegen → RBFA match / ranking / squad /
player**), met een visuele editor. Alles hieronder werkt ook in YAML.

### Wedstrijdkaart

![Wedstrijdkaart](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/rbfa-match-card.png)

```yaml
type: custom:rbfa-match-card
entity: sensor.mijn_ploeg_start      # eender welke wedstrijdsensor van de ploeg
```

Voor de wedstrijd toont ze het aftrapuur met een aftelling ("morgen", "over 3 uur", "nu
bezig"); daarna de uitslag, strafschoppen en een W/G/V-badge voor je ploeg. Uitgestelde en
forfaitwedstrijden worden aangeduid. De knopjes openen de route naar het terrein, tonen de
scheidsrechter en linken naar de wedstrijd op rbfa.be.

| Optie | Standaard | |
|---|---|---|
| `entity` | | Eender welke RBFA-wedstrijdsensor van de ploeg. De kaart vindt de andere sensoren zelf. |
| `tag` | uit `entity` | `upcoming` (volgende) of `lastmatch` (laatste). Twee kaarten met dezelfde entity tonen beide wedstrijden. |
| `title` | Volgende wedstrijd | Titel. |
| `theme` | `rbfa` | Clubthema, zie [clubkleuren](#clubkleuren). |
| `style` | `hero` | `hero` (stadionverloop), `glass` (voor donkere dashboards) of `ha` (je Home Assistant-thema). |
| `language` | je HA-taal | `nl`, `fr` of `en`. |
| `maps` | `google` | Route via `google`, `apple`, `waze` of `osm`. |
| `compact` | `false` | Kleinere logo's en tekst, voor een gsm of een zijkolom. |
| `show_countdown` | `true` | Aftellen tot de aftrap. |
| `show_position` | `true` | Plaats van beide ploegen in het klassement. |
| `show_series` | `true` | Naam van de reeks in de titelbalk. |
| `show_venue` | `true` | Naam van het terrein op het routeknopje. |
| `show_route` | `true` | Routeknop. |
| `show_referee` | `true` | Scheidsrechter. |
| `show_rbfa_link` | `true` | Link naar de wedstrijd op rbfa.be. |
| `highlight_own_team` | `true` | Ring rond het logo van je eigen ploeg. |
| `show_header` | `true` | Titelbalk met icoon en titel. |
| `radius` | 28 | Afronding van de hoeken in pixels. |

### Klassementskaart

```yaml
type: custom:rbfa-ranking-card
entity: sensor.mijn_ploeg_rangschikkingen
```

Alle reeksen van de ploeg als tabbladen (competitie, beker, najaars- en voorjaarsreeks), je
eigen ploeg uitgelicht en de volgende tegenstander met een bolletje aangeduid. In
jeugdreeksen, waar de RBFA geen klassement publiceert, toont de kaart de ploegen en het
**fairplayklassement**.

![Klassementskaart in verschillende stijlen](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/rbfa-ranking-styles.png)

| Optie | Standaard | |
|---|---|---|
| `entity` | | De sensor *Rangschikkingen* van de ploeg. De sensor *Reeks* werkt ook. |
| `series_id` | alle, als tabbladen | Toon maar één reeks, bv. `CHP_132623`. |
| `view` | `auto` | `standings` (klassement), `fairplay`, `both` (beide), of `auto`: klassement als er punten zijn, anders beide. |
| `columns` | automatisch | Keuze uit `played`, `won`, `drawn`, `lost`, `goals`, `diff`, `points`, `fairplay`. |
| `max_rows` | 0 (alle) | Toon zoveel rijen van het klassement, met je eigen ploeg in het midden. |
| `highlight_own_team` | `true` | Eigen ploeg uitlichten. |
| `highlight_next_opponent` | `true` | Volgende tegenstander aanduiden. |
| `show_logos` | `true` | Clublogo's. |
| `compact` | `false` | Smallere rijen, minder kolommen. |
| `title`, `theme`, `style`, `language`, `show_header`, `radius` | | Zoals bij de wedstrijdkaart. |

De kolommen gewonnen, gelijk en verloren staan er zodra de reeks uitslagen heeft. De kolom
doelpunten vraagt een brede kaart, en op een heel smalle kaart (onder 360 px) verdwijnen ook
gewonnen/gelijk/verloren.

De fairplaytabel heeft eigen opties, zodat ze volledig blijft als je het klassement inkort:

| Optie | Standaard | |
|---|---|---|
| `fairplay_rows` | 0 (alle) | Toon zoveel fairplayrijen, met je eigen ploeg in het midden. |
| `fairplay_sort` | `percentage` | `percentage`, `position` (officiële volgorde) of `name`. |
| `fairplay_good` | 90 | Groen vanaf dit percentage. |
| `fairplay_ok` | 80 | Oranje vanaf dit percentage, daaronder rood. |
| `fairplay_bar` | `true` | Toon de balk; zonder balk krijgt het percentage de kleur. |
| `fairplay_logos` | `false` | Clublogo's in de fairplayrijen. |
| `fairplay_played` | `false` | Aantal gespeelde wedstrijden. |

```yaml
# Jeugdploeg: enkel de fairplaytabel, met logo's
type: custom:rbfa-ranking-card
entity: sensor.mijn_ploeg_rangschikkingen
view: fairplay
fairplay_logos: true
fairplay_played: true
```

### Selectiekaart

Spelers en staf van je ploeg. Met de keuzelijst bekijk je de andere ploegen uit de reeks.

![Selectiekaarten: eigen ploeg, een andere ploeg met doelpunten en een spelerskaart](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/rbfa-squad-cards.png)

```yaml
type: custom:rbfa-squad-card
entity: sensor.mijn_ploeg_spelers   # elke sensor van de ploeg werkt
highlight: Jan Janssens             # één naam of een lijst; een deel van de naam volstaat
sort: matches
```

| Optie | Standaard | |
|---|---|---|
| `show` | `both` | `players`, `staff` of `both`. |
| `sort` | `name` | Spelers op `name`, `matches` of `goals`. |
| `layout` | `list` | `list` met een balk per speler, of `grid` met tegels. |
| `team_selector` | `true` | Keuzelijst met de andere ploegen uit de reeks. |
| `team` | eigen ploeg | Begin bij dit ploegnummer. |
| `highlight` | | Deze spelers uitlichten. |
| `show_stats` | `true` | Samenvatting: aantal spelers en staf, gemiddeld aantal wedstrijden, meest gespeeld, topschutter. |
| `show_bars` | `true` | Balk per speler, ten opzichte van het meeste aantal wedstrijden in de ploeg. |
| `show_goals` | `auto` | Doelpunten: `auto` verbergt ze als niemand scoorde (jeugdploegen). |
| `title`, `theme`, `style`, `language`, kleuren, `compact`, `show_header` | | Zoals bij de wedstrijdkaart. |

Spelers en staf van je eigen ploeg komen uit de sensoren *Spelers* en *Staf*. Die van de
andere ploegen komen uit het attribuut `squads` van de sensor *Reeks*: schakel die dus ook in,
en laat "uitslagen en klassement" aan in de opties.

### Spelerskaart

Eén speler: een ring met het deel van de wedstrijden van de ploeg dat hij of zij meespeelde,
de plaats in de ploeg en de doelpunten.

![Tegels, een spelerskaart in de ha-stijl en een compacte staflijst](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/rbfa-squad-variants.png)

```yaml
type: custom:rbfa-player-card
entity: sensor.mijn_ploeg_spelers
player: Jan Janssens    # of een deel van de naam
nickname: Jan           # optioneel, groot op de kaart
```

`show_logo`, `show_rank` en `show_goals` (`auto`) zetten onderdelen aan of uit; `title`,
`theme`, `style`, `language` en de kleuren werken zoals bij de andere kaarten. Het aantal
wedstrijden van de ploeg komt uit het klassement; is dat lager, dan telt het hoogste aantal
dat een speler speelde.

### Clubkleuren

![Thema's](https://raw.githubusercontent.com/Maffiow/RBFA/main/images/rbfa-themes.png)

Kies een thema: `rbfa` (blauw), `red`, `claret` (bordeaux), `green`, `yellow` (geel-zwart),
`orange`, `purple`, `sky` (hemelsblauw) of `black`. Of stel je eigen kleuren in; die gaan
voor op het thema:

```yaml
type: custom:rbfa-match-card
entity: sensor.mijn_ploeg_start
primary_color: "#c8102e"     # hoofdkleur van de club
secondary_color: "#1a0508"   # donkere achtergrond
accent_color: "#ffd100"      # accenten: ring rond het logo, aftelling, eigen ploeg
```

In de visuele editor kies je elke kleur met een kleurkiezer.

### Ideeën

```yaml
# Volgende en laatste wedstrijd naast elkaar, met het klassement eronder
type: grid
columns: 2
square: false
cards:
  - type: custom:rbfa-match-card
    entity: sensor.mijn_ploeg_start
  - type: custom:rbfa-match-card
    entity: sensor.mijn_ploeg_start
    tag: lastmatch
    compact: true
  - type: custom:rbfa-ranking-card
    entity: sensor.mijn_ploeg_rangschikkingen
    max_rows: 5
```

- Toon de wedstrijdkaart alleen op wedstrijddagen met de instelling *Zichtbaarheid* van de
  kaart, of een [voorwaardelijke kaart](https://www.home-assistant.io/dashboards/conditional/)
  op de kalender.
- Eén dashboard voor meerdere kinderen: één wedstrijdkaart per ploeg, elk in de eigen
  clubkleuren.

## Automatiseringen

Een herinnering twee uur voor de aftrap, met het adres:

```yaml
alias: Herinnering wedstrijd
triggers:
  - trigger: calendar
    event: start
    entity_id: calendar.mijn_ploeg   # de RBFA-kalender van de ploeg
    offset: "-02:00:00"
actions:
  - action: notify.notify
    data:
      title: "⚽ {{ trigger.calendar_event.summary }}"
      message: "Aftrap over 2 uur in {{ trigger.calendar_event.location | replace('\n', ', ') }}"
```

Met de sensor *Status* krijg je eenvoudig een melding als een wedstrijd uitgesteld wordt:

```yaml
triggers:
  - trigger: state
    entity_id: sensor.mijn_ploeg_status
    to: postponed
```

## Entiteiten en attributen

Elke ploeg is een apparaat met een kalender, twee reeksen wedstrijdsensoren (**eerstvolgende**
en **laatste** wedstrijd), een sensor *Rangschikkingen* en de sensoren *Spelers* en *Staf*. Entiteit-ID's volgen de taal van
Home Assistant en beginnen met de naam van het apparaat, bijvoorbeeld
`sensor.eendracht_mechelen_a_d_maas_u10_a_thuis_volgende_wedstrijd`.

| Sensor | Status | Extra attributen |
|---|---|---|
| Start, Eind | Aftrap en einduur | |
| Thuis, Uit | Ploegnaam, clublogo als afbeelding | `id`, `goals`, `penalties`, `position` |
| Locatie | Adres op drie regels | `venue`, `latitude`, `longitude` |
| Reeks | Naam van de reeks, logo van de organisator als afbeelding | `id`, `ranking` of `teams`, `squads` |
| Status | `planned`, `finished`, `postponed`, `forfeitbyoneteam`, `forfeitnopassportsbyoneteam`, `generalforfeit` | |
| Scheidsrechter | Naam | |
| Wedstrijd ID | RBFA-wedstrijdnummer (diagnostisch) | |
| Rangschikkingen | Aantal reeksen | `series` |
| Spelers | Aantal spelers | `players`: naam, wedstrijden en doelpunten dit seizoen |
| Staf | Aantal stafleden | `staff`: naam en functie (T1, T2, afgevaardigde, ...) |
| Kalender | `on` tijdens een wedstrijd | elke wedstrijd van het seizoen als afspraak |

Alle sensoren behalve Rangschikkingen, Spelers en Staf bestaan in een versie voor de
eerstvolgende en voor de laatste wedstrijd, en elke sensor noemt zijn wedstrijd:
*Reeks (volgende wedstrijd)* en *Reeks (vorige wedstrijd)*. Elke wedstrijdsensor heeft ook `baseid` (je ploegnummer), `tag` (`upcoming` of `lastmatch`),
`field` (welke sensor het is) en `team` (ploegnaam). Daarmee vinden de kaarten elkaar.

<details>
<summary>Opbouw van <code>series</code>, <code>ranking</code>, <code>teams</code> en <code>squads</code></summary>

`series` op de sensor Rangschikkingen, één element per reeks:

```yaml
- seriesId: CHP_132623
  name: U10 Gewestelijk
  ranking:
    - teamId: "378177"
      name: E. Mechelen a/d Maas A 2
      position: 1
      clubId: "1932"
      logo: https://...
      points: 22                # null in jeugdreeksen
      matchesPlayed: 9
      matchesWon: 7
      matchesDrawn: 1
      matchesLost: 1
      goalsFor: 30
      goalsAgainst: 8
      goalDifference: 22
      fairplayPercentage: 95
```

`ranking` op de sensor Reeks (blijft bestaan voor bestaande dashboards): per ploeg
`position`, `team`, `id`, `logo`, `matches` en `fairplay`.

`teams` op de sensor Reeks, in plaats van `ranking` zolang de RBFA voor die reeks geen stand
publiceert. Bij een nieuwe ronde bijvoorbeeld blijft de oude reeks gerangschikt en heeft de
nieuwe nog niets tot ze begint. Dezelfde velden per ploeg, alfabetisch, maar uit de
wedstrijdkalender gehaald: `position`, `matches` en `fairplay` blijven leeg en de namen houden
het ploegnummer (`A 2`) dat de kalender meegeeft. De klassementskaart toont die ploegen als een
tabel zonder posities, met de melding dat de reeks nog niet gestart is.

`players` en `staff` op de sensoren Spelers en Staf van je eigen ploeg:

```yaml
players:
  - { name: Jan Janssens, matches: 8, goals: 0 }
staff:
  - { name: Piet Peeters, function: T1 }
```

`squads` op de sensor Reeks, dezelfde lijsten voor elke ploeg in de reeks, per ploegnummer:

```yaml
"378177":
  players:
    - { name: Jan Janssens, matches: 8, goals: 0 }
  staff:
    - { name: Piet Peeters, function: T1 }
```

> **Privacy.** De spelerslijsten bevatten de namen die de RBFA op de openbare ploegpagina
> publiceert; bij jeugdploegen zijn dat kinderen. De sensoren Spelers en Staf staan standaard
> uit, en de lijsten worden niet in de recorder bewaard. Denk na voor je er screenshots van deelt.

</details>

## Goed om te weten

- **Verversen.** Elke 30 minuten, met een seconde tussen de aanvragen (rbfa.be blokkeert
  salvo's). Spelerslijsten hoogstens om de 12 uur. Is rbfa.be onbereikbaar, dan blijven de
  laatste gegevens staan.
- **Geen live-uitslagen.** De RBFA publiceert uitslagen na de wedstrijd, vaak uren later.
- **Jeugdreeksen.** Voor de jongste leeftijdscategorieën publiceren de federaties bewust geen
  uitslagen en geen klassement. `position` is dan gewoon de volgorde van de RBFA en `points`
  blijft leeg; het fairplaypercentage wordt *wel* gepubliceerd.
  [Hoe het fairplayklassement werkt](https://voetbalvlaanderensupport.zendesk.com/hc/nl/articles/15311010709917-Hoe-gaat-het-fairplayklassement-in-zijn-werk).
- **Coördinaten** komen van [OpenStreetMap](https://www.openstreetmap.org/copyright)
  (© OpenStreetMap contributors, ODbL). Elk adres wordt één keer opgezocht en bewaard; tussen
  twee opzoekingen zit minstens 16 seconden, dus een nieuw terrein kan een update of twee
  duren.
- **Scheidsrechter en locatie** verschijnen een paar dagen voor de wedstrijd, soms later.
- **Onofficiële API.** rbfa.be documenteert zijn API niet en verandert hem af en toe; de
  integratie wordt er elke week tegen getest.

## Problemen oplossen

| Symptoom | Oplossing |
|---|---|
| Kaart zegt *Geen RBFA-sensoren gevonden* | Schakel de sensoren van de ploeg in (ze staan standaard uit), minstens die van de eerstvolgende wedstrijd. |
| *Custom element doesn't exist: rbfa-…* | Herstart Home Assistant na installeren of bijwerken en herlaad de browser (op een gsm: wis de cache van de app). |
| *Ploeg … niet gevonden*, of een melding onder **Reparaties** | Nieuw seizoen: wijzig het ploegnummer met **Opnieuw configureren**. |
| *Request blocked by the RBFA firewall* | rbfa.be blokkeerde de aanvraag; de integratie probeert het vanzelf opnieuw. Open een [issue](https://github.com/Maffiow/RBFA/issues) als het blijft duren. |
| Locatie, scheidsrechter of coördinaten leeg | Nog niet gepubliceerd of nog niet opgezocht; komt bij een volgende update. |

Voeg bij een foutmelding de diagnostiek toe (**Instellingen → Apparaten & diensten → RBFA → ⋮
→ Diagnostiek downloaden**; namen van personen worden weggelaten) en zo mogelijk een
debuglog:

```yaml
logger:
  logs:
    custom_components.rbfa: debug
```

De integratie verwijderen: verwijder elke ploeg onder **Instellingen → Apparaten & diensten →
RBFA**, verwijder RBFA daarna in HACS en herstart.

## Ontwikkeling

- **Release:** verhoog `version` in `custom_components/rbfa/manifest.json` en push naar
  `main`; de workflow *Release* maakt de tag en een GitHub-release, die HACS oppikt.
- **Tests** draaien bij elke push en wekelijks, op Home Assistant 2024.12 (minimum) en de
  nieuwste release, plus een controle van elke query tegen de live API:

  ```bash
  pip install pytest-homeassistant pytest-cov
  pytest
  python scripts/check_rbfa_api.py 378177
  ```

- **Kaarten** staan in `custom_components/rbfa/www/rbfa-cards.js`, gewone JavaScript zonder
  build-stap. De integratie serveert ze op `/rbfa_static/rbfa-cards.js` en laadt ze op elk
  dashboard.

## Licentie

[MIT](LICENSE)
