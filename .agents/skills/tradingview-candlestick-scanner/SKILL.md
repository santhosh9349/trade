---
name: "tradingview-candlestick-scanner"
description: "Scans a TradingView watchlist or a whole stock market for candlestick patterns on the newest candle of any timeframe. Use for any request to find, scan or check candlestick patterns."
---

# TradingView Candlestick Scanner

Find candlestick patterns with TradingView's own pattern detection, on the user's open watchlist or across a whole stock market, and report every hit with the candle's four prices so it can be checked by hand.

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
| Patterns | "All" (the 16 main patterns), "bullish", "bearish", one or more pattern names, or "every pattern" (all 43 that TradingView detects) | All |
| Timeframe | Daily, weekly, monthly, 4 hours, 1 hour, or 30, 15 or 5 minutes | Daily |
| How many | For a market scan only | 10, at most 20 |

Nothing here needs a question. If the user gave no details, scan the open watchlist for all patterns on the daily candle.

The 16 main patterns, with the exact names to use:

| Bullish | Bearish | Neutral |
|---|---|---|
| Hammer | Shooting Star | Doji |
| Inverted Hammer | Hanging Man | Spinning Top |
| Bullish Engulfing | Bearish Engulfing | |
| Morning Star | Evening Star | |
| Bullish Harami | Bearish Harami | |
| Three White Soldiers | Three Black Crows | |
| Dragonfly Doji | Gravestone Doji | |

The user can also ask for any other pattern that TradingView detects. These 27 work the same way when the user names them, or all at once with "every pattern":

| Bullish | Bearish |
|---|---|
| Piercing Line | Dark Cloud Cover |
| Morning Doji Star | Evening Doji Star |
| Bullish Doji Star | Bearish Doji Star |
| Bullish Harami Cross | Bearish Harami Cross |
| Bullish Abandoned Baby | Bearish Abandoned Baby |
| Bullish Kicking | Bearish Kicking |
| Bullish Tri-Star | Bearish Tri-Star |
| Tweezer Bottom | Tweezer Top |
| Rising Three Methods | Falling Three Methods |
| Rising Window | Falling Window |
| Upside Tasuki Gap | Downside Tasuki Gap |
| White Marubozu | Black Marubozu |
| Long Lower Shadow | Long Upper Shadow |
| | On Neck |

If the user uses another common name for one of these (for example "bullish piercing"), use the name from the table. Only if the pattern is in neither table, say that TradingView does not detect it, and scan for the rest.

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
- `patterns`: `'all'` (the 16 main patterns), `'bullish'`, `'bearish'`, `'every'` (all 43), or a list of exact names from either table like `['Hammer', 'Piercing Line']`
- `timeframe`: `'D'` daily, `'W'` weekly, `'M'` monthly, `'240'` 4 hours, `'60'` 1 hour, `'30'`, `'15'` or `'5'` minutes
- `count`: how many hits to show in a market scan
- `nearPct`: leave at 5 unless the user asks for a different location rule

