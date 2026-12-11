import type { Range } from './model';

export type Status = 'not-seen' | 'early-signs' | 'observed';
export type Group = 'control' | 'power' | 'destruction';

/** A yes-or-no question that resolves within 12 months, registered before the answer is known. */
export interface Question {
  /** Set when this row uses another row's question: that row's key. */
  ref?: string;
  text: string;
  /** ISO date by which it resolves. */
  resolves: string;
  /** Our chance of yes, fixed at registration. Used to score us afterwards. */
  chance: number;
  /** The row's best guess if the answer is yes, fixed at registration. */
  ifYes: number;
  effect: 'raises' | 'lowers';
}

export interface Step {
  id: string;
  name: string;
  text: string;
  mechanisms: string[];
  /** What kind of evidence bears on this row. */
  evidence: string;
  status: Status;
  /** Null when the row is the same row as another (`sameAs`). */
  baseline: Range | null;
  why: string;
  question: Question | null;
  driver?: string;
  sameAs?: string;
  /** The family's end state, where it carries a chance of its own. */
  endState?: boolean;
}

export interface Family {
  id: string;
  name: string;
  short: string;
  group: Group;
  /** Scenarios of this family among the 95 in the review. */
  scenarios: number;
  order: number;
  summary: string;
  /** The end state, where it follows from the last step and carries no chance of its own. */
  end: { id: string; text: string } | null;
  steps: Step[];
}

export type Strength = 'weak' | 'moderate' | 'strong';

/** One line of the log. Everything that ever moves a row is one of these. */
export interface Entry {
  id: string;
  /** The day it was logged. */
  date: string;
  /** The row it bears on, as family.step. For a resolution: the row that owns the question. */
  step: string;
  kind: 'evidence' | 'resolution' | 'revision';
  title: string;
  url: string;
  publisher: string;
  /** The day the source was published. */
  published: string;
  /** What it shows and why it bears on this row, in plain words. */
  summary: string;
  /** evidence: which way and how hard. */
  direction?: 'up' | 'down';
  strength?: Strength;
  /** resolution: how the question came out. */
  outcome?: 'yes' | 'no';
  /** revision: the new range, set by a person, with the reason. */
  to?: Range;
  reason?: string;
  /** Who logged it: a model id, or "human:<handle>". */
  by: string;
  status: 'applied' | 'proposed' | 'rejected';
  reviewedBy?: string;
}

export interface Driver { id: string; name: string; text: string }

export interface OutsideForecast {
  id: string;
  source: 'manifold' | 'metaculus' | 'kalshi' | 'airo' | 'panel' | 'bot';
  who: string;
  title: string;
  url: string;
  /** Platform id used by the importer: a Manifold slug, a Metaculus question id, a Kalshi ticker. */
  ref?: string;
  value: number | null;
  n: string;
  /** The day the value was read. */
  read: string;
  /** Rows it bears on, or "headline". */
  maps: string[];
  trust: 'fair' | 'thin' | 'not-a-level' | 'context';
  note: string;
  /** The last year the forecast covers: "by 2050" and "before 2051" are both 2050. */
  by?: number;
  /** Where it counts as an independent vote: row keys, or "headline". Elsewhere it is context. */
  pool?: string[];
  event?: string;
  /** The source's own spread around its value, where it publishes one. */
  low?: number;
  high?: number;
  /** Play money traded on a market, in mana. */
  volume?: number;
}

export interface Reading {
  date: string;
  mean: number;
  p5: number;
  p25: number;
  p50: number;
  p75: number;
  p95: number;
  /** Product of best guesses. */
  point: number;
  families: Record<string, { mean: number; p5: number; p95: number }>;
  /** Short hash of every input the reading was computed from. */
  inputs: string;
  /** The published headline: independent forecasters and the step model, pooled. */
  combined?: { value: number; low: number; high: number; votes: { who: string; value: number; ours?: boolean }[] };
  /** True for readings rebuilt after the fact. */
  reconstructed?: boolean;
}
