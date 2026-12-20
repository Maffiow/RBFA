/*
 * RBFA cards for Home Assistant: match, ranking, squad and player cards.
 *
 * Served by the RBFA integration itself, so no dashboard resource is needed.
 *
 *   type: custom:rbfa-match-card
 *   entity: sensor.my_team_upcoming_start   # any match sensor of the team
 *
 *   type: custom:rbfa-ranking-card
 *   entity: sensor.my_team_rankings
 */

const VERSION = "1.5.2";

/* ------------------------------------------------------------------ themes */

// primary: main club colour, secondary: dark background, accent: highlights.
const THEMES = {
  rbfa: { primary: "#0a4fa8", secondary: "#06142e", accent: "#0090f0" },
  red: { primary: "#b3121b", secondary: "#24060a", accent: "#ff4d57" },
  claret: { primary: "#7a1d3a", secondary: "#1f0710", accent: "#f43f6e" },
  green: { primary: "#0f7a3a", secondary: "#04200f", accent: "#22c55e" },
  yellow: { primary: "#3b3410", secondary: "#0d0d0d", accent: "#facc15" },
  orange: { primary: "#c2410c", secondary: "#260d03", accent: "#fb923c" },
  purple: { primary: "#5b21b6", secondary: "#170a30", accent: "#a78bfa" },
  sky: { primary: "#0369a1", secondary: "#04213a", accent: "#38bdf8" },
  black: { primary: "#3f3f46", secondary: "#09090b", accent: "#e4e4e7" },
};

const STYLES = ["hero", "glass", "ha"];

/* -------------------------------------------------------------- languages */

const I18N = {
  nl: {
    home: "Thuis", away: "Uit", us: "Onze ploeg", them: "Tegenstander",
    live: "Nu bezig", finished: "Afgelopen", no_match: "Geen wedstrijd gepland",
    no_last: "Nog geen wedstrijd gespeeld", route: "Route", referee: "Scheidsrechter",
    match_info: "Wedstrijd op rbfa.be", position: "#{p} in de stand",
    upcoming: "Volgende wedstrijd", lastmatch: "Laatste wedstrijd",
    ranking: "Klassement", fairplay: "Fairplay", next: "Volgende", we: "Wij",
    no_ranking: "Geen klassement beschikbaar", no_points: "Geen officiële stand in deze reeks",
    not_started: "Reeks nog niet gestart: nog geen stand",
    team: "Ploeg", played: "M", won: "W", drawn: "G", lost: "V", goals: "Doelp.",
    diff: "+/-", points: "Ptn", res_w: "W", res_d: "G", res_l: "V",
    not_found: "Geen RBFA-sensoren gevonden. Schakel de sensoren van de ploeg in.",
    states: {
      postponed: "Uitgesteld", forfeitbyoneteam: "Forfait", generalforfeit: "Algemeen forfait",
      forfeitnopassportsbyoneteam: "Forfait", finished: "Afgelopen", planned: "Gepland",
    },
  },
  fr: {
    home: "Domicile", away: "Extérieur", us: "Notre équipe", them: "Adversaire",
    live: "En cours", finished: "Terminé", no_match: "Aucun match prévu",
    no_last: "Pas encore de match joué", route: "Itinéraire", referee: "Arbitre",
    match_info: "Match sur rbfa.be", position: "{p}e au classement",
    upcoming: "Prochain match", lastmatch: "Dernier match",
    ranking: "Classement", fairplay: "Fair-play", next: "Prochain", we: "Nous",
    no_ranking: "Aucun classement disponible", no_points: "Pas de classement officiel dans cette série",
    not_started: "Série pas encore commencée : pas encore de classement",
    team: "Équipe", played: "J", won: "G", drawn: "N", lost: "P", goals: "Buts",
    diff: "+/-", points: "Pts", res_w: "V", res_d: "N", res_l: "D",
    not_found: "Aucun capteur RBFA trouvé. Activez les capteurs de l'équipe.",
    states: {
      postponed: "Reporté", forfeitbyoneteam: "Forfait", generalforfeit: "Forfait général",
      forfeitnopassportsbyoneteam: "Forfait", finished: "Terminé", planned: "Prévu",
    },
  },
  en: {
    home: "Home", away: "Away", us: "Our team", them: "Opponent",
    live: "Live", finished: "Finished", no_match: "No match planned",
    no_last: "No match played yet", route: "Directions", referee: "Referee",
    match_info: "Match on rbfa.be", position: "#{p} in the table",
    upcoming: "Next match", lastmatch: "Last match",
    ranking: "Standings", fairplay: "Fair play", next: "Next", we: "Us",
    no_ranking: "No standings available", no_points: "No official standings in this series",
    not_started: "Series has not started yet: no standings",
    team: "Team", played: "P", won: "W", drawn: "D", lost: "L", goals: "Goals",
    diff: "+/-", points: "Pts", res_w: "W", res_d: "D", res_l: "L",
    not_found: "No RBFA sensors found. Enable the sensors of the team.",
    states: {
      postponed: "Postponed", forfeitbyoneteam: "Forfeit", generalforfeit: "General forfeit",
      forfeitnopassportsbyoneteam: "Forfeit", finished: "Finished", planned: "Planned",
    },
  },
};

const LOCALES = { nl: "nl-BE", fr: "fr-BE", en: "en-GB" };
const RBFA_MATCH_PATH = { nl: "wedstrijd", fr: "match", en: "game" };

/* ---------------------------------------------------------------- helpers */

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]
  );