```js
(() => { const cfg = { mode: 'market', market: 'america', tickers: [], patterns: 'all', timeframe: 'D', count: 10, nearPct: 5 }; const P = [['Hammer', 'Bullish', ['Candle.Hammer']], ['Inverted Hammer', 'Bullish', ['Candle.InvertedHammer']], ['Bullish Engulfing', 'Bullish', ['Candle.Engulfing.Bullish']], ['Morning Star', 'Bullish', ['Candle.MorningStar']], ['Bullish Harami', 'Bullish', ['Candle.Harami.Bullish']], ['Three White Soldiers', 'Bullish', ['Candle.3WhiteSoldiers']], ['Dragonfly Doji', 'Bullish', ['Candle.Doji.Dragonfly']], ['Shooting Star', 'Bearish', ['Candle.ShootingStar']], ['Hanging Man', 'Bearish', ['Candle.HangingMan']], ['Bearish Engulfing', 'Bearish', ['Candle.Engulfing.Bearish']], ['Evening Star', 'Bearish', ['Candle.EveningStar']], ['Bearish Harami', 'Bearish', ['Candle.Harami.Bearish']], ['Three Black Crows', 'Bearish', ['Candle.3BlackCrows']], ['Gravestone Doji', 'Bearish', ['Candle.Doji.Gravestone']], ['Doji', 'Neutral', ['Candle.Doji']], ['Spinning Top', 'Neutral', ['Candle.SpinningTop.White', 'Candle.SpinningTop.Black']]]; const X = [['Piercing Line', 'Bullish', ['Candle.Piercing.Bullish']], ['Morning Doji Star', 'Bullish', ['Candle.MorningDojiStar.Bullish']], ['Bullish Doji Star', 'Bullish', ['Candle.DojiStar.Bullish']], ['Bullish Harami Cross', 'Bullish', ['Candle.HaramiCross.Bullish']], ['Bullish Abandoned Baby', 'Bullish', ['Candle.AbandonedBaby.Bullish']], ['Bullish Kicking', 'Bullish', ['Candle.Kicking.Bullish']], ['Bullish Tri-Star', 'Bullish', ['Candle.TriStar.Bullish']], ['Tweezer Bottom', 'Bullish', ['Candle.TweezerBottom.Bullish']], ['Rising Three Methods', 'Bullish', ['Candle.RisingThreeMethods.Bullish']], ['Rising Window', 'Bullish', ['Candle.RisingWindow.Bullish']], ['Upside Tasuki Gap', 'Bullish', ['Candle.UpsideTasukiGap.Bullish']], ['White Marubozu', 'Bullish', ['Candle.Marubozu.White']], ['Long Lower Shadow', 'Bullish', ['Candle.LongShadow.Lower']], ['Dark Cloud Cover', 'Bearish', ['Candle.DarkCloudCover.Bearish']], ['Evening Doji Star', 'Bearish', ['Candle.EveningDojiStar.Bearish']], ['Bearish Doji Star', 'Bearish', ['Candle.DojiStar.Bearish']], ['Bearish Harami Cross', 'Bearish', ['Candle.HaramiCross.Bearish']], ['Bearish Abandoned Baby', 'Bearish', ['Candle.AbandonedBaby.Bearish']], ['Bearish Kicking', 'Bearish', ['Candle.Kicking.Bearish']], ['Bearish Tri-Star', 'Bearish', ['Candle.TriStar.Bearish']], ['Tweezer Top', 'Bearish', ['Candle.TweezerTop.Bearish']], ['Falling Three Methods', 'Bearish', ['Candle.FallingThreeMethods.Bearish']], ['Falling Window', 'Bearish', ['Candle.FallingWindow.Bearish']], ['Downside Tasuki Gap', 'Bearish', ['Candle.DownsideTasukiGap.Bearish']], ['Black Marubozu', 'Bearish', ['Candle.Marubozu.Black']], ['Long Upper Shadow', 'Bearish', ['Candle.LongShadow.Upper']], ['On Neck', 'Bearish', ['Candle.OnNeck.Bearish']]]; const ALL = P.concat(X); const asked = Array.isArray(cfg.patterns) ? cfg.patterns.map(n => String(n).toLowerCase()) : []; const want = cfg.patterns === 'all' ? P : cfg.patterns === 'bullish' ? P.filter(p => p[1] === 'Bullish') : cfg.patterns === 'bearish' ? P.filter(p => p[1] === 'Bearish') : cfg.patterns === 'every' ? ALL : ALL.filter(p => asked.indexOf(p[0].toLowerCase()) >= 0); const unknown = asked.filter(n => !ALL.some(p => p[0].toLowerCase() === n)); const TF = {D: ['', 'Daily'], W: ['|1W', 'Weekly'], M: ['|1M', 'Monthly'], '240': ['|240', '4-hour'], '60': ['|60', '1-hour'], '30': ['|30', '30-minute'], '15': ['|15', '15-minute'], '5': ['|5', '5-minute']}; const tf = TF[cfg.timeframe] || TF.D; const sfx = tf[0]; const base = ['description', 'currency', 'open' + sfx, 'high' + sfx, 'low' + sfx, 'close' + sfx, 'close', 'High.1M', 'Low.1M', 'SMA50', 'SMA200', 'relative_volume_10d_calc', 'market_cap_basic', 'relative_volume_intraday|5', 'current_session']; const fields = []; want.forEach(p => p[2].forEach(f => fields.push(f + sfx))); const cols = base.concat(fields); const r1 = (x) => x == null ? null : Math.round(x * 10) / 10; const px = (x) => x == null ? null : (Math.abs(x) >= 100 ? Math.round(x * 100) / 100 : Math.round(x * 10000) / 10000); const build = (x) => { const d = x.d; const hit = want.filter(p => p[2].some(f => d[base.length + fields.indexOf(f + sfx)])); if (!hit.length) return null; const c = d[6], hi = d[7], lo = d[8]; const nearLow = lo ? (c / lo - 1) * 100 <= cfg.nearPct : false; const nearHigh = hi ? (1 - c / hi) * 100 <= cfg.nearPct : false; const where = nearLow && !nearHigh ? 'Near 1-month low' : nearHigh && !nearLow ? 'Near 1-month high' : 'Mid-range'; const sides = hit.map(p => p[1]); const bull = sides.indexOf('Bullish') >= 0, bear = sides.indexOf('Bearish') >= 0; const side = bull && !bear ? 'Bullish' : bear && !bull ? 'Bearish' : 'Neutral'; const location = side === 'Neutral' ? 'n/a' : ((side === 'Bullish' && where === 'Near 1-month low') || (side === 'Bearish' && where === 'Near 1-month high')) ? 'Good' : 'Weak'; const trend = (d[9] == null || d[10] == null) ? 'n/a' : (c > d[9] && c > d[10]) ? 'Uptrend' : (c < d[9] && c < d[10]) ? 'Downtrend' : 'Mixed'; return {symbol: x.s, name: d[0], patterns: hit.map(p => p[0]), side: side, candle: {open: px(d[2]), high: px(d[3]), low: px(d[4]), close: px(d[5])}, currency: d[1], where: where, location: location, trend: trend, volX: sfx ? null : r1(d[14] === 'market' && d[13] != null ? d[13] : d[11]), marketOpen: d[14] === 'market', cap: d[12] || 0}; }; const rank = {Good: 0, Weak: 1, 'n/a': 2}; const finish = (rowsBySymbol, totals, extra) => { const hits = Object.keys(rowsBySymbol).map(k => build(rowsBySymbol[k])).filter(Boolean); hits.sort((a, b) => (rank[a.location] - rank[b.location]) || (b.cap - a.cap)); const out = hits.slice(0, cfg.mode === 'market' ? cfg.count : 30).map(h => { delete h.cap; return h; }); window.__candleScan = JSON.stringify(Object.assign({status: 'ok', mode: cfg.mode, timeframe: tf[1], unknown: unknown, totals: totals, shown: out.length, hits: out}, extra)); }; window.__candleScan = 'pending'; const post = (url, body) => fetch(url, {method: 'POST', credentials: 'include', body: JSON.stringify(body)}).then(r => r.text().then(t => { try { return JSON.parse(t); } catch (e) { throw new Error(r.status + ' ' + t.slice(0, 150)); } })); if (cfg.mode === 'market') { const filt = [{left: 'is_primary', operation: 'equal', right: true}, {left: 'typespecs', operation: 'has', right: ['common']}, {left: 'average_volume_30d_calc', operation: 'greater', right: 500000}]; const rows = {}, totals = {}; const jobs = []; want.forEach(p => p[2].forEach(f => jobs.push(post('https://scanner.tradingview.com/' + cfg.market + '/scan', {filter: filt.concat([{left: f + sfx, operation: 'nequal', right: 0}]), options: {lang: 'en'}, markets: [cfg.market], symbols: {query: {types: ['stock']}, tickers: []}, columns: cols, sort: {sortBy: 'market_cap_basic', sortOrder: 'desc'}, range: [0, 50]}).then(j => { totals[p[0]] = (totals[p[0]] || 0) + (j.totalCount || 0); (j.data || []).forEach(x => { rows[x.s] = x; }); })))); Promise.all(jobs).then(() => finish(rows, totals, {market: cfg.market})).catch(e => { window.__candleScan = 'ERROR: ' + e.message; }); } else { post('https://scanner.tradingview.com/global/scan', {symbols: {tickers: cfg.tickers}, columns: cols}).then(j => { const rows = {}, totals = {}; (j.data || []).forEach(x => { rows[x.s] = x; }); const got = Object.keys(rows); got.forEach(k => { const h = build(rows[k]); if (h) h.patterns.forEach(n => { totals[n] = (totals[n] || 0) + 1; }); }); finish(rows, totals, {scanned: got.length, missing: cfg.tickers.filter(s => got.indexOf(s) < 0)}); }).catch(e => { window.__candleScan = 'ERROR: ' + e.message; }); } return 'started'; })()
```

