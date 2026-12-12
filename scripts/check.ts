import { readFileSync } from 'node:fs';
// Validates everything under data/ and the rules that keep the figures consistent and auditable.
// Fails loudly: a build never ships on data that breaks a rule.
import { z } from 'zod';
import { load, loadFamilies, read } from '../src/lib/model';
import type { OutsideForecast, Reading } from '../src/engine/types';
import { readingAt, stored } from '../src/lib/past';

const errors: string[] = [];
const fail = (m: string) => errors.push(m);

const prob = z.number().gt(0).lt(1);
const day = z.string().regex(/^\d{4}-\d{2}-\d{2}$/);
const step = z.object({
  id: z.string().regex(/^[PC]\d$/), name: z.string().min(3), text: z.string().min(10), value: prob.nullable(), why: z.string().min(10),
  updated: day.optional(), sameAs: z.string().optional(), endState: z.boolean().optional(),
}).strict();
const family = z.object({
  id: z.string().regex(/^[a-z-]+$/), name: z.string(), short: z.string(), group: z.enum(['control', 'power', 'destruction']), scenarios: z.number().int().positive(),
  order: z.number().int(), summary: z.string().min(20), end: z.object({ id: z.string(), text: z.string() }).strict().nullable(), steps: z.array(step).min(2),
}).strict();
const forecast = z.object({
  id: z.string(), source: z.enum(['manifold', 'metaculus', 'kalshi', 'airo', 'panel', 'bot']), who: z.string(), title: z.string(), url: z.string().url(), ref: z.string().optional(),
  value: z.number().gte(0).lte(1).nullable(), n: z.string(), read: day, maps: z.array(z.string()).min(1), trust: z.enum(['fair', 'thin', 'not-a-level', 'context']), note: z.string(),
  by: z.number().int().optional(), event: z.string().optional(), pool: z.array(z.string()).min(1).optional(), low: z.number().gte(0).lte(1).optional(), high: z.number().gte(0).lte(1).optional(), volume: z.number().optional(),
}).strict();

const parse = <T>(schema: z.ZodType<T>, v: unknown, where: string): T | undefined => {
  const r = schema.safeParse(v);
  if (!r.success) fail(`${where}: ${r.error.issues.map((i) => `${i.path.join('.')} ${i.message}`).join('; ')}`);
  return r.success ? r.data : undefined;
};

// Families and steps: the AI step model and the nuclear one. sameAs stays within its own model.
const families = loadFamilies();
const keys = new Set<string>();
for (const [dir, where] of [['data/families', 'families'], ['data/nuclear/families', 'nuclear/families']] as const) {
  const fams = dir === 'data/families' ? families : loadFamilies(dir);
  for (const f of fams) {
    parse(family, f, `${where}/${f.id}`);
    for (const s of f.steps) keys.add(`${where}:${f.id}.${s.id}`);
  }
  const stepOf = (key: string) => { const [fid, sid] = key.split('.'); return fams.find((f) => f.id === fid)?.steps.find((s) => s.id === sid); };
  for (const f of fams) for (const s of f.steps) {
    const at = `${where}/${f.id}.${s.id}`;
    if (s.sameAs) {
      const target = stepOf(s.sameAs);
      if (!target) fail(`${at}: sameAs ${s.sameAs} does not exist`);
      else if (target.sameAs) fail(`${at}: sameAs points at a step that is itself sameAs`);
      if (s.value !== null) fail(`${at}: a sameAs step carries no default of its own`);
    } else if (s.value === null || !s.updated) fail(`${at}: needs a default and the day it was last updated`);
  }
}
const firstReading = read<{ firstReading: string }>('data/meta.json').firstReading;

// Outside forecasts.
for (const f of read<OutsideForecast[]>('data/forecasts.json')) {
  parse(forecast, f, `forecasts ${f.id}`);
  for (const m of f.maps) if (m !== 'headline') fail(`forecasts ${f.id}: maps to ${m}, only the headline takes forecasts`);
  if (f.source !== 'panel' && !f.ref) fail(`forecasts ${f.id}: no platform ref for the importer`);
  for (const p of f.pool ?? []) {
    if (!f.maps.includes(p)) fail(`forecasts ${f.id}: pooled into ${p} but not mapped to it`);
    if (p === 'headline' && !f.by && f.source !== 'bot') fail(`forecasts ${f.id}: a headline vote needs the year it runs to`);
    if (f.value === null) fail(`forecasts ${f.id}: a pooled forecast needs a value`);
  }
}

// History: every reading must reproduce from the data as it stands.
if (!errors.length) {
  const m = load();
  const h: Reading[] = m.history;
  for (let i = 1; i < h.length; i++) if (h[i].date <= h[i - 1].date) fail(`history: ${h[i].date} is out of order`);
  for (const r of h.filter((x) => x.reconstructed)) {
    if (r.date >= firstReading) fail(`history: rebuilt reading ${r.date} is not before the first reading`);
    if (Math.abs(readingAt(r.date).combined.value - r.combined.value) > 1e-6) fail(`history: rebuilt reading ${r.date} does not reproduce, run npm run backfill`);
  }
  const latest = h.at(-1);
  if (!latest) fail('history: no reading yet, run npm run compute');
  else if (JSON.stringify(latest.combined) !== JSON.stringify(stored(m.combined))) fail(`history: the latest reading (${latest.date}) does not match the forecasts, run npm run compute`);
}

// A comparison sits under the headline and swaps with the bias switch: past 72 characters it wraps
// to another line and shifts the page.
for (const c of JSON.parse(readFileSync('data/comparisons.json', 'utf8')) as { text: string }[]) if (c.text.length > 72) fail(`comparisons: "${c.text}" is over 72 characters`);

if (errors.length) {
  console.error(errors.map((e) => '✗ ' + e).join('\n'));
  process.exit(1);
}
console.log(`data ok: ${families.length} families, ${keys.size} steps across both step models`);
