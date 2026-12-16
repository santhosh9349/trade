---
name: "tradingview-chart-setup"
description: "Sets up a TradingView chart for a trading style in one step (symbol, timeframe, candles, indicators) and reports every indicator value. Use for any request to set up, prepare or configure a chart."
---

# TradingView Chart Setup

Turn a request like "Set up my chart: NVDA, swing trading" into a ready chart in the user's TradingView app, then report what is on it with live values.

## What you need

- TradingView open with the TradingView MCP connected.
- These tools: `tv_health_check`, `chart_get_state`, `data_get_study_values`, `quote_get`, `symbol_search`, `chart_set_symbol`, `chart_set_timeframe`, `chart_set_type`, `chart_manage_indicator`, `indicator_add`, `indicator_search`, `ui_keyboard`.

Tool names can carry a prefix that depends on the setup. Match on the last part of the name.

Start with `tv_health_check`. If it fails, tell the user to open TradingView with the MCP connected, and stop.

## Step 1: Get the inputs

| Input | Meaning | If missing |
|---|---|---|
| Symbol | What to chart | Keep the symbol that is open |
| Style | Day trading, swing trading or long-term investing, or the user's own list of indicators | Ask |

## Step 2: Pick the setup

| Style | Timeframe | Indicators, in this order |
|---|---|---|
| Day trading | `5` | 9 EMA, 20 EMA, VWAP, Volume |
| Swing trading | `D` | 50 SMA, 200 SMA, Volume, RSI 14 |
| Long-term investing | `W` | 40 SMA, Volume |

The order matters. TradingView's free plan allows only two indicators per chart, so the most important ones go first.

If the user lists their own setup instead ("daily, 20 EMA, MACD"), use their timeframe and indicators in the order they gave. Add at most 5 indicators in one setup. If they ask for more, say that 5 is the cap because a crowded chart is hard to read, and ask which 5.

## Step 3: Read the chart as it is now

Run `chart_get_state` and `data_get_study_values`. Note every indicator that is already there, with its settings.

Existing indicators stay. Do not remove anything on your own.

If the user asks for a clean chart or a fresh start, list what is on the chart and wait for a clear yes before removing. Remove with `chart_manage_indicator`, action `remove`, and the `entity_id` from `chart_get_state`. Removing someone's indicators cannot be undone by this skill, which is why it always asks first.

## Step 4: Set the symbol, timeframe and chart type

1. If the user gave a symbol, find it with `symbol_search` and take the `full_name` of the main listing (for example `NASDAQ:NVDA`). Then `chart_set_symbol`. If there is no clear match, say so and stop.
2. `chart_set_timeframe` with the code from Step 2.
3. `chart_set_type` with `Candles`.

## Step 5: Add the missing indicators

Skip any indicator that is already on the chart with the same setting (compare names without regard to upper and lower case). Add the rest one at a time, in order, with `chart_manage_indicator`, action `add`:

| Indicator | `indicator` | `inputs` |
|---|---|---|
| Simple moving average (SMA) | `Moving Average` | `{"length": 50}` with the length you need |
| Exponential moving average (EMA) | `Exponential moving average` | `{"length": 9}` with the length you need |
| VWAP | `VWAP` | none |
| Volume | `Volume` | none |
| RSI | `Relative Strength Index` | none for the standard 14 |
| MACD | `MACD` | none |

Check `success` in every result. Indicator names differ between TradingView versions, so a name that works on one setup can fail on another.

**If an add fails:** try `indicator_add` with the common name as `query` and `section` set to `Technicals`. For an indicator that is not in the table, use `indicator_search` first to find its exact title.

**If that fails too:** stop adding. Press `Escape` once with `ui_keyboard`, because a TradingView popup may be open. Report which indicators are missing. The usual reason is the plan limit: the free plan allows two indicators per chart.

## Step 6: Read the chart back

Run `chart_get_state`, `data_get_study_values` and `quote_get` (no symbol, so it reads the open chart).

Only what the read-back shows counts as done. Some indicators return a very long `text` value in their inputs. Ignore it and use the `values`.

## Step 7: Report everything

The answer has to stand on its own. Someone reading it should know exactly what is on the chart without opening TradingView.

```
Chart ready: [SYMBOL], [timeframe in words], candles
Price now: [price]

| Indicator | Setting | Value now | What it shows |
|---|---|---|---|
| 50-day average | 50, close | 218.00 | Medium-term trend |
| 200-day average | 200, close | 204.54 | Long-term trend |
| Volume | | 428.99M | How much was traded |
| RSI | 14 | 23.95 | Speed of recent moves |

Already on the chart and kept: [list, or "nothing"]
Not added: [indicator and reason, or "nothing"]
```

Keep "What it shows" to 6 words or fewer. Report the values as they are. Do not turn them into a signal or an opinion.

If other indicators were kept, add one line: "Say 'remove them' if you want a clean chart."

## Boundaries

- Never remove an indicator without a clear yes.
- Never touch drawings, watchlists or alerts.
- Never add more than 5 indicators in one setup.
- Never say buy or sell.
