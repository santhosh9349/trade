import "./style.css";
import { toSeries, reaction } from "./reactions.js";

const BASE = import.meta.env.BASE_URL;
const REPO = "santhosh9349/trade";
const EDIT_EVENTS_URL = `https://github.com/${REPO}/edit/main/public/data/events.json`;

const TYPES = {
  fed: { label: "Fed", color: "#f5a524" },
  macro: { label: "Macro data", color: "#4da3ff" },
  earnings: { label: "Earnings", color: "#b388ff" },
  company: { label: "Company event", color: "#2dd4bf" },
  geo: { label: "Geopolitics", color: "#ff7a59" },
  options: { label: "Options", color: "#f472b6" },
  unexplained: { label: "Unexplained", color: "#9aa4b2" },
};
const STATUS = { confirmed: "Confirmed", reported: "Reported, not confirmed", upcoming: "Upcoming" };
const MARKET_ROWS = [
  { key: "SPX", label: "S&P 500" },
  { key: "IXIC", label: "Nasdaq" },
];

const app = document.getElementById("app");
const state = { events: [], themes: null, stocks: null, prices: null, series: {}, month: null, error: null };

// ---------- helpers ----------
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const safeUrl = (u) => (/^https?:\/\//i.test(u || "") ? u : "");
const todayStr = () => new Date().toLocaleDateString("en-CA");
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const DOW = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

function longDate(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d));
  return dt.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
}

function pctCell(v) {
  if (v == null) return `<td class="na">-</td>`;
  const cls = v > 0 ? "pos" : v < 0 ? "neg" : "";
  const arrow = v > 0 ? "▲" : v < 0 ? "▼" : "";
  return `<td class="${cls}">${arrow}${Math.abs(v).toFixed(1)}%</td>`;
}
function pctText(v) {
  if (v == null) return `<span class="na">-</span>`;
  const cls = v > 0 ? "pos" : v < 0 ? "neg" : "";
  const arrow = v > 0 ? "▲" : v < 0 ? "▼" : "";
  return `<span class="${cls}">${arrow} ${Math.abs(v).toFixed(1)}%</span>`;
}

const seriesFor = (key) => state.series[key] || null;
const lastDate = () => {
  const s = seriesFor("SPX") || seriesFor("IXIC");
  return s ? s.dates[s.dates.length - 1] : null;
};
const firstDate = () => {
  const s = seriesFor("SPX") || seriesFor("IXIC");
  return s ? s.dates[0] : null;
};

function dayChange(key, date) {
  const s = seriesFor(key);
  if (!s) return null;
  const i = s.dates.indexOf(date);
  if (i < 1) return null;
  return Math.round((s.closes[i] / s.closes[i - 1] - 1) * 10000) / 100;
}

// ---------- reaction table ----------
function reactionTable(ev) {
  const rows = ev.tickers && ev.tickers.length
    ? [...ev.tickers.map((t) => ({ key: t, label: t })), { key: "IXIC", label: "Nasdaq" }]
    : MARKET_ROWS;
  const last = lastDate();
  const first = firstDate();
  if (last && ev.date > last) {
    return `<p class="note">Not measured yet. This fills in by itself once the price data covers ${esc(ev.date)}.</p>`;
  }
  const body = rows
    .map((r) => {
      const s = seriesFor(r.key);
      if (!s) return `<tr><th scope="row">${esc(r.label)}</th><td class="na" colspan="5">no price data yet</td></tr>`;
      const x = reaction(s, ev.date, ev.timing);
      if (!x) return `<tr><th scope="row">${esc(r.label)}</th><td class="na" colspan="5">outside price history${first ? ` (starts ${esc(first)})` : ""}</td></tr>`;
      return `<tr><th scope="row">${esc(r.label)}</th>${pctCell(x.pre3)}${pctCell(x.day)}${pctCell(x.d1)}${pctCell(x.d2)}${pctCell(x.d3)}</tr>`;
    })
    .join("");
  const ref = reaction(seriesFor(rows[0].key) || seriesFor("SPX") || { dates: [], closes: [] }, ev.date, ev.timing);
  const measured = ref && ref.session !== ev.date ? `<p class="note">Measured on the ${esc(ref.session)} session${ev.timing === "post" ? " (reported after the close)" : ""}.</p>` : "";
  return `
    <div class="tablewrap">
    <table class="react">
      <thead><tr><th></th><th title="3 sessions before">−3d</th><th>Day</th><th>+1d</th><th>+2d</th><th>+3d</th></tr></thead>
      <tbody>${body}</tbody>
    </table></div>
    <p class="note">−3d: change over the 3 sessions before the event. +1d to +3d: cumulative from the event-day close.</p>
    ${measured}`;
}

