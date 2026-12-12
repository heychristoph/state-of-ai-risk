// Reads data/ and computes everything the pages and scripts show. Node only (the browser gets a
// JSON copy of the rows, see src/pages/model.astro).
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { run, type Result, type Row } from '../engine/model';
import { decimalYear, pool, readCurves, sourceVote, type Curve, type Pooled, type Vote } from '../engine/pool';
import type { Comparison } from './compare';
import type { Family, OutsideForecast, Reading, Step } from '../engine/types';

// Scripts and the site build both run from the repository root.
export const root = process.cwd();
export const read = <T>(p: string): T => JSON.parse(readFileSync(join(root, p), 'utf8'));

export interface Meta { windowYears: number; /** Years after which a forecast's vote counts half. */ halfLifeYears: number; draft: boolean; draftNote: string; firstReading: string }

export interface RowView extends Step {
  key: string;
  family: string;
  /** The step this one takes its number from: itself, or its `sameAs` target. */
  source: string;
  /** The default in use: its own, or its `sameAs` target's. */
  default: number;
  updated: string;
}
export interface FamilyView extends Omit<Family, 'steps'> { steps: RowView[] }

export interface Model {
  meta: Meta;
  families: FamilyView[];
  rows: RowView[];
  engineRows: Row[];
  /** The step model at its defaults. A tool for the reader, not part of the headline. */
  result: Result;
  /** The published headline: every outside source, one vote each. */
  combined: Pooled;
  forecasts: OutsideForecast[];
  history: Reading[];
  comparisons: Comparison[];
}

export function loadFamilies(dir = 'data/families'): Family[] {
  return readdirSync(join(root, dir))
    .filter((f) => f.endsWith('.json'))
    .map((f) => read<Family>(`${dir}/${f}`))
    .sort((a, b) => a.order - b.order);
}

/** A step model read from one folder of paths: the AI one in data/families, the nuclear one in data/nuclear/families. */
export function stepModel(dir = 'data/families') {
  const families = loadFamilies(dir);
  const steps = new Map<string, Step>();
  for (const f of families) for (const s of f.steps) steps.set(`${f.id}.${s.id}`, s);
  const view = (f: Family, s: Step): RowView => {
    const key = `${f.id}.${s.id}`, source = s.sameAs ?? key, src = steps.get(source);
    if (!src || src.value === null || !src.updated) throw new Error(`${key}: no default (sameAs ${s.sameAs ?? 'unset'})`);
    return { ...s, key, family: f.id, source, default: src.value, updated: src.updated };
  };
  const views: FamilyView[] = families.map((f) => ({ ...f, steps: f.steps.map((s) => view(f, s)) }));
  const rows = views.flatMap((f) => f.steps);
  const engineRows: Row[] = rows.map((r) => ({ key: r.key, family: r.family, value: r.default, sameAs: r.sameAs }));
  return { families: views, rows, engineRows, result: run(engineRows) };
}

/**
 * The votes on the headline. Sources that forecast to fixed years are read over the window
 * from `date`. AI forecasters are asked the window question directly (no `by`), so their answer is
 * the vote as it stands.
 */
export function headlineVotes(forecasts: OutsideForecast[], date: string, windowYears: number, halfLife: number): Vote[] {
  const pooled = forecasts.filter((f) => f.pool?.includes('headline') && f.value !== null && f.read <= date);
  const mine = pooled.filter((f) => f.by);
  const curves: Curve[] = [...new Set(mine.map((f) => f.who))].map((who) => {
    const own = mine.filter((f) => f.who === who);
    return { who, made: decimalYear(own.map((f) => f.read).sort()[0]), points: own.map((f) => ({ t: f.by! + 1, p: f.value! })), from: own.map((f) => f.id) };
  });
  const now = decimalYear(date);
  const direct = pooled.filter((f) => !f.by && f.source === 'bot');
  const asked = [...new Set(direct.map((f) => f.who))].map((who) => sourceVote(who, direct.filter((f) => f.who === who).map((f) => ({ id: f.id, value: f.value! }))));
  // Each vote's weight halves with every half-life since the source's forecast was made.
  const made = (who: string) => decimalYear(pooled.filter((f) => f.who === who).map((f) => f.read).sort()[0]);
  return [...readCurves(curves, now, now + windowYears), ...asked].map((v) => ({ ...v, weight: 0.5 ** (Math.max(0, now - made(v.who)) / halfLife) }));
}

/** The headline: the outside sources only. The step model is a tool for the reader, not a vote. */
export function combine(forecasts: OutsideForecast[], date: string, windowYears: number, halfLife: number): Pooled {
  return pool(headlineVotes(forecasts, date, windowYears, halfLife));
}

let cached: Model | undefined;

export function load(): Model {
  if (cached) return cached;
  const meta = read<Meta>('data/meta.json');
  const forecasts = read<OutsideForecast[]>('data/forecasts.json');
  const { families: views, rows, engineRows, result } = stepModel();
  const history = read<Reading[]>('data/history.json');
  cached = {
    meta,
    families: views,
    rows,
    engineRows,
    result,
    combined: combine(forecasts, process.env.REPORT_DATE ?? history.at(-1)?.date ?? today(), meta.windowYears, meta.halfLifeYears),
    forecasts,
    history,
    comparisons: read<Comparison[]>('data/comparisons.json'),
  };
  return cached;
}

export const today = () => process.env.REPORT_DATE ?? new Date().toISOString().slice(0, 10);

/** What stands behind a vote: the forecasts it was read from. */
export function voteDetail(m: Model, v: Vote) {
  const fs = v.from.map((id) => m.forecasts.find((f) => f.id === id)!).filter(Boolean);
  const f = fs[0];
  return f ? { url: f.url, event: f.event ?? f.title, read: fs.map((x) => x.read).sort().at(-1)!, n: f.n, years: fs.map((x) => x.by).filter(Boolean).sort() as number[] } : null;
}

/**
 * How a source's own figures become its vote over the window, for saying so in words. Mirrors
 * readCurves in engine/pool.ts: several end years are joined by straight lines in cumulative
 * hazard and read at the window's end, less whatever hazard fell between the forecast date and
 * today; a single end year is scaled by the share of hazard the other sources put in the window.
 */
export function conversion(m: Model, v: Vote) {
  const fs = v.from.map((id) => m.forecasts.find((f) => f.id === id)!).filter((f) => f && f.by && f.value !== null).sort((a, b) => a.by! - b.by!);
  if (!fs.length) return null;
  const date = m.history.at(-1)!.date, now = decimalYear(date), end = now + m.meta.windowYears;
  const made = decimalYear(fs.map((f) => f.read).sort()[0]);
  const H = (p: number) => -Math.log(1 - p);
  if (fs.length === 1) return { kind: 'share' as const, at: fs[0], share: H(v.value) / H(fs[0].value!), end };
  const i = fs.findIndex((f) => end <= f.by! + 1);
  // Before the first end year: from the forecast date to it. Past the last: the last two, extended.
  const pair = i === 0 ? [null, fs[0]] as const : i < 0 ? [fs.at(-2)!, fs.at(-1)!] as const : [fs[i - 1], fs[i]] as const;
  return { kind: 'line' as const, from: pair[0], to: pair[1], extended: i < 0, stale: now - made > 0.25, end };
}
