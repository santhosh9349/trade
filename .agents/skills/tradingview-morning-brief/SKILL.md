---
name: "tradingview-morning-brief"
description: "Writes a morning brief for the open TradingView watchlist with movers, trend, flags, key levels, alerts and news. Use when the user asks for a morning brief, a market brief or a watchlist rundown."
---

# TradingView Morning Brief

Read the watchlist that is open in the user's TradingView app and write one complete brief: what moved, where each symbol stands, what deserves a look today.

Every number in the brief is read from TradingView. Nothing is estimated.

## What you need

- TradingView open with the TradingView MCP connected.
- These tools: `tv_health_check`, `watchlist_get`, `ui_evaluate`, `alert_list`, `pane_set_layout`, `pane_set_symbol`, `pane_focus`, `pane_list`, `chart_set_timeframe`, `chart_set_symbol`.

Tool names can carry a prefix that depends on the setup. Match on the last part of the name.

Start with `tv_health_check`. If it fails, tell the user to open TradingView with the MCP connected, and stop.

## Step 1: Read the watchlist

Run `watchlist_get`. Keep the list name, every full symbol (like `NASDAQ:NVDA`), and each row's price and daily change. You need those rows later for symbols with limited data.

- If the list is empty, say so, suggest building one with the Watchlist Builder, and stop.
- If it has more than 30 symbols, use the first 30 and say so in the brief.

## Step 2: Read the data for every symbol in one go

Run this with `ui_evaluate`. Change only `tickers` in the `cfg` object at the start. Change the other numbers only if the user asks for different thresholds.

```js
(() => { const cfg = { tickers: ['NASDAQ:NVDA', 'NASDAQ:AAPL'], volX: 1.5, rsiHi: 70, rsiLo: 30, nearPct: 3, earnDays: 7 }; const cols = ['description', 'type', 'close', 'currency', 'change', 'Perf.W', 'Perf.1M', 'SMA50', 'SMA200', 'RSI', 'relative_volume_10d_calc', 'price_52_week_high', 'price_52_week_low', 'High.1M', 'Low.1M', 'earnings_release_next_date', 'relative_volume_intraday|5', 'current_session']; const r1 = (x) => x == null ? null : Math.round(x * 10) / 10; const px = (x) => x == null ? null : (Math.abs(x) >= 100 ? Math.round(x * 100) / 100 : Math.round(x * 10000) / 10000); const dayNum = (ms) => Math.floor(ms / 86400000); window.__morningBrief = 'pending'; fetch('https://scanner.tradingview.com/global/scan', {method: 'POST', credentials: 'include', body: JSON.stringify({symbols: {tickers: cfg.tickers}, columns: cols})}).then(r => r.text().then(t => { try { const j = JSON.parse(t); const now = Date.now(); const rows = (j.data || []).map(x => { const d = x.d; const open = d[17] === 'market'; const vx = open && d[16] != null ? d[16] : d[10]; const o = {symbol: x.s, name: d[0], type: d[1], price: px(d[2]), currency: d[3], day: r1(d[4]), week: r1(d[5]), month: r1(d[6]), sma50: px(d[7]), sma200: px(d[8]), rsi: r1(d[9]), volX: r1(vx), marketOpen: open, hi52: px(d[11]), lo52: px(d[12]), hi1m: px(d[13]), lo1m: px(d[14]), earnings: d[15] ? new Date(d[15] * 1000).toISOString().slice(0, 10) : null}; o.trend = (d[7] == null || d[8] == null) ? 'n/a' : (d[2] > d[7] && d[2] > d[8]) ? 'Uptrend' : (d[2] < d[7] && d[2] < d[8]) ? 'Downtrend' : 'Mixed'; const f = []; if (vx != null && vx >= cfg.volX) f.push('Unusual volume (' + r1(vx) + 'x normal' + (open ? ' for this time of day' : '') + ')'); if (d[9] != null && d[9] >= cfg.rsiHi) f.push('Overbought (RSI ' + r1(d[9]) + ')'); if (d[9] != null && d[9] <= cfg.rsiLo) f.push('Oversold (RSI ' + r1(d[9]) + ')'); if (d[11]) { const p = (1 - d[2] / d[11]) * 100; if (p <= cfg.nearPct) f.push('Near 52-week high (' + r1(p) + '% below)'); } if (d[12]) { const p = (d[2] / d[12] - 1) * 100; if (p <= cfg.nearPct) f.push('Near 52-week low (' + r1(p) + '% above)'); } if (d[15]) { const days = dayNum(d[15] * 1000) - dayNum(now); if (days >= 0 && days <= cfg.earnDays) f.push('Earnings in ' + days + ' days (' + o.earnings + ')'); } o.flags = f; return o; }); rows.sort((a, b) => Math.abs(b.day || 0) - Math.abs(a.day || 0)); const got = rows.map(x => x.symbol); window.__morningBrief = JSON.stringify({status: r.status, today: new Date(now).toISOString().slice(0, 10), up: rows.filter(x => x.day > 0).length, down: rows.filter(x => x.day < 0).length, marketsOpen: rows.filter(x => x.marketOpen).length, rows: rows, missing: cfg.tickers.filter(s => got.indexOf(s) < 0)}); } catch (e) { window.__morningBrief = 'ERROR: ' + r.status + ' ' + t.slice(0, 200); } })).catch(e => { window.__morningBrief = 'ERROR: ' + e.message; }); return 'started'; })()
```

