---
name: "tradingview-stock-picker"
description: "Screens a whole stock market on TradingView from ready-made words or any rule stated freely (growth over years, profit, value, dividend, trend). Use for any request to pick, find or screen stocks."
---

# TradingView Stock Picker

Turn a request into a real screen of the whole market, using the same data as TradingView's own screener.

The user can do it the easy way or the free way, and can mix both:

- **Easy:** ready-made words, like "US market, growing revenue, profitable, uptrend, 10 results".
- **Free:** anything they say in their own words, like "at least 15% revenue growth a year over the last 3 years" or "net margin above 20%".

Anything that is a number in TradingView's data can be screened. The skill only reads data. It changes nothing in TradingView.

## What you need

- TradingView open with the TradingView MCP connected.
- These tools: `tv_health_check` and `ui_evaluate`. Tool names can carry a prefix that depends on the setup. Match on the last part of the name.

Start with `tv_health_check`. If it fails, tell the user to open TradingView with the MCP connected, and stop.

## Step 1: Get the three inputs

| Input | Meaning | If missing |
|---|---|---|
| Market | One country | Ask |
| Criteria | Ready-made words, free wishes, or both | Ask. Show the ready-made list as suggestions and say they can also describe what they want freely |
| How many | Number of results | 10 |

The number of results is at most 20. Ask for everything that is missing in one message.

## Step 2: Turn the request into exact rules

Every wish becomes one exact rule. There are three kinds. Use A when the words match, B and C for everything else.

### A. Ready-made rules

The user can replace any number ("revenue growth above 25%"). When they give no number, use the default.

| The user says | Rule object | Column to show |
|---|---|---|
| Growing revenue | `{left: 'total_revenue_yoy_growth_ttm', operation: 'greater', right: 10}` | `total_revenue_yoy_growth_ttm` |
| Long-term growth | `{left: 'total_revenue_cagr_5y', operation: 'greater', right: 10}` | `total_revenue_cagr_5y` |
| Consistent growth | history rule, see C: `{field: 'total_revenue_fy_h', kind: 'up_every_year', years: 5}` | none, the result is added as a column |
| Growing earnings | `{left: 'earnings_per_share_diluted_yoy_growth_ttm', operation: 'greater', right: 10}` | `earnings_per_share_diluted_yoy_growth_ttm` |
| Profitable | `{left: 'net_income_ttm', operation: 'greater', right: 0}` | `net_income_ttm` |
| Cheap | `{left: 'price_earnings_ttm', operation: 'less', right: 15}` | `price_earnings_ttm` |
| Pays a dividend | `{left: 'dividends_yield_current', operation: 'greater', right: 2}` | `dividends_yield_current` |
| Uptrend | `{left: 'close', operation: 'greater', right: 'SMA200'}` | `SMA200` |
| Strong momentum | `{left: 'Perf.3M', operation: 'greater', right: 10}` | `Perf.3M` |
| Oversold | `{left: 'RSI', operation: 'less', right: 30}` | `RSI` |
| Overbought | `{left: 'RSI', operation: 'greater', right: 70}` | `RSI` |
| Large companies (US only) | `{left: 'market_cap_basic', operation: 'greater', right: 10000000000}` | none, market cap is always shown |
| A sector | `{left: 'sector', operation: 'in_range', right: ['Sector Name']}` | none, sector is always shown |

In plain words: Growing revenue is revenue up more than 10% in the last twelve months against the twelve months before. Long-term growth is revenue up more than 10% a year on average over the last 5 fiscal years. Consistent growth is revenue higher in each of the last 5 fiscal years.

For "below" use `less`, for "above" use `greater`.

### B. Any other number TradingView has

Use this when the wish is not in the table: "net margin above 20%", "return on equity above 15%", "little debt", "price up more than 50% in 3 years".

1. Find the real field name. Run this with `ui_evaluate`. Change only `words` (one or two short words, such as `['net', 'margin']`, `['return_on']`, `['debt']`, `['Perf']`) and the market code:

```js
(() => { const words = ['net', 'margin']; const market = 'america'; window.__stockPickerFields = 'pending'; fetch('https://scanner.tradingview.com/' + market + '/metainfo', {method: 'POST', credentials: 'include', body: '{}'}).then(r => r.json()).then(m => { const hits = (m.fields || []).filter(f => !f.n.includes('|') && words.every(w => f.n.toLowerCase().includes(w.toLowerCase()))).map(f => f.n + ' (' + f.t + ')'); window.__stockPickerFields = JSON.stringify({found: hits.length, fields: hits.slice(0, 60)}); }).catch(e => { window.__stockPickerFields = 'ERROR: ' + e.message; }); return 'started'; })()
```

