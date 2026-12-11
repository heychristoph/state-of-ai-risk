// Computes today's reading from the inputs and records it in data/history.json. One reading per
// day: running it again on the same day replaces that day's reading.
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { load, root, today } from '../src/lib/model';
import { pct } from '../src/engine/model';
import type { Reading } from '../src/engine/types';

process.env.REPORT_DATE ??= today();
const m = load();
const t = m.result.total;
const r6 = (v: number) => Number(v.toPrecision(6));
const reading: Reading = {
  date: today(),
  mean: t.mean, p5: r6(t.p5), p25: r6(t.p25), p50: r6(t.p50), p75: r6(t.p75), p95: r6(t.p95),
  point: r6(m.result.point.total),
  families: Object.fromEntries(Object.entries(m.result.families).map(([id, s]) => [id, { mean: r6(s.mean), p5: r6(s.p5), p95: r6(s.p95) }])),
  inputs: m.inputs,
  combined: { value: r6(m.combined.value), low: r6(m.combined.low), high: r6(m.combined.high), votes: m.combined.votes.map((v) => ({ who: v.who, value: r6(v.value), ...(v.ours ? { ours: true } : {}) })) },
};
const history = m.history.filter((h) => h.date !== reading.date);
history.push(reading);
history.sort((a, b) => a.date.localeCompare(b.date));
writeFileSync(join(root, 'data/history.json'), JSON.stringify(history, null, 2) + '\n');
console.log(`${reading.date}: combined ${pct(m.combined.value)}; step model ${pct(t.mean)} (${pct(t.p5)} to ${pct(t.p95)}), inputs ${m.inputs}`);
for (const v of m.combined.votes) console.log(`  ${pct(v.value).padStart(7)}  ${v.who}`);