// Only http(s) URLs end up in src/href attributes.
const safeUrl = (url) => (/^https?:\/\//i.test(url || "") ? esc(url) : "");

function colour(value, fallback) {
  if (Array.isArray(value) && value.length === 3) return `rgb(${value.join(",")})`;
  if (typeof value === "string" && /^(#[0-9a-f]{3,8}|rgba?\([\d\s.,%]+\)|hsla?\([\d\s.,%deg]+\)|[a-z]+)$/i.test(value.trim())) {
    return value.trim();
  }
  return fallback;
}

function language(config, hass) {
  const wanted = config.language || hass?.locale?.language || hass?.language || "en";
  const short = String(wanted).slice(0, 2).toLowerCase();
  return I18N[short] ? short : "en";
}

function themeVars(config) {
  const base = THEMES[config.theme] || THEMES.rbfa;
  const p = colour(config.primary_color, base.primary);
  const s = colour(config.secondary_color, base.secondary);
  const a = colour(config.accent_color, base.accent);
  return `--rbfa-p:${p};--rbfa-s:${s};--rbfa-a:${a};`;
}

// Every RBFA match sensor carries baseid (team), tag (upcoming|lastmatch) and
// field (starttime, hometeam, ...); collect the sensors of one match by field.
function matchSensors(hass, baseid, tag) {
  const found = {};
  for (const state of Object.values(hass.states)) {
    const a = state.attributes;
    if (a.baseid === baseid && a.tag === tag && a.field && state.entity_id.startsWith("sensor.")) {
      found[a.field] = state;
    }
  }
  return found;
}

function firstEntity(hass, test) {
  return Object.values(hass.states).find(
    (s) => s.entity_id.startsWith("sensor.") && s.attributes.baseid && test(s)
  );
}

const valid = (state) => state && !["unknown", "unavailable", ""].includes(state.state);

const BASE_CSS = `
  :host { display: block; }
  ha-card {
    --rbfa-text: #eef5ff;
    --rbfa-muted: rgba(226, 238, 255, .66);
    --rbfa-soft: rgba(255, 255, 255, .08);
    --rbfa-line: rgba(255, 255, 255, .12);
    --rbfa-home: #4ade80;
    --rbfa-away: #fbbf24;
    --rbfa-win: #21c45d;
    --rbfa-draw: #f59e0b;
    --rbfa-loss: #ef4444;
    display: block;
    color: var(--rbfa-text);
    overflow: hidden;
    container-type: inline-size;
    position: relative;
  }
  ha-card.hero {
    border-radius: var(--rbfa-radius, 28px);
    border: none;
    background:
      radial-gradient(circle at 50% 0%, color-mix(in srgb, var(--rbfa-a) 35%, transparent) 0%, transparent 55%),
      repeating-linear-gradient(90deg, rgba(255,255,255,.035) 0 60px, transparent 60px 120px),
      linear-gradient(160deg, var(--rbfa-s) 0%, color-mix(in srgb, var(--rbfa-s) 60%, var(--rbfa-p)) 60%, var(--rbfa-p) 100%);
    box-shadow: 0 12px 32px rgba(0, 0, 0, .28);
  }
  ha-card.glass {
    border-radius: var(--rbfa-radius, 24px);
    background: rgba(255, 255, 255, .075);
    backdrop-filter: blur(16px) saturate(140%);
    -webkit-backdrop-filter: blur(16px) saturate(140%);
    border: 1px solid rgba(255, 255, 255, .12);
    box-shadow: 0 8px 24px rgba(0, 0, 0, .18);
  }
  ha-card.ha {
    background: var(--ha-card-background, var(--card-background-color, #fff));
    --rbfa-text: var(--primary-text-color);
    --rbfa-muted: var(--secondary-text-color);
    --rbfa-soft: var(--secondary-background-color, rgba(127,127,127,.12));
    --rbfa-line: var(--divider-color, rgba(127,127,127,.2));
  }
  .header { display: flex; align-items: center; gap: 10px; padding: 18px 20px 0; }
  .header .tile {
    width: 34px; height: 34px; border-radius: 11px; flex: 0 0 34px;
    display: flex; align-items: center; justify-content: center;
    background: color-mix(in srgb, var(--rbfa-a) 14%, transparent); color: var(--rbfa-a);
    --mdc-icon-size: 20px;
  }
  .header .title { font-size: 15px; font-weight: 700; flex: 1; min-width: 0;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .pill {
    display: inline-flex; align-items: center; gap: 4px; white-space: nowrap;
    font-size: 11px; font-weight: 800; letter-spacing: .06em; text-transform: uppercase;
    padding: 4px 10px; border-radius: 999px; background: var(--rbfa-soft); color: var(--rbfa-text);
  }
  .muted { color: var(--rbfa-muted); }
  .empty { padding: 24px 20px; color: var(--rbfa-muted); text-align: center; }
  a { color: inherit; text-decoration: none; }
`;

class RbfaBase extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._signature = "";
  }

  set hass(hass) {
    this._hass = hass;
    const signature = this._watch(hass);
    if (signature !== this._signature) {
      this._signature = signature;
      this._render();
    }
  }

  get hass() {
    return this._hass;
  }

  connectedCallback() {
    // Countdowns and "live" labels move on even when no state changes.
    this._timer = setInterval(() => this._hass && this._render(), 60 * 1000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
  }

  _t(key) {
    return I18N[this._lang][key] ?? I18N.en[key] ?? key;
  }

  get _lang() {
    return language(this._config || {}, this._hass);
  }

  get _locale() {
    return LOCALES[this._lang];
  }

  _card(content, extraClass = "") {
    const style = STYLES.includes(this._config.style) ? this._config.style : this._defaultStyle;
    const radius = Number.isFinite(this._config.radius) ? `--rbfa-radius:${this._config.radius}px;` : "";
    return `<ha-card class="${style} ${extraClass}" style="${themeVars(this._config)}${radius}">${content}</ha-card>`;
  }

  _header(icon, title, extra = "") {
    if (this._config.show_header === false) return "";
    return `<div class="header"><div class="tile"><ha-icon icon="${esc(icon)}"></ha-icon></div>
      <div class="title">${esc(title)}</div>${extra}</div>`;
  }
}

/* ------------------------------------------------------------- match card */

class RbfaMatchCard extends RbfaBase {
  static getStubConfig(hass) {
    const s = firstEntity(hass, (e) => e.attributes.field === "starttime" && e.attributes.tag === "upcoming");
    return { entity: s ? s.entity_id : "" };
  }

  static getConfigForm() {
    return {
      schema: [
        { name: "entity", required: true, selector: { entity: { filter: { integration: "rbfa", domain: "sensor" } } } },
        {
          name: "tag",
          selector: { select: { mode: "dropdown", options: [
            { value: "upcoming", label: "Upcoming / volgende" },
            { value: "lastmatch", label: "Last / laatste" },
          ] } },
        },
        { name: "title", selector: { text: {} } },
        {
          type: "grid", name: "", schema: [
            { name: "theme", selector: { select: { mode: "dropdown", options: Object.keys(THEMES) } } },
            { name: "style", selector: { select: { mode: "dropdown", options: STYLES } } },
            { name: "language", selector: { select: { mode: "dropdown", options: ["nl", "fr", "en"] } } },
            { name: "maps", selector: { select: { mode: "dropdown", options: ["google", "apple", "waze", "osm"] } } },
          ],
        },
        {
          type: "expandable", name: "", title: "Club colours", schema: [
            { type: "grid", name: "", schema: [
              { name: "primary_color", selector: { color_rgb: {} } },
              { name: "secondary_color", selector: { color_rgb: {} } },
              { name: "accent_color", selector: { color_rgb: {} } },
            ] },
          ],
        },
        {
          type: "expandable", name: "", title: "Show / hide", schema: [
            { type: "grid", name: "", schema: [
              { name: "show_header", selector: { boolean: {} } },
              { name: "show_countdown", selector: { boolean: {} } },
              { name: "show_position", selector: { boolean: {} } },
              { name: "show_series", selector: { boolean: {} } },
              { name: "show_venue", selector: { boolean: {} } },
              { name: "show_route", selector: { boolean: {} } },
              { name: "show_referee", selector: { boolean: {} } },
              { name: "show_rbfa_link", selector: { boolean: {} } },
              { name: "highlight_own_team", selector: { boolean: {} } },
              { name: "compact", selector: { boolean: {} } },
            ] },
          ],
        },
      ],
      computeLabel: (s) => ({
        entity: "Any match sensor of the team", tag: "Match", title: "Title",
        theme: "Club theme", style: "Card style", language: "Language", maps: "Route via",
        primary_color: "Primary", secondary_color: "Background", accent_color: "Accent",
        show_header: "Header", show_countdown: "Countdown", show_position: "Position in table",
        show_series: "Series", show_venue: "Venue", show_route: "Route button",
        show_referee: "Referee", show_rbfa_link: "Link to rbfa.be",
        highlight_own_team: "Highlight own team", compact: "Compact",
      })[s.name],
    };
  }

  setConfig(config) {
    if (!config.entity && !config.baseid) {
      throw new Error("Set 'entity' to one of the team's RBFA match sensors");
    }
    this._config = {
      show_countdown: true, show_position: true, show_series: true, show_venue: true,
      show_route: true, show_referee: true, show_rbfa_link: true, highlight_own_team: true,
      maps: "google", ...config,
    };
    this._signature = "";
    if (this._hass) this.hass = this._hass;
  }

  get _defaultStyle() {
    return "hero";
  }

  getCardSize() {
    return this._config?.compact ? 3 : 5;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  _target(hass) {
    const source = this._config.entity ? hass.states[this._config.entity] : null;
    const baseid = this._config.baseid ?? source?.attributes.baseid;
    const tag = this._config.tag ?? source?.attributes.tag ?? "upcoming";
    return { baseid: baseid == null ? null : String(baseid), tag };
  }

  _watch(hass) {
    const { baseid, tag } = this._target(hass);
    this._sensors = baseid ? matchSensors(hass, baseid, tag) : {};
    return Object.values(this._sensors).map((s) => s.entity_id + s.last_updated).join("|") + this._lang;
  }

  _render() {
    if (!this._config || !this._hass) return;
    const c = this._config;
    const { tag, baseid } = this._target(this._hass);
    const s = this._sensors || {};
    const title = c.title ?? this._t(tag);
    const upcoming = tag === "upcoming";

    let body;
    if (!Object.keys(s).length) {
      body = `<div class="empty">${esc(this._t("not_found"))}</div>`;
    } else if (!valid(s.hometeam) && !valid(s.starttime)) {
      body = `<div class="empty">${esc(this._t(upcoming ? "no_match" : "no_last"))}</div>`;
    } else {
      body = this._match(s, baseid, upcoming);
    }

    const serieName = c.show_series && valid(s.series) ? `<span class="pill">${esc(s.series.state)}</span>` : "";
    this.shadowRoot.innerHTML = `<style>${BASE_CSS}${MATCH_CSS}</style>${this._card(
      this._header(upcoming ? "mdi:soccer" : "mdi:scoreboard-outline", title, serieName) + body,
      c.compact ? "compact" : ""
    )}`;
  }

  _team(sensor, side, ownSide) {
    const c = this._config;
    const own = ownSide === side;
    const name = valid(sensor) ? sensor.state : "–";
    const logo = sensor?.attributes.entity_picture;
    const pos = sensor?.attributes.position;
    const label = ownSide ? this._t(own ? "us" : "them") : this._t(side);
    return `<div class="team ${own && c.highlight_own_team ? "own" : ""}">
      <div class="logo">${logo ? `<img src="${safeUrl(logo)}" alt="" loading="lazy">` : `<ha-icon icon="mdi:shield-outline"></ha-icon>`}</div>
      <div class="label">${esc(label)}</div>
      <div class="name">${esc(name)}</div>
      ${c.show_position && pos ? `<div class="pos">${esc(this._t("position").replace("{p}", pos))}</div>` : ""}
    </div>`;
  }

  _match(s, baseid, upcoming) {
    const c = this._config;
    const home = s.hometeam;
    const away = s.awayteam;
    const ownSide = home?.attributes.id === baseid ? "home" : away?.attributes.id === baseid ? "away" : null;
    const start = valid(s.starttime) ? new Date(s.starttime.state) : null;
    const end = valid(s.endtime) ? new Date(s.endtime.state) : null;
    const now = new Date();
    const tz = this._hass.config?.time_zone;
    const fmt = (opts) => (start ? new Intl.DateTimeFormat(this._locale, { timeZone: tz, ...opts }).format(start) : "");
    const state = valid(s.state) ? s.state.state : null;
    const special = state && !["planned", "finished"].includes(state);

    // Centre: time and countdown before the match, score afterwards.
    const hg = home?.attributes.goals;
    const ag = away?.attributes.goals;
    const hasScore = hg != null && ag != null;
    let centre;
    if (hasScore && (!upcoming || (start && now >= start))) {
      const hp = home.attributes.penalties;
      const ap = away.attributes.penalties;
      const pens = hp != null && ap != null ? `<div class="pens">(${esc(hp)} - ${esc(ap)} pen.)</div>` : "";
      let result = "";
      if (ownSide) {
        const us = ownSide === "home" ? hg : ag;
        const them = ownSide === "home" ? ag : hg;
        const r = us > them ? "w" : us < them ? "l" : "d";
        result = `<span class="result ${r}">${esc(this._t("res_" + r))}</span>`;
      }
      centre = `<div class="when">${esc(fmt({ weekday: "long", day: "numeric", month: "long" }))}</div>
        <div class="score">${esc(hg)}<span>-</span>${esc(ag)}</div>${pens}${result}`;
    } else {
      centre = `<div class="when">${esc(fmt({ weekday: "long", day: "numeric", month: "long" }))}</div>
        <div class="time">${esc(fmt({ hour: "2-digit", minute: "2-digit" }))}</div>
        ${upcoming && c.show_countdown && start && !special ? `<div class="countdown">${esc(this._countdown(start, end, now))}</div>` : ""}`;
    }
    if (special) {
      centre += `<div class="special">${esc(I18N[this._lang].states[state] || state)}</div>`;
    }

    const badge = ownSide
      ? `<span class="side ${ownSide}">${esc(this._t(ownSide))}</span>`
      : "";

    // Chips: venue / route, referee, link to rbfa.be.
    const chips = [];
    const loc = s.location;
    if (valid(loc) && (c.show_venue || c.show_route)) {
      const lines = loc.state.split("\n").filter((l) => l && l !== "Belgium");
      const venue = loc.attributes.venue || lines[1] || lines[0];
      const text = c.show_venue ? venue : this._t("route");
      if (c.show_route) {
        chips.push(`<a class="chip" href="${esc(this._mapsUrl(loc, lines))}" target="_blank" rel="noopener noreferrer" title="${esc(lines.join(", "))}"><ha-icon icon="mdi:map-marker-radius"></ha-icon>${esc(text)}</a>`);
      } else {
        chips.push(`<span class="chip" title="${esc(lines.join(", "))}"><ha-icon icon="mdi:map-marker"></ha-icon>${esc(text)}</span>`);
      }
    }
    if (c.show_referee && valid(s.referee)) {
      chips.push(`<span class="chip" title="${esc(this._t("referee"))}"><ha-icon icon="mdi:whistle"></ha-icon>${esc(s.referee.state)}</span>`);
    }
    if (c.show_rbfa_link && valid(s.matchid)) {
      chips.push(`<a class="chip" href="https://www.rbfa.be/${this._lang}/${RBFA_MATCH_PATH[this._lang]}/${encodeURIComponent(s.matchid.state)}" target="_blank" rel="noopener noreferrer"><ha-icon icon="mdi:open-in-new"></ha-icon>${esc(this._t("match_info"))}</a>`);
    }

    return `<div class="match">
        ${this._team(home, "home", ownSide)}
        <div class="centre">${badge}${centre}</div>
        ${this._team(away, "away", ownSide)}
      </div>
      ${chips.length ? `<div class="chips">${chips.join("")}</div>` : ""}`;
  }

  _countdown(start, end, now) {
    if (now >= start && (!end || now < end)) return this._t("live");
    if (end && now >= end) return this._t("finished");
    const rtf = new Intl.RelativeTimeFormat(this._locale, { numeric: "auto" });
    const tz = this._hass.config?.time_zone;
    const day = (d) => new Intl.DateTimeFormat("en-CA", { timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit" }).format(d);
    const days = Math.round((Date.parse(day(start)) - Date.parse(day(now))) / 86400000);
    if (days >= 1) return rtf.format(days, "day");
    const minutes = Math.max(1, Math.round((start - now) / 60000));
    if (minutes >= 60) return rtf.format(Math.round(minutes / 60), "hour");
    return rtf.format(minutes, "minute");
  }

  _mapsUrl(loc, lines) {
    const lat = loc.attributes.latitude;
    const lon = loc.attributes.longitude;
    const hasCoords = lat != null && lon != null;
    const dest = hasCoords ? `${lat},${lon}` : [...lines, "Belgium"].join(", ");
    const q = encodeURIComponent(dest);
    switch (this._config.maps) {
      case "apple":
        return `https://maps.apple.com/?daddr=${q}`;
      case "waze":
        return hasCoords ? `https://waze.com/ul?ll=${q}&navigate=yes` : `https://waze.com/ul?q=${q}&navigate=yes`;
      case "osm":
        return hasCoords
          ? `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=17/${lat}/${lon}`
          : `https://www.openstreetmap.org/search?query=${q}`;
      default:
        return `https://www.google.com/maps/dir/?api=1&destination=${q}`;
    }
  }
}

const MATCH_CSS = `
  .match {
    display: grid; grid-template-columns: 1fr minmax(0, 1.1fr) 1fr; align-items: start;
    gap: 8px; padding: 22px 16px 8px; text-align: center;
  }
  .team { display: flex; flex-direction: column; align-items: center; gap: 6px; min-width: 0; }
  .logo {
    width: min(124px, 24cqw); height: min(124px, 24cqw); border-radius: 50%; background: #fff;
    display: flex; align-items: center; justify-content: center; overflow: hidden;
    box-shadow: 0 6px 18px rgba(0, 0, 0, .3); color: var(--rbfa-s);
    --mdc-icon-size: min(56px, 11cqw);
  }
  .logo img { width: 86%; height: 86%; object-fit: contain; }
  .team.own .logo { box-shadow: 0 0 0 4px color-mix(in srgb, var(--rbfa-a) 70%, white), 0 6px 18px rgba(0, 0, 0, .3); }
  .label { font-size: 11px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--rbfa-muted); margin-top: 6px; }
  .name { font-size: clamp(13px, 3.2cqw, 17px); font-weight: 800; line-height: 1.2; overflow-wrap: anywhere; }
  .team.own .name { color: color-mix(in srgb, var(--rbfa-a) 35%, white); }
  ha-card.ha .team.own .name { color: var(--rbfa-a); }
  .pos { font-size: 12px; color: var(--rbfa-muted); font-weight: 600; }
  .centre { display: flex; flex-direction: column; align-items: center; gap: 6px; min-width: 0; padding-top: 4px; }
  .side { font-size: 11px; font-weight: 800; letter-spacing: .08em; text-transform: uppercase;
    padding: 4px 12px; border-radius: 999px; color: #06142e; }
  .side.home { background: var(--rbfa-home); }
  .side.away { background: var(--rbfa-away); }
  .when { font-size: 13px; color: var(--rbfa-muted); }
  .when::first-letter { text-transform: uppercase; }
  .time { font-size: clamp(36px, 10cqw, 62px); font-weight: 800; line-height: 1; letter-spacing: -.02em; }
  .score { font-size: clamp(40px, 11cqw, 66px); font-weight: 800; line-height: 1; display: flex; gap: .2em; }
  .score span { opacity: .5; }
  .pens { font-size: 12px; color: var(--rbfa-muted); }
  .result { min-width: 30px; padding: 4px 10px; border-radius: 10px; font-weight: 800; color: #fff; }
  .result.w { background: var(--rbfa-win); }
  .result.d { background: var(--rbfa-draw); }
  .result.l { background: var(--rbfa-loss); }
  .countdown { font-size: 13px; font-weight: 700; padding: 5px 12px; border-radius: 999px;
    background: color-mix(in srgb, var(--rbfa-a) 20%, transparent);
    color: color-mix(in srgb, var(--rbfa-a) 30%, white); }
  ha-card.ha .countdown { color: var(--rbfa-a); }
  .special { font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: .06em;
    padding: 4px 10px; border-radius: 999px; background: var(--rbfa-loss); color: #fff; }
  .chips { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; padding: 10px 16px 18px; }
  .chip { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 600;
    padding: 7px 12px; border-radius: 999px; background: rgba(255, 255, 255, .12); --mdc-icon-size: 16px;
    max-width: 100%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  ha-card.ha .chip { background: var(--rbfa-soft); }
  a.chip:hover { background: rgba(255, 255, 255, .2); }
  ha-card.compact .match { padding-top: 12px; }
  ha-card.compact .logo { width: min(64px, 16cqw); height: min(64px, 16cqw); }
  ha-card.compact .label, ha-card.compact .pos { display: none; }
  ha-card.compact .time, ha-card.compact .score { font-size: clamp(28px, 8cqw, 40px); }
  ha-card.compact .chips { padding-bottom: 12px; }
`;

/* ----------------------------------------------------------- ranking card */

const ALL_COLUMNS = ["played", "won", "drawn", "lost", "goals", "diff", "points", "fairplay"];

class RbfaRankingCard extends RbfaBase {
  static getStubConfig(hass) {
    const s = firstEntity(hass, (e) => e.attributes.field === "rankings");
    return { entity: s ? s.entity_id : "" };
  }

  static getConfigForm() {
    return {
      schema: [
        { name: "entity", required: true, selector: { entity: { filter: { integration: "rbfa", domain: "sensor" } } } },
        { name: "series_id", selector: { text: {} } },
        { name: "title", selector: { text: {} } },
        {
          type: "grid", name: "", schema: [
            { name: "view", selector: { select: { mode: "dropdown", options: ["auto", "standings", "fairplay", "both"] } } },
            { name: "max_rows", selector: { number: { min: 0, max: 30, mode: "box" } } },
            { name: "theme", selector: { select: { mode: "dropdown", options: Object.keys(THEMES) } } },
            { name: "style", selector: { select: { mode: "dropdown", options: STYLES } } },
            { name: "language", selector: { select: { mode: "dropdown", options: ["nl", "fr", "en"] } } },
          ],
        },
        {
          name: "columns",
          selector: { select: { multiple: true, mode: "list", options: ALL_COLUMNS } },
        },
        {
          type: "expandable", name: "", title: "Fair play", schema: [
            { type: "grid", name: "", schema: [
              { name: "fairplay_rows", selector: { number: { min: 0, max: 30, mode: "box" } } },
              { name: "fairplay_sort", selector: { select: { mode: "dropdown", options: ["percentage", "position", "name"] } } },
              { name: "fairplay_good", selector: { number: { min: 0, max: 100, mode: "box", unit_of_measurement: "%" } } },
              { name: "fairplay_ok", selector: { number: { min: 0, max: 100, mode: "box", unit_of_measurement: "%" } } },
              { name: "fairplay_logos", selector: { boolean: {} } },
              { name: "fairplay_bar", selector: { boolean: {} } },
              { name: "fairplay_played", selector: { boolean: {} } },
            ] },
          ],
        },
        {
          type: "expandable", name: "", title: "Club colours", schema: [
            { type: "grid", name: "", schema: [
              { name: "primary_color", selector: { color_rgb: {} } },
              { name: "secondary_color", selector: { color_rgb: {} } },
              { name: "accent_color", selector: { color_rgb: {} } },
            ] },
          ],
        },
        {
          type: "expandable", name: "", title: "Show / hide", schema: [
            { type: "grid", name: "", schema: [
              { name: "show_header", selector: { boolean: {} } },
              { name: "show_logos", selector: { boolean: {} } },
              { name: "highlight_own_team", selector: { boolean: {} } },
              { name: "highlight_next_opponent", selector: { boolean: {} } },
              { name: "compact", selector: { boolean: {} } },
            ] },
          ],
        },
      ],
      computeLabel: (s) => ({
        entity: "Rankings sensor", series_id: "Series ID (empty: all, as tabs)", title: "Title",
        view: "View", max_rows: "Rows (0 = all, centred on own team)", theme: "Club theme",
        style: "Card style", language: "Language", columns: "Columns",
        primary_color: "Primary", secondary_color: "Background", accent_color: "Accent",
        show_header: "Header", show_logos: "Logos", highlight_own_team: "Highlight own team",
        highlight_next_opponent: "Mark next opponent", compact: "Compact",
        fairplay_rows: "Rows (0 = all)", fairplay_sort: "Sort by",
        fairplay_good: "Green from", fairplay_ok: "Orange from",
        fairplay_logos: "Logos", fairplay_bar: "Bar", fairplay_played: "Matches played",
      })[s.name],
    };
  }

  setConfig(config) {
    if (!config.entity) throw new Error("Set 'entity' to the RBFA rankings sensor");
    this._config = {
      view: "auto", max_rows: 0, show_logos: true, highlight_own_team: true,
      highlight_next_opponent: true,
      fairplay_rows: 0, fairplay_sort: "percentage", fairplay_good: 90, fairplay_ok: 80,
      fairplay_bar: true, fairplay_played: false, ...config,
    };
    this._signature = "";
    if (this._hass) this.hass = this._hass;
  }

  get _defaultStyle() {
    return "hero";
  }

  getCardSize() {
    return 8;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  _watch(hass) {
    const entity = hass.states[this._config.entity];
    const baseid = entity?.attributes.baseid;
    const next = baseid ? matchSensors(hass, String(baseid), "upcoming") : {};
    this._next = next;
    return [entity?.last_updated, next.hometeam?.last_updated, next.awayteam?.last_updated, this._lang, this._selected].join("|");
  }

  // Both the rankings sensor ("series") and the old series sensor, which
  // carries "ranking", or "teams" while the series has no ranking yet.
  _seriesList(entity) {
    const a = entity.attributes;
    if (Array.isArray(a.series)) return a.series;
    const teams = Array.isArray(a.ranking) ? a.ranking : a.teams;
    if (Array.isArray(teams)) {
      return [{
        seriesId: a.id || entity.entity_id,
        name: entity.state,
        ranking: teams.map((r) => ({
          teamId: r.id, name: r.team, position: r.position, logo: r.logo,
          matchesPlayed: r.matches, fairplayPercentage: r.fairplay,
        })),
      }];
    }
    return [];
  }

  _render() {
    if (!this._config || !this._hass) return;
    const c = this._config;
    const entity = this._hass.states[c.entity];
    let list = entity ? this._seriesList(entity) : [];
    if (c.series_id) list = list.filter((s) => String(s.seriesId) === String(c.series_id));

    const selected = list.find((s) => s.seriesId === this._selected) || list[0];
    const tabs = !c.series_id && list.length > 1
      ? `<div class="tabs">${list.map((s) => `<button class="tab ${s === selected ? "on" : ""}" data-series="${esc(s.seriesId)}">${esc(s.name)}</button>`).join("")}</div>`
      : "";
    const title = c.title ?? (selected && list.length === 1 ? selected.name : this._t("ranking"));

    let body;
    if (!entity) body = `<div class="empty">${esc(this._t("not_found"))}</div>`;
    else if (!selected) body = `<div class="empty">${esc(this._t("no_ranking"))}</div>`;
    else body = this._table(selected, String(entity.attributes.baseid ?? ""));

    this.shadowRoot.innerHTML = `<style>${BASE_CSS}${RANKING_CSS}</style>${this._card(
      this._header("mdi:trophy-outline", title) + tabs + body,
      c.compact ? "compact" : ""
    )}`;
    this.shadowRoot.querySelectorAll(".tab").forEach((tab) =>
      tab.addEventListener("click", () => {
        this._selected = tab.dataset.series;
        this._render();
      })
    );
  }

  _table(series, own) {
    const c = this._config;
    const rows = [...(series.ranking || [])].sort((a, b) => (a.position ?? 99) - (b.position ?? 99));
    const hasPoints = rows.some((r) => r.points != null);
    const hasFairplay = rows.some((r) => r.fairplayPercentage != null);
    const ranked = rows.some((r) => r.position != null);
    let view = c.view;
    if (view === "auto") view = hasPoints ? "standings" : hasFairplay ? "both" : "standings";

    const next = this._next || {};
    const nextId = next.hometeam?.attributes.id === own ? next.awayteam?.attributes.id : next.hometeam?.attributes.id;

    let out = "";
    if (view === "standings" || view === "both") {
      if (!hasPoints) out += `<div class="note">${esc(this._t(ranked ? "no_points" : "not_started"))}</div>`;
      out += this._standings(this._window(rows, own, c.max_rows), own, nextId, hasPoints);
    }
    if ((view === "fairplay" || view === "both") && hasFairplay) {
      if (view === "both") out += `<div class="section">${esc(this._t("fairplay"))}</div>`;
      const fp = this._fairplaySort(rows.filter((r) => r.fairplayPercentage != null));
      out += this._fairplay(this._window(fp, own, c.fairplay_rows), own, fp, nextId);
    }
    return `<div class="table">${out}</div>`;
  }

  // Fair play ranks by percentage; ties keep the official order.
  _fairplaySort(rows) {
    const byPos = (a, b) => (a.position ?? 99) - (b.position ?? 99);
    const sort = this._config.fairplay_sort;
    if (sort === "position") return [...rows].sort(byPos);
    if (sort === "name") return [...rows].sort((a, b) => String(a.name).localeCompare(String(b.name)));
    return [...rows].sort((a, b) => b.fairplayPercentage - a.fairplayPercentage || byPos(a, b));
  }

  // At most `limit` rows (0: all), keeping the own team in view.
  _window(rows, own, limit) {
    const max = Number(limit) || 0;
    if (!max || rows.length <= max) return rows;
    const idx = rows.findIndex((r) => String(r.teamId) === own);
    const start = Math.min(Math.max(0, idx - Math.floor(max / 2)), rows.length - max);
    return rows.slice(idx < 0 ? 0 : start, (idx < 0 ? 0 : start) + max);
  }

  _columns(hasPoints) {
    if (Array.isArray(this._config.columns) && this._config.columns.length) {
      return this._config.columns.filter((col) => ALL_COLUMNS.includes(col));
    }
    if (this._config.compact) return hasPoints ? ["played", "diff", "points"] : ["played"];
    // Without points (youth series) fair play gets its own section below.
    return hasPoints ? ["played", "won", "drawn", "lost", "diff", "points"] : ["played"];
  }

  _cell(row, col) {
    switch (col) {
      case "played": return row.matchesPlayed;
      case "won": return row.matchesWon;
      case "drawn": return row.matchesDrawn;
      case "lost": return row.matchesLost;
      case "goals": return row.goalsFor == null ? null : `${row.goalsFor}-${row.goalsAgainst}`;
      case "diff": return row.goalDifference == null ? null : (row.goalDifference > 0 ? "+" : "") + row.goalDifference;
      case "points": return row.points;
      case "fairplay": return row.fairplayPercentage == null ? null : `${row.fairplayPercentage}%`;
      default: return null;
    }
  }

  _logo(row, own) {
    if (!this._config.show_logos || this._config.compact) return "";
    return `<span class="logo ${own ? "own" : ""}">${row.logo ? `<img src="${safeUrl(row.logo)}" alt="" loading="lazy">` : `<ha-icon icon="mdi:shield-outline"></ha-icon>`}</span>`;
  }

  _flags(isNext) {
    return isNext && this._config.highlight_next_opponent
      ? `<span class="flag next" title="${esc(this._t("next"))}">${esc(this._t("next"))}</span>`
      : "";
  }

  _standings(rows, own, nextId, hasPoints) {
    const cols = this._columns(hasPoints);
    const head = `<div class="row head"><span class="pos">#</span>${this._config.show_logos && !this._config.compact ? `<span class="logo-h"></span>` : ""}
      <span class="team">${esc(this._t("team"))}</span>${cols.map((col) => `<span class="num ${col}">${esc(col === "fairplay" ? "FP" : this._t(col))}</span>`).join("")}</div>`;
    return head + rows.map((r) => {
      const isOwn = String(r.teamId) === own;
      const isNext = nextId && String(r.teamId) === String(nextId);
      return `<div class="row ${isOwn && this._config.highlight_own_team ? "own" : ""}">
        <span class="pos">${esc(r.position ?? "")}</span>${this._logo(r, isOwn)}
        <span class="team"><span class="tname">${esc(r.name)}</span>${this._flags(isNext)}</span>
        ${cols.map((col) => `<span class="num ${col}">${esc(this._cell(r, col) ?? "–")}</span>`).join("")}
      </div>`;
    }).join("");
  }

  _fairplay(rows, own, all, nextId) {
    const c = this._config;
    const good = Number(c.fairplay_good ?? 90);
    const ok = Number(c.fairplay_ok ?? 80);
    const logos = c.fairplay_logos ?? false;
    const ranked = c.fairplay_sort !== "name";
    return rows.map((r) => {
      const isOwn = String(r.teamId) === own;
      const isNext = nextId && String(r.teamId) === String(nextId);
      const raw = Number(r.fairplayPercentage) || 0;
      const pct = Math.max(0, Math.min(100, raw));
      const level = pct >= good ? "w" : pct >= ok ? "d" : "l";
      return `<div class="row fp ${isOwn && c.highlight_own_team ? "own" : ""} ${c.fairplay_bar ? "" : "nobar"}">
        <span class="pos">${ranked ? all.indexOf(r) + 1 : esc(r.position ?? "")}</span>
        ${logos ? this._logo(r, isOwn) : ""}
        <span class="team"><span class="tname">${esc(r.name)}</span>${this._flags(isNext)}</span>
        ${c.fairplay_bar ? `<span class="bar"><span class="${level}" style="width:${pct}%"></span></span>` : ""}
        ${c.fairplay_played ? `<span class="num played">${esc(r.matchesPlayed ?? "–")}</span>` : ""}
        <span class="num pct ${level}">${esc(raw)}%</span>
      </div>`;
    }).join("");
  }
}

const RANKING_CSS = `
  .tabs { display: flex; gap: 6px; flex-wrap: wrap; padding: 12px 20px 0; }
  .tab { font: inherit; font-size: 12px; font-weight: 700; cursor: pointer; border: 1px solid var(--rbfa-line);
    color: var(--rbfa-text); background: transparent; padding: 5px 12px; border-radius: 999px; }
  .tab.on { background: var(--rbfa-a); border-color: var(--rbfa-a); color: #fff; }
  .table { padding: 12px 12px 16px; }
  .note { font-size: 12px; color: var(--rbfa-muted); padding: 0 8px 8px; }
  .section { font-size: 11px; text-transform: uppercase; letter-spacing: .08em; color: var(--rbfa-muted); margin: 14px 8px 6px; }
  .row { display: flex; align-items: center; gap: 10px; padding: 6px 8px; border-radius: 14px; margin-bottom: 2px; font-size: 14px; }
  .row.head { font-size: 11px; text-transform: uppercase; letter-spacing: .06em; color: var(--rbfa-muted); padding-top: 0; padding-bottom: 2px; }
  .row.own { background: linear-gradient(90deg, color-mix(in srgb, var(--rbfa-a) 24%, transparent), color-mix(in srgb, var(--rbfa-a) 4%, transparent)); font-weight: 800; }
  .pos { flex: 0 0 22px; text-align: center; font-weight: 800; color: var(--rbfa-muted); font-size: 13px; }
  .row.own .pos { color: var(--rbfa-text); }
  .logo, .logo-h { flex: 0 0 34px; height: 34px; }
  .logo { border-radius: 50%; background: #fff; display: flex; align-items: center; justify-content: center;
    overflow: hidden; box-shadow: 0 2px 6px rgba(0, 0, 0, .25); color: var(--rbfa-s); --mdc-icon-size: 20px; }
  .logo.own { box-shadow: 0 0 0 2px var(--rbfa-a); }
  .logo img { width: 30px; height: 30px; object-fit: contain; }
  .team { flex: 1; min-width: 0; display: flex; align-items: center; gap: 6px; }
  .tname { flex: 0 1 auto; min-width: 48px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 600; }
  .row.own .tname { font-weight: 800; }
  .flag { font-size: 10px; font-weight: 800; padding: 2px 7px; border-radius: 999px; text-transform: uppercase; flex: 0 0 auto; }
  .flag.next { background: var(--rbfa-away); color: #1f2937; }
  .num { flex: 0 0 30px; text-align: right; font-variant-numeric: tabular-nums; }
  .num.points { font-weight: 800; flex-basis: 34px; }
  .num.goals { flex-basis: 46px; }
  .num.fairplay { flex-basis: 42px; }
  .row.fp .bar { flex: 1.2; height: 8px; border-radius: 999px; background: var(--rbfa-soft); overflow: hidden; }
  .row.fp .bar span { display: block; height: 100%; border-radius: 999px; }
  .row.fp .bar .w { background: var(--rbfa-win); }
  .row.fp .bar .d { background: var(--rbfa-draw); }
  .row.fp .bar .l { background: var(--rbfa-loss); }
  .row.fp .num.pct { flex-basis: 46px; font-weight: 800; }
  .row.fp.nobar .num.pct.w { color: var(--rbfa-win); }
  .row.fp.nobar .num.pct.d { color: var(--rbfa-draw); }
  .row.fp.nobar .num.pct.l { color: var(--rbfa-loss); }
  ha-card.compact .row { padding: 3px 8px; font-size: 13px; }
  @container (max-width: 520px) {
    .row { gap: 6px; font-size: 13px; }
    .num { flex-basis: 24px; }
    .num.points { flex-basis: 28px; }
    .num.won, .num.drawn, .num.lost { color: var(--rbfa-muted); }
    .row.head .num { font-size: 11px; }
    .num.goals { display: none; }
    .flag.next { font-size: 0; padding: 0; width: 8px; height: 8px; }
  }
  @container (max-width: 360px) {
    .num.won, .num.drawn, .num.lost { display: none; }
  }
`;

/* ------------------------------------------------------- squad and player */

const MEMBER_I18N = {
  nl: {
    squad: "Selectie", players: "Spelers", staff: "Staf", matches: "Wedstrijden",
    goals_long: "Doelpunten", our_team: "Onze ploeg", position_short: "#{p}",
    no_members: "Geen spelerslijst beschikbaar. Schakel de sensoren Spelers en Staf in.",
    no_squad: "Nog geen spelerslijst voor deze ploeg.", most_played: "Meest gespeeld",
    top_scorer: "Topschutter", participation: "Speelde mee", of_matches: "van {n} wedstrijden",
    rank_in_team: "#{p} van {n} in de ploeg", player_not_found: "Speler „{p}” niet gevonden",
    set_player: "Kies een speler in de kaartinstellingen", avg_matches: "gem. wedstrijden",
  },
  fr: {
    squad: "Effectif", players: "Joueurs", staff: "Encadrement", matches: "Matchs",
    goals_long: "Buts", our_team: "Notre équipe", position_short: "{p}e",
    no_members: "Aucune liste de joueurs. Activez les capteurs Joueurs et Encadrement.",
    no_squad: "Pas encore de liste pour cette équipe.", most_played: "Le plus joué",
    top_scorer: "Meilleur buteur", participation: "A joué", of_matches: "sur {n} matchs",
    rank_in_team: "{p}e sur {n} dans l'équipe", player_not_found: "Joueur « {p} » introuvable",
    set_player: "Choisissez un joueur dans la configuration", avg_matches: "matchs en moy.",
  },
  en: {
    squad: "Squad", players: "Players", staff: "Staff", matches: "Matches",
    goals_long: "Goals", our_team: "Our team", position_short: "#{p}",
    no_members: "No player list. Enable the Players and Staff sensors.",
    no_squad: "No player list for this team yet.", most_played: "Most played",
    top_scorer: "Top scorer", participation: "Played", of_matches: "of {n} matches",
    rank_in_team: "#{p} of {n} in the team", player_not_found: "Player \u201c{p}\u201d not found",
    set_player: "Pick a player in the card settings", avg_matches: "avg. matches",
  },
};
for (const [lang, words] of Object.entries(MEMBER_I18N)) Object.assign(I18N[lang], words);

const fold = (text) => String(text ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/\s+/g, " ").trim();

function initials(name) {
  const parts = String(name || "?").trim().split(/\s+/);
  return ((parts[0]?.[0] || "") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}

// A stable hue per name, so every player keeps the same avatar colour.
function hue(name) {
  let h = 0;
  for (const c of String(name)) h = (h * 31 + c.charCodeAt(0)) % 360;
  return h;
}

function avatar(name, cls = "") {
  return `<span class="avatar ${cls}" style="--h:${hue(name)}">${esc(initials(name))}</span>`;
}

function staffIcon(fn) {
  const f = fold(fn);
  if (/^t\d|trainer|coach|entraineur/.test(f)) return "mdi:whistle";
  if (/afgevaardigde|delegue|delegate/.test(f)) return "mdi:clipboard-account";
  if (/keeper|gardien|doelman/.test(f)) return "mdi:hand-back-left";
  if (/medisch|verzorger|soigneur|kine|medical/.test(f)) return "mdi:medical-bag";
  return "mdi:account-tie";
}

// Teams of one RBFA team's world, keyed by team id: the own team from the
// Players/Staff sensors, the others from the squads on the Series sensor.
// Names, logos and positions come from the rankings, or from the teams of a
// series that has none yet.
function squadTeams(hass, baseid) {
  const teams = new Map();
  const team = (id) => {
    const key = String(id);
    if (!teams.has(key)) teams.set(key, { id: key });
    return teams.get(key);
  };
  const states = Object.values(hass.states).filter(
    (s) => s.entity_id.startsWith("sensor.") && String(s.attributes.baseid) === baseid
  );
  const signature = [];
  for (const s of states) {
    const a = s.attributes;
    if (!["series", "rankings", "players", "staff"].includes(a.field)) continue;
    signature.push(s.entity_id, s.last_updated);
    if (a.field === "rankings") {
      for (const series of a.series || []) {
        for (const r of series.ranking || []) {
          const t = team(r.teamId);
          t.name ??= r.name; t.logo ??= r.logo; t.position ??= r.position; t.played ??= r.matchesPlayed;
        }
      }
    }
    if (a.field === "series") {
      for (const r of a.ranking || a.teams || []) {
        const t = team(r.id);
        t.name ??= r.team; t.logo ??= r.logo; t.position ??= r.position; t.played ??= r.matches;
      }
      for (const [id, squad] of Object.entries(a.squads || {})) {
        const t = team(id);
        t.players ??= squad.players || [];
        t.staff ??= squad.staff || [];
      }
    }
  }
  // The own team's own sensors win over the copy in the squads.
  const own = team(baseid);
  own.own = true;
  for (const s of states) {
    const a = s.attributes;
    if (a.field === "players" && valid(s)) { own.players = a.players || []; own.name ??= a.team; }
    if (a.field === "staff" && valid(s)) { own.staff = a.staff || []; own.name ??= a.team; }
  }
  return { teams, signature: signature.join("|") };
}

function sortPlayers(players, sort) {
  const list = [...(players || [])];
  const byName = (a, b) => String(a.name).localeCompare(String(b.name));
  if (sort === "matches") return list.sort((a, b) => (b.matches || 0) - (a.matches || 0) || byName(a, b));
  if (sort === "goals") return list.sort((a, b) => (b.goals || 0) - (a.goals || 0) || (b.matches || 0) - (a.matches || 0) || byName(a, b));
  return list.sort(byName);
}

const THEME_FORM = [
  { name: "theme", selector: { select: { mode: "dropdown", options: Object.keys(THEMES) } } },
  { name: "style", selector: { select: { mode: "dropdown", options: STYLES } } },
  { name: "language", selector: { select: { mode: "dropdown", options: ["nl", "fr", "en"] } } },
];
const COLOUR_FORM = {
  type: "expandable", name: "", title: "Club colours", schema: [
    { type: "grid", name: "", schema: [
      { name: "primary_color", selector: { color_rgb: {} } },
      { name: "secondary_color", selector: { color_rgb: {} } },
      { name: "accent_color", selector: { color_rgb: {} } },
    ] },
  ],
};
const COMMON_LABELS = {
  entity: "Players or Staff sensor", title: "Title", theme: "Club theme", style: "Card style",
  language: "Language", primary_color: "Primary", secondary_color: "Background", accent_color: "Accent",
  show_header: "Header", compact: "Compact",
};

class RbfaMembersBase extends RbfaBase {
  // Nothing on these cards moves with the clock.
  connectedCallback() {}

  get _defaultStyle() {
    return "hero";
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  get _baseid() {
    const c = this._config;
    if (c.baseid != null) return String(c.baseid);
    const id = this._hass?.states[c.entity]?.attributes.baseid;
    return id == null ? null : String(id);
  }

  _watch(hass) {
    const baseid = this._baseid;
    this._data = baseid ? squadTeams(hass, baseid) : { teams: new Map(), signature: "" };
    return [baseid, this._data.signature, this._lang, this._team].join("|");
  }

  _highlighted(name) {
    const wanted = [].concat(this._config.highlight || []).map(fold).filter(Boolean);
    const n = fold(name);
    return wanted.some((w) => n === w || n.includes(w));
  }
}

class RbfaSquadCard extends RbfaMembersBase {
  static getStubConfig(hass) {
    const s = firstEntity(hass, (e) => e.attributes.field === "players")
      || firstEntity(hass, (e) => e.attributes.field === "staff");
    return { entity: s ? s.entity_id : "" };
  }

  static getConfigForm() {
    return {
      schema: [
        { name: "entity", required: true, selector: { entity: { filter: { integration: "rbfa", domain: "sensor" } } } },
        { name: "title", selector: { text: {} } },
        {
          type: "grid", name: "", schema: [
            { name: "show", selector: { select: { mode: "dropdown", options: ["both", "players", "staff"] } } },
            { name: "sort", selector: { select: { mode: "dropdown", options: ["name", "matches", "goals"] } } },
            { name: "layout", selector: { select: { mode: "dropdown", options: ["list", "grid"] } } },
            ...THEME_FORM,
          ],
        },
        { name: "highlight", selector: { text: {} } },
        COLOUR_FORM,
        {
          type: "expandable", name: "", title: "Show / hide", schema: [
            { type: "grid", name: "", schema: [
              { name: "show_header", selector: { boolean: {} } },
              { name: "team_selector", selector: { boolean: {} } },
              { name: "show_stats", selector: { boolean: {} } },
              { name: "show_bars", selector: { boolean: {} } },
              { name: "show_goals", selector: { boolean: {} } },
              { name: "compact", selector: { boolean: {} } },
            ] },
          ],
        },
      ],
      computeLabel: (s) => ({
        ...COMMON_LABELS, show: "Show", sort: "Sort players by", layout: "Layout",
        highlight: "Highlight player (name)", team_selector: "Team dropdown (other teams in the series)",
        show_stats: "Summary", show_bars: "Match bars", show_goals: "Goals",
      })[s.name],
    };
  }

  setConfig(config) {
    if (!config.entity && config.baseid == null) throw new Error("Set 'entity' to the RBFA Players or Staff sensor");
    this._config = {
      show: "both", sort: "name", layout: "list", team_selector: true, show_stats: true,
      show_bars: true, show_goals: "auto", ...config,
    };
    this._team = config.team != null ? String(config.team) : this._team;
    this._signature = "";
    if (this._hass) this.hass = this._hass;
  }

  getCardSize() {
    return 8;
  }

  _render() {
    if (!this._config || !this._hass) return;
    const c = this._config;
    const baseid = this._baseid;
    const teams = this._data?.teams || new Map();
    const own = baseid ? teams.get(baseid) : null;
    if (!own || (!own.players && !own.staff && teams.size <= 1)) {
      this.shadowRoot.innerHTML = `<style>${BASE_CSS}${SQUAD_CSS}</style>${this._card(
        this._header("mdi:account-group", c.title ?? this._t("squad")) + `<div class="empty">${esc(this._t("no_members"))}</div>`
      )}`;
      return;
    }

    // The own team first, then the others in table order.
    const others = [...teams.values()].filter((t) => !t.own && (t.players || t.staff))
      .sort((a, b) => (a.position ?? 99) - (b.position ?? 99) || String(a.name).localeCompare(String(b.name)));
    const choices = [own, ...others];
    const selected = choices.find((t) => t.id === this._team) || own;

    const picker = c.team_selector !== false && choices.length > 1
      ? `<label class="picker">${selected.logo ? `<img src="${safeUrl(selected.logo)}" alt="">` : `<ha-icon icon="mdi:shield-outline"></ha-icon>`}
          <select aria-label="${esc(this._t("team"))}">${choices.map((t) => `<option value="${esc(t.id)}" ${t === selected ? "selected" : ""}>${
            esc((t.own ? "★ " : (t.position ? `${t.position}. ` : "")) + (t.name || t.id))}</option>`).join("")}</select>
          <ha-icon class="chev" icon="mdi:chevron-down"></ha-icon></label>`
      : "";

    const title = c.title ?? (picker ? this._t("squad") : (selected.name || this._t("squad")));
    const players = sortPlayers(selected.players, c.sort);
    const staff = selected.staff || [];
    const goals = players.reduce((sum, p) => sum + (Number(p.goals) || 0), 0);
    const showGoals = c.show_goals === "auto" ? goals > 0 : c.show_goals !== false;

    let body = picker ? `<div class="toolbar">${picker}</div>` : "";
    if (!selected.players && !selected.staff) {
      body += `<div class="empty">${esc(this._t("no_squad"))}</div>`;
    } else {
      if (c.show_stats !== false) body += this._stats(players, staff, goals, showGoals);
      if (c.show !== "staff" && players.length) body += this._players(players, showGoals);
      if (c.show !== "players" && staff.length) body += this._staff(staff);
    }

    this.shadowRoot.innerHTML = `<style>${BASE_CSS}${SQUAD_CSS}</style>${this._card(
      this._header("mdi:account-group", title) + body,
      `${c.compact ? "compact" : ""} ${c.layout === "grid" ? "grid" : ""}`
    )}`;
    this.shadowRoot.querySelector("select")?.addEventListener("change", (ev) => {
      this._team = ev.target.value;
      this._render();
    });
  }

  _stats(players, staff, goals, showGoals) {
    const c = this._config;
    const chips = [];
    if (c.show !== "staff") chips.push(`<span class="stat"><b>${players.length}</b> ${esc(this._t("players").toLowerCase())}</span>`);
    if (c.show !== "players") chips.push(`<span class="stat"><b>${staff.length}</b> ${esc(this._t("staff").toLowerCase())}</span>`);
    if (c.show !== "staff" && players.length) {
      const top = sortPlayers(players, "matches")[0];
      const avg = players.reduce((s, p) => s + (Number(p.matches) || 0), 0) / players.length;
      chips.push(`<span class="stat"><b>${esc(avg.toFixed(1))}</b> ${esc(this._t("avg_matches"))}</span>`);
      chips.push(`<span class="stat"><ha-icon icon="mdi:medal"></ha-icon>${esc(this._t("most_played"))}: <b>${esc(top.name)}</b> (${esc(top.matches)})</span>`);
      if (showGoals) {
        const scorer = sortPlayers(players, "goals")[0];
        chips.push(`<span class="stat"><b>${goals}</b> ${esc(this._t("goals_long").toLowerCase())}</span>`);
        if (scorer.goals) chips.push(`<span class="stat"><ha-icon icon="mdi:soccer"></ha-icon>${esc(this._t("top_scorer"))}: <b>${esc(scorer.name)}</b> (${esc(scorer.goals)})</span>`);
      }
    }
    return `<div class="stats">${chips.join("")}</div>`;
  }

  _players(players, showGoals) {
    const c = this._config;
    const max = Math.max(1, ...players.map((p) => Number(p.matches) || 0));
    const head = `<div class="section">${esc(this._t("players"))}</div>`;
    if (c.layout === "grid") {
      return head + `<div class="tiles">${players.map((p) => `
        <div class="tile-p ${this._highlighted(p.name) ? "hl" : ""}">
          ${avatar(p.name, "big")}
          <div class="pname">${esc(p.name)}</div>
          <div class="pmeta"><ha-icon icon="mdi:tshirt-crew"></ha-icon>${esc(p.matches ?? 0)}${showGoals && p.goals ? ` · <ha-icon icon="mdi:soccer"></ha-icon>${esc(p.goals)}` : ""}</div>
        </div>`).join("")}</div>`;
    }
    return head + players.map((p) => {
      const n = Number(p.matches) || 0;
      return `<div class="prow ${this._highlighted(p.name) ? "hl" : ""}">
        ${c.compact ? "" : avatar(p.name)}
        <span class="pname">${esc(p.name)}</span>
        ${c.show_bars !== false ? `<span class="pbar"><span style="width:${Math.round((n / max) * 100)}%"></span></span>` : ""}
        <span class="pnum" title="${esc(this._t("matches"))}">${esc(n)}</span>
        ${showGoals ? `<span class="pgoals ${p.goals ? "" : "zero"}" title="${esc(this._t("goals_long"))}"><ha-icon icon="mdi:soccer"></ha-icon>${esc(p.goals || 0)}</span>` : ""}
      </div>`;
    }).join("");
  }

  _staff(staff) {
    return `<div class="section">${esc(this._t("staff"))}</div>` + staff.map((m) => `
      <div class="prow staff ${this._highlighted(m.name) ? "hl" : ""}">
        <span class="sicon"><ha-icon icon="${esc(staffIcon(m.function))}"></ha-icon></span>
        <span class="pname">${esc(m.name)}</span>
        ${m.function ? `<span class="fn">${esc(m.function)}</span>` : ""}
      </div>`).join("");
  }
}

class RbfaPlayerCard extends RbfaMembersBase {
  static getStubConfig(hass) {
    const s = firstEntity(hass, (e) => e.attributes.field === "players");
    const first = s?.attributes.players?.[0]?.name;
    return { entity: s ? s.entity_id : "", player: first || "" };
  }

  static getConfigForm() {
    return {
      schema: [
        { name: "entity", required: true, selector: { entity: { filter: { integration: "rbfa", domain: "sensor" } } } },
        { name: "player", required: true, selector: { text: {} } },
        { name: "title", selector: { text: {} } },
        { name: "nickname", selector: { text: {} } },
        { type: "grid", name: "", schema: [...THEME_FORM] },
        COLOUR_FORM,
        {
          type: "expandable", name: "", title: "Show / hide", schema: [
            { type: "grid", name: "", schema: [
              { name: "show_header", selector: { boolean: {} } },
              { name: "show_logo", selector: { boolean: {} } },
              { name: "show_rank", selector: { boolean: {} } },
              { name: "show_goals", selector: { boolean: {} } },
            ] },
          ],
        },
      ],
      computeLabel: (s) => ({
        ...COMMON_LABELS, entity: "Players sensor", player: "Player (name, or part of it)",
        nickname: "Name shown on the card", show_logo: "Club logo", show_rank: "Rank in the team",
        show_goals: "Goals",
      })[s.name],
    };
  }

  setConfig(config) {
    if (!config.entity && config.baseid == null) throw new Error("Set 'entity' to the RBFA Players sensor");
    this._config = { show_logo: true, show_rank: true, show_goals: "auto", ...config };
    this._signature = "";
    if (this._hass) this.hass = this._hass;
  }

  getCardSize() {
    return 4;
  }

  _render() {
    if (!this._config || !this._hass) return;
    const c = this._config;
    const baseid = this._baseid;
    const own = baseid ? this._data?.teams.get(baseid) : null;
    const players = own?.players;
    const header = (title) => this._header("mdi:account", title);

    let body;
    let title = c.title ?? this._t("players");
    if (!players) {
      body = `<div class="empty">${esc(this._t("no_members"))}</div>`;
    } else if (!c.player) {
      body = `<div class="empty">${esc(this._t("set_player"))}</div>`;
    } else {
      const wanted = fold(c.player);
      const player = players.find((p) => fold(p.name) === wanted) || players.find((p) => fold(p.name).includes(wanted));
      if (!player) {
        body = `<div class="empty">${esc(this._t("player_not_found").replace("{p}", c.player))}</div>`;
      } else {
        title = c.title ?? own.name ?? title;
        body = this._player(player, players, own);
      }
    }

    this.shadowRoot.innerHTML = `<style>${BASE_CSS}${SQUAD_CSS}${PLAYER_CSS}</style>${this._card(header(title) + body)}`;
  }

  _player(player, players, own) {
    const c = this._config;
    const matches = Number(player.matches) || 0;
    // RBFA counts every match the player was on the sheet for; the team's
    // matches come from the ranking, or else the most any player played.
    const most = Math.max(0, ...players.map((p) => Number(p.matches) || 0));
    const total = Math.max(Number(own.played) || 0, most, 1);
    const pct = Math.min(100, Math.round((matches / total) * 100));
    const rank = 1 + players.filter((p) => (Number(p.matches) || 0) > matches).length;
    const goals = Number(player.goals) || 0;
    const teamGoals = players.reduce((s, p) => s + (Number(p.goals) || 0), 0);
    const showGoals = c.show_goals === "auto" ? teamGoals > 0 : c.show_goals !== false;
    const r = 52;
    const circ = 2 * Math.PI * r;

    return `<div class="player">
      <div class="ring">
        <svg viewBox="0 0 120 120" aria-hidden="true">
          <circle class="track" cx="60" cy="60" r="${r}"></circle>
          <circle class="value" cx="60" cy="60" r="${r}" stroke-dasharray="${circ.toFixed(1)}" stroke-dashoffset="${(circ * (1 - pct / 100)).toFixed(1)}"></circle>
        </svg>
        ${avatar(player.name, "huge")}
        ${c.show_logo !== false && own.logo ? `<img class="club" src="${safeUrl(own.logo)}" alt="">` : ""}
      </div>
      <div class="pinfo">
        <div class="big">${esc(c.nickname || player.name)}</div>
        ${c.nickname ? `<div class="muted">${esc(player.name)}</div>` : ""}
        ${c.show_rank !== false ? `<div class="rank"><ha-icon icon="mdi:podium"></ha-icon>${esc(this._t("rank_in_team").replace("{p}", rank).replace("{n}", players.length))}</div>` : ""}
      </div>
    </div>
    <div class="kpis">
      <div class="kpi"><b>${matches}</b><span>${esc(this._t("matches"))}</span></div>
      <div class="kpi"><b>${pct}%</b><span>${esc(this._t("participation"))} ${esc(this._t("of_matches").replace("{n}", total))}</span></div>
      ${showGoals ? `<div class="kpi"><b>${goals}</b><span>${esc(this._t("goals_long"))}</span></div>` : ""}
    </div>`;
  }
}

const SQUAD_CSS = `
  .toolbar { padding: 12px 20px 0; }
  .picker { position: relative; display: flex; align-items: center; gap: 10px; padding: 6px 12px; border-radius: 14px;
    background: var(--rbfa-soft); border: 1px solid var(--rbfa-line); cursor: pointer; }
  .picker img, .picker > ha-icon:first-child { width: 28px; height: 28px; border-radius: 50%; background: #fff; object-fit: contain; flex: 0 0 28px; color: var(--rbfa-s); --mdc-icon-size: 18px; }
  .picker select { appearance: none; -webkit-appearance: none; flex: 1; min-width: 0; font: inherit; font-weight: 700; font-size: 14px;
    color: var(--rbfa-text); background: transparent; border: none; outline: none; cursor: pointer; padding: 4px 24px 4px 0; }
  .picker select option { background-color: Canvas; color: CanvasText; font-weight: 500; }
  .picker .chev { position: absolute; right: 10px; pointer-events: none; color: var(--rbfa-muted); }
  .stats { display: flex; flex-wrap: wrap; gap: 6px; padding: 12px 20px 0; }
  .stat { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; padding: 4px 10px; border-radius: 999px;
    background: var(--rbfa-soft); color: var(--rbfa-muted); --mdc-icon-size: 14px; white-space: nowrap; max-width: 100%; overflow: hidden; text-overflow: ellipsis; }
  .stat b { color: var(--rbfa-text); }
  .stat ha-icon { color: var(--rbfa-a); }
  .section { font-size: 11px; text-transform: uppercase; letter-spacing: .08em; color: var(--rbfa-muted); margin: 16px 20px 6px; }
  .prow { display: flex; align-items: center; gap: 10px; padding: 5px 12px; margin: 0 8px 2px; border-radius: 14px; font-size: 14px; }
  .prow:last-child { margin-bottom: 14px; }
  .prow.hl, .tile-p.hl { background: linear-gradient(90deg, color-mix(in srgb, var(--rbfa-a) 26%, transparent), color-mix(in srgb, var(--rbfa-a) 4%, transparent)); font-weight: 800; }
  .avatar { flex: 0 0 32px; width: 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
    font-size: 12px; font-weight: 800; letter-spacing: .02em; color: #fff;
    background: linear-gradient(135deg, hsl(var(--h) 55% 48%), hsl(calc(var(--h) + 40) 60% 34%));
    box-shadow: 0 2px 6px rgba(0,0,0,.25); }
  .hl .avatar { box-shadow: 0 0 0 2px var(--rbfa-a); }
  .pname { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 600; }
  .hl .pname { font-weight: 800; }
  .pbar { flex: 0 1 30%; height: 6px; border-radius: 999px; background: var(--rbfa-soft); overflow: hidden; }
  .pbar span { display: block; height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--rbfa-p), var(--rbfa-a)); }
  .pnum { flex: 0 0 26px; text-align: right; font-weight: 800; font-variant-numeric: tabular-nums; }
  .pgoals { flex: 0 0 auto; display: inline-flex; align-items: center; gap: 2px; font-size: 12px; font-weight: 800; --mdc-icon-size: 14px; color: var(--rbfa-a); }
  .pgoals.zero { opacity: .35; color: var(--rbfa-muted); }
  .sicon { flex: 0 0 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
    background: color-mix(in srgb, var(--rbfa-a) 16%, transparent); color: var(--rbfa-a); --mdc-icon-size: 18px; }
  .fn { font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 999px; background: var(--rbfa-soft); color: var(--rbfa-text);
    max-width: 45%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(104px, 1fr)); gap: 8px; padding: 0 14px 14px; }
  .tile-p { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 12px 6px 10px; border-radius: 18px;
    background: var(--rbfa-soft); text-align: center; min-width: 0; }
  .avatar.big { width: 48px; height: 48px; flex-basis: 48px; font-size: 16px; }
  .tile-p .pname { font-size: 13px; width: 100%; white-space: normal; line-height: 1.2; }
  .pmeta { display: flex; align-items: center; gap: 3px; font-size: 12px; color: var(--rbfa-muted); --mdc-icon-size: 13px; }
  ha-card.compact .prow { padding: 2px 12px; font-size: 13px; }
  ha-card.compact .section { margin-top: 10px; }
  @container (max-width: 380px) { .pbar { display: none; } }
`;

const PLAYER_CSS = `
  .player { display: flex; align-items: center; gap: 18px; padding: 18px 20px 6px; }
  .ring { position: relative; flex: 0 0 112px; width: 112px; height: 112px; display: flex; align-items: center; justify-content: center; }
  .ring svg { position: absolute; inset: 0; transform: rotate(-90deg); }
  .ring circle { fill: none; stroke-width: 7; }
  .ring .track { stroke: var(--rbfa-soft); }
  .ring .value { stroke: var(--rbfa-a); stroke-linecap: round; transition: stroke-dashoffset .6s ease; }
  .avatar.huge { width: 84px; height: 84px; flex-basis: 84px; font-size: 28px; }
  .ring .club { position: absolute; right: 0; bottom: 2px; width: 34px; height: 34px; border-radius: 50%; background: #fff;
    object-fit: contain; padding: 2px; box-shadow: 0 2px 8px rgba(0,0,0,.3); }
  .pinfo { min-width: 0; }
  .pinfo .big { font-size: 22px; font-weight: 800; line-height: 1.15; }
  .rank { display: inline-flex; align-items: center; gap: 4px; margin-top: 8px; font-size: 12px; font-weight: 700; padding: 4px 10px;
    border-radius: 999px; background: var(--rbfa-soft); --mdc-icon-size: 14px; }
  .rank ha-icon { color: var(--rbfa-a); }
  .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(90px, 1fr)); gap: 8px; padding: 12px 16px 16px; }
  .kpi { display: flex; flex-direction: column; gap: 2px; padding: 10px 12px; border-radius: 16px; background: var(--rbfa-soft); }
  .kpi b { font-size: 22px; font-weight: 800; font-variant-numeric: tabular-nums; }
  .kpi span { font-size: 11px; color: var(--rbfa-muted); line-height: 1.25; }
`;

/* ----------------------------------------------------------- registration */

if (!customElements.get("rbfa-match-card")) customElements.define("rbfa-match-card", RbfaMatchCard);
if (!customElements.get("rbfa-ranking-card")) customElements.define("rbfa-ranking-card", RbfaRankingCard);
if (!customElements.get("rbfa-squad-card")) customElements.define("rbfa-squad-card", RbfaSquadCard);
if (!customElements.get("rbfa-player-card")) customElements.define("rbfa-player-card", RbfaPlayerCard);

window.customCards = window.customCards || [];
for (const card of [
  { type: "rbfa-match-card", name: "RBFA match", description: "Next or last match of an RBFA team, with countdown, score and route." },
  { type: "rbfa-ranking-card", name: "RBFA ranking", description: "Standings and fair play of the series of an RBFA team." },
  { type: "rbfa-squad-card", name: "RBFA squad", description: "Players and staff of an RBFA team, and of the other teams in its series." },
  { type: "rbfa-player-card", name: "RBFA player", description: "One player of an RBFA team: matches played, share of the team's matches and goals." },
]) {
  if (!window.customCards.some((c) => c.type === card.type)) {
    window.customCards.push({ ...card, preview: true, documentationURL: "https://github.com/Maffiow/RBFA" });
  }
}

console.info(`%c RBFA cards %c ${VERSION} `, "background:#0090f0;color:#fff;border-radius:4px 0 0 4px;padding:2px 6px", "background:#06142e;color:#fff;border-radius:0 4px 4px 0;padding:2px 6px");