Then read the result. Run this with `ui_evaluate`:

```js
window.__morningBrief
```

If it says `pending`, read it again, up to three times.

What comes back:

- `rows`: one entry per symbol, already sorted with the biggest daily move first. Changes are in percent. `volX` is volume against normal. For a symbol whose market is open (`marketOpen` is `true`) it compares the volume so far today with the usual volume by this time of day. For a closed market it compares the last full day with the average of the previous 10 days. `marketsOpen` counts the symbols whose market is open. `trend` and `flags` are already worked out by the rules below, so use them as they are and do not recalculate.
- `missing`: symbols TradingView's screener has no data for (some index feeds and broker CFDs). For these, show only the price and daily change from Step 1 and list them under "Limited data".

The rules the snippet applies:

| Word | Rule |
|---|---|
| Uptrend | Price above both the 50-day and the 200-day average |
| Downtrend | Price below both |
| Mixed | Anything else |
| Unusual volume | 1.5 times normal or more. Normal is the usual volume by this time of day when the market is open, and the 10-day average when it is closed |
| Overbought / oversold | RSI at 70 or above / at 30 or below |
| Near a 52-week high or low | Within 3% |
| Earnings soon | Within 7 days |

If the result is an error, say so plainly and write the brief from the Step 1 rows only. Never fill in numbers from memory.

## Step 3: Read the alerts

Run `alert_list`. For each alert keep only: symbol, kind (price, indicator or strategy), whether it is active, and when it last fired. Ignore the long settings data. An alert counts as "fired" if `last_fired` is within the last 24 hours.

## Step 4: Find out what happened to the three biggest movers

The news comes from TradingView's own news feed, so no web search is needed. Run this with `ui_evaluate`. Change only `symbols`: the first three symbols in `rows`.

```js
(() => { const symbols = ['NASDAQ:NVDA', 'NASDAQ:MSFT', 'NASDAQ:AMZN']; const hours = 48, perSymbol = 8; window.__briefNews = {}; const cutoff = Date.now() / 1000 - hours * 3600; symbols.forEach(s => { window.__briefNews[s] = 'pending'; fetch('https://news-headlines.tradingview.com/v2/headlines?client=web&lang=en&symbol=' + encodeURIComponent(s), {credentials: 'include'}).then(r => r.json()).then(j => { window.__briefNews[s] = (j.items || []).filter(i => i.published >= cutoff).sort((a, b) => b.published - a.published).slice(0, perSymbol).map(i => ({title: (i.title || '').slice(0, 160), source: i.source || i.provider, date: new Date(i.published * 1000).toISOString().slice(0, 16).replace('T', ' '), link: 'https://www.tradingview.com' + i.storyPath})); }).catch(e => { window.__briefNews[s] = 'ERROR: ' + e.message; }); }); return 'started'; })()
```

