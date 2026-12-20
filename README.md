# Market events calendar

A static site that shows, for each day, what could move the market (Fed, macro data, earnings, company events, options expiry, geopolitics) and how the S&P 500, Nasdaq or the stock itself moved 3 sessions before, on the day, and up to 3 sessions after. A second page groups the stocks by theme (28 themes, ~290 tickers) with stable details only: company, estimated cap tier, leadership order, a one-line note and related ETFs. It shows no prices, because they change too fast for a static page.

Live site: https://santhosh9349.github.io/trade/

## How it works

- `public/data/events.json` - the events. Edit this to add more.
- `public/data/themes.json` - themes and tickers. Shape: `themes[]` (id, name, maturity, related `etfs`, ordered `tickers`, leaders first) and `tickers{}` (name, `cap` Large/Mid/Small/Micro, `source` sheet/holding/idea, optional `note`, `spec`, `etf`, `ex`, `recent`). Cap tier, order and notes are editorial estimates, reviewed on the `updated` date. Check listings before adding names: some companies get acquired or change tickers.
- `public/data/stocks.json` - the 75-stock scoring snapshot transcribed from the workbook; the Stocks page can search and filter it.
- `public/data/Stock_Sheet_Rich.xlsx` - the original scoring workbook, also downloadable from the Stocks page. The ratings are a dated source-author snapshot, not live analysis or trade advice.
- `public/data/prices.json` - daily closes for the indices and the tickers in `events.json` only, used for event reactions. Updated by a weekday GitHub Action.
- `src/reactions.js` - turns closes into reactions. The browser calculates them, so a new event gets numbers automatically.
- `scripts/update-prices.mjs` - fetches closes from Yahoo Finance's unofficial chart endpoint. It is not an official API and can be rate-limited; if it fails, the site keeps working from the last saved prices.

## Run locally

```
npm install
npm run dev      # http://localhost:5173/trade/
npm test         # checks the reaction maths against fixed numbers
npm run build
```

`npm run dev` also prints a Network address, so a phone on the same Wi-Fi can open it.

## Deploy

Pushes to `main` run `.github/workflows/deploy.yml` (test, build, publish to GitHub Pages). One-off setup: repo Settings, Pages, Source = **GitHub Actions**.

`.github/workflows/update-prices.yml` runs on weekdays at 22:15 UTC, commits new closes and triggers a deploy. It can also be run by hand from the Actions tab.

## Keeping the calendar current

Macro dates come from the BLS (bls.gov/schedule), BEA (bea.gov/news/schedule) and Federal Reserve (federalreserve.gov/monetarypolicy/fomccalendars.htm) calendars. Company dates should come from the company's own announcement; mark a date `upcoming` until it is confirmed there. After an event happens, change its `status` and edit the `detail` to past tense. Reactions fill in by themselves once `prices.json` covers the date, and a ticker used in an event is added to the daily price update automatically.

## Adding an event

Add an object to `events.json`:

```json
{
  "id": "2027-02-10-be-earnings",
  "date": "2027-02-10",
  "type": "earnings",
  "title": "Bloom Energy Q4 results",
  "detail": "What happened.",
  "tickers": ["BE"],
  "timing": "post",
  "status": "confirmed",
  "source": "Company release",
  "url": "https://..."
}
```

`type`: fed, macro, earnings, company, geo, options, unexplained. `timing`: pre (before the open), during, post (after the close; the reaction is measured on the next session). `status`: confirmed, reported, upcoming. Leave `tickers` empty for market-wide events.

Research notes only, not financial advice.
