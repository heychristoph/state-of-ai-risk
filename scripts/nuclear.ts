// The Nuclear page's data: reads the outside forecasts of nuclear catastrophe, rebuilds one reading
// per week since FROM, and adds today's. Same pooling, age weighting and window as the AI headline.
// Writes data/nuclear/forecasts.json, forecast-history.json and history.json.
// Usage: npm run nuclear [-- 2026-01-02]
import { existsSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { combine, read, root, today, type Meta } from '../src/lib/model';
import { forecastsAt, stored, type ForecastHistory } from '../src/lib/past';
import { addDays } from '../src/lib/format';
import { pct } from '../src/engine/model';
import type { Reading } from '../src/engine/types';
import type { NuclearForecast } from '../src/lib/nuclear';

const DIR = 'data/nuclear';
const day = today(), FROM = process.argv[2] ?? '2026-01-02';
const meta = read<Meta>('data/meta.json');
const dates: string[] = [];
for (let d = FROM; d < day; d = addDays(d, 7)) dates.push(d);
const endOf = (d: string) => Date.parse(d + 'T23:59:59Z');
const UA = { 'user-agent': 'state-of-ai-risk forecast importer (https://github.com/heychristoph/state-of-ai-risk)' };
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
async function get(url: string): Promise<string> {
  for (let i = 0; ; i++) {
    const r = await fetch(url, { headers: UA });
    if (r.ok) return r.text();
    if (i >= 3) throw new Error(`${r.status} ${url}`);
    await sleep(3000 * (i + 1));
  }
}
const r4 = (v: number) => Number(v.toPrecision(4));
const n0 = (n: number) => n.toLocaleString('en-US');

// A Metaculus question's community prediction now and at every date it changed, from its embed page.
async function metaculus(ref: string) {
  const html = (await get(`https://www.metaculus.com/questions/embed/${ref}/`)).replaceAll('\\"', '"');
  const latest = html.match(/"latest":\{"start_time":[\d.]+,"end_time":[\d.a-z]+,"forecaster_count":(\d+),"interval_lower_bounds":\[[\d.e-]+\],"centers":\[([\d.e-]+)\]/);
  if (!latest) throw new Error(`Metaculus ${ref}: no community prediction on the embed page`);
  const hist = [...html.matchAll(/\{"start_time":([\d.]+),"end_time":[\d.a-z]+,"forecaster_count":\d+,"interval_lower_bounds":\[[\d.e-]+\],"centers":\[([\d.e-]+)\]/g)].map((m) => ({ t: Number(m[1]) * 1000, v: Number(m[2]) })).sort((a, b) => a.t - b.t);
  return { value: Number(latest[2]), n: Number(latest[1]), at: (d: string) => hist.findLast((h) => h.t <= endOf(d))?.v };
}

const forecasts = read<NuclearForecast[]>(`${DIR}/forecasts.json`);
const fh: ForecastHistory = {};
for (const f of forecasts) {
  if (!f.ref) continue;
  const series: [string, number][] = [];
  if (f.source === 'manifold') {
    const m = JSON.parse(await get(`https://api.manifold.markets/v0/slug/${f.ref}`));
    if (m.isResolved) throw new Error(`${f.id}: resolved on Manifold, review it`);
    Object.assign(f, { value: r4(m.probability), n: `${n0(m.uniqueBettorCount)} traders`, volume: Math.round(m.volume ?? 0), url: m.url, read: day });
    for (const d of dates) {
      if (endOf(d) < m.createdTime) continue;
      const bets = JSON.parse(await get(`https://api.manifold.markets/v0/bets?contractId=${m.id}&beforeTime=${endOf(d)}&limit=1`));
      if (bets[0]?.probAfter) series.push([d, r4(bets[0].probAfter)]);
      await sleep(150);
    }
  } else if (f.source === 'metaculus') {
    // Two questions: the chance of the catastrophe, and the chance that nuclear war causes it.
    const qs: Awaited<ReturnType<typeof metaculus>>[] = [];
    for (const ref of f.ref.split('*')) { qs.push(await metaculus(ref)); await sleep(1000); }
    const value = qs.reduce((a, q) => a * q.value, 1);
    f.parts = f.parts?.map((p, i) => ({ ...p, value: qs[i].value, n: qs[i].n }));
    Object.assign(f, { value: r4(value), n: `${qs.map((q) => n0(q.n)).join(' and ')} forecasters`, read: day });
    for (const d of dates) {
      const vs = qs.map((q) => q.at(d));
      if (vs.every((v) => v !== undefined)) series.push([d, r4(vs.reduce((a, v) => a! * v!, 1)!)]);
    }
  } else continue;
  fh[f.id] = series;
  console.log(`${f.id}: ${pct(f.value!)} now, ${series.length} weeks`);
}

const reading = (date: string, fs: NuclearForecast[]) => stored(combine(fs, date, meta.windowYears, meta.halfLifeYears));
const old = (existsSync(join(root, `${DIR}/history.json`)) ? read<Reading[]>(`${DIR}/history.json`) : []).filter((h) => !h.reconstructed && h.date !== day);
const history: Reading[] = [
  ...dates.filter((d) => !old.some((h) => h.date === d)).map((d) => ({ date: d, combined: reading(d, forecastsAt(forecasts, fh, d)), reconstructed: true })),
  ...old,
  { date: day, combined: reading(day, forecasts) },
].sort((a, b) => a.date.localeCompare(b.date));

writeFileSync(join(root, `${DIR}/forecasts.json`), JSON.stringify(forecasts, null, 2) + '\n');
writeFileSync(join(root, `${DIR}/forecast-history.json`), JSON.stringify(fh) + '\n');
writeFileSync(join(root, `${DIR}/history.json`), JSON.stringify(history, null, 2) + '\n');
const now = history.at(-1)!.combined;
console.log(`${day}: nuclear ${pct(now.value)}`);
for (const v of now.votes) console.log(`  ${pct(v.value).padStart(7)}  ${v.who}${v.w ? ` (weight ${v.w})` : ''}`);