Then read the result with `ui_evaluate`:

```js
JSON.stringify(window.__briefNews)
```

If a symbol still says `pending`, read again, up to three times. Each symbol comes back with up to eight headlines from the last 48 hours: title, source, date (UTC) and link.

Read all the headlines for a symbol together and work out the main story. Then write what happened in plain English, the way you would tell a friend who has not seen the news.

- One or two short sentences per symbol. Lead with the main story, the one most of the headlines are about.
- Say it plainly. Never hide the main story behind a side detail. If the news is that a CEO admitted to something, or that a company is under investigation, say exactly that and name the source ("Reuters reports that...").
- Explain names and jargon in a few words. The reader should not need to know who a law firm or an analyst is to understand the line.
- Stick to what the headlines say. Add nothing from your own memory, and do not speculate about what it means for the stock.
- If a headline itself links the news to the price move, you can say that the source makes that link. Do not make the link yourself.
- End with the one or two most useful sources as links.
- If a symbol has no headlines, or the read fails, write "No recent news in TradingView's feed."

## Step 5: Write the brief

The brief has to stand on its own. Someone reading it should not need to open TradingView.

```
Morning Brief: [list name], [today]
[N] symbols: [up] up, [down] down.

Price moves (biggest move first)
| Symbol | Price | 1 day | 1 week | 1 month | Trend | RSI (14) | Volume vs normal |
|---|---|---|---|---|---|---|---|
| NASDAQ:NVDA | 168.89 USD | -5.5% | -18.8% | -27.8% | Downtrend | 23.9 | 2.5x |

[One line under the table that says what "normal" is, see below]

Flags (facts worth a look today)
- NVDA: Unusual volume (2.5x normal). Oversold (RSI 23.9).

Key price levels
| Symbol | 50-day moving average | 200-day moving average | 1-month high | 1-month low | 52-week high | 52-week low |
|---|---|---|---|---|---|---|

Alerts (your TradingView alerts)
- [symbol]: [kind], [active or paused], last fired [time or "never"]

What happened (news on the 3 biggest movers)
- NVDA: [one or two plain sentences]. Sources: [Source name](link), [Source name](link)

Limited data: [symbols], price and daily change only.

Flags are facts, not signals.

Open the 4 biggest movers side by side?
```

- Use the full symbol in the tables so the next skill can use it as is.
- If volume is missing or 0, show "n/a".
- The line under the price table depends on `marketsOpen`. All markets closed: "Volume vs normal: the last full day against the average of the previous 10 days." All open: "Volume vs normal: the volume so far today against the usual volume by this time of day. The market is open." Mixed: say both, and which symbols are open.
- If no symbol has a flag, write "No flags today."
- If there are no alerts, write "No alerts set."
- Leave the "Limited data" line out when nothing is missing.
- Write every column header and label exactly as in the template. Short labels like "50-day" on their own are unclear.

## Step 6: Open the charts, only after a yes

If the user says yes and the list has at least 4 symbols with data:

1. `pane_set_layout` with `2x2`.
2. `pane_set_symbol` for index 0, 1, 2 and 3 with the four biggest movers, in order.
3. `pane_list`. For any pane that is not on the daily timeframe, use `pane_focus` on it and then `chart_set_timeframe` with `D`.
4. `pane_list` again and report which symbol is on which pane.

Tell the user they can say "single chart" to go back. That is `pane_set_layout` with `s`.

If the layout change fails or does not give 4 panes, put the biggest mover on the chart with `chart_set_symbol` instead, and explain why: more than one chart per tab needs a paid TradingView plan. Do the same if the list has fewer than 4 symbols with data.

## Boundaries

- Never say buy or sell. A flag is a fact to look at, not a signal.
- Never invent news or guess why something moved. Say what the sources report, and name them.
- Never guess a level. Every level is a number read from TradingView.
- Never change the chart layout without a clear yes.
- Never create, change or delete an alert.
