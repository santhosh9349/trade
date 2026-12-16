---
name: "tradingview-alert-setter"
description: "Sets TradingView price alerts at the entry, stop and target of the Long or Short Position tool on the chart, or at prices the user types. Use for any request to set, create or add alerts."
---

# TradingView Alert Setter

Read the Long Position or Short Position tool the user drew on their TradingView chart, and turn its entry, stop and target into price alerts.

Alerts are only created after the user says yes.

## What you need

- TradingView open with the TradingView MCP connected.
- These tools: `tv_health_check`, `ui_evaluate`, `alert_create`, `alert_list`, `symbol_search`, `chart_set_symbol`.

Tool names can carry a prefix that depends on the setup. Match on the last part of the name.

Start with `tv_health_check`. If it fails, tell the user to open TradingView with the MCP connected, and stop.

## Step 1: Read the position tool on the chart

Run this with `ui_evaluate`. Do not change it.

```js
(() => { try { const chart = window.TradingViewApi.activeChart(); const series = chart._chartWidget.model().mainSeries(); const si = series.symbolInfo(); const tick = si.minmov / si.pricescale; const dec = Math.max(0, Math.round(Math.log10(si.pricescale))); const rd = (x) => Number(x.toFixed(dec)); let last = null; try { last = parseFloat(String(series.lastValueData(4, true).text).replace(/,/g, '')); } catch (e) {} const pct = (x) => last ? Math.round((x / last - 1) * 1000) / 10 : null; const pos = chart.getAllShapes().filter(s => s.name === 'long_position' || s.name === 'short_position').map(s => { const sh = chart.getShapeById(s.id); const pts = sh.getPoints(); const p = sh.getProperties(); const long = s.name === 'long_position'; const entry = pts[0].price; const stop = long ? entry - p.stopLevel * tick : entry + p.stopLevel * tick; const target = long ? entry + p.profitLevel * tick : entry - p.profitLevel * tick; return {id: s.id, side: long ? 'Long' : 'Short', entry: rd(entry), stop: rd(stop), target: rd(target), riskPerUnit: rd(Math.abs(entry - stop)), rewardPerUnit: rd(Math.abs(target - entry)), rewardToRisk: p.stopLevel ? Math.round(p.profitLevel / p.stopLevel * 100) / 100 : null, entryFromPrice: pct(entry), stopFromPrice: pct(stop), targetFromPrice: pct(target), entryAtPrice: last ? Math.abs(entry / last - 1) * 100 <= 0.2 : false}; }); return JSON.stringify({status: 'ok', symbol: chart.symbol(), currency: si.currency_code, price: last, positions: pos}); } catch (e) { return 'ERROR: ' + e.message; } })()
```

It answers straight away with the chart's symbol, the current price, and every position tool on the chart: side, entry, stop, target, risk and reward per unit, reward to risk, and how far each level is from the current price in percent. All numbers are already worked out. Use them as they are and do not recalculate.

What to do with the answer:

- **One position:** use it.
- **No position:** say that there is no Long or Short Position tool on the chart. Ask the user to draw one and say "ready", or to type the prices instead.
- **More than one position:** list them (side, entry, stop, target) and ask which one.
- **An error:** say that the drawing could not be read, and ask the user to type the prices instead.

## Step 2: Build the plan

**From a position tool:** three alerts, at the entry, the stop and the target.

If `entryAtPrice` is true, the entry is within 0.2% of the current price. Leave the entry alert out and say why: it would fire straight away.

**From typed prices:** one alert per price, at most 5. If the user names a symbol that is not on the chart, find its full name with `symbol_search`, switch with `chart_set_symbol`, and run the Step 1 snippet again to get the current price. Alerts are always set on the symbol that is on the chart.

Every alert is a "crossing" alert: it fires when the price crosses the level in either direction. Use `greater_than` or `less_than` only if the user asks for "above" or "below".

## Step 3: Show the plan and wait for a yes

```
Alert plan: [SYMBOL], [Long or Short] position
Price now: [price] [currency]

| Alert | Price | From current price |
|---|---|---|
| Entry | 700.00 | -2.5% |
| Stop | 642.44 | -10.5% |
| Target | 757.56 | +5.5% |

Risk per share: 57.56. Reward per share: 57.56. Reward to risk: 1.0 to 1.

Each alert fires once, when the price crosses its level.

Create these 3 alerts?
```

- Say "per share" for stocks and "per unit" for anything else.
- For typed prices, leave out the position line and the risk and reward line.
- Do not comment on whether the trade is good. The numbers speak for themselves.

Then stop and wait. Creating alerts changes the user's TradingView account, so it needs a clear yes every time.

## Step 4: Create the alerts

For each alert, run `alert_create` with:

- `condition`: `crossing`
- `price`: the level
- `message`: short and clear, like `TMO long: stop 642.44`

Create them one at a time, in the order entry, stop, target, and check `success` each time. Keep the `alert_id` of each one.

**If one fails:** stop. Do not retry in a loop. Report which alerts were created and which were not. The usual reason is the plan limit: TradingView's free plan allows 3 price alerts.

## Step 5: Read the alert list back and report

Run `alert_list` and find the alerts you just created by their ids. The list can contain long settings data for other alerts. Ignore it.

```
Alerts created on [SYMBOL]

| Alert | Price | Fires | Expires |
|---|---|---|---|
| Entry | 700.00 | Once, on crossing | 2026-12-11 |
| Stop | 642.44 | Once, on crossing | 2026-12-11 |
| Target | 757.56 | Once, on crossing | 2026-12-11 |

You now have [N] active alerts in TradingView.
Not created: [alert and reason, or leave this line out]
```

Only what the read-back shows counts as created. Take the expiry date from the list. If an alert has no expiry, write "No expiry".

## Boundaries

- Never create an alert without a clear yes.
- Never delete or change an alert that already exists, and never use the delete-all option. If the user wants an alert removed, tell them to do it in TradingView's alert panel.
- Never move, change or remove a drawing.
- Never create more than 5 alerts in one run.
- Never say buy or sell, and never judge the trade.
