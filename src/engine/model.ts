// The step model. Plain TypeScript with no dependencies: the site build, the scripts and the
// browser all run this same file.
//
// Each path is a chain of steps. A step has one number: the chance that it holds within the
// window, given every step above it. A path's chance is the product of its steps. The total is the
// chance that at least one path completes: see `between`.

export interface Row { key: string; family: string; value: number; sameAs?: string }
export interface Result {
  /** The chance that at least one path completes, with the two bounds it sits between. */
  total: number;
  low: number;
  high: number;
  families: Record<string, number>;
}

export const logit = (p: number) => Math.log(p / (1 - p));
export const expit = (x: number) => 1 / (1 + Math.exp(-x));
export const clamp = (p: number, lo = 0.0005, hi = 0.9995) => Math.min(hi, Math.max(lo, p));

export function run(rows: Row[]): Result {
  const byKey = new Map(rows.map((r) => [r.key, r]));
  const families: Record<string, number> = {};
  for (const r of rows) {
    const src = r.sameAs ? byKey.get(r.sameAs) : r;
    if (!src) throw new Error(`${r.key}: sameAs ${r.sameAs} not found`);
    families[r.family] = (families[r.family] ?? 1) * src.value;
  }
  return { ...between(Object.values(families)), families };
}

/**
 * The chance that at least one path completes, when nothing is assumed about how the paths depend
 * on each other. It cannot be below the largest path (they all happen together) or above their
 * sum (they never overlap). The figure is the geometric midpoint of those two bounds.
 */
export function between(families: number[]): { total: number; low: number; high: number } {
  const low = Math.max(...families), high = Math.min(1, families.reduce((a, b) => a + b, 0));
  return { total: Math.sqrt(low * high), low, high };
}

/** Percent with two significant figures: 2.5%, 0.73%, 0.048%. */
export function pct(p: number, digits = 2): string {
  const v = Number((p * 100).toPrecision(12));
  if (v === 0) return '0%';
  if (v >= 99.5) return '>99%';
  const d = Math.max(0, digits - 1 - Math.floor(Math.log10(Math.abs(v))));
  return `${v.toFixed(Math.min(d, 4))}%`;
}
