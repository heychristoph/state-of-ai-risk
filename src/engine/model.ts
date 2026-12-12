// The model. Plain TypeScript with no dependencies: the site build, the scripts and the browser
// all run this same file.
//
// Each family is a chain of rows (premises, then steps). A row has a chance that it holds within the
// window, given every row above it: a best guess with a low and a high, read as a 90% range. A
// family's chance is the product of its rows. The total is the chance that at least one family
// completes: see `between`.
//
// Uncertainty: every row is drawn from its range (two-sided normal in log-odds), the chains are
// multiplied, and this is repeated. Rows that depend on the same thing are drawn together: rows
// with the same `driver` share part of their draw (correlation RHO), and a row marked `sameAs` is
// the very same row as another and uses its draw unchanged.

export interface Range { best: number; low: number; high: number }
export interface Row { key: string; family: string; range: Range; driver?: string; sameAs?: string }
export interface Stat { mean: number; p5: number; p25: number; p50: number; p75: number; p95: number }
export interface Result {
  total: Stat;
  families: Record<string, Stat>;
  /** Product of best guesses, no sampling. */
  point: { total: number; families: Record<string, number> };
}

export const RHO = 0.7;
export const DRAWS = 40_000;
export const SEED = 20261211;
const Z90 = 1.6448536269514722;

export const logit = (p: number) => Math.log(p / (1 - p));
export const expit = (x: number) => 1 / (1 + Math.exp(-x));
export const clamp = (p: number, lo = 0.0005, hi = 0.9995) => Math.min(hi, Math.max(lo, p));

/** Moves a whole range by `delta` in log-odds. */
export function shift(r: Range, delta: number): Range {
  const f = (p: number) => clamp(expit(logit(clamp(p)) + delta));
  return { best: f(r.best), low: f(r.low), high: f(r.high) };
}

/** Moves a range so that its best guess lands on `to`, keeping its width in log-odds. */
export function moveTo(r: Range, to: number): Range {
  return shift(r, logit(clamp(to)) - logit(clamp(r.best)));
}

// Deterministic random numbers, so the same inputs always give the same figures.
function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function normals(n: number, rand: () => number): Float64Array {
  const out = new Float64Array(n);
  for (let i = 0; i < n; i += 2) {
    const u = Math.max(rand(), 1e-12), v = rand();
    const r = Math.sqrt(-2 * Math.log(u)), a = 2 * Math.PI * v;
    out[i] = r * Math.cos(a);
    if (i + 1 < n) out[i + 1] = r * Math.sin(a);
  }
  return out;
}

function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

function stat(x: Float64Array): Stat {
  const s = Float64Array.from(x).sort();
  const q = (p: number) => s[Math.min(s.length - 1, Math.floor(p * s.length))];
  let sum = 0;
  for (let i = 0; i < x.length; i++) sum += x[i];
  return { mean: sum / x.length, p5: q(0.05), p25: q(0.25), p50: q(0.5), p75: q(0.75), p95: q(0.95) };
}

export interface Options { draws?: number; seed?: number; rho?: number }

export function run(rows: Row[], opts: Options = {}): Result {
  const n = opts.draws ?? DRAWS, seed = opts.seed ?? SEED, rho = opts.rho ?? RHO;
  // Every stream of random numbers is keyed by name, so adding or editing one row leaves the draws
  // of every other row unchanged. A change in the result is then a change in the inputs.
  const stream = (name: string) => normals(n, mulberry32(seed ^ hash(name)));
  const drivers = new Map<string, Float64Array>();
  const driver = (d: string) => drivers.get(d) ?? (drivers.set(d, stream('driver:' + d)), drivers.get(d)!);
  const byKey = new Map(rows.map((r) => [r.key, r]));
  const zs = new Map<string, Float64Array>();
  const zOf = (r: Row): Float64Array => {
    const src = r.sameAs ? byKey.get(r.sameAs) : undefined;
    if (r.sameAs && !src) throw new Error(`${r.key}: sameAs ${r.sameAs} not found`);
    if (src) return zOf(src);
    let z = zs.get(r.key);
    if (z) return z;
    z = stream('row:' + r.key);
    if (r.driver && rho > 0) {
      const c = driver(r.driver), a = Math.sqrt(rho), b = Math.sqrt(1 - rho);
      for (let i = 0; i < n; i++) z[i] = a * c[i] + b * z[i];
    }
    zs.set(r.key, z);
    return z;
  };

  const families: Record<string, Float64Array> = {};
  const point: Record<string, number> = {};
  for (const r of rows) {
    const src = r.sameAs ? byKey.get(r.sameAs)! : r;
    if (r.sameAs && !src) throw new Error(`${r.key}: sameAs ${r.sameAs} not found`);
    const { best, low, high } = src.range;
    const m = logit(clamp(best)), sl = (m - logit(clamp(low))) / Z90, sh = (logit(clamp(high)) - m) / Z90;
    const z = zOf(r);
    const f = (families[r.family] ??= new Float64Array(n).fill(1));
    for (let i = 0; i < n; i++) f[i] *= expit(m + z[i] * (z[i] < 0 ? sl : sh));
    point[r.family] = (point[r.family] ?? 1) * best;
  }
  const out: Record<string, Stat> = {};
  for (const [id, f] of Object.entries(families)) out[id] = stat(f);
  return { total: between(Object.values(out).map((s) => s.mean)), families: out, point: { total: between(Object.values(point)).mean, families: point } };
}

/**
 * The chance that at least one family completes, when nothing is assumed about how the families
 * depend on each other. It cannot be below the largest family (they all happen together) or above
 * their sum (they never overlap). The figure is the geometric midpoint of those two bounds; p5 and
 * p95 carry the bounds themselves.
 */
export function between(families: number[]): Stat {
  const low = Math.max(...families), high = Math.min(1, families.reduce((a, b) => a + b, 0));
  const mid = Math.sqrt(low * high);
  return { mean: mid, p5: low, p25: mid, p50: mid, p75: mid, p95: high };
}

export interface Sensitivity { key: string; atLow: number; atHigh: number; swing: number }

/**
 * How far the headline moves when one row is pinned to its low or its high while everything else
 * keeps its range. The same draws are used throughout, so differences come from the row alone.
 */
export function sensitivity(rows: Row[], opts: Options = {}): Sensitivity[] {
  const o = { ...opts, draws: opts.draws ?? 8_000 };
  const pin = (key: string, v: number) => run(rows.map((r) => (r.key === key ? { ...r, range: { best: v, low: v, high: v } } : r)), o).total.mean;
  return rows
    .filter((r) => !r.sameAs)
    .map((r) => {
      const atLow = pin(r.key, r.range.low), atHigh = pin(r.key, r.range.high);
      return { key: r.key, atLow, atHigh, swing: atHigh - atLow };
    })
    .sort((a, b) => b.swing - a.swing);
}

/** Percent with two significant figures: 2.5%, 0.73%, 0.048%. */
export function pct(p: number, digits = 2): string {
  const v = p * 100;
  if (v === 0) return '0%';
  if (v >= 99.5) return '>99%';
  const d = Math.max(0, digits - 1 - Math.floor(Math.log10(Math.abs(v))));
  return `${v.toFixed(Math.min(d, 4))}%`;
}
