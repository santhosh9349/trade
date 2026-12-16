---
name: "tradingview-watchlist-builder"
description: "Builds a new TradingView watchlist from a short request (market, style, theme, size) using the TradingView MCP. Use for any request to build or create a watchlist or a list of symbols to watch."
---

# TradingView Watchlist Builder

Turn a short request like "US stocks, swing trading, AI theme, 15 symbols" into a real watchlist inside the user's TradingView app.

The result is a new, clearly named watchlist. The user's existing watchlists are never changed.

## What you need

- The TradingView desktop app, open, with the TradingView MCP connected.
- These tools: `tv_health_check`, `symbol_search`, `ui_open_panel`, `ui_evaluate`, `ui_type_text`, `ui_keyboard`, `watchlist_get`, `watchlist_add_bulk`, `watchlist_remove`.

Tool names can carry a prefix that depends on the setup (for example `mcp__tradingview__watchlist_get`). Match on the last part of the name.

Start with `tv_health_check`. If it fails, tell the user to open TradingView with the MCP connected, and stop. Nothing else in this skill works without it.

## Step 1: Get the four inputs

| Input | Meaning | If missing |
|---|---|---|
| Market | For example US stocks, Indian stocks, crypto, forex | Ask |
| Style | Day trading, swing trading or long-term investing | Ask |
| Theme | Anything: AI, dividends, large caps, a sector | Use "the most liquid names in that market" |
| Size | How many symbols | 15 |

Size is at least 5 and at most 20. If the user asks for more than 20, say that 20 is the cap and why: the other skills in this pack read every chart on the list, so long lists get slow and expensive.

Ask for everything that is missing in one message. Do not ask for anything the user already gave.

**If the user already has the symbols** (for example a result from the Stock Picker skill, or their own list), skip Step 2. Keep their order, check each symbol with Step 3, and continue from Step 4. Symbols that came straight from TradingView's screener in this conversation, with their full name like `NASDAQ:AAPL`, count as checked. The 20 symbol cap still applies.

## Step 2: Pick and rank the candidates

Make a ranked list, best fit first, about twice as long as the size. Use your own knowledge. If you have a web search tool and the theme depends on recent events, search to check that the names are current.

Selection rules:

- **Day trading:** only the most actively traded names in that market.
- **Swing trading:** liquid names that tend to trend and move.
- **Long-term investing:** large, established companies and broad funds.
- Use the main listing in the user's market. Skip depositary receipts, leveraged funds, inverse funds and penny stocks unless the user asks for them.
- For crypto, use one pair per coin against USD or USDT, all from one large exchange.

Write one short reason for each candidate (8 words or fewer).

Fix the ranking before you check anything on TradingView, so the final list depends on fit, not on search order.

## Step 3: Check each symbol on TradingView

Go down the ranking and run `symbol_search` for each candidate (the ticker as `query`, plus the `type` filter such as `stock` or `crypto`). Stop as soon as you have enough checked symbols to fill the size.

In the results, find the entry that is the same company or asset on the right exchange and keep its `full_name` (for example `NASDAQ:NVDA`). The same ticker often appears on other exchanges, as a depositary receipt, or inside the name of a leveraged fund. Those are not matches.

If there is no clear match, drop the candidate and move to the next one.

Why this matters: `watchlist_add_bulk` reports success even for a symbol that does not exist, and leaves a dead row in the watchlist. Checking first is the only way to keep the list clean.

## Step 4: Show the list and wait for a yes

Pick a short, clear watchlist name (30 characters or fewer), for example "AI Swing Stocks". If the user gave a name, use theirs.

Show this, then stop and wait:

```
New watchlist: [name]

| Symbol | Name | Why |
|---|---|---|
| NASDAQ:NVDA | NVIDIA | Leading AI chip maker |

Add these to a new watchlist in TradingView?
```

If the user wants changes, check any new symbol with Step 3 before it goes on the list. Skip the wait only if the user already said to add without asking.

## Step 5: Create the new watchlist

There is no direct tool for this, so it is done through TradingView's own menu. Follow the steps in order.