Then read the result. Run this with `ui_evaluate`:

```js
window.__candleScan
```

If it says `pending`, read it again, up to three times. A market scan for many patterns can need the second or third read.

What comes back:

- `unknown`: pattern names the user asked for that TradingView does not detect. Name them in the report.
- `totals`: how many times each pattern was found. In a market scan this is the count for the whole market. In a watchlist scan it is the count on the list.
- `hits`: the hits to show, already sorted with good locations first and bigger companies before smaller ones. Each hit has the symbol, the pattern names, the type, the candle's open, high, low and close, the location and the trend. `volX` is volume against normal: for an open market (`marketOpen` is `true`) the volume so far today against the usual volume by this time of day, for a closed market the full day against the average of the previous 10 days. Use them as they are and do not recalculate.
- `scanned` and `missing` (watchlist scans): how many symbols had data, and which ones TradingView's screener does not cover (some index feeds and broker CFDs).

The rules the snippet applies:

| Word | Rule |
|---|---|
| Good location | A bullish pattern within 5% of the 1-month low, or a bearish pattern within 5% of the 1-month high |
| Weak location | A bullish or bearish pattern anywhere else |
| Uptrend | Price above both the 50-day and the 200-day moving average |
| Downtrend | Price below both |
| Mixed | Anything else |
| Market scan filter | Main listing, ordinary shares, average volume above 500,000 shares a day |

