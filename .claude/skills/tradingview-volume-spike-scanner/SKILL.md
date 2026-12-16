---
name: "tradingview-volume-spike-scanner"
description: "Scans a TradingView watchlist or a whole stock market for unusual volume and explains what happened to the top hits. Use for any request to find volume spikes, unusual volume or high relative volume."
---

# TradingView Volume Spike Scanner

Find symbols trading far above their normal volume, on the user's open watchlist or across a whole stock market, and say in plain English what happened to the top hits.

The skill only reads data. It changes nothing in TradingView.

## What you need

- TradingView open with the TradingView MCP connected.
- These tools: `tv_health_check`, `watchlist_get`, `ui_evaluate`.

Tool names can carry a prefix that depends on the setup. Match on the last part of the name.

Start with `tv_health_check`. If it fails, tell the user to open TradingView with the MCP connected, and stop.

## Step 1: Get the inputs

| Input | Meaning | If missing |
|---|---|---|
| Where | The open watchlist, or one market (a country) | The open watchlist |
| How big | Volume as a multiple of normal | 2 |
| Direction | Up days, down days or both | Both |
| Order | Biggest companies first, or biggest spikes first | Biggest companies first |
| How many | For a market scan only | 10, at most 20 |

Nothing here needs a question. If the user gave no details, scan the open watchlist with the defaults.

The exact rule depends on whether the market is open, because a half-finished day cannot be compared with full days:

- **Market closed:** the full day's volume is at least 2 times the average of the previous 10 days. This is TradingView's "relative volume".
- **Market open:** the volume so far today is at least 2 times the usual volume by this time of day. This is TradingView's "relative volume at time".

The snippet reads from TradingView whether the market is open and picks the right number by itself.

If the user asks for "biggest spikes first" in a market scan, do it, and warn in one line that very small and very cheap stocks will fill the top of the list.

## Step 2: Fill in the settings

- **Watchlist scan:** run `watchlist_get` and keep the list name and every full symbol (like `NASDAQ:NVDA`). If the list is empty, say so and stop.
- **Market scan:** pick the market code.

| Market | Code |
|---|---|
| US | `america` |
| India | `india` |
| UK | `uk` |
| Canada | `canada` |
| Germany | `germany` |
| Australia | `australia` |
| Sweden | `sweden` |
| Nigeria | `nigeria` |
| Kenya | `kenya` |
| South Africa | `rsa` |
| Pakistan | `pakistan` |
| Philippines | `philippines` |

For another country, try its English name in lowercase. If the scan returns an error, tell the user that market is not available.

A market scan covers stocks only.

## Step 3: Run the scan

Run this with `ui_evaluate`. Change only the `cfg` object at the start:

- `mode`: `'market'` or `'watchlist'`
- `market`: the code from Step 2 (market scans)
- `tickers`: the full symbols from the watchlist (watchlist scans)
- `minX`: the multiple of normal volume
- `direction`: `'both'`, `'up'` or `'down'`
- `order`: `'size'` for biggest companies first, `'spike'` for biggest spikes first
- `count`: how many hits to show in a market scan