1. `ui_open_panel` with panel `watchlist` and action `open`.

2. Open the watchlist menu. Run this with `ui_evaluate`:

```js
(() => { const item = () => [...document.querySelectorAll('#overlap-manager-root [data-role="menuitem"]')].find(e => (e.innerText || '').trim().toLowerCase().startsWith('create new list')); if (item()) return 'menu-open'; const b = document.querySelector('[data-name="watchlists-button"]'); if (!b) return 'no-button'; const r = b.getBoundingClientRect(); const o = {bubbles: true, cancelable: true, view: window, clientX: r.x + r.width / 2, clientY: r.y + r.height / 2, button: 0}; ['pointerover', 'mouseover', 'pointermove', 'mousemove', 'pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click'].forEach(t => b.dispatchEvent(new (t.startsWith('pointer') ? PointerEvent : MouseEvent)(t, o))); return 'menu-open'; })()
```

3. Click "Create new list…". Run this with `ui_evaluate`:

```js
(() => { const it = [...document.querySelectorAll('#overlap-manager-root [data-role="menuitem"]')].find(e => (e.innerText || '').trim().toLowerCase().startsWith('create new list')); if (!it) return 'no-item'; const r = it.getBoundingClientRect(); const o = {bubbles: true, cancelable: true, view: window, clientX: r.x + r.width / 2, clientY: r.y + r.height / 2, button: 0}; ['pointerover', 'mouseover', 'pointerenter', 'mouseenter', 'pointermove', 'mousemove', 'pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click'].forEach(t => it.dispatchEvent(new (t.startsWith('pointer') ? PointerEvent : MouseEvent)(t, o))); return 'clicked'; })()
```

4. Check that the name box is ready. Run this with `ui_evaluate`:

```js
(() => { const a = document.activeElement; return a && a.tagName === 'INPUT' && a.type === 'text' ? 'name-box-ready' : 'not-ready'; })()
```

5. If it says `name-box-ready`: `ui_type_text` with the watchlist name, then `ui_keyboard` with key `Enter`.

6. Confirm the new list is the one that is open. Run this with `ui_evaluate`, then run `watchlist_get`:

```js
(() => { const b = document.querySelector('[data-name="watchlists-button"]'); return b ? b.innerText.trim() : 'no-button'; })()
```

Continue only if the snippet returns the new name and `watchlist_get` shows `count` 0. An empty list does not return its name through `watchlist_get`, which is why the name is read from the screen.

The menu item is found by its text on purpose. "Clear list" sits right next to "Create new list…" in that menu, so never click by position or coordinates.

**If any step fails:** press `Escape` with `ui_keyboard` and try steps 2 to 6 one more time. If it fails again, stop and tell the user plainly. The usual reasons are that TradingView's free plan allows only one watchlist, or that TradingView is not set to English. Offer two choices:

- They create an empty watchlist by hand and reply "ready". Then run `watchlist_get` and continue only if `count` is 0.
- They ask you to add the symbols to the watchlist that is open now. Tell them its name and how many symbols it already has, and continue only after a clear yes.

Never add symbols to a list unless it is the new empty one, or the user clearly chose their open list. This is what protects their existing watchlists.

## Step 6: Add the symbols and read the list back

1. `watchlist_add_bulk` with the checked `full_name` values.
2. `watchlist_get` and compare with what you sent.
3. A row with no price (`last` is null) is a dead symbol. Remove it with `watchlist_remove` and note it for the report.
4. Note any symbol that is missing.

Do not trust the `added` count from `watchlist_add_bulk`. Only the read-back shows what is really on the list.

## Step 7: Report

Keep it short:

```
Watchlist ready: [name]
[N] symbols added.

| Symbol | Name | Last | Change |
|---|---|---|---|

Dropped: [symbol and reason, or "none"]

This is a list to study, not a list to buy.
```

## Boundaries

- Never remove, rename or clear anything on the user's existing watchlists.
- Never add a symbol that was not checked in Step 3 or did not come straight from TradingView's screener.
- Never add more than 20 symbols.
- Never say buy or sell. The watchlist is a starting point for the user's own analysis.
