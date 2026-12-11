// Refreshes data/forecasts.json from the platforms. Every forecast with a `ref` is re-read:
//   manifold   ref = market slug                      api.manifold.markets
//   metaculus  ref = question id                      the question's public embed page
//   kalshi     ref = market ticker                    api.elections.kalshi.com
//   airo       ref = "<question id>:<horizon>"        the AIRO dashboard's embedded data
// A source that fails keeps its last value and is reported. Nothing here is a judgment: values are
// copied as published. AIRO's past runs are kept in data/airo-history.json for the weekly trace.
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { read, root, today } from '../src/lib/model';
import type { OutsideForecast } from '../src/engine/types';

const UA = { 'user-agent': 'state-of-ai-risk forecast importer (https://github.com/heychristoph/state-of-ai-risk)', accept: 'application/json,text/html' };
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
async function get(url: string, tries = 3): Promise<string> {
  for (let i = 0; ; i++) {
    const r = await fetch(url, { headers: UA });
    if (r.ok) return r.text();
    if (i >= tries - 1 || (r.status !== 429 && r.status < 500)) throw new Error(`${r.status} ${url}`);
    await sleep(4000 * (i + 1));
  }
}
const n0 = (n: number) => n.toLocaleString('en-US');

interface Got { value: number; n?: string; url?: string; title?: string; closed?: boolean; low?: number; high?: number; volume?: number }

async function manifold(ref: string): Promise<Got> {
  const m = JSON.parse(await get(`https://api.manifold.markets/v0/slug/${ref}`));
  if (typeof m.probability !== 'number') throw new Error('no probability');
  return { value: m.probability, n: `${n0(m.uniqueBettorCount)} traders`, url: m.url, closed: m.isResolved, volume: Math.round(m.volume ?? 0) };
}

