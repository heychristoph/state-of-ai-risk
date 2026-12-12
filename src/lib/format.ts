import { pct } from '../engine/model';
import type { Group } from '../engine/types';

export { pct };

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
/** 2026-12-11 -> 11 December 2026 */
export function longDate(iso: string): string {
  const [y, m, d] = iso.split('-').map(Number);
  return `${d} ${MONTHS[m - 1]} ${y}`;
}
/** 2026-12-11 -> 11 Dec */
export function shortDate(iso: string, year = false): string {
  const [y, m, d] = iso.split('-').map(Number);
  return `${d} ${MONTHS[m - 1].slice(0, 3)}${year ? ' ' + y : ''}`;
}
export const addDays = (iso: string, n: number) => new Date(Date.parse(iso + 'T00:00:00Z') + n * 864e5).toISOString().slice(0, 10);
export const daysBetween = (a: string, b: string) => Math.round((Date.parse(b + 'T00:00:00Z') - Date.parse(a + 'T00:00:00Z')) / 864e5);

export const GROUPS: { id: Group; name: string; text: string }[] = [
  { id: 'control', name: 'Control passes to AI systems', text: 'People permanently lose the ability to direct the future, to systems that take it or are handed it.' },
  { id: 'power', name: 'Control passes to a narrow group', text: 'A small group of people holds power permanently, and nobody else can change it.' },
  { id: 'destruction', name: 'Destruction without recovery', text: 'A technology or a war that humanity does not come back from.' },
];

/** "1 in 40" for a probability. */
export function oneIn(p: number): string {
  const n = 1 / p;
  const r = n >= 1000 ? Math.round(n / 100) * 100 : n >= 100 ? Math.round(n / 10) * 10 : n >= 20 ? Math.round(n / 5) * 5 : Math.round(n);
  return `1 in ${r.toLocaleString('en-US')}`;
}

// One log scale for the chart's axis and every source row: the same bounds and ticks.
export const FAMILY_MIN = 0.0001, FAMILY_MAX = 0.1;
export const familyX = (p: number) => clamp01((Math.log10(p) - Math.log10(FAMILY_MIN)) / (Math.log10(FAMILY_MAX) - Math.log10(FAMILY_MIN)));
export const FAMILY_TICKS = [0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03, 0.1];
const clamp01 = (v: number) => Math.min(1, Math.max(0, v));
export const tick = (p: number) => `${Number((p * 100).toPrecision(2))}%`;
