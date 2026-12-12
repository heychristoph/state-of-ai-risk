// The visitor's own bias correction: one factor per source, multiplied into its odds. Runs in the
// browser. The settings stay in this browser and in the link the visitor shares.
import { expit, logit } from '../engine/model';

/** Every source that can be corrected, in a fixed order: a share link names a source by its place here. Only ever add to the end. */
const IDS = ['manifold', 'metaculus', 'airo', 'futuresearch', 'xpt-supers', 'xpt-experts', 'leap', 'metaculus-autocast', 'prophet-arena-ask'];
/** A source has two factors: its id is the one for low forecasts, its id + "+ai" the one for AI questions. */
export const SOURCES = [...IDS, ...IDS.map((id) => `${id}+ai`)];
/** A source's whole factor: both of its factors multiplied, each the visitor's or the default. */
export const factorOf = (id: string, f: Record<string, number>, defaults: Record<string, number>) => toF(f[id] ?? defaults[id] ?? ONE) * toF(f[`${id}+ai`] ?? defaults[`${id}+ai`] ?? ONE);

// A factor is stored as a whole number: 2000 is x1, every 1000 is a factor of ten.
export const ONE = 2000, MIN_I = 1000, MAX_I = 3000;
export const toF = (i: number) => 10 ** ((i - ONE) / 1000);
export const toI = (f: number) => Math.min(MAX_I, Math.max(MIN_I, Math.round(ONE + 1000 * Math.log10(f))));
/** A probability with its odds multiplied by f. */
export const adj = (p: number, f: number) => (f === 1 ? p : expit(logit(Math.min(Math.max(p, 1e-6), 1 - 1e-6)) + Math.log(f)));
/** The average in log-odds, each vote weighted. */
export function poolOf(values: number[], weights?: number[]): number {
  let s = 0, w = 0;
  values.forEach((v, i) => { const k = weights?.[i] ?? 1; s += k * logit(Math.min(Math.max(v, 1e-6), 1 - 1e-6)); w += k; });
  return expit(s / w);
}
export const times = (f: number) => `×${Number(f.toPrecision(2))}`;

const KEY = 'stateofairisk:bias';
/** Half-life bounds, in tenths of a year: half a year to twenty. */
export const MIN_H = 5, MAX_H = 200;
/** A vote's weight: it halves with every half-life of the forecast's age. */
export const weightOf = (ageYears: number, halfLifeYears: number) => 0.5 ** (Math.max(0, ageYears) / halfLifeYears);
export interface Settings { /** "Correct for bias" is switched on. */ on: boolean; /** The visitor's half-life for old forecasts, in tenths of a year. Unset = the site's. */ h?: number; /** Factor key -> the visitor's setting, only where they moved it. */ f: Record<string, number> }
export function settings(): Settings {
  try {
    const s = JSON.parse(localStorage.getItem(KEY) ?? '{}') as Partial<Settings>;
    const f: Record<string, number> = {};
    for (const [k, v] of Object.entries(s.f ?? {})) if (SOURCES.includes(k) && Number.isInteger(v) && v >= MIN_I && v <= MAX_I) f[k] = v;
    return { on: s.on === true, f, ...(Number.isInteger(s.h) && s.h! >= MIN_H && s.h! <= MAX_H ? { h: s.h } : {}) };
  } catch { return { on: false, f: {} }; }
}
export function keep(s: Settings) {
  try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private mode */ }
}

const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
/**
 * The settings as a piece of a share link: "~b", 1 or 0 for the switch, then three characters per
 * source (which source, and its factor), then "." and two characters for the half-life if the
 * visitor set one. Every source is written, moved or not, so the link gives
 * the same result after a default changes.
 */
export const pack = (s: Settings, defaults: Record<string, number>) =>
  `~b${s.on ? 1 : 0}${Object.keys(defaults).filter((id) => SOURCES.includes(id)).map((id) => { const i = s.f[id] ?? defaults[id]; return B64[SOURCES.indexOf(id)] + B64[Math.floor(i / 64)] + B64[i % 64]; }).join('')}${s.h ? `.${B64[Math.floor(s.h / 64)]}${B64[s.h % 64]}` : ''}`;
/** Reads that piece out of a link's hash, or null if the hash has none. */
export function unpack(hash: string, defaults: Record<string, number>): Settings | null {
  const m = /~b([01])((?:[A-Za-z0-9_-]{3})*)(?:\.([A-Za-z0-9_-]{2}))?/.exec(hash);
  if (!m) return null;
  const f: Record<string, number> = {};
  for (let k = 0; k < m[2].length; k += 3) {
    const id = SOURCES[B64.indexOf(m[2][k])], i = B64.indexOf(m[2][k + 1]) * 64 + B64.indexOf(m[2][k + 2]);
    if (id && id in defaults && i >= MIN_I && i <= MAX_I && i !== defaults[id]) f[id] = i;
  }
  const h = m[3] ? B64.indexOf(m[3][0]) * 64 + B64.indexOf(m[3][1]) : 0;
  return { on: m[1] === '1', f, ...(h >= MIN_H && h <= MAX_H ? { h } : {}) };
}
