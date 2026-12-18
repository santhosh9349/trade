// Checks reactions.js against numbers worked out earlier by hand from the same closes.
import fs from "node:fs";
import { toSeries, reaction } from "../src/reactions.js";

const prices = JSON.parse(fs.readFileSync(new URL("./fixture-prices.json", import.meta.url)));
const spx = toSeries(prices.series.SPX);
const ixic = toSeries(prices.series.IXIC);

let failed = 0;
function check(name, got, want, tol = 0.06) {
  const ok = got != null && Math.abs(got - want) <= tol;
  if (!ok) failed++;
  console.log(`${ok ? "ok  " : "FAIL"} ${name}: got ${got}, want ${want}`);
}

// 28 Oct Fed hold, S&P: lead-up +0.77, day +0.28, +1d -0.3, +2d -2.12
let r = reaction(spx, "2026-10-28", "during");
check("SPX 28 Oct pre3", r.pre3, 0.77);
check("SPX 28 Oct day", r.day, 0.28);
check("SPX 28 Oct d1", r.d1, -0.3);
check("SPX 28 Oct d2", r.d2, -2.12);

// Same event, Nasdaq: +1.8, +0.27, -1.38, -4.19
r = reaction(ixic, "2026-10-28", "during");
check("IXIC 28 Oct pre3", r.pre3, 1.8);
check("IXIC 28 Oct day", r.day, 0.27);
check("IXIC 28 Oct d1", r.d1, -1.38);
check("IXIC 28 Oct d2", r.d2, -4.19);

// 15 Dec PPI, S&P: day -1.3, +1d +1.2, +2d +4.4
r = reaction(spx, "2026-12-15", "during");
check("SPX 15 Dec day", r.day, -1.3, 0.1);
check("SPX 15 Dec d1", r.d1, 1.2, 0.1);
check("SPX 15 Dec d2", r.d2, 4.4, 0.1);

// Unexplained drops quoted in events.json
check("SPX 5 Nov day", reaction(spx, "2026-11-05").day, -4.4, 0.1);
check("IXIC 5 Nov day", reaction(ixic, "2026-11-05").day, -5.5, 0.1);
check("SPX 20 Nov day", reaction(spx, "2026-11-20").day, -3.7, 0.1);
check("IXIC 20 Nov day", reaction(ixic, "2026-11-20").day, -5.2, 0.1);

// Edge cases
if (reaction(spx, "2026-06-02") !== null) { failed++; console.log("FAIL event before first bar should be null"); } else console.log("ok   event before first bar -> null");
if (reaction(spx, "2027-01-13") !== null) { failed++; console.log("FAIL future event should be null"); } else console.log("ok   future event -> null");
r = reaction(spx, "2026-12-17"); // last bar: lead-up and day exist, nothing after
if (!(r && r.day != null && r.d1 == null)) { failed++; console.log("FAIL last-bar event", r); } else console.log("ok   last-bar event has no after-days");
// weekend date maps to next session
r = reaction(spx, "2026-12-12");
if (!(r && r.session === "2026-12-14")) { failed++; console.log("FAIL weekend mapping", r); } else console.log("ok   weekend date -> next session");

console.log(failed ? `\n${failed} FAILED` : "\nall checks passed");
process.exit(failed ? 1 : 0);
