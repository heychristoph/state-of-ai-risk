// Computes today's headline from the outside forecasts and records it in data/history.json. One
// reading per day: running it again on the same day replaces that day's reading.
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { load, root, today } from '../src/lib/model';
import { stored } from '../src/lib/past';
import { pct } from '../src/engine/model';
import type { Reading } from '../src/engine/types';

process.env.REPORT_DATE ??= today();
const m = load();
const reading: Reading = { date: today(), combined: stored(m.combined) };
const history = m.history.filter((h) => h.date !== reading.date);
history.push(reading);
history.sort((a, b) => a.date.localeCompare(b.date));
writeFileSync(join(root, 'data/history.json'), JSON.stringify(history, null, 2) + '\n');
console.log(`${reading.date}: combined ${pct(m.combined.value)}`);
for (const v of m.combined.votes) console.log(`  ${pct(v.value).padStart(7)}  ${v.who}`);
