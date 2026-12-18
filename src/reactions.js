// Pure functions: turn daily closes into event reactions. No DOM, so it can be tested in node.

export function toSeries(map) {
  // map: { "YYYY-MM-DD": close } -> { dates: [...sorted], closes: [...] }
  const dates = Object.keys(map || {}).sort();
  return { dates, closes: dates.map((d) => map[d]) };
}

const pct = (a, b) => (a == null || b == null || a === 0 ? null : Math.round(((b / a - 1) * 100) * 100) / 100);

// First trading session on or after the event date. Returns -1 if the event is after the last bar.
export function sessionIndex(series, date) {
  return series.dates.findIndex((d) => d >= date);
}

/**
 * Reaction around an event.
 *  pre3  : close 4 sessions before the base session -> close 1 session before it (the lead-up)
 *  day   : previous close -> base-session close
 *  d1..d3: base-session close -> close 1, 2, 3 sessions later (cumulative)
 * timing "post" (reported after the close) moves the base session one day forward.
 * Returns null when the date is outside the price history.
 */
export function reaction(series, date, timing = "during") {
  let i = sessionIndex(series, date);
  if (i < 0) return null;
  const c = series.closes;
  if (series.dates[i] > date && i === 0) return null; // event is before the first bar
  if (timing === "post") i += 1;
  if (i >= c.length || i < 1) return null;
  const at = (k) => (k >= 0 && k < c.length ? c[k] : null);
  return {
    session: series.dates[i],
    pre3: pct(at(i - 4), at(i - 1)),
    day: pct(at(i - 1), at(i)),
    d1: pct(at(i), at(i + 1)),
    d2: pct(at(i), at(i + 2)),
    d3: pct(at(i), at(i + 3)),
  };
}