```js
(() => { const cfg = { mode: 'market', market: 'america', tickers: [], minX: 2, direction: 'both', order: 'size', count: 10, nearPct: 5 }; const cols = ['description', 'currency', 'close', 'change', 'volume', 'relative_volume_10d_calc', 'open', 'high', 'low', 'High.1M', 'Low.1M', 'SMA50', 'SMA200', 'market_cap_basic', 'relative_volume_intraday|5', 'current_session']; const r1 = (x) => x == null ? null : Math.round(x * 10) / 10; const px = (x) => x == null ? null : (Math.abs(x) >= 100 ? Math.round(x * 100) / 100 : Math.round(x * 10000) / 10000); const fmt = (n) => n == null ? null : n >= 1e9 ? (n / 1e9).toFixed(2) + 'B' : n >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : n >= 1e3 ? Math.round(n / 1e3) + 'K' : String(Math.round(n)); const build = (x) => { const d = x.d; const open = d[15] === 'market'; const vx = open && d[14] != null ? d[14] : d[5]; const c = d[2], hi = d[7], lo = d[8]; const pos = hi > lo ? (c - lo) / (hi - lo) : null; const nearLow = d[10] ? (c / d[10] - 1) * 100 <= cfg.nearPct : false; const nearHigh = d[9] ? (1 - c / d[9]) * 100 <= cfg.nearPct : false; return {symbol: x.s, name: d[0], price: px(c), currency: d[1], day: r1(d[3]), volume: fmt(d[4]), normal: vx ? fmt(d[4] / vx) : null, volX: r1(vx), marketOpen: open, closedIn: pos == null ? 'n/a' : pos >= 2 / 3 ? 'Top third' : pos <= 1 / 3 ? 'Bottom third' : 'Middle', where: nearLow && !nearHigh ? 'Near 1-month low' : nearHigh && !nearLow ? 'Near 1-month high' : 'Mid-range', trend: (d[11] == null || d[12] == null) ? 'n/a' : (c > d[11] && c > d[12]) ? 'Uptrend' : (c < d[11] && c < d[12]) ? 'Downtrend' : 'Mixed', raw: vx || 0, cap: d[13] || 0, chg: d[3] || 0}; }; const clean = (h) => { delete h.raw; delete h.cap; delete h.chg; return h; }; window.__volScan = 'pending'; const post = (url, body) => fetch(url, {method: 'POST', credentials: 'include', body: JSON.stringify(body)}).then(r => r.text().then(t => { try { return JSON.parse(t); } catch (e) { throw new Error(r.status + ' ' + t.slice(0, 150)); } })); if (cfg.mode === 'market') { const url = 'https://scanner.tradingview.com/' + cfg.market + '/scan'; const basic = [{left: 'is_primary', operation: 'equal', right: true}, {left: 'typespecs', operation: 'has', right: ['common']}, {left: 'average_volume_30d_calc', operation: 'greater', right: 500000}]; post(url, {filter: basic, options: {lang: 'en'}, markets: [cfg.market], symbols: {query: {types: ['stock']}, tickers: []}, columns: ['current_session'], sort: {sortBy: 'market_cap_basic', sortOrder: 'desc'}, range: [0, 5]}).then(s => { const isOpen = (s.data || []).filter(x => x.d[0] === 'market').length >= 3; const rv = isOpen ? 'relative_volume_intraday|5' : 'relative_volume_10d_calc'; const filt = basic.concat([{left: rv, operation: 'egreater', right: cfg.minX}]); const dir = (s) => s === 'up' ? [{left: 'change', operation: 'greater', right: 0}] : s === 'down' ? [{left: 'change', operation: 'less', right: 0}] : []; const body = (extra, range) => ({filter: filt.concat(extra), options: {lang: 'en'}, markets: [cfg.market], symbols: {query: {types: ['stock']}, tickers: []}, columns: cols, sort: {sortBy: cfg.order === 'spike' ? rv : 'market_cap_basic', sortOrder: 'desc'}, range: [0, range]}); return Promise.all([post(url, body(dir(cfg.direction), cfg.count)), post(url, body(dir('up'), 1)), post(url, body(dir('down'), 1))]).then(a => { const hits = (a[0].data || []).map(build).map(clean); window.__volScan = JSON.stringify({status: 'ok', mode: 'market', market: cfg.market, marketOpen: isOpen, minX: cfg.minX, direction: cfg.direction, order: cfg.order, total: a[0].totalCount, up: a[1].totalCount, down: a[2].totalCount, shown: hits.length, hits: hits}); }); }).catch(e => { window.__volScan = 'ERROR: ' + e.message; }); } else { post('https://scanner.tradingview.com/global/scan', {symbols: {tickers: cfg.tickers}, columns: cols}).then(j => { const all = (j.data || []).map(build); const got = all.map(h => h.symbol); const pass = all.filter(h => h.raw >= cfg.minX && (cfg.direction === 'both' || (cfg.direction === 'up' ? h.chg > 0 : h.chg < 0))); pass.sort((a, b) => cfg.order === 'spike' ? b.raw - a.raw : b.cap - a.cap); const best = all.slice().sort((a, b) => b.raw - a.raw)[0]; window.__volScan = JSON.stringify({status: 'ok', mode: 'watchlist', marketOpen: all.some(h => h.marketOpen), minX: cfg.minX, direction: cfg.direction, order: cfg.order, scanned: got.length, missing: cfg.tickers.filter(s => got.indexOf(s) < 0), total: pass.length, up: pass.filter(h => h.chg > 0).length, down: pass.filter(h => h.chg < 0).length, highest: best ? {symbol: best.symbol, volX: best.volX} : null, shown: pass.length, hits: pass.map(clean)}); }).catch(e => { window.__volScan = 'ERROR: ' + e.message; }); } return 'started'; })()
```

Then read the result. Run this with `ui_evaluate`:

```js
window.__volScan
```

If it says `pending`, read it again, up to three times.

What comes back:

- `total`, `up`, `down`: how many symbols qualify, and how many of them rose or fell today. In a market scan these count the whole market. Some qualifying stocks are unchanged on the day, so up plus down can be less than the total.
- `marketOpen`: `true` when the market is open right now. In a watchlist scan it is `true` when at least one symbol's market is open, and every hit has its own `marketOpen`.
- `hits`: the hits to show, already in the right order. `volume` is today's volume. When the market is closed, `normal` is the average full day of the previous 10 days. When it is open, `normal` is the usual volume by this time of day. `volX` is how many times normal. `closedIn`, `where` and `trend` are already worked out by the rules below. Use them as they are and do not recalculate.
- `scanned`, `missing` and `highest` (watchlist scans): how many symbols had data, which ones TradingView's screener does not cover, and the symbol with the highest volume against normal on the list.

The rules the snippet applies:

