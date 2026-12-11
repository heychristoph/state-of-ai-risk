// Past values of the pooled forecasts, one per week, for the rebuilt part of the trace.
// Writes data/forecast-history.json: { "<forecast id>": [["2026-01-02", 0.07], ...] }.
//   manifold   the last trade at or before each date
//   metaculus  the community prediction in force on each date, from the question's embed page
//   airo       the ensemble median of the latest run at or before each date (data/airo-history.json)
// Panels are not here: a panel's figures hold from the day they were published.
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { read, root } from '../src/lib/model';
import { addDays } from '../src/lib/format';
import type { OutsideForecast } from '../src/engine/types';
import type { AiroHistory } from './fetch-forecasts';

const FROM = process.argv[2] ?? '2026-01-02', TO = process.argv[3] ?? read<{ firstReading: string }>('data/meta.json').firstReading;
const dates: string[] = [];
for (let d = FROM; d < TO; d = addDays(d, 7)) dates.push(d);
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

const out: Record<string, [string, number][]> = {};
const forecasts = read<OutsideForecast[]>('data/forecasts.json').filter((f) => f.pool?.length && f.ref);
for (const f of forecasts) {
  const series: [string, number][] = [];
  try {
    if (f.source === 'manifold') {
      const m = JSON.parse(await get(`https://api.manifold.markets/v0/slug/${f.ref}`));
      for (const d of dates) {
        if (endOf(d) < m.createdTime) continue;
        const bets = JSON.parse(await get(`https://api.manifold.markets/v0/bets?contractId=${m.id}&beforeTime=${endOf(d)}&limit=1`));
        if (bets[0]?.probAfter) series.push([d, r4(bets[0].probAfter)]);
        await sleep(150);
      }
    } else if (f.source === 'metaculus') {
      const html = (await get(`https://www.metaculus.com/questions/embed/${f.ref}/`)).replaceAll('\\"', '"');
      const hist = [...html.matchAll(/\{"start_time":([\d.]+),"end_time":[\d.a-z]+,"forecaster_count":\d+,"interval_lower_bounds":\[[\d.e-]+\],"centers":\[([\d.e-]+)\]/g)].map((m) => ({ t: Number(m[1]) * 1000, v: Number(m[2]) })).sort((a, b) => a.t - b.t);
      for (const d of dates) {
        const at = hist.findLast((h) => h.t <= endOf(d));
        if (at) series.push([d, r4(at.v)]);
      }
      await sleep(1000);
    } else if (f.source === 'airo') {
      const h = read<AiroHistory>('data/airo-history.json');
      const i = f.ref!.lastIndexOf(':'), vs = h.questions[f.ref!.slice(0, i)][f.ref!.slice(i + 1)];
      for (const d of dates) {
        let at = -1;
        h.dates.forEach((x, k) => { if (x <= d && vs[k] !== null) at = k; });
        if (at >= 0) series.push([d, vs[at]!]);
      }
    } else continue;
    out[f.id] = series;
    console.log(`${f.id}: ${series.length} weeks, ${series[0]?.[1]} to ${series.at(-1)?.[1]}`);
  } catch (e) {
    console.log(`! ${f.id}: ${(e as Error).message}`);
  }
}
writeFileSync(join(root, 'data/forecast-history.json'), JSON.stringify(out) + '\n');