function eventCard(ev) {
  const t = TYPES[ev.type] || { label: ev.type, color: "#9aa4b2" };
  const link = safeUrl(ev.url);
  const chips = (ev.tickers || []).map((k) => `<a class="chip" href="#stocks/${esc(k)}">${esc(k)}</a>`).join("");
  return `
  <article class="card" style="--c:${t.color}">
    <header>
      <span class="tag" style="--c:${t.color}">${esc(t.label)}</span>
      <span class="status ${esc(ev.status)}">${esc(STATUS[ev.status] || ev.status)}</span>
    </header>
    <h3>${esc(ev.title)}</h3>
    <p class="when">${esc(longDate(ev.date))}</p>
    <p>${esc(ev.detail)}</p>
    ${chips ? `<p class="chips">${chips}</p>` : ""}
    ${reactionTable(ev)}
    ${link ? `<p class="src"><a href="${esc(link)}" target="_blank" rel="noopener noreferrer">Source: ${esc(ev.source || link)} ↗</a></p>` : ev.source ? `<p class="src">Source: ${esc(ev.source)}</p>` : `<p class="src na">No source yet</p>`}
  </article>`;
}

// ---------- calendar ----------
const visibleEvents = () => (state.typeFilter ? state.events.filter((e) => e.type === state.typeFilter) : state.events);
function eventsOn(date) {
  return visibleEvents().filter((e) => e.date === date);
}
const daysFromToday = (iso) => {
  const [y, m, d] = iso.split("-").map(Number);
  const [ty, tm, td] = todayStr().split("-").map(Number);
  return Math.round((Date.UTC(y, m - 1, d) - Date.UTC(ty, tm - 1, td)) / 864e5);
};
const relLabel = (iso) => {
  const n = daysFromToday(iso);
  if (n === 0) return "today";
  if (n === 1) return "tomorrow";
  if (n === -1) return "yesterday";
  return n > 0 ? `in ${n} days` : `${-n} days ago`;
};
const dayLabel = (iso) => {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
};

