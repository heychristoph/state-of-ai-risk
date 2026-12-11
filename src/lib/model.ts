// Reads data/ and computes everything the pages and scripts show. Node only (the browser gets a
// JSON copy of the rows, see src/pages/model.astro).
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { run, sensitivity, type Range, type Result, type Row, type Sensitivity } from '../engine/model';
import { current, ifNo, type Applied } from '../engine/update';
import type { Driver, Entry, Family, OutsideForecast, Question, Reading, Step } from '../engine/types';

// Scripts and the site build both run from the repository root.
export const root = process.cwd();
export const read = <T>(p: string): T => JSON.parse(readFileSync(join(root, p), 'utf8'));

export interface Meta { windowYears: number; draft: boolean; draftNote: string; firstReading: string }
export interface Source { title: string; url: string }

export interface RowView extends Step {
  key: string;
  family: string;
  /** The row this one takes its values from: itself, or its `sameAs` target. */
  source: string;
  range: Range;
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
  sensitivity: Sensitivity[];
  drivers: Driver[];
  log: Entry[];
  forecasts: OutsideForecast[];
  history: Reading[];
  sources: Record<string, Source>;
  inputs: string;
}

export function loadFamilies(): Family[] {
  return readdirSync(join(root, 'data/families'))
    .filter((f) => f.endsWith('.json'))
    .map((f) => read<Family>(`data/families/${f}`))
    .sort((a, b) => a.order - b.order);
}

/** A short hash of every input the figures depend on. */
export function inputsHash(families: Family[], log: Entry[], meta: Meta): string {
  const applied = log.filter((e) => e.status === 'applied');
  return createHash('sha256').update(JSON.stringify([families, applied, meta.windowYears])).digest('hex').slice(0, 12);
}

let cached: Model | undefined;

export function load(): Model {
  if (cached) return cached;
  const meta = read<Meta>('data/meta.json');
  const families = loadFamilies();
  const log = read<Entry[]>('data/log.json');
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
    return { ...s, key, family: f.id, source, range: cur.range, trail: cur.trail, resolved: cur.resolved, questionKey, ifNo: q ? ifNo(src.baseline.best, q) : null, question: s.sameAs ? null : q };
  };
  const views: FamilyView[] = families.map((f) => ({ ...f, steps: f.steps.map((s) => view(f, s)) }));
  const rows = views.flatMap((f) => f.steps);
  const engineRows: Row[] = rows.map((r) => ({ key: r.key, family: r.family, range: r.range, driver: r.driver, sameAs: r.sameAs }));
  cached = {
    meta,
    families: views,
    rows,
    engineRows,
    result: run(engineRows),
    sensitivity: sensitivity(engineRows),
    drivers: read<Driver[]>('data/drivers.json'),
    log,
    forecasts: read<OutsideForecast[]>('data/forecasts.json'),
    history: read<Reading[]>('data/history.json'),
    sources: read<Record<string, Source>>('data/sources.json'),
    inputs: inputsHash(families, log, meta),
  };
  return cached;
}

export const today = () => process.env.REPORT_DATE ?? new Date().toISOString().slice(0, 10);
