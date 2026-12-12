// How each source's low forecasts have turned out, from data/calibration/bias.json, and the
// correction that follows for the sources that have one. Node only.
import { read, load } from './model';
import { adj, toF, toI } from './adjust';

export interface Bin { lo: number; hi: number; n: number | null; yes: number | null; mean_pred: number; obs: number; ci_lo: number | null; ci_hi: number | null; ratio: number; ratio_ci: [number, number] | null }
export interface Part {
  /** "measured", "inferred", "inferred: pooled LLM forecasters" or "none". */
  basis: string;
  multiplier: number;
  interval: [number, number] | null;
  measured?: { value: number; ci: [number, number]; n?: number; yes?: number; n_ai?: number; yes_ai?: number };
  reasoning?: string[];
  citations?: { title: string; url: string }[];
}
export interface BiasSource {
  label: string;
  low_prob: { lt10: (Bin & { ratio_ci: [number, number] }) | null; bins: Bin[] };
  ai_domain: { ai?: { bins?: Bin[] } | Bin[] | null };
  adjustment: { low_prob: Part; ai_domain: Part; combined_default: number };
  citations: { title: string; url: string }[];
}
const data = read<{ run_date: string; sources: Record<string, BiasSource> }>('data/calibration/bias.json');

/** The site's name for a source -> its entry in bias.json. */
const ID: Record<string, string> = {
  Manifold: 'manifold',
  Metaculus: 'metaculus',
  'AIRO, frontier AI models': 'airo',
  FutureSearch: 'futuresearch',
  'XPT superforecasters': 'xpt-supers',
  'XPT domain experts': 'xpt-experts',
  'LEAP expert panel': 'leap',
  'Metaculus Autocast': 'metaculus-autocast',
  'Prophet Arena': 'prophet-arena-ask',
};
export const biasId = (who: string) => ID[who];
export const biasOf = (who: string): BiasSource | undefined => data.sources[ID[who]];

/** What the pages' scripts need: every source in the headline with its figure and its two default factors, as the whole numbers the sliders use. */
export function biasData() {
  const m = load();
  return {
    sources: m.combined.votes.filter((v) => biasOf(v.who)).map((v) => { const a = biasOf(v.who)!.adjustment; return { who: v.who, id: biasId(v.who), raw: v.value, def: toI(a.low_prob.multiplier), defAi: toI(a.ai_domain.multiplier), age: -Math.log2(v.weight ?? 1) * m.meta.halfLifeYears }; }),
    comparisons: m.comparisons,
    halfLife: m.meta.halfLifeYears,
  };
}
export const biasDefaults = () => Object.fromEntries(biasData().sources.flatMap((s) => [[s.id, s.def], [`${s.id}+ai`, s.defAi]]));
/** A source's figure with its default factors applied, as every page shows it. */
export const byDefault = (who: string, p: number) => { const a = biasOf(who)?.adjustment; return a ? adj(p, toF(toI(a.low_prob.multiplier)) * toF(toI(a.ai_domain.multiplier))) : p; };
