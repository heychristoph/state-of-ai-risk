// The Nuclear page: the same pooling as the AI headline, over published forecasts of nuclear war
// killing a large share of humanity. No step model. Data in data/nuclear/, written by
// scripts/nuclear.ts. Node only.
import type { OutsideForecast, Reading } from '../engine/types';
import { combine, read, type Meta, type Model } from './model';

/** A forecast that is the product of several questions on one platform: `parts` are those questions. */
export interface NuclearForecast extends OutsideForecast { parts?: { ref: string; url: string; text: string; value?: number; n?: number }[] }

export function loadNuclear() {
  const meta = read<Meta>('data/meta.json');
  const forecasts = read<NuclearForecast[]>('data/nuclear/forecasts.json');
  const history = read<Reading[]>('data/nuclear/history.json');
  const combined = combine(forecasts, history.at(-1)!.date, meta.windowYears, meta.halfLifeYears);
  // The parts of Model that conversion() and voteDetail() read.
  const model = { meta, forecasts, history } as unknown as Model;
  return { meta, forecasts, history, combined, model };
}
