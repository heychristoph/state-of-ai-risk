// Pooling outside forecasts. Plain TypeScript, no dependencies.
//
// Each source gets one vote. The sources are not independent of each other: several read the
// same evidence and cite each other. Votes are averaged in log-odds (the geometric mean of odds), which is the
// standard way to combine probability forecasts. Several questions from one source are averaged
// into that source's single vote first, so no source counts twice.
//
// A vote loses weight with age: after one half-life it counts half, after two a quarter.
//
// Sources forecast to fixed years (2030, 2050, 2100), and the site reports a rolling window. A
// source's figures are read at the window's end by drawing its cumulative hazard as straight lines
// between the years it gives. A source with a single year borrows the average time shape of the
// sources that give several.
import { clamp, expit, logit } from './model';

export interface Vote {
  /** The source, for example "Metaculus". One vote per source. */
  who: string;
  value: number;
  /** True for this site's own estimate. */
  ours?: boolean;
  /** Ids of the forecasts behind the vote. */
  from: string[];
  /** How much the vote counts, 1 when fresh: it halves with every half-life of the forecast's age. Unset = 1. */
  weight?: number;
}
export interface Pooled { value: number; low: number; high: number; votes: Vote[] }

/** The geometric mean of odds. */
export function pool(votes: Vote[]): Pooled {
  const total = votes.reduce((a, v) => a + (v.weight ?? 1), 0);
  const value = expit(votes.reduce((a, v) => a + (v.weight ?? 1) * logit(clamp(v.value, 1e-6, 1 - 1e-6)), 0) / total);
  return { value, low: Math.min(...votes.map((v) => v.value)), high: Math.max(...votes.map((v) => v.value)), votes };
}

/** One source's vote from several of its questions: their mean in log-odds. */
export function sourceVote(who: string, items: { id: string; value: number }[]): Vote {
  const m = items.reduce((a, b) => a + logit(clamp(b.value, 1e-6, 1 - 1e-6)), 0) / items.length;
  return { who, value: expit(m), from: items.map((i) => i.id) };
}

export interface Point { /** Decimal year the forecast runs to. */ t: number; p: number }
export interface Curve { who: string; /** Decimal year the forecast was made: no risk has accrued before it. */ made: number; points: Point[]; from: string[] }

const H = (p: number) => -Math.log(1 - Math.min(p, 0.999999));

/** Cumulative hazard at year t: straight lines from zero at `made` through each point, never falling. */
function hazardAt(c: Curve, t: number): number {
  const pts = [{ t: c.made, h: 0 }, ...[...c.points].sort((a, b) => a.t - b.t).map((p) => ({ t: p.t, h: H(p.p) }))];
  for (let i = 1; i < pts.length; i++) pts[i].h = Math.max(pts[i].h, pts[i - 1].h);
  if (t <= pts[0].t) return 0;
  for (let i = 1; i < pts.length; i++) {
    if (t <= pts[i].t) return pts[i - 1].h + ((pts[i].h - pts[i - 1].h) * (t - pts[i - 1].t)) / (pts[i].t - pts[i - 1].t);
  }
  // Past the last year given: continue at the last segment's rate.
  const a = pts[pts.length - 2], b = pts[pts.length - 1];
  return b.h + ((b.h - a.h) * (t - b.t)) / (b.t - a.t);
}

/** Chance of the event between `now` and `end`, given it has not happened by `now`. */
export function windowChance(c: Curve, now: number, end: number): number {
  return 1 - Math.exp(-(hazardAt(c, end) - hazardAt(c, now)));
}

/**
 * Each curve read over the window. Curves with one year are scaled by the average share of hazard
 * that the multi-year curves place inside the window, relative to that same year.
 */
export function readCurves(curves: Curve[], now: number, end: number): Vote[] {
  const multi = curves.filter((c) => c.points.length > 1);
  const share = (t: number) => {
    const rs = multi.map((c) => (hazardAt(c, end) - hazardAt(c, now)) / Math.max(hazardAt(c, t) - hazardAt(c, now), 1e-12)).filter((r) => Number.isFinite(r) && r > 0);
    return rs.length ? Math.exp(rs.reduce((a, b) => a + Math.log(b), 0) / rs.length) : (end - now) / (t - now);
  };
  return curves.map((c) => {
    if (c.points.length > 1) return { who: c.who, value: windowChance(c, now, end), from: c.from };
    const p = c.points[0];
    return { who: c.who, value: 1 - Math.exp(-H(p.p) * Math.min(1, share(p.t))), from: c.from };
  });
}

/** 2026-12-11 -> 2026.94 */
export const decimalYear = (iso: string) => {
  const y = Number(iso.slice(0, 4));
  return y + (Date.parse(iso + 'T00:00:00Z') - Date.UTC(y, 0, 1)) / (Date.UTC(y + 1, 0, 1) - Date.UTC(y, 0, 1));
};
