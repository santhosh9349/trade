// Fetches daily closes and merges them into public/data/prices.json.
// Symbols = market indices below + tickers named in events.json (needed for event reactions).
// Theme watchlists and the scored stock list show no prices, so they are not fetched.
// Source: Yahoo Finance's unofficial chart endpoint (no key needed, no guarantees; see README).
import fs from "node:fs";

const PRICES = new URL("../public/data/prices.json", import.meta.url);
const EVENTS = new URL("../public/data/events.json", import.meta.url);

// key used in prices.json -> Yahoo symbol
const INDICES = { SPX: "^GSPC", IXIC: "^IXIC", NDX: "^NDX", VIX: "^VIX" };

const events = JSON.parse(fs.readFileSync(EVENTS, "utf8"));
const symbols = { ...INDICES };
for (const ev of events) {
  for (const t of ev.tickers || []) symbols[t] = t === "BRK.B" ? "BRK-B" : t;
}

const store = JSON.parse(fs.readFileSync(PRICES, "utf8"));
store.series ||= {};

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function fetchSeries(yahoo) {
  const hosts = ["query1.finance.yahoo.com", "query2.finance.yahoo.com"];
  let lastErr;
  for (let attempt = 1; attempt <= 3; attempt++) {
    const url = `https://${hosts[(attempt - 1) % hosts.length]}/v8/finance/chart/${encodeURIComponent(yahoo)}?range=1y&interval=1d&includePrePost=false`;
    try {
      const res = await fetch(url, { headers: { "User-Agent": "Mozilla/5.0 (compatible; trade-calendar-bot)", Accept: "application/json" } });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = await res.json();
      const r = json?.chart?.result?.[0];
      if (!r?.timestamp) throw new Error(json?.chart?.error?.description || "no timestamps in response");
      const closes = r.indicators?.quote?.[0]?.close || [];
      const off = r.meta?.gmtoffset ?? 0;
      const reg = r.meta?.currentTradingPeriod?.regular;
      const marketOpenNow = reg && Date.now() / 1000 < reg.end && Date.now() / 1000 >= reg.start;
      const out = {};
      r.timestamp.forEach((ts, i) => {
        const c = closes[i];
        if (c == null || !Number.isFinite(c)) return;
        if (marketOpenNow && ts >= reg.start) return; // skip today's unfinished bar
        out[new Date((ts + off) * 1000).toISOString().slice(0, 10)] = Math.round(c * 100) / 100;
      });
      if (!Object.keys(out).length) throw new Error("no usable closes");
      return out;
    } catch (e) {
      lastErr = e;
      await sleep(2000 * attempt);
    }
  }
  throw lastErr;
}

let ok = 0;
const failed = [];
for (const [key, yahoo] of Object.entries(symbols)) {
  try {
    const fresh = await fetchSeries(yahoo);
    const old = store.series[key] || {};
    // Warn if overlapping dates disagree a lot (would hint at splits or a bad feed).
    for (const [d, c] of Object.entries(fresh)) {
      if (old[d] && Math.abs(c / old[d] - 1) > 0.02) console.warn(`::warning::${key} ${d}: stored ${old[d]} vs fetched ${c}`);
    }
    store.series[key] = { ...old, ...fresh };
    ok++;
    console.log(`ok   ${key} (${yahoo}): ${Object.keys(fresh).length} bars, last ${Object.keys(fresh).sort().pop()}`);
  } catch (e) {
    failed.push(key);
    console.warn(`::warning::${key} (${yahoo}) failed: ${e.message}`);
  }
  await sleep(300);
}

if (!ok) {
  console.error("No symbol could be fetched. Leaving prices.json unchanged.");
  process.exit(1);
}

// Drop series that nothing uses any more (keeps prices.json small).
for (const k of Object.keys(store.series)) if (!(k in symbols)) delete store.series[k];

const lastDay = Object.keys(store.series.SPX || {}).sort().pop();
store.updated = `${lastDay} close (Yahoo Finance, fetched ${new Date().toISOString().slice(0, 16)}Z)`;
const keys = Object.keys(store.series);
const body = keys
  .map((k) => {
    const sorted = Object.fromEntries(Object.entries(store.series[k]).sort(([a], [b]) => (a < b ? -1 : 1)));
    return `    ${JSON.stringify(k)}: ${JSON.stringify(sorted)}`;
  })
  .join(",\n");
fs.writeFileSync(PRICES, `{\n  "updated": ${JSON.stringify(store.updated)},\n  "series": {\n${body}\n  }\n}\n`);
console.log(`\nWrote ${keys.length} series. ${failed.length ? "Failed: " + failed.join(", ") : "All symbols fetched."}`);
