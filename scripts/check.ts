// Validates everything under data/ and the rules that keep the figures consistent and auditable.
// Fails loudly: a build never ships on data that breaks a rule.
import { z } from 'zod';
import { load, loadFamilies, read, today } from '../src/lib/model';
import { DAILY_CAP, STRENGTH, ifNo } from '../src/engine/update';
import type { Entry, OutsideForecast, Reading } from '../src/engine/types';
import { readingAt } from '../src/lib/past';

const errors: string[] = [];
const fail = (m: string) => errors.push(m);

const prob = z.number().gt(0).lt(1);
const range = z.object({ best: prob, low: prob, high: prob }).strict();
const day = z.string().regex(/^\d{4}-\d{2}-\d{2}$/);
const question = z.object({ ref: z.string().optional(), text: z.string().min(10), resolves: day, chance: prob, ifYes: prob, effect: z.enum(['raises', 'lowers']) }).strict();
const step = z.object({
  id: z.string().regex(/^[PC]\d$/), name: z.string().min(3), text: z.string().min(10), mechanisms: z.array(z.string()), evidence: z.string().min(5),
  status: z.enum(['not-seen', 'early-signs', 'observed']), baseline: range.nullable(), why: z.string().min(10), question: question.nullable(),
  driver: z.string().optional(), sameAs: z.string().optional(), endState: z.boolean().optional(),
}).strict();
const family = z.object({
  id: z.string().regex(/^[a-z-]+$/), name: z.string(), short: z.string(), group: z.enum(['control', 'power', 'destruction']), scenarios: z.number().int().positive(),
  order: z.number().int(), summary: z.string().min(20), end: z.object({ id: z.string(), text: z.string() }).strict().nullable(), steps: z.array(step).min(2),
}).strict();
const entry = z.object({
  id: z.string().regex(/^\d{4}-\d{2}-\d{2}-[a-z0-9-]+$/), date: day, step: z.string(), kind: z.enum(['evidence', 'resolution', 'revision']),
  title: z.string().min(5), url: z.string().url(), publisher: z.string().min(2), published: day, summary: z.string().min(20),
  direction: z.enum(['up', 'down']).optional(), strength: z.enum(['weak', 'moderate', 'strong']).optional(), outcome: z.enum(['yes', 'no']).optional(),
  to: range.optional(), reason: z.string().optional(), by: z.string().min(2), status: z.enum(['applied', 'proposed', 'rejected']), reviewedBy: z.string().optional(),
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

// Families and rows.
const families = loadFamilies();
const keys = new Set<string>();
const drivers = new Set(read<{ id: string }[]>('data/drivers.json').map((d) => d.id));
for (const f of families) {
  parse(family, f, `families/${f.id}`);
  for (const s of f.steps) keys.add(`${f.id}.${s.id}`);
}
const stepOf = (key: string) => { const [fid, sid] = key.split('.'); return families.find((f) => f.id === fid)?.steps.find((s) => s.id === sid); };
for (const f of families) for (const s of f.steps) {
  const where = `${f.id}.${s.id}`;
  if (s.sameAs) {
    const target = stepOf(s.sameAs);
    if (!target) fail(`${where}: sameAs ${s.sameAs} does not exist`);
    else if (target.sameAs) fail(`${where}: sameAs points at a row that is itself sameAs`);
    if (s.baseline || s.question || s.driver) fail(`${where}: a sameAs row carries no baseline, question or driver of its own`);
    continue;
  }
  if (!s.baseline) { fail(`${where}: no baseline`); continue; }
  const { best, low, high } = s.baseline;
  if (!(low < best && best < high)) fail(`${where}: needs low < best < high`);
  if (s.driver && !drivers.has(s.driver)) fail(`${where}: unknown driver ${s.driver}`);
  const q = s.question;
  if (q) {
    if (q.ref && !stepOf(q.ref)?.question) fail(`${where}: question ref ${q.ref} has no question`);
    const no = ifNo(best, q);
    if (!(no > 0 && no < 1)) fail(`${where}: chance and ifYes leave no valid value for "no" (${no.toFixed(4)})`);
    if ((q.ifYes > best) !== (q.effect === 'raises')) fail(`${where}: ifYes ${q.ifYes} contradicts effect "${q.effect}"`);
    if (q.resolves <= '2026-12-11') fail(`${where}: question resolves in the past`);
  }
}

// The log.
const log = read<Entry[]>('data/log.json');
const ids = new Set<string>();
const moved = new Map<string, number>();
const seenUrl = new Set<string>();
const resolved = new Set<string>();
let last = '';
for (const e of log) {
  const where = `log ${e.id}`;
  if (!parse(entry, e, where)) continue;
  if (ids.has(e.id)) fail(`${where}: duplicate id`);
  ids.add(e.id);
  if (!e.id.startsWith(e.date)) fail(`${where}: id must start with its date`);
  if (e.date < last) fail(`${where}: the log is append-only and in date order`);
  last = e.date;
  if (e.date > today()) fail(`${where}: dated in the future`);
  if (e.published > e.date) fail(`${where}: source published after it was logged`);
  const target = stepOf(e.step);
  if (!target) { fail(`${where}: row ${e.step} does not exist`); continue; }
  if (target.sameAs) fail(`${where}: log against ${target.sameAs}, the row ${e.step} takes its values from`);
  if (e.kind === 'evidence') {
    if (!e.direction || !e.strength) fail(`${where}: evidence needs direction and strength`);
    if (e.status === 'applied') {
      const k = `${e.step}|${e.url}`;
      if (seenUrl.has(k)) fail(`${where}: this source already moved ${e.step}`);
      seenUrl.add(k);
      const d = `${e.step}|${e.date}`;
      moved.set(d, (moved.get(d) ?? 0) + STRENGTH[e.strength ?? 'weak']);
      if ((moved.get(d) ?? 0) > DAILY_CAP + 1e-9) fail(`${where}: ${e.step} moves more than ${DAILY_CAP} log-odds on ${e.date}`);
      if (e.strength === 'strong' && !e.reviewedBy) fail(`${where}: a strong item needs a reviewer before it is applied`);
    }
  }
  if (e.kind === 'resolution') {
    if (!e.outcome) fail(`${where}: resolution needs an outcome`);
    if (!target.question || target.question.ref) fail(`${where}: ${e.step} does not own a question`);
    if (e.status === 'applied') {
      if (resolved.has(e.step)) fail(`${where}: ${e.step} already resolved`);
      resolved.add(e.step);
      if (!e.reviewedBy) fail(`${where}: a resolution needs a reviewer before it is applied`);
    }
  }
  if (e.kind === 'revision') {
    if (!e.to || !e.reason || e.reason.length < 20) fail(`${where}: a revision needs a new range and a reason`);
    if (!e.by.startsWith('human:')) fail(`${where}: only a person revises a range`);
    if (e.to && !(e.to.low < e.to.best && e.to.best < e.to.high)) fail(`${where}: needs low < best < high`);
  }
}

// Backfill: dated evidence from before the first reading. Used only to rebuild past readings.
const firstReading = read<{ firstReading: string }>('data/meta.json').firstReading;
const backIds = new Set<string>();
for (const e of read<Entry[]>('data/backfill.json')) {
  const where = `backfill ${e.id}`;
  if (!parse(entry, e, where)) continue;
  if (backIds.has(e.id)) fail(`${where}: duplicate id`);
  backIds.add(e.id);
  if (e.kind !== 'evidence' || !e.direction || !e.strength) fail(`${where}: backfill holds evidence only`);
  if (e.strength === 'strong') fail(`${where}: backfill items are weak or moderate`);
  if (e.published >= firstReading) fail(`${where}: published on or after the first reading, it belongs in the log`);
  if (e.date !== e.published) fail(`${where}: date must equal the publication date`);
  const target = stepOf(e.step);
  if (!target || target.sameAs) fail(`${where}: row ${e.step} does not exist or is a sameAs row`);
}

// Outside forecasts.
for (const f of read<OutsideForecast[]>('data/forecasts.json')) {
  parse(forecast, f, `forecasts ${f.id}`);
  for (const m of f.maps) if (m !== 'headline' && !keys.has(m)) fail(`forecasts ${f.id}: maps to unknown row ${m}`);
  if (f.source !== 'panel' && !f.ref) fail(`forecasts ${f.id}: no platform ref for the importer`);
  for (const p of f.pool ?? []) {
    if (!f.maps.includes(p)) fail(`forecasts ${f.id}: pooled into ${p} but not mapped to it`);
    if (p === 'headline' && !f.by && f.source !== 'bot') fail(`forecasts ${f.id}: a headline vote needs the year it runs to`);
    if (f.value === null) fail(`forecasts ${f.id}: a pooled forecast needs a value`);
  }
}

// History: the latest reading must come from the inputs as they stand.
if (!errors.length) {
  const m = load();
  const h: Reading[] = m.history;
  for (let i = 1; i < h.length; i++) if (h[i].date <= h[i - 1].date) fail(`history: ${h[i].date} is out of order`);
  // Rebuilt readings must reproduce from the data as it stands.
  for (const r of h.filter((x) => x.reconstructed)) {
    if (r.date >= firstReading) fail(`history: rebuilt reading ${r.date} is not before the first reading`);
    const again = readingAt(r.date);
    if (Math.abs(again.mean - r.mean) > 1e-9 || Math.abs(again.combined!.value - r.combined!.value) > 1e-6) fail(`history: rebuilt reading ${r.date} does not reproduce, run npm run backfill`);
  }
  const latest = h.at(-1);
  if (!latest) fail('history: no reading yet, run npm run compute');
  else if (latest.inputs !== m.inputs) fail(`history: the latest reading (${latest.date}) was computed from other inputs, run npm run compute`);
  else if (Math.abs(latest.mean - m.result.total.mean) > 1e-9) fail('history: the latest reading does not reproduce');
}

if (errors.length) {
  console.error(errors.map((e) => '✗ ' + e).join('\n'));
  process.exit(1);
}
console.log(`data ok: ${families.length} families, ${keys.size} rows, ${log.length} log entries`);
