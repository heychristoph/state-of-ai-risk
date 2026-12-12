// How each source's low forecasts have turned out, from data/calibration/bias.json, and the
// correction that follows for the sources that have one. Node only.
import { clamp, expit, logit } from '../engine/model';
import { pool, type Pooled, type Vote } from '../engine/pool';
import { read, load } from './model';
import { adj, toF, toI } from './adjust';

export interface Bin { lo: number; hi: number; n: number | null; yes: number | null; mean_pred: number; obs: number; ci_lo: number | null; ci_hi: number | null; ratio: number; ratio_ci: [number, number] | null }
export interface Curve { a: number; b: number; fit_on: { n: number; yes: number; clip: [number, number] } }
export interface BiasSource {
  label: string;
  low_prob: { lt10: (Bin & { ratio_ci: [number, number] }) | null; bins: Bin[]; note?: string };
  correction: Curve | null;
  citations: { title: string; url: string }[];
}
const data = read<{ run_date: string; sources: Record<string, BiasSource> }>('data/calibration/bias.json');
export const biasRun = data.run_date;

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

export const onCurve = (c: Curve, p: number) => expit(c.a + c.b * logit(clamp(p, c.fit_on.clip[0], c.fit_on.clip[1])));
/** A source's figure after its correction, or unchanged where it has none. */
export const corrected = (who: string, p: number) => { const c = biasOf(who)?.correction; return c ? onCurve(c, p) : p; };
export const correctVotes = <V extends { who: string; value: number }>(votes: V[]): V[] => votes.map((v) => ({ ...v, value: corrected(v.who, v.value) }));
export const correctedPool = (p: { votes: Vote[] }): Pooled => pool(correctVotes(p.votes));

const odds = (p: number) => p / (1 - p);
/** A source's default factor on its odds, as the whole number the slider uses: its curve read at its current figure, or x1. */
export const defaultOf = (who: string, p: number) => toI(odds(corrected(who, p)) / odds(p));
/** What the pages' scripts need: every source in the headline with its figure and default factor. */
export function biasData() {
  const m = load();
  return { sources: m.combined.votes.filter((v) => biasId(v.who)).map((v) => ({ who: v.who, id: biasId(v.who), raw: v.value, def: defaultOf(v.who, v.value) })), comparisons: m.comparisons };
}
/** A source's figure with its default factor applied, as every page shows it. */
export const byDefault = (who: string, p: number) => adj(p, toF(defaultOf(who, p)));