Then read `window.__stockPickerFields` with `ui_evaluate`. If it says `pending`, read it again.

2. Pick the field that fits the user's words and period. The end of the name tells the period:

| Name ending | Meaning |
|---|---|
| `_ttm` | Last twelve months |
| `_fy` | Last fiscal year |
| `_fq` | Last quarter |
| `_current` | Right now |
| `yoy_growth` | Change against one year earlier |
| `qoq_growth` | Change against the quarter before |
| `cagr_5y` | Average growth per year over 5 years |
| `_5y_growth_fy` | Total growth over 5 years |
| `Perf.3M`, `Perf.Y`, `Perf.3Y`, `Perf.5Y` | Price change over that period |
| `_fy_h` | Yearly history, used in C |

3. The type in brackets tells the unit. `percent` is already in percent (20 means 20%). `fundamental_price` is a money amount in the company's currency. `number` is a plain number or ratio. `num_slice` is a history list for C.

4. Write the rule as `{left: 'field_name', operation: 'greater', right: 20}` and add the field to `show`.

Never type a field name from memory. TradingView does not complain about a wrong name: a wrong filter quietly returns zero stocks and a wrong column quietly returns empty values. The screen in Step 4 checks every field against TradingView's own list and stops if one is not real.

If the finder returns nothing, try one other word. If there is still nothing, that wish cannot be screened.

### C. Growth over several years (history rules)

Use this when TradingView has no ready number for the period: "15% a year over the last 3 years", "revenue up every year for 5 years", "profitable in each of the last 5 years". The screen calculates it from the yearly history. Put these objects in `calc`:

| The user wants | calc object |
|---|---|
| Average growth per year over N years | `{field: 'total_revenue_fy_h', kind: 'avg_growth', years: 3, operation: 'greater', right: 15}` |
| Total growth over N years | `{field: 'total_revenue_fy_h', kind: 'total_growth', years: 3, operation: 'greater', right: 50}` |
| Higher every year for N years | `{field: 'total_revenue_fy_h', kind: 'up_every_year', years: 5}` |
| Above a number in each of the last N years | `{field: 'net_income_fy_h', kind: 'every_year_above', years: 5, right: 0}` |

History fields: `total_revenue_fy_h` (revenue), `net_income_fy_h` (profit), `earnings_per_share_diluted_fy_h` (earnings per share), `free_cash_flow_fy_h`, `ebitda_fy_h`, `gross_profit_fy_h`, `total_debt_fy_h`, `total_assets_fy_h`, `dps_common_stock_prim_issue_fy_h` (dividend per share).

Years are fiscal years. N is at most 15.

"15% growth over the last 3 years" can mean 15% a year or 15% in total. Read it as growth per year (`avg_growth`) unless the user says "in total". Say which reading you used at the top of the report, so the user can ask for the other one.

A stock that cannot be judged is left out and counted: not enough years of history, or a starting value of zero or below for a growth rule.

### What cannot be screened

Only things that are not numbers in TradingView's data: "good management", "a strong brand", "will go up". Say that it cannot be screened, run the rest, and name what was left out at the top of the report.

### Notes

**Sectors.** Use TradingView's exact names: Commercial Services, Communications, Consumer Durables, Consumer Non-Durables, Consumer Services, Distribution Services, Electronic Technology, Energy Minerals, Finance, Health Services, Health Technology, Industrial Services, Miscellaneous, Non-Energy Minerals, Process Industries, Producer Manufacturing, Retail Trade, Technology Services, Transportation, Utilities. Everyday words can map to more than one: "tech" is Electronic Technology plus Technology Services, "healthcare" is Health Technology plus Health Services.

**Large companies outside the US.** Market cap is in local currency, so the $10B rule only fits the US. For other markets, leave the size rule out and say so. Results are sorted biggest company first anyway.

**Stocks only.** If the user asks for crypto, forex or funds, say this skill screens stocks.

## Step 3: Pick the market code and the sort order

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

For another country, try its English name in lowercase. If the screen returns an error, tell the user that market is not available.

