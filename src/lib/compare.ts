// Real-world odds to set beside a probability. Works in Node and in the browser.
// Each entry in data/comparisons.json is a measured frequency with its source. The one shown is the
// nearest in log-odds.
export interface Comparison { p: number; text: string; span: string; source: string; url: string; accessed: string }

const lo = (p: number) => Math.log(p / (1 - p));

/** The entry nearest in log-odds. The library is dense from 0.01% to 10%; outside that range nothing is close enough to say. */
export function nearest(list: Comparison[], p: number): Comparison | null {
  if (!(p > 0 && p < 1) || !list.length) return null;
  const d = (c: Comparison) => Math.abs(lo(c.p) - lo(p));
  const pick = list.reduce((a, b) => (d(b) < d(a) ? b : a));
  return d(pick) <= 0.25 ? pick : null;
}

/** "about as likely as a US birth being twins" */
export const likeText = (c: Comparison | null) => (c ? `About as likely as ${c.text}` : '');