function renderCalendar(selected) {
  const today = todayStr();
  if (!selected) selected = state.selected || today;
  state.selected = selected;
  if (!state.month) state.month = selected.slice(0, 7);
  const [y, m] = state.month.split("-").map(Number);
  const firstDow = (new Date(Date.UTC(y, m - 1, 1)).getUTCDay() + 6) % 7; // Monday first
  const days = new Date(Date.UTC(y, m, 0)).getUTCDate();
  let cells = "";
  for (let i = 0; i < firstDow; i++) cells += `<div class="cell blank"></div>`;
  for (let d = 1; d <= days; d++) {
    const date = `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
    const evs = eventsOn(date);
    const chg = dayChange("IXIC", date);
    const tint = chg == null ? "" : `background:${chg >= 0 ? "rgba(34,197,94," : "rgba(239,68,68,"}${Math.min(Math.abs(chg) / 3, 1) * 0.4})`;
    const dots = evs.slice(0, 3).map((e) => `<i style="background:${(TYPES[e.type] || {}).color || "#9aa4b2"}"></i>`).join("");
    const more = evs.length > 3 ? `<b>+${evs.length - 3}</b>` : "";
    const label = `${longDate(date)}${evs.length ? `, ${evs.length} event${evs.length > 1 ? "s" : ""}` : ""}${chg != null ? `, Nasdaq ${chg > 0 ? "+" : ""}${chg}%` : ""}`;
    cells += `<button class="cell${date === today ? " today" : ""}${date === selected ? " sel" : ""}" style="${tint}" data-date="${date}" aria-label="${esc(label)}"><span>${d}</span><div class="dots">${dots}${more}</div></button>`;
  }
  const dayEvents = eventsOn(selected);
  const spx = dayChange("SPX", selected);
  const ixic = dayChange("IXIC", selected);
  const market = spx != null || ixic != null ? `<p class="market">That day: S&amp;P ${pctText(spx)} &nbsp; Nasdaq ${pctText(ixic)}</p>` : "";
  const upcoming = visibleEvents()
    .filter((e) => e.date >= today)
    .sort((a, b) => a.date.localeCompare(b.date))
    .slice(0, 5);
  const upHtml = upcoming.length
    ? `<section class="upnext"><h2>Coming up</h2>${upcoming
        .map((e) => `<button class="up" data-date="${e.date}" style="--c:${(TYPES[e.type] || {}).color || "#9aa4b2"}"><span class="d">${esc(dayLabel(e.date))}</span> ${esc(e.title)}<span class="rel">${esc(relLabel(e.date))}</span></button>`)
        .join("")}</section>`
    : "";
  const presentTypes = Object.keys(TYPES).filter((k) => state.events.some((e) => e.type === k));
  const filterHtml = `<div class="filters" role="group" aria-label="Filter events by type">
      <button class="fchip${state.typeFilter ? "" : " on"}" data-type="">All</button>
      ${presentTypes.map((k) => `<button class="fchip${state.typeFilter === k ? " on" : ""}" data-type="${k}" style="--c:${TYPES[k].color}"><i></i>${esc(TYPES[k].label)}</button>`).join("")}
    </div>`;
  const nextAfter = visibleEvents().filter((e) => e.date > selected).sort((a, b) => a.date.localeCompare(b.date))[0];
  const emptyDay = `<p class="empty">No ${state.typeFilter ? "matching " : ""}events on this day.</p>
      ${nextAfter ? `<button class="up" data-date="${nextAfter.date}" style="--c:${(TYPES[nextAfter.type] || {}).color || "#9aa4b2"}"><span class="d">Next: ${esc(dayLabel(nextAfter.date))}</span> ${esc(nextAfter.title)}</button>` : ""}
      <p class="note">Missing something? <a href="#about">Add an event</a>.</p>`;

  app.innerHTML = `
    <h1>Market events</h1>
    ${upHtml}
    ${filterHtml}
    <section class="cal">
      <div class="calhead">
        <button class="nav" data-step="-1" aria-label="Previous month">‹</button>
        <h2>${MONTHS[m - 1]} ${y} <button class="todaybtn" data-today type="button">Today</button></h2>
        <button class="nav" data-step="1" aria-label="Next month">›</button>
      </div>
      <div class="dow">${DOW.map((d) => `<span>${d}</span>`).join("")}</div>
      <div class="grid">${cells}</div>
      <p class="legend">Cell colour = Nasdaq move that day (green up, red down). Dots = events, coloured by type. Tap a day to read it.</p>
    </section>
    <section class="day">
      <h2>${esc(longDate(selected))} <span class="rel">${esc(relLabel(selected))}</span></h2>
      ${market}
      ${dayEvents.length ? dayEvents.map(eventCard).join("") : emptyDay}
    </section>`;

  app.querySelectorAll("[data-date]").forEach((b) =>
    b.addEventListener("click", () => {
      const date = b.dataset.date;
      state.month = date.slice(0, 7);
      location.hash = `calendar/${date}`;
    })
  );
  app.querySelectorAll("[data-type]").forEach((b) =>
    b.addEventListener("click", () => {
      state.typeFilter = b.dataset.type || "";
      renderCalendar(state.selected);
    })
  );
  const todayBtn = app.querySelector("[data-today]");
  if (todayBtn)
    todayBtn.addEventListener("click", () => {
      state.month = today.slice(0, 7);
      location.hash = `calendar/${today}`;
    });
  app.querySelectorAll("[data-step]").forEach((b) =>
    b.addEventListener("click", () => {
      const [yy, mm] = state.month.split("-").map(Number);
      const dt = new Date(Date.UTC(yy, mm - 1 + Number(b.dataset.step), 1));
      state.month = `${dt.getUTCFullYear()}-${String(dt.getUTCMonth() + 1).padStart(2, "0")}`;
      renderCalendar(state.selected);
    })
  );
}

// ---------- stocks ----------
const CAP_LABEL = { Large: "Large cap", Mid: "Mid cap", Small: "Small cap", Micro: "Micro cap" };
const SOURCE_LABEL = { sheet: "Scored", holding: "Holding", idea: "Idea" };
const SOURCE_HELP = { sheet: "One of the 75 scored stocks", holding: "In your TradingView holdings, not in the scored sheet", idea: "Added to fill a gap or an emerging area" };

const shortDate = (iso) => {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
};
const nextEvent = (sym) =>
  state.events
    .filter((e) => (e.tickers || []).includes(sym) && e.date >= todayStr())
    .sort((a, b) => a.date.localeCompare(b.date))[0] || null;
const eventCount = (sym) => state.events.filter((e) => (e.tickers || []).includes(sym)).length;

function badges(info, { source = true } = {}) {
  if (!info) return "";
  const out = [];
  if (info.etf) out.push(`<span class="b b-etf">ETF</span>`);
  else if (info.cap) out.push(`<span class="b b-cap b-${esc(String(info.cap).toLowerCase())}" title="Estimated market-cap tier">${esc(CAP_LABEL[info.cap] || info.cap)}</span>`);
  if (info.spec) out.push(`<span class="b b-spec" title="Pre-profit, tiny, or high-risk business">Speculative</span>`);
  if (info.recent) out.push(`<span class="b b-new" title="Listed on an exchange since 2024">Listed ${esc(info.recent)}</span>`);
  if (source && SOURCE_LABEL[info.source]) out.push(`<span class="b b-src" title="${esc(SOURCE_HELP[info.source])}">${esc(SOURCE_LABEL[info.source])}</span>`);
  return out.join("");
}

function themeCard(sym, rank) {
  const info = state.themes.tickers[sym] || {};
  const n = eventCount(sym);
  const nx = nextEvent(sym);
  return `<a class="tk theme-card" href="#stocks/${esc(sym)}" data-t="${esc(sym)}" data-search="${esc(`${sym} ${info.name || ""}`.toLowerCase())}" data-cap="${esc(info.cap || "")}" data-src="${esc(info.source || "")}">
    <div class="top"><strong>${esc(sym)}</strong>${info.etf ? "" : `<span class="rank" title="Estimated leadership order inside this theme">#${rank}</span>`}</div>
    <div class="nm">${esc(info.name || "")}</div>
    <div class="badges">${badges(info)}</div>
    ${info.note ? `<div class="desc">${esc(info.note)}</div>` : ""}
    ${n ? `<div class="sub">${n} event${n === 1 ? "" : "s"}${nx ? ` · next ${esc(shortDate(nx.date))}: ${esc(nx.title)}` : ""}</div>` : ""}
  </a>`;
}

function themeSection(th) {
  const { etfs = {} } = state.themes;
  const etfLine = th.etfs?.length
    ? `<p class="etfs">Related ETFs: ${th.etfs.map((e) => `<span class="etf" title="${esc(`${etfs[e]?.name || e}${etfs[e]?.what ? ` - ${etfs[e].what}` : ""}`)}">${esc(e)}</span>`).join(" ")}</p>`
    : "";
  return `<details class="theme" data-id="${esc(th.id)}">
    <summary><span class="th-name">${esc(th.name)}</span><span class="b b-mat">${esc(th.maturity)}</span><span class="th-count" data-total="${th.tickers.length}">${th.tickers.length}</span></summary>
    ${etfLine}
    <div class="tickers">${th.tickers.map((t, i) => themeCard(t, i + 1)).join("")}</div>
  </details>`;
}

function renderStocks(sym) {
  if (sym) return renderTicker(sym);
  const { themes } = state.themes;
  const stocks = state.stocks.stocks;
  const sectors = [...new Set(stocks.map((stock) => stock.sector).filter(Boolean))].sort();
  const matches = (stock) => {
    const query = (state.stockQuery || "").trim().toLowerCase();
    return (!query || `${stock.ticker} ${stock.company}`.toLowerCase().includes(query))
      && (!state.stockSector || stock.sector === state.stockSector)
      && (!state.stockTier || stock.tier === state.stockTier);
  };
  const stockCards = stocks
    .map((stock) => {
      const ratio = stock.percentOfIntrinsicValue == null
        ? "IV n/a"
        : `${(stock.percentOfIntrinsicValue * 100).toFixed(0)}% of IV`;
      return `<a class="tk stock-card"${matches(stock) ? "" : " hidden"} href="#stocks/${esc(stock.ticker)}">
        <div class="top"><strong>${esc(stock.ticker)}</strong><span class="score">${esc(stock.score)}</span></div>
        <div class="nm stock-name">${esc(stock.company)}</div>
        <div class="stock-meta"><span class="tier">${esc(stock.tier)}</span><span>${esc(ratio)}</span></div>
        <div class="sub">${esc(stock.sector || stock.type)}</div>
      </a>`;
    })
    .join("");
  const total = themes.reduce((n, th) => n + th.tickers.length, 0);
  const tab = state.stockTab || "themes";
  app.innerHTML = `<h1>Stocks</h1>
    <div class="seg" role="tablist">
      <button role="tab" data-tab="themes" aria-selected="${tab === "themes"}" class="${tab === "themes" ? "on" : ""}">By theme <small>${themes.length}</small></button>
      <button role="tab" data-tab="scored" aria-selected="${tab === "scored"}" class="${tab === "scored" ? "on" : ""}">Scored list <small>${stocks.length}</small></button>
    </div>
    <p class="note">No prices are shown on this page: they change too fast to stay accurate here. Open a chart in TradingView for live data.</p>
    <div id="pane-scored"${tab === "scored" ? "" : " hidden"}>
    <p class="note">Scores and valuation ratios are the source author's snapshot from ${esc(longDate(state.stocks.snapshotDate))}.</p>
    <p><a href="${BASE}data/${encodeURIComponent(state.stocks.sourceWorkbook)}" download>Download the original workbook ↗</a></p>
    <div class="stock-filters">
      <label>Search <input id="stock-search" type="search" value="${esc(state.stockQuery || "")}" placeholder="Ticker or company"></label>
      <label>Sector <select id="stock-sector"><option value="">All sectors</option>${sectors.map((sector) => `<option value="${esc(sector)}"${state.stockSector === sector ? " selected" : ""}>${esc(sector)}</option>`).join("")}</select></label>
      <label>Rating <select id="stock-tier"><option value="">All ratings</option>${["Buy zone", "Near buy", "Neutral", "Weak"].map((tier) => `<option value="${tier}"${state.stockTier === tier ? " selected" : ""}>${tier}</option>`).join("")}</select></label>
    </div>
    <p class="note" id="stock-count">${stocks.filter(matches).length} of ${stocks.length} stocks</p>
    <div class="tickers stock-list">${stockCards}${stocks.some(matches) ? "" : `<p class="empty">No stocks match those filters.</p>`}</div>
    </div>
    <div id="pane-themes"${tab === "themes" ? "" : " hidden"}>
    <p class="note">${themes.length} themes, ${total} tickers. Cap tier, leadership order and the one-line notes are editorial estimates last reviewed ${esc(longDate(state.themes.updated))}, not live data. Order inside a theme is my rough view of the leaders first. Speculative means pre-profit, tiny or high-risk.</p>
    <div class="stock-filters">
      <label>Find <input id="theme-search" type="search" value="${esc(state.themeQuery || "")}" placeholder="Ticker or company"></label>
      <label>Cap tier <select id="theme-cap"><option value="">All</option>${["Large", "Mid", "Small", "Micro"].map((c) => `<option value="${c}"${state.themeCap === c ? " selected" : ""}>${c}</option>`).join("")}</select></label>
      <label>Source <select id="theme-src"><option value="">All</option>${Object.entries(SOURCE_LABEL).map(([k, v]) => `<option value="${k}"${state.themeSrc === k ? " selected" : ""}>${v}</option>`).join("")}</select></label>
    </div>
    <p class="note"><span id="theme-count"></span> <button type="button" class="linkbtn" id="theme-expand">Expand all</button> · <button type="button" class="linkbtn" id="theme-collapse">Collapse all</button></p>
    <div id="themes">${themes.map(themeSection).join("")}</div>
    </div>
    <p class="note">Not investment advice. Check each company before acting.</p>`;
  app.querySelectorAll("[data-tab]").forEach((b) =>
    b.addEventListener("click", () => {
      state.stockTab = b.dataset.tab;
      renderStocks();
    })
  );

  const search = document.getElementById("stock-search");
  const sector = document.getElementById("stock-sector");
  const tier = document.getElementById("stock-tier");
  const updateStockList = () => {
    state.stockQuery = search.value;
    state.stockSector = sector.value;
    state.stockTier = tier.value;
    const visible = stocks.filter(matches);
    const visibleTickers = new Set(visible.map((stock) => stock.ticker));
    document.getElementById("stock-count").textContent = `${visible.length} of ${stocks.length} stocks`;
    document.querySelectorAll(".stock-card").forEach((card) => {
      card.hidden = !visibleTickers.has(card.getAttribute("href").slice("#stocks/".length));
    });
    const list = document.querySelector(".stock-list");
    const empty = list.querySelector(".empty");
    if (visible.length && empty) empty.remove();
    if (!visible.length && !empty) list.insertAdjacentHTML("beforeend", `<p class="empty">No stocks match those filters.</p>`);
  };
  search.addEventListener("input", updateStockList);
  sector.addEventListener("change", updateStockList);
  tier.addEventListener("change", updateStockList);

  // theme watchlists: filters + collapsible sections
  state.openThemes ||= new Set();
  const tSearch = document.getElementById("theme-search");
  const tCap = document.getElementById("theme-cap");
  const tSrc = document.getElementById("theme-src");
  const sections = [...document.querySelectorAll("#themes details.theme")];
  let applying = false;
  const applyThemeFilters = () => {
    state.themeQuery = tSearch.value;
    state.themeCap = tCap.value;
    state.themeSrc = tSrc.value;
    const q = tSearch.value.trim().toLowerCase();
    const active = Boolean(q || tCap.value || tSrc.value);
    let shown = 0;
    applying = true;
    for (const d of sections) {
      let n = 0;
      d.querySelectorAll(".theme-card").forEach((c) => {
        const ok = (!q || c.dataset.search.includes(q)) && (!tCap.value || c.dataset.cap === tCap.value) && (!tSrc.value || c.dataset.src === tSrc.value);
        c.hidden = !ok;
        if (ok) n++;
      });
      shown += n;
      d.hidden = n === 0;
      const count = d.querySelector(".th-count");
      count.textContent = active ? `${n} of ${count.dataset.total}` : count.dataset.total;
      d.open = active ? n > 0 : state.openThemes.has(d.dataset.id);
    }
    applying = false;
    document.getElementById("theme-count").textContent = active ? `${shown} matching tickers.` : "";
  };
  sections.forEach((d) =>
    d.addEventListener("toggle", () => {
      if (applying || state.themeQuery || state.themeCap || state.themeSrc) return;
      if (d.open) state.openThemes.add(d.dataset.id);
      else state.openThemes.delete(d.dataset.id);
    })
  );
  tSearch.addEventListener("input", applyThemeFilters);
  tCap.addEventListener("change", applyThemeFilters);
  tSrc.addEventListener("change", applyThemeFilters);
  document.getElementById("theme-expand").addEventListener("click", () => {
    sections.filter((d) => !d.hidden).forEach((d) => (d.open = true));
  });
  document.getElementById("theme-collapse").addEventListener("click", () => {
    sections.forEach((d) => (d.open = false));
  });
  applyThemeFilters();
}

function renderTicker(sym) {
  const stock = state.stocks.stocks.find((item) => item.ticker === sym);
  const info = state.themes.tickers[sym];
  const name = stock?.company || info?.name || sym;
  const evs = state.events.filter((e) => (e.tickers || []).includes(sym)).sort((a, b) => b.date.localeCompare(a.date));
  const nx = nextEvent(sym);
  const inThemes = state.themes.themes.filter((th) => th.tickers.includes(sym));
  const rating = stock
    ? `<section class="card rating">
        <div class="stock-meta"><strong>Snapshot score ${esc(stock.score)}</strong><span class="tier">${esc(stock.tier)}</span></div>
        <p>${esc(stock.sector)}${stock.industry ? ` · ${esc(stock.industry)}` : ""}${stock.percentOfIntrinsicValue == null ? "" : ` · ${Math.round(stock.percentOfIntrinsicValue * 100)}% of IV`}</p>
        <p class="sub">Valuation ${esc(stock.valuation ?? "n/a")}/20 · Growth ${esc(stock.growth ?? "n/a")}/20 · Moat ${esc(stock.moat ?? "n/a")}/20 · Execution risk ${esc(stock.executionRisk ?? "n/a")}/10 · Economy ${esc(stock.economy ?? "n/a")}/30</p>
        <p class="note">Source author's ratings; snapshot ${esc(stock.dateUpdated || state.stocks.snapshotDate)}. Not independent analysis or trade advice.</p>
      </section>`
    : "";
  const about = info || inThemes.length
    ? `<section class="card about">
        <div class="badges">${badges(info)}${info?.ex ? `<span class="b b-src">${esc(info.ex)}</span>` : ""}</div>
        ${info?.note ? `<p>${esc(info.note)}</p>` : ""}
        ${inThemes
          .map((th) => {
            const pos = th.tickers.indexOf(sym) + 1;
            const etfs = (th.etfs || []).map((e) => `<span class="etf" title="${esc(state.themes.etfs?.[e]?.name || e)}">${esc(e)}</span>`).join(" ");
            return `<p class="sub">Theme: <b>${esc(th.name)}</b> (${esc(th.maturity)})${info?.etf ? "" : ` · estimated leader order ${pos} of ${th.tickers.length}`}${etfs ? ` · Related ETFs: ${etfs}` : ""}</p>`;
          })
          .join("")}
        <p class="note">Cap tier, leader order and notes are editorial estimates reviewed ${esc(longDate(state.themes.updated))}. They are not live data.</p>
      </section>`
    : "";
  app.innerHTML = `
    <p class="back"><a href="#stocks">‹ All stocks</a></p>
    <h1>${esc(sym)} <small>${esc(name)}</small></h1>
    ${about}
    ${rating}
    <h2>Events${nx ? ` <span class="sub">next: ${esc(shortDate(nx.date))}, ${esc(nx.title)}</span>` : ""}</h2>
    ${evs.length ? evs.map(eventCard).join("") : `<p class="empty">No events recorded for ${esc(sym)} yet. Add one on the <a href="#about">Add data</a> page.</p>`}`;
}

// ---------- add data ----------
function renderAbout() {
  const asof = state.prices?.updated ? esc(state.prices.updated) : "unknown";
  const example = `  {
    "id": "2027-02-10-be-earnings",
    "date": "2027-02-10",
    "type": "earnings",
    "title": "Bloom Energy Q4 results",
    "detail": "What happened, in a line or two.",
    "tickers": ["BE"],
    "timing": "post",
    "status": "confirmed",
    "source": "Company release",
    "url": "https://..."
  },`;
  app.innerHTML = `
    <h1>Add data</h1>
    <section class="card">
      <h3>Add an event from your phone</h3>
      <ol>
        <li>Open <a href="${EDIT_EVENTS_URL}" target="_blank" rel="noopener noreferrer">events.json in the GitHub editor ↗</a> (sign in once).</li>
        <li>Paste a new block like the one below inside the list, keep the commas right.</li>
        <li>Press <b>Commit changes</b>. The site rebuilds in about a minute.</li>
      </ol>
      <pre>${esc(example)}</pre>
      <ul>
        <li><b>type</b>: ${Object.keys(TYPES).join(", ")}</li>
        <li><b>timing</b>: <code>pre</code> = before the open, <code>during</code> = market hours, <code>post</code> = after the close (the reaction is then measured on the next session).</li>
        <li><b>status</b>: confirmed, reported (not confirmed), upcoming.</li>
        <li><b>tickers</b>: leave empty for market-wide events. Ticker events are compared with the Nasdaq.</li>
      </ul>
    </section>
    <section class="card">
      <h3>Add a stock or theme</h3>
      <p>Edit <a href="https://github.com/${REPO}/edit/main/public/data/themes.json" target="_blank" rel="noopener noreferrer">themes.json ↗</a> for theme watchlists: each ticker has a name, cap tier, source, an optional one-line note and flags. Order inside a theme is the leadership order. The scored stock list and its original workbook are in <code>public/data/stocks.json</code> and <code>public/data/Stock_Sheet_Rich.xlsx</code>.</p>
    </section>
    <section class="card">
      <h3>Price data</h3>
      <p>Daily closes are kept only for the market indices and the tickers in your events, to measure reactions. Last update: <b>${asof}</b>. A weekday job fetches new closes after the US market shuts and commits them to <code>public/data/prices.json</code>. You can also run it by hand from the Actions tab.</p>
      <p>Reactions are calculated in your browser from those closes, so a new event gets its numbers without any extra step. Stock and theme pages show no prices on purpose.</p>
    </section>
    <section class="card">
      <h3>Install on your phone</h3>
      <p>In Chrome on Android: menu ⋮ → <b>Add to Home screen</b> (or <b>Install app</b>). It then opens full screen like an app.</p>
    </section>
    <p class="note">Research notes only, not financial advice. Events marked "Reported" are not confirmed by the company or an official source.</p>`;
}

// ---------- router ----------
function route() {
  const [view, arg] = location.hash.replace(/^#/, "").split("/");
  document.querySelectorAll("#nav a").forEach((a) => a.classList.toggle("on", a.dataset.view === (view || "calendar")));
  if (state.error) {
    app.innerHTML = `<h1>Market events</h1><p class="empty">Could not load the data: ${esc(state.error)}. Pull down to refresh.</p>`;
    return;
  }
  if (view === "stocks") renderStocks(arg);
  else if (view === "about") renderAbout();
  else {
    if (arg && /^\d{4}-\d{2}-\d{2}$/.test(arg)) state.month = arg.slice(0, 7);
    renderCalendar(arg && /^\d{4}-\d{2}-\d{2}$/.test(arg) ? arg : state.selected);
  }
  if (view !== "calendar" && view) window.scrollTo(0, 0);
}

async function load() {
  const get = async (f) => {
    const r = await fetch(`${BASE}data/${f}`, { cache: "no-cache" });
    if (!r.ok) throw new Error(`${f}: HTTP ${r.status}`);
    return r.json();
  };
  try {
    const [events, themes, stocks, prices] = await Promise.all([get("events.json"), get("themes.json"), get("stocks.json"), get("prices.json")]);
    state.events = events;
    state.themes = themes;
    state.stocks = stocks;
    state.prices = prices;
    for (const [k, v] of Object.entries(prices.series || {})) state.series[k] = toSeries(v);
  } catch (e) {
    state.error = e.message;
  }
  route();
}

window.addEventListener("hashchange", route);
if ("serviceWorker" in navigator && import.meta.env.PROD) {
  navigator.serviceWorker.register(`${BASE}sw.js`).catch(() => {});
}
load();
