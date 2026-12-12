// The Nuclear page: the same pooling as the AI headline, over outside forecasts of nuclear war
// killing a large share of humanity, and a step model of its own (data/nuclear/families). Data in data/nuclear/, written by
// scripts/nuclear.ts. Node only.
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import type { OutsideForecast, Reading } from '../engine/types';
import type { BotRun } from './bots';
import { combine, read, root, stepModel, type Meta, type Model } from './model';

/** A forecast that is the product of several questions on one platform: `parts` are those questions. */
export interface NuclearForecast extends OutsideForecast { parts?: { ref: string; url: string; text: string; value?: number; n?: number }[] }

export function loadNuclear() {
  const meta = read<Meta>('data/meta.json');
  const forecasts = read<NuclearForecast[]>('data/nuclear/forecasts.json');
  const history = read<Reading[]>('data/nuclear/history.json');
  const combined = combine(forecasts, history.at(-1)!.date, meta.windowYears, meta.halfLifeYears);
  // The parts of Model that conversion() and voteDetail() read.
  const model = { meta, forecasts, history } as unknown as Model;
  // The AI forecasters asked the nuclear question, one run each, in the same shape as data/bot-runs.json.
  const runs = existsSync(join(root, 'data/nuclear/bot-runs.json')) ? read<BotRun[]>('data/nuclear/bot-runs.json') : [];
  return { meta, forecasts, history, combined, model, runs, steps: stepModel('data/nuclear/families') };
}
