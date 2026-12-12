import { pct } from '../engine/model';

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

// One log scale for the chart's axis and every source row: the same bounds and ticks.
export const FAMILY_MIN = 0.0001, FAMILY_MAX = 0.3;
export const familyX = (p: number) => clamp01((Math.log10(p) - Math.log10(FAMILY_MIN)) / (Math.log10(FAMILY_MAX) - Math.log10(FAMILY_MIN)));
export const FAMILY_TICKS = [0.0001, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3];
const clamp01 = (v: number) => Math.min(1, Math.max(0, v));
export const tick = (p: number) => `${Number((p * 100).toPrecision(2))}%`;
