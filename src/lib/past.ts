// Readings for dates before the first real one, rebuilt after the fact. Node only.
//
// A past reading uses two things as they stood on that date:
//   outside forecasts  market and platform values from data/forecast-history.json, panels from the
//                      day they were published
//   our steps          today's baseline with every item in data/backfill.json published after that
//                      date taken out again
// The backfill items were chosen and graded with hindsight. They never touch the current reading.
import { createHash } from 'node:crypto';
import { run, shift, type Row } from '../engine/model';
import { STRENGTH } from '../engine/update';
import type { Entry, OutsideForecast, Reading } from '../engine/types';
import { combine, loadFamilies, pooledRange, read, rowVotes, type Meta } from './model';

export type ForecastHistory = Record<string, [string, number][]>;

export function forecastsAt(forecasts: OutsideForecast[], history: ForecastHistory, date: string): OutsideForecast[] {
  const out: OutsideForecast[] = [];
  for (const f of forecasts) {
    if (!f.pool?.length) continue;
    if (f.source === 'panel') { if (f.read <= date) out.push(f); continue; }
    const at = history[f.id]?.findLast(([d]) => d <= date);
    if (at) out.push({ ...f, value: at[1], read: at[0] });
  }
  return out;
}

export function readingAt(date: string): Reading {
  const meta = read<Meta>('data/meta.json');
  const families = loadFamilies();
  const backfill = read<Entry[]>('data/backfill.json');
  const history = read<ForecastHistory>('data/forecast-history.json');
  const forecasts = forecastsAt(read<OutsideForecast[]>('data/forecasts.json'), history, date);
  const later = backfill.filter((e) => e.published > date);
  const rows: Row[] = [];
  for (const f of families) for (const s of f.steps) {
    const key = `${f.id}.${s.id}`;
    if (s.sameAs) { rows.push({ key, family: f.id, range: { best: 0.5, low: 0.4, high: 0.6 }, sameAs: s.sameAs }); continue; }
    const undo = later.filter((e) => e.step === key).reduce((a, e) => a + (e.direction === 'down' ? -1 : 1) * STRENGTH[e.strength ?? 'weak'], 0);
    const ours = shift(s.baseline!, -undo);
    rows.push({ key, family: f.id, range: pooledRange(ours, rowVotes(forecasts, key)).range, driver: s.driver });
  }
  const res = run(rows), t = res.total;
  const c = combine(t.mean, forecasts, date, meta.windowYears);
  const r6 = (v: number) => Number(v.toPrecision(6));
  return {
    date,
    mean: t.mean, p5: r6(t.p5), p25: r6(t.p25), p50: r6(t.p50), p75: r6(t.p75), p95: r6(t.p95),
    point: r6(res.point.total),
    families: Object.fromEntries(Object.entries(res.families).map(([id, s]) => [id, { mean: r6(s.mean), p5: r6(s.p5), p95: r6(s.p95) }])),
    inputs: createHash('sha256').update(JSON.stringify([families, later.map((e) => e.id), forecasts.map((f) => [f.id, f.value, f.read]), meta.windowYears])).digest('hex').slice(0, 12),
    combined: { value: r6(c.value), low: r6(c.low), high: r6(c.high), votes: c.votes.map((v) => ({ who: v.who, value: r6(v.value), ...(v.ours ? { ours: true } : {}) })) },
    reconstructed: true,
  };
}