async function metaculus(ref: string): Promise<Got> {
  // The API withholds the community prediction without a token. The embed page, which Metaculus
  // serves for showing a question on other sites, carries it.
  const html = (await get(`https://www.metaculus.com/questions/embed/${ref}/`)).replaceAll('\\"', '"');
  const m = html.match(/"latest":\{"start_time":[\d.]+,"end_time":[\d.a-z]+,"forecaster_count":(\d+),"interval_lower_bounds":\[[\d.e-]+\],"centers":\[([\d.e-]+)\]/);
  if (!m) throw new Error('no community prediction on the embed page');
  return { value: Number(m[2]), n: `${n0(Number(m[1]))} forecasters` };
}

async function kalshi(ref: string): Promise<Got> {
  const { market: m } = JSON.parse(await get(`https://api.elections.kalshi.com/trade-api/v2/markets/${ref}`));
  const num = (v: unknown) => (v === undefined || v === null || v === '' ? NaN : Number(v));
  const bid = num(m.yes_bid_dollars), ask = num(m.yes_ask_dollars), last = num(m.last_price_dollars);
  const mid = bid > 0 && ask > 0 && ask < 1 ? (bid + ask) / 2 : last;
  if (!(mid > 0 && mid < 1)) throw new Error('no usable price');
  return { value: mid, n: `${n0(Math.round(num(m.volume_fp) || 0))} contracts traded`, closed: m.status !== 'active' && m.status !== 'open' };
}

// AIRO: the dashboard page carries its data. The timeline block holds, for each question and
// horizon, the ensemble median at every run date. The latest run with a value is the current
// forecast, and the whole series is kept in data/airo-history.json for the weekly trace.
interface AiroQuestion { id: string; median: Record<string, (number | null)[]>; series?: { label: string; ps: Record<string, (number | null)[]> }[] }
// Per question and horizon, each model's own figures at every run date: the spread between models.
const airoModels: Record<string, Record<string, (number | null)[][]>> = {};
export interface AiroHistory { dates: string[]; questions: Record<string, Record<string, (number | null)[]>> }
const AIRO_QUESTIONS = ['disempowerment', 'extinction:ai', 'catastrophe:ai'];
let airoData: AiroHistory | undefined;
async function airoHistory(): Promise<AiroHistory> {
  if (airoData) return airoData;
  const page = await get('https://airo.forecastingresearch.org/');
  const m = page.match(/window\.__TIMELINE__ = (\{.*?\})\s*;?\s*<\/script>/s);
  if (!m) throw new Error('AIRO: no timeline block');
  const t = JSON.parse(m[1]) as { snapshots: { date: string }[]; questions: AiroQuestion[] };
  const questions: AiroHistory['questions'] = {};
  for (const id of AIRO_QUESTIONS) {
    const q = t.questions.find((x) => x.id === id);
    if (!q) throw new Error(`AIRO: no question ${id}`);
    airoModels[id] = Object.fromEntries(Object.keys(q.median).map((h) => [h, (q.series ?? []).map((s) => s.ps[h] ?? [])]));
    questions[id] = Object.fromEntries(Object.entries(q.median).map(([h, vs]) => [h, vs.map((v) => (v === null ? null : Number((v / 100).toPrecision(4))))]));
  }
  return (airoData = { dates: t.snapshots.map((x) => x.date), questions });
}
async function airo(ref: string): Promise<Got & { read: string }> {
  const i = ref.lastIndexOf(':'), q = ref.slice(0, i), h = ref.slice(i + 1);
  const hist = await airoHistory();
  const vs = hist.questions[q]?.[h];
  if (!vs) throw new Error(`AIRO: no ${ref}`);
  const at = vs.findLastIndex((v) => v !== null);
  if (at < 0) throw new Error(`AIRO: ${ref} has no value`);
  const each = (airoModels[q]?.[h] ?? []).map((ps) => ps[at]).filter((v): v is number => v !== null && v !== undefined).map((v) => Number((v / 100).toPrecision(4)));
  const spread = each.length > 1 ? { low: Math.min(...each), high: Math.max(...each) } : {};
  return { value: vs[at]!, n: `${each.length || 4} frontier AI models`, read: hist.dates[at], ...spread };
}

const file = 'data/forecasts.json';
const forecasts = read<OutsideForecast[]>(file);
const day = today();
const problems: string[] = [];
let changed = 0;
for (const f of forecasts) {
  if (!f.ref || f.source === 'panel' || f.source === 'bot') continue;
  try {
    const got = f.source === 'manifold' ? await manifold(f.ref) : f.source === 'metaculus' ? await metaculus(f.ref) : f.source === 'kalshi' ? await kalshi(f.ref) : await airo(f.ref);
    const value = Number(got.value.toPrecision(4));
    if (value !== f.value) changed++;
    f.value = value;
    if (got.n) f.n = got.n;
    if (got.url) f.url = got.url;
    if (got.volume) f.volume = got.volume;
    if (got.low !== undefined && got.high !== undefined) { f.low = got.low; f.high = got.high; } else { delete f.low; delete f.high; }
    f.read = 'read' in got ? (got as { read: string }).read : day;
    if (got.closed) problems.push(`${f.id}: closed or resolved on the platform, review it`);
  } catch (e) {
    problems.push(`${f.id}: ${(e as Error).message}, kept ${f.value} from ${f.read}`);
  }
  if (f.source !== 'airo') await sleep(f.source === 'kalshi' ? 1500 : 700);
}
writeFileSync(join(root, file), JSON.stringify(forecasts, null, 2) + '\n');

try {
  writeFileSync(join(root, 'data/airo-history.json'), JSON.stringify(await airoHistory()) + '\n');
} catch (e) {
  problems.push(`AIRO history: ${(e as Error).message}`);
}

console.log(`forecasts: ${forecasts.filter((f) => f.ref && f.source !== 'panel').length} read, ${changed} changed`);
for (const p of problems) console.log('! ' + p);
