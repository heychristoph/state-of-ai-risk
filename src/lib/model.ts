// Reads data/ and computes everything the pages and scripts show. Node only (the browser gets a
// JSON copy of the rows, see src/pages/model.astro).
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { moveTo, run, sensitivity, type Range, type Result, type Row, type Sensitivity } from '../engine/model';
import { decimalYear, pool, readCurves, sourceVote, windowChance, type Curve, type Pooled, type Vote } from '../engine/pool';
import { current, ifNo, type Applied } from '../engine/update';
import type { Comparison } from './compare';
import type { Driver, Entry, Family, OutsideForecast, Question, Reading, Step } from '../engine/types';

// Scripts and the site build both run from the repository root.
export const root = process.cwd();
export const read = <T>(p: string): T => JSON.parse(readFileSync(join(root, p), 'utf8'));

export interface Meta { windowYears: number; draft: boolean; draftNote: string; firstReading: string }

export interface RowView extends Step {
  key: string;
  family: string;
  /** The row this one takes its values from: itself, or its `sameAs` target. */
  source: string;
  range: Range;
  /** This site's own estimate, before independent forecasts are pooled in. */
  ours: Range;
  /** The votes behind `range`: ours and one per independent source. Only ours when no source covers the row. */
  votes: Vote[];
  trail: Applied[];
  /** The key of the row that owns this row's question. */
  questionKey: string | null;
  ifNo: number | null;
  resolved?: 'yes' | 'no';
}
export interface FamilyView extends Omit<Family, 'steps'> { steps: RowView[] }

export interface Model {
  meta: Meta;
  families: FamilyView[];
  rows: RowView[];
  engineRows: Row[];
  result: Result;
  /** The published headline: the step model and every independent source, one vote each. */
  combined: Pooled;
  sensitivity: Sensitivity[];
  drivers: Driver[];
  log: Entry[];
  /** Dated evidence from before the first reading, used only for the rebuilt trace. */
  backfill: Entry[];
  forecasts: OutsideForecast[];
  history: Reading[];
  comparisons: Comparison[];
  inputs: string;
}

export function loadFamilies(): Family[] {
  return readdirSync(join(root, 'data/families'))
    .filter((f) => f.endsWith('.json'))
    .map((f) => read<Family>(`data/families/${f}`))
    .sort((a, b) => a.order - b.order);
}

/** A short hash of every input the figures depend on. */
export function inputsHash(families: Family[], log: Entry[], meta: Meta, forecasts: OutsideForecast[] = []): string {
  const applied = log.filter((e) => e.status === 'applied');
  const pooled = forecasts.filter((f) => f.pool?.length).map((f) => [f.id, f.value, f.by, f.read, f.pool]);
  return createHash('sha256').update(JSON.stringify([families, applied, meta.windowYears, pooled])).digest('hex').slice(0, 12);
}

/** Independent votes on one row: one per source, from the forecasts pooled into it. */
export function rowVotes(forecasts: OutsideForecast[], key: string): Vote[] {
  const mine = forecasts.filter((f) => f.pool?.includes(key) && f.value !== null);
  return [...new Set(mine.map((f) => f.who))].map((who) => sourceVote(who, mine.filter((f) => f.who === who).map((f) => ({ id: f.id, value: f.value! }))));
}

/** A row's range once independent votes are pooled with ours: our range, moved to the pooled value and stretched to cover every vote. */
export function pooledRange(ours: Range, outside: Vote[]): { range: Range; votes: Vote[] } {
  const votes: Vote[] = [{ who: 'This site', value: ours.best, ours: true, from: [] }, ...outside];
  if (!outside.length) return { range: ours, votes };
  const p = pool(votes), moved = moveTo(ours, p.value);
  return { range: { best: p.value, low: Math.min(moved.low, p.low), high: Math.max(moved.high, p.high) }, votes };
}

/**
 * Independent votes on the headline. Sources that forecast to fixed years are read over the window
 * from `date`. AI forecasters are asked the window question directly (no `by`), so their answer is
 * the vote as it stands.
 */
