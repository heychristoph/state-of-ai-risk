// The headline for dates before the first real reading, rebuilt after the fact from the outside
// forecasts as they stood on that date: market and platform values from
// data/forecast-history.json, panels from the day they were published. Node only.
import type { OutsideForecast, Reading } from '../engine/types';
import { combine, read, type Meta } from './model';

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

export const r6 = (v: number) => Number(v.toPrecision(6));
export const stored = (c: { value: number; low: number; high: number; votes: { who: string; value: number; weight?: number }[] }): Reading['combined'] =>
  ({ value: r6(c.value), low: r6(c.low), high: r6(c.high), votes: c.votes.map((v) => ({ who: v.who, value: r6(v.value), ...((v.weight ?? 1) < 0.9995 ? { w: Number(v.weight!.toFixed(4)) } : {}) })) });

export function readingAt(date: string): Reading {
  const meta = read<Meta>('data/meta.json');
  const forecasts = forecastsAt(read<OutsideForecast[]>('data/forecasts.json'), read<ForecastHistory>('data/forecast-history.json'), date);
  return { date, combined: stored(combine(forecasts, date, meta.windowYears, meta.halfLifeYears)), reconstructed: true };
}
