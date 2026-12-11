// How a row moves. A row's current range is its baseline plus every applied log entry, in order.
// Nothing else changes a row, so the log is a complete account of every figure on the site.
//
// Three kinds of entry:
//   evidence    a dated source bearing on the row. It moves the row by a fixed step in log-odds,
//               set by its strength, up or down. The size is the same for every row and every day.
//   resolution  a 12-month question resolved. The row moves by the amount registered with the
//               question before the answer was known.
//   revision    a person sets a new range, with a reason. The only way to change a row's width.
import { clamp, logit, moveTo, shift, type Range } from './model';
import type { Entry, Question, Strength } from './types';

/** Log-odds moved by one piece of evidence. A strong item multiplies the odds by about 1.65. */
export const STRENGTH: Record<Strength, number> = { weak: 0.1, moderate: 0.25, strong: 0.5 };
/** The most a row may move on evidence in one day, in log-odds. */
export const DAILY_CAP = 0.5;

/**
 * The row's best guess if the question resolves no. Not a free choice: it is the value that makes
 * today's best guess the average of the two outcomes, weighted by our chance of yes.
 */
export function ifNo(best: number, q: Question): number {
  return (best - q.chance * q.ifYes) / (1 - q.chance);
}

/** Log-odds the row moves when its question resolves, fixed against the baseline. */
export function resolutionDelta(baseline: Range, q: Question, outcome: 'yes' | 'no'): number {
  const to = outcome === 'yes' ? q.ifYes : ifNo(baseline.best, q);
  return logit(clamp(to)) - logit(clamp(baseline.best));
}

export function entryDelta(e: Entry, baseline: Range, q: Question | null): number {
  if (e.kind === 'evidence') return (e.direction === 'down' ? -1 : 1) * STRENGTH[e.strength ?? 'weak'];
  if (e.kind === 'resolution' && q && e.outcome) return resolutionDelta(baseline, q, e.outcome);
  return 0;
}

export interface Applied { entry: Entry; before: Range; after: Range }
export interface Current { range: Range; trail: Applied[]; resolved?: 'yes' | 'no' }

/**
 * @param entries the applied entries that bear on this row: evidence and revisions logged against
 * it, and the resolution of its question.
 */
export function current(baseline: Range, q: Question | null, entries: Entry[]): Current {
  let range = baseline;
  let resolved: 'yes' | 'no' | undefined;
  const trail: Applied[] = [];
  const ordered = [...entries].filter((e) => e.status === 'applied').sort((a, b) => a.date.localeCompare(b.date) || a.id.localeCompare(b.id));
  for (const entry of ordered) {
    const before = range;
    if (entry.kind === 'revision' && entry.to) range = entry.to;
    else range = shift(range, entryDelta(entry, baseline, q));
    if (entry.kind === 'resolution') resolved = entry.outcome;
    trail.push({ entry, before, after: range });
  }
  return { range, trail, resolved };
}

/** Brier score of our registered chance against the outcome: 0 is perfect, 0.25 is a coin flip. */
export const brier = (chance: number, outcome: 'yes' | 'no') => (chance - (outcome === 'yes' ? 1 : 0)) ** 2;

export { moveTo };