| Word | Rule |
|---|---|
| Volume spike, market closed | The full day's volume at least `minX` times the average of the previous 10 days |
| Volume spike, market open | The volume so far today at least `minX` times the usual volume by this time of day |
| Closed in the top third | The close (or the latest price while the market is open) is in the upper third of the day's range, from low to high |
| Closed in the bottom third | The close is in the lower third of the day's range |
| Near the 1-month high or low | Within 5% |
| Uptrend | Price above both the 50-day and the 200-day moving average |
| Downtrend | Price below both |
| Mixed | Anything else |
| Market scan filter | Main listing, ordinary shares, average volume above 500,000 shares a day |

If the result is an error, say so plainly and stop. Never report a number from memory or by guessing.

## Step 4: Find out what happened to the top three hits

A volume spike nearly always has a reason. The news comes from TradingView's own news feed, so no web search is needed. Run this with `ui_evaluate`. Change only `symbols`: the first three symbols in `hits`. Skip this step if there are no hits.

```js
(() => { const symbols = ['NASDAQ:NVDA', 'NASDAQ:TTWO', 'NYSE:GFL']; const hours = 48, perSymbol = 8; window.__scanNews = {}; const cutoff = Date.now() / 1000 - hours * 3600; symbols.forEach(s => { window.__scanNews[s] = 'pending'; fetch('https://news-headlines.tradingview.com/v2/headlines?client=web&lang=en&symbol=' + encodeURIComponent(s), {credentials: 'include'}).then(r => r.json()).then(j => { window.__scanNews[s] = (j.items || []).filter(i => i.published >= cutoff).sort((a, b) => b.published - a.published).slice(0, perSymbol).map(i => ({title: (i.title || '').slice(0, 160), source: i.source || i.provider, date: new Date(i.published * 1000).toISOString().slice(0, 16).replace('T', ' '), link: 'https://www.tradingview.com' + i.storyPath})); }).catch(e => { window.__scanNews[s] = 'ERROR: ' + e.message; }); }); return 'started'; })()
```

Then read the result with `ui_evaluate`:

```js
JSON.stringify(window.__scanNews)
```

If a symbol still says `pending`, read again, up to three times. Each symbol comes back with up to eight headlines from the last 48 hours: title, source, date (UTC) and link.

Read all the headlines for a symbol together and work out the main story. Then write what happened in plain English, the way you would tell a friend who has not seen the news.

- One or two short sentences per symbol. Lead with the main story, the one most of the headlines are about.
- Say it plainly. Never hide the main story behind a side detail. If the news is that a company reported earnings, lost a deal, or that its CEO admitted to something, say exactly that and name the source ("Reuters reports that...").
- Explain jargon in a few words. The reader should not need a dictionary to understand the line.
- Stick to what the headlines say. Add nothing from your own memory, and do not speculate about what it means for the stock.
- If a headline itself links the news to the price move, you can say that the source makes that link. Do not make the link yourself.
- End with the one or two most useful sources as links.
- If a symbol has no headlines, or the read fails, write "No recent news in TradingView's feed."

## Step 5: Report everything

The answer has to stand on its own.

```
Volume Spike Scanner: [market or list name]
[Market closed] Rule: the full day's volume at least [2] times the average of the previous 10 days.
[Market open] Rule: the volume so far today at least [2] times the usual volume by this time of day. The market is open, so the day is not finished.

[total] qualify: [up] up, [down] down. Showing [shown], [order in plain words].

| Symbol | Name | Price | 1 day | Volume today | Normal volume | Times normal | Position in day's range | Location | Trend (50/200-day moving averages) |
|---|---|---|---|---|---|---|---|---|---|
| NASDAQ:NVDA | NVIDIA Corporation | 168.89 USD | -5.5% | 429.3M | 173.3M | 2.5x | Middle | Near 1-month low | Downtrend |

What happened (news on the top 3)
- NVDA: [one or two plain sentences]. Sources: [Source name](link), [Source name](link)

Not covered by TradingView's screener: [symbols]

A volume spike shows attention, not direction.

Save these as a watchlist in TradingView?
```

- Write only the rule line that fits `marketOpen`, without the label in brackets.
- When the market is open, name the columns "Volume so far today" and "Normal by this time".
- If a watchlist mixes open and closed markets, write both rule lines and add a column "Market" with Open or Closed.
- Use the full symbol in the table so the next skill can use it as is.
- In a market scan, say that the counts are for the whole market and the table shows the top hits.
- Leave the "Not covered" line out when nothing is missing.
- If a watchlist scan finds nothing, say so in one line and name the highest one: "No symbol on [list] traded at [2] times normal or more. The highest is [symbol] at [x] times." Then offer a market scan instead, and skip the watchlist question.

## Step 6: Hand over to the watchlist

If the user says yes, pass the symbols to the Watchlist Builder skill in the same order, with a short name built from the scan (for example "US Volume Spikes"). If that skill is not installed, say so. Do not try to create the watchlist another way.

## Boundaries

- Never say buy or sell. A volume spike shows attention, not direction.
- Never report a number that was not read from TradingView.
- Never invent news or guess why something moved. Say what the sources report, and name them.
- Never show more than 20 hits in a market scan.
- Never change anything in TradingView.
