// A visitor who changed steps sees their own total on the report and Nuclear pages: in the
// "Your model" row and on the chart's green dot.
import { run, pct, type Row } from '../engine/model';
import { FAMILY_MAX, FAMILY_MIN, familyX } from '../lib/format';
const { rows, store = 'stateofairisk:mine' } = JSON.parse(document.getElementById('own-data')!.textContent!) as { rows: Row[]; /** The localStorage key of the step model shown: the AI one by default. */ store?: string };
let mine: Record<string, number> = {};
try { mine = JSON.parse(localStorage.getItem(store) ?? '{}'); } catch { /* nothing stored */ }
const ok = (r: Row) => !r.sameAs && mine[r.key] > 0 && mine[r.key] < 1;
if (rows.some(ok)) {
  const res = run(rows.map((r) => (ok(r) ? { ...r, value: mine[r.key] } : r)));
  const x = (p: number) => `${(familyX(p) * 100).toFixed(2)}%`;
  const live = (key: string, v: number, low = v, high = v) => {
    document.querySelectorAll(`[data-live="${key}"]`).forEach((el) => (el.textContent = pct(v)));
    for (const lane of document.querySelectorAll<HTMLElement>(`[data-live-lane="${key}"]`)) {
      lane.querySelector<HTMLElement>('.at')!.style.left = x(v);
      const r = lane.querySelector<HTMLElement>('.r90')!;
      r.style.left = x(low); r.style.width = `${((familyX(high) - familyX(low)) * 100).toFixed(2)}%`;
    }
  };
  live('total', res.total, res.low, res.high);
  for (const [id, v] of Object.entries(res.families)) live(id, v);
  document.querySelectorAll('[data-live-low]').forEach((el) => (el.textContent = pct(res.low)));
  document.querySelectorAll('[data-live-high]').forEach((el) => (el.textContent = pct(res.high)));
  // The chart's dot and its name move to the same value, on the chart's own scale.
  const frac = 1 - (Math.log(Math.min(Math.max(res.total, FAMILY_MIN), FAMILY_MAX)) - Math.log(FAMILY_MIN)) / (Math.log(FAMILY_MAX) - Math.log(FAMILY_MIN));
  for (const dot of document.querySelectorAll<SVGCircleElement>('.own-dot')) {
    const svg = dot.ownerSVGElement!, to = Number(dot.dataset.top) + frac * Number(dot.dataset.span);
    dot.setAttribute('cy', String(to));
    (svg.closest('figure') as HTMLElement).dataset.own = String(res.total);
    // Its name takes the free place nearest the dot, clear of the other names.
    const label = svg.querySelector<SVGTextElement>('[data-end="own"]')!;
    const taken = [...svg.querySelectorAll<SVGTextElement>('text.end:not(.own)')].map((t) => Number(t.getAttribute('y')));
    const free = (y: number) => taken.every((t) => Math.abs(t - y) >= 13);
    let y = to + 4;
    for (let d = 0; d < 80 && !free(y); d++) y = free(to + 4 - d) ? to + 4 - d : free(to + 4 + d) ? to + 4 + d : y;
    label.setAttribute('y', String(y));
  }
}