Sort order is biggest company first (`market_cap_basic`, `desc`) unless the user asks for another order:

| The user says | sortBy | sortOrder |
|---|---|---|
| Fastest growing | `total_revenue_yoy_growth_ttm` | `desc` |
| Cheapest | `price_earnings_ttm` | `asc` |
| Highest dividend | `dividends_yield_current` | `desc` |
| Strongest | `Perf.3M` | `desc` |

Any field from a rule can be used as `sortBy`. To sort by a history rule from C, biggest value first, set `sortCalc` to its position in `calc` (0 for the first one).

## Step 4: Run the screen

Run this with `ui_evaluate`. Change only the `cfg` object at the start: the market code, the count, the sort, the rules from A and B, the columns to show, and the history rules from C in `calc` (leave `calc` empty when there are none).

```js
(() => { const cfg = { market: 'america', count: 10, sortBy: 'market_cap_basic', sortOrder: 'desc', rules: [ {left: 'total_revenue_yoy_growth_ttm', operation: 'greater', right: 10}, {left: 'net_income_ttm', operation: 'greater', right: 0}, {left: 'close', operation: 'greater', right: 'SMA200'} ], show: ['total_revenue_yoy_growth_ttm', 'net_income_ttm', 'SMA200'], calc: [], sortCalc: null }; const base = [ {left: 'is_primary', operation: 'equal', right: true}, {left: 'typespecs', operation: 'has', right: ['common']}, {left: 'average_volume_30d_calc', operation: 'greater', right: 500000} ]; const calc = cfg.calc || []; const hist = [...new Set(calc.map(c => c.field))]; const first = ['name', 'description', 'close', 'currency', 'market_cap_basic', 'sector'].concat(cfg.show); const columns = first.concat(hist); const used = [...new Set(cfg.rules.map(r => r.left).concat(cfg.rules.filter(r => typeof r.right === 'string' && ['greater', 'less'].includes(r.operation)).map(r => r.right), cfg.show, hist, [cfg.sortBy]))]; const judge = (h, c) => { const need = c.kind === 'every_year_above' ? c.years : c.years + 1; if (!Array.isArray(h) || h.length < need) return null; const v = h.slice(0, need); if (v.some(x => x === null || x === undefined)) return null; if (c.kind === 'up_every_year') { let n = 0; for (let i = 0; i < c.years; i++) if (v[i] > v[i + 1]) n++; return {ok: n === c.years, value: n + ' of ' + c.years}; } if (c.kind === 'every_year_above') { let n = 0; for (let i = 0; i < c.years; i++) if (v[i] > c.right) n++; return {ok: n === c.years, value: n + ' of ' + c.years}; } const a = v[0], b = v[c.years]; if (a <= 0 || b <= 0) return null; const val = c.kind === 'total_growth' ? (a / b - 1) * 100 : (Math.pow(a / b, 1 / c.years) - 1) * 100; return {ok: c.operation === 'less' ? val < c.right : val > c.right, value: Math.round(val * 10) / 10}; }; const url = 'https://scanner.tradingview.com/' + cfg.market; window.__stockPicker = 'pending'; fetch(url + '/metainfo', {method: 'POST', credentials: 'include', body: '{}'}).then(r => r.json()).then(m => { const real = new Set((m.fields || []).map(f => f.n).concat(['name', 'description'])); const unknown = used.filter(f => !real.has(f)); if (unknown.length) { window.__stockPicker = 'ERROR: these fields do not exist in TradingView: ' + unknown.join(', ') + '. Find the real name with the field finder.'; return; } return fetch(url + '/scan', {method: 'POST', credentials: 'include', body: JSON.stringify({filter: base.concat(cfg.rules), options: {lang: 'en'}, markets: [cfg.market], symbols: {query: {types: ['stock']}, tickers: []}, columns: columns, sort: {sortBy: cfg.sortBy, sortOrder: cfg.sortOrder}, range: [0, calc.length ? 5000 : cfg.count]})}).then(r => r.text().then(t => { try { const j = JSON.parse(t); let rows = (j.data || []).map(x => [x.s].concat(x.d)); let passed = j.totalCount, unjudged = 0; if (calc.length) { const kept = []; rows.forEach(row => { const res = calc.map(c => judge(row[1 + columns.indexOf(c.field)], c)); if (res.some(x => x === null)) { unjudged++; return; } if (res.every(x => x.ok)) kept.push(row.slice(0, 1 + first.length).concat(res.map(x => x.value))); }); if (Number.isInteger(cfg.sortCalc)) { const k = 1 + first.length + cfg.sortCalc; kept.sort((p, q) => (typeof q[k] === 'number' ? q[k] : 0) - (typeof p[k] === 'number' ? p[k] : 0)); } passed = kept.length; rows = kept.slice(0, cfg.count); } window.__stockPicker = JSON.stringify({status: r.status, screened: j.totalCount, passed: passed, unjudged: unjudged, columns: first.concat(calc.map(c => c.kind + ' ' + c.years + 'y ' + c.field)), rows: rows}); } catch (e) { window.__stockPicker = 'ERROR: ' + r.status + ' ' + t.slice(0, 200); } })); }).catch(e => { window.__stockPicker = 'ERROR: ' + e.message; }); return 'started'; })()
```

