// Real-world odds to set beside a probability. Works in Node and in the browser.
// Each entry in data/comparisons.json is a measured frequency with its source. The one shown is the
// nearest in log-odds. An entry over the preferred time span wins when it is nearly as close.
export interface Comparison { p: number; text: string; span: string; source: string; url: string }

const lo = (p: number) => Math.log(p / (1 - p));

export function nearest(list: Comparison[], p: number, span?: string): Comparison | null {
  if (!(p > 0 && p < 1) || !list.length) return null;
  const d = (c: Comparison) => Math.abs(lo(c.p) - lo(p));
  const best = list.reduce((a, b) => (d(b) < d(a) ? b : a));
  const same = span ? list.filter((c) => c.span === span) : [];
  const alt = same.length ? same.reduce((a, b) => (d(b) < d(a) ? b : a)) : null;
  const pick = alt && d(alt) <= d(best) + 0.2 ? alt : best;
  // Further than a factor of about 1.6 in odds is not a comparison worth making.
  return d(pick) <= 0.47 ? pick : null;
}

/** "about as likely as a US birth being twins" */
export const likeText = (c: Comparison | null) => (c ? `About as likely as ${c.text}` : '');
