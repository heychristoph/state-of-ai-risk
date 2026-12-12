export type Group = 'control' | 'power' | 'destruction';

export interface Step {
  id: string;
  name: string;
  text: string;
  /** The default: the chance the step holds within the window, given the steps above. Null when the step is the same step as another (`sameAs`). */
  value: number | null;
  /** Why the default is what it is. */
  why: string;
  /** The day the default was last changed. */
  updated?: string;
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
  /** What it bears on: "headline". */
  maps: string[];
  trust: 'fair' | 'thin' | 'not-a-level' | 'context';
  note: string;
  /** The last year the forecast covers: "by 2050" and "before 2051" are both 2050. */
  by?: number;
  /** Where it counts as an independent vote: "headline". Elsewhere it is context. */
  pool?: string[];
  event?: string;
  /** The source's own spread around its value, where it publishes one. */
  low?: number;
  high?: number;
  /** Play money traded on a market, in mana. */
  volume?: number;
}

/** One day's headline: the outside sources, averaged. */
export interface Reading {
  date: string;
  combined: { value: number; low: number; high: number; votes: { who: string; value: number; /** The vote's weight where an old forecast counts less than 1. */ w?: number }[] };
  /** True for readings rebuilt after the fact. */
  reconstructed?: boolean;
}