export function headlineVotes(forecasts: OutsideForecast[], date: string, windowYears: number): Vote[] {
  const pooled = forecasts.filter((f) => f.pool?.includes('headline') && f.value !== null && f.read <= date);
  const mine = pooled.filter((f) => f.by);
  const curves: Curve[] = [...new Set(mine.map((f) => f.who))].map((who) => {
    const own = mine.filter((f) => f.who === who);
    return { who, made: decimalYear(own.map((f) => f.read).sort()[0]), points: own.map((f) => ({ t: f.by! + 1, p: f.value! })), from: own.map((f) => f.id) };
  });
  const now = decimalYear(date);
  const direct = pooled.filter((f) => !f.by && f.source === 'bot');
  const asked = [...new Set(direct.map((f) => f.who))].map((who) => sourceVote(who, direct.filter((f) => f.who === who).map((f) => ({ id: f.id, value: f.value! }))));
  return [...readCurves(curves, now, now + windowYears), ...asked];
}

/** The headline: the outside sources only. The step model is a tool for the reader, not a vote. */
export function combine(forecasts: OutsideForecast[], date: string, windowYears: number): Pooled {
  return pool(headlineVotes(forecasts, date, windowYears));
}

let cached: Model | undefined;

export function load(): Model {
  if (cached) return cached;
  const meta = read<Meta>('data/meta.json');
  const families = loadFamilies();
  const log = read<Entry[]>('data/log.json');
  const forecasts = read<OutsideForecast[]>('data/forecasts.json');
  const steps = new Map<string, Step>();
  for (const f of families) for (const s of f.steps) steps.set(`${f.id}.${s.id}`, s);

  const view = (f: Family, s: Step): RowView => {
    const key = `${f.id}.${s.id}`;
    const source = s.sameAs ?? key;
    const src = steps.get(source);
    if (!src?.baseline) throw new Error(`${key}: no baseline (sameAs ${s.sameAs ?? 'unset'})`);
    const q: Question | null = src.question;
    const questionKey = q ? (q.ref ?? source) : null;
    const entries = log.filter((e) => (e.kind === 'resolution' ? e.step === questionKey : e.step === source));
    const cur = current(src.baseline, q, entries);
    const pooled = pooledRange(cur.range, rowVotes(forecasts, source));
    return { ...s, key, family: f.id, source, range: pooled.range, ours: cur.range, votes: pooled.votes, trail: cur.trail, resolved: cur.resolved, questionKey, ifNo: q ? ifNo(src.baseline.best, q) : null, question: s.sameAs ? null : q };
  };
  const views: FamilyView[] = families.map((f) => ({ ...f, steps: f.steps.map((s) => view(f, s)) }));
  const rows = views.flatMap((f) => f.steps);
  const engineRows: Row[] = rows.map((r) => ({ key: r.key, family: r.family, range: r.range, driver: r.driver, sameAs: r.sameAs }));
  const result = run(engineRows);
  cached = {
    meta,
    families: views,
    rows,
    engineRows,
    result,
    combined: combine(forecasts, process.env.REPORT_DATE ?? read<Reading[]>('data/history.json').at(-1)?.date ?? today(), meta.windowYears),
    sensitivity: sensitivity(engineRows),
    drivers: read<Driver[]>('data/drivers.json'),
    log,
    backfill: read<Entry[]>('data/backfill.json'),
    forecasts,
    history: read<Reading[]>('data/history.json'),
    comparisons: read<Comparison[]>('data/comparisons.json'),
    inputs: inputsHash(families, log, meta, forecasts),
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

/** A source's own spread on the headline, read over the window like its value. Null where it publishes none. */
export function voteSpread(m: Model, v: Vote): { low: number; high: number } | null {
  const fs = v.from.map((id) => m.forecasts.find((f) => f.id === id)!).filter((f) => f && f.by && f.low !== undefined && f.high !== undefined);
  if (fs.length < 2) return null;
  const date = m.history.at(-1)!.date, now = decimalYear(date), made = decimalYear(fs.map((f) => f.read).sort()[0]);
  const read = (k: 'low' | 'high') => windowChance({ who: v.who, made, points: fs.map((f) => ({ t: f.by! + 1, p: f[k]! })), from: [] }, now, now + m.meta.windowYears);
  return { low: read('low'), high: read('high') };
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
