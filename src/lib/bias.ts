// How each source's low forecasts have turned out, from data/calibration/bias.json, and the
// correction that follows for the sources that have one. Node only.
import { read, load } from './model';
import { adj, toF, toI } from './adjust';

export interface Bin { lo: number; hi: number; n: number | null; yes: number | null; mean_pred: number; obs: number; ci_lo: number | null; ci_hi: number | null; ratio: number; ratio_ci: [number, number] | null }
export interface Part {
  /** The line in log-odds: logit(true) = a + b * logit(forecast), after shrinkage. */
  llo?: { a: number; b: number };
  /** "measured", "measured: few resolved questions, prior-shrunk", "inferred", "inferred: pooled LLM forecasters" or "none". */
  basis: string;
  /** The curve's factor at a 2% forecast; the site uses the curve at each forecast's own level instead. */
  multiplier: number;
  /** The correction as a log-odds shift at fixed forecasts, joined linearly on the log-odds scale. */
  curve: { knots: number[]; delta: number[] };
  /** The forecast range the data covers. Outside it there is no correction. */
  support: [number, number] | null;
  pool_members?: [string, number][];
  /** false: tested on held-out questions it did not predict better than no correction, so the default is x1. */
  applied?: boolean;
  /** The held-out test: log-score gain per 1,000 questions and its standard error. */
  test?: { n: number; gain_per_1000: number; se_per_1000: number; z: number | null };
  interval: [number, number] | null;
  measured?: { value: number; ci: [number, number]; n?: number; yes?: number; n_ai?: number; yes_ai?: number };
  reasoning?: string[];
  citations?: { title: string; url: string }[];
}
export interface BiasSource {
  label: string;
  /** Whose resolved forecasts the chart and the line come from. */
  record?: string;
  ai_domain: { ai?: { bins?: Bin[] } | Bin[] | null };
  adjustment: { low_prob: Part; ai_domain: Part; combined_default: number; explain: { low_prob?: string; ai_domain?: string }; resolved_questions?: { question: string; forecast: number; outcome: number; ai: boolean }[]; resolved_amounts?: { question: string; forecast: number; actual: number; actual_text?: string }[] };
  low_prob: { lt10: (Bin & { ratio_ci: [number, number] }) | null; bins: Bin[]; points?: (Bin & { group: 'all' | 'ai' | 'non_ai' })[] };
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
export const sourceById = (id: string): BiasSource | undefined => data.sources[id];

const lg = (p: number) => { const q = Math.min(Math.max(p, 0.001), 0.999); return Math.log(q / (1 - q)); };
/** A part's log-odds shift at forecast p: its curve at that level, or 0 (no correction) outside the range its data covers. */
export function shiftAt(part: Part, p: number): number {
  if (!part.support || p < part.support[0] || p > part.support[1]) return 0;
  const x = lg(p), k = part.curve.knots.map(lg), d = part.curve.delta;
  if (x <= k[0]) return d[0];
  if (x >= k[k.length - 1]) return d[d.length - 1];
  let i = 0;
  while (k[i + 1] < x) i++;
  const t = (x - k[i]) / (k[i + 1] - k[i]);
  return d[i] * (1 - t) + d[i + 1] * t;
}
/** A part's factor on the odds at forecast p. */
export const factorAt = (part: Part, p: number) => Math.exp(shiftAt(part, p));
export const inRange = (part: Part, p: number) => !!part.support && p >= part.support[0] && p <= part.support[1];
export const biasOf = (who: string): BiasSource | undefined => data.sources[ID[who]];

/** What the pages' scripts need: every source in the headline with its figure and its two default factors, as the whole numbers the sliders use. */
export function biasData() {
  const m = load();
  return {
    sources: m.combined.votes.filter((v) => biasOf(v.who)).map((v) => { const a = biasOf(v.who)!.adjustment; return { who: v.who, id: biasId(v.who), raw: v.value, def: toI(factorAt(a.low_prob, v.value)), age: -Math.log2(v.weight ?? 1) * m.meta.halfLifeYears }; }),
    comparisons: m.comparisons,
    halfLife: m.meta.halfLifeYears,
  };
}
export const biasDefaults = () => Object.fromEntries(biasData().sources.map((s) => [s.id, s.def]));
/** A source's figure with its default factor applied, as every page shows it. */
export const byDefault = (who: string, p: number) => { const a = biasOf(who)?.adjustment; return a ? adj(p, toF(toI(factorAt(a.low_prob, p)))) : p; };