Two limits to keep honest about:

- TradingView's detection reads the newest candle only. If the market is open, that candle is not finished and the pattern can still change.
- TradingView does not publish its exact detection math. That is why every hit shows the candle's four prices.

If the result is an error, say so plainly and stop. Never report a pattern from memory or by guessing.

## Step 4: Report everything

The answer has to stand on its own.

```
Candlestick Scanner: [market or list name], [timeframe] candles

Patterns found
| Pattern | Count |
|---|---|
| Bullish Engulfing | 22 |

[shown] hits, good locations first
| Symbol | Name | Pattern | Type | Open | High | Low | Close | Location | Trend (50/200-day moving averages) | Volume vs normal |
|---|---|---|---|---|---|---|---|---|---|---|
| NYSE:CVX | Chevron Corporation | Bullish Engulfing | Bullish | 208.07 | 211.85 | 206.01 | 211.22 | Good: near 1-month low | Mixed | 1.2x |

Not covered by TradingView's screener: [symbols]

The four prices are the pattern candle, so every hit can be checked by hand.
Patterns are read from the newest candle. If the market is open, that candle is not finished yet.
A pattern is something to look at, not a signal.

Save these as a watchlist in TradingView?
```

- In "Patterns found", list only patterns with a count above 0, biggest count first. If the user asked for specific patterns, list those even when the count is 0.
- In a market scan, say that the counts are for the whole market and the table shows the top hits.
- Write the location as "Good: near 1-month low", "Weak: mid-range" and so on. For neutral patterns write only where the candle is, like "Mid-range".
- Use the full symbol so the next skill can use it as is.
- If volume is missing or 0, show "n/a". Only daily scans have a volume figure.
- When any hit has `marketOpen` `true`, add one line under the table: "Volume vs normal compares the volume so far today with the usual volume by this time of day."
- If `unknown` is not empty, add one line above the table: "TradingView does not detect: [names]."
- Leave the "Not covered" line out when nothing is missing.
- If a watchlist scan finds nothing, say so in one line: no patterns on the newest candle for the symbols on that list. Add that this is normal for a short list, and offer a market scan instead.

## Step 5: Hand over to the watchlist

If the user says yes, pass the symbols to the Watchlist Builder skill in the same order, with a short name built from the scan (for example "US Bullish Engulfing"). If that skill is not installed, say so. Do not try to create the watchlist another way.

Skip the question when a watchlist scan found nothing.

## Boundaries

- Never say buy or sell. A pattern is something to look at, not a signal.
- Never report a pattern that was not read from TradingView.
- Never refuse a pattern that is in one of the two tables.
- Never show more than 20 hits in a market scan.
- Never change anything in TradingView.