The `base` rules are always on: main listing only, ordinary shares only, and average volume above 500,000 shares a day. Change the volume number only if the user asks.

Then read the result. Run this with `ui_evaluate`:

```js
window.__stockPicker
```

If it says `pending`, read it again, up to three times.

How to read the result:

- `screened` is how many stocks passed the rules from A and B.
- `passed` is how many passed everything, including the history rules from C.
- `unjudged` is how many could not be judged by a history rule and were left out.
- The first value in each row is the full symbol (for example `NASDAQ:AAPL`). The rest follow the order in `columns`. Each history rule adds one column at the end: a percentage for growth, or a count like "5 of 5".

A stock with no data for one of the rules never passes, so every row has a real number for every rule.

If the result is an error, say so plainly and stop. If it names fields that do not exist, find the real names with the field finder in Step 2 and run the screen again. Never fill in numbers from your own memory.

## Step 5: Report everything

The answer has to stand on its own. Someone reading it should see how the request was read, the rules, the count and every number without opening TradingView.

```
Stock Picker: [market]

How I read your request
[One line per free wish, in plain words. Example: "15% growth over the last 3 years" = revenue up at least 15% a year on average over the last 3 fiscal years. Say "in total" if you meant that instead.]

Rules used
| Rule | Exact filter | Source |
|---|---|---|
| Growing revenue | Revenue growth above 10% (last twelve months) | TradingView screener |
| 3-year growth | Revenue up more than 15% a year on average over 3 fiscal years | Calculated from TradingView's yearly revenue |
| Always on | Main listing, ordinary shares, average volume above 500K | TradingView screener |

Left out: [a wish that cannot be screened and why, or leave this line out]

[passed] stocks passed. Showing the top [N], [sort order in plain words].
[If there are history rules: [unjudged] stocks could not be judged (not enough yearly history, or a starting value of zero or below) and are not included.]

| # | Symbol | Name | Price | Market cap | Sector | [one column per rule] |
|---|---|---|---|---|---|---|

Data: TradingView screener, read just now.
Passing a screen is not a recommendation. It is a shortlist to study.

Want these as a watchlist in TradingView?
```

Leave out "How I read your request" when the user only used ready-made words.

Formatting:

- Symbol is the full name, like `NASDAQ:AAPL`, so the next skill can use it as is.
- Price with its currency code. Some markets quote in pence or cents (GBX, ZAC). Show the code as given.
- Market cap and other money amounts shortened: 5.06T, 845B, 29.1B, 640M, with the currency code.
- Percentages with one decimal. P/E, RSI and other ratios with one decimal.
- For the uptrend rule, show how far the price is above the 200-day average in percent: (price / SMA200 - 1) x 100.
- Give every column a plain name the user understands, not the field name.

If fewer stocks passed than the user asked for, show what passed and say which rule is the tightest. If nothing passed, say so and suggest one rule to loosen.

## Step 6: Hand over to the watchlist

If the user says yes, pass the symbols to the Watchlist Builder skill in the same order, with a short name built from the rules (for example "US Growth Uptrend"). If that skill is not installed, say so. Do not try to create the watchlist another way.

## Boundaries

- Never say buy or sell. A screen is a starting point for the user's own analysis.
- Never guess a number, and never use a field name that did not come from this skill or from the field finder.
- Never refuse a wish that can be measured. Find the field or use a history rule.
- Never show more than 20 results.
- Never change anything in TradingView.
