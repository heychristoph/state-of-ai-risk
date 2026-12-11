// Rebuilds one reading per week before the first real reading and writes them into
// data/history.json, marked `reconstructed`. Safe to run again: it replaces the rebuilt readings and
// leaves real ones alone. See src/lib/past.ts for what a rebuilt reading is.
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { read, root, type Meta } from '../src/lib/model';
import { readingAt } from '../src/lib/past';
import { addDays } from '../src/lib/format';
import { pct } from '../src/engine/model';
import type { Reading } from '../src/engine/types';

const meta = read<Meta>('data/meta.json');
const from = process.argv[2] ?? '2026-01-02';
const real = read<Reading[]>('data/history.json').filter((h) => !h.reconstructed);
const rebuilt: Reading[] = [];
for (let d = from; d < meta.firstReading; d = addDays(d, 7)) {
  const r = readingAt(d);
  rebuilt.push(r);
  console.log(`${d}: combined ${pct(r.combined!.value)} of ${r.combined!.votes.length} votes; step model ${pct(r.mean)}`);
}
writeFileSync(join(root, 'data/history.json'), JSON.stringify([...rebuilt, ...real], null, 2) + '\n');
