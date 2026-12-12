// The "Correct for bias" switch. On, every source row, the headline and the chart are recomputed
// with each source's factor: the default from the Bias page, or the visitor's own. The choice is
// kept in this browser, so it holds across pages.
import { pct } from '../engine/model';
import { adj, factorOf, keep, poolOf, settings, unpack, weightOf } from '../lib/adjust';
import { likeText, nearest, type Comparison } from '../lib/compare';
import { familyX } from '../lib/format';

type Data = { sources: { who: string; id: string; raw: number; def: number; defAi: number; age: number }[]; comparisons: Comparison[]; halfLife: number };
const data = JSON.parse(document.getElementById('bias-data')!.textContent!) as Data;
const defaults = Object.fromEntries(data.sources.flatMap((s) => [[s.id, s.def], [`${s.id}+ai`, s.defAi]]));
// A shared link's settings win over what is stored.
const linked = unpack(location.hash, defaults);
if (linked) { keep(linked); if (!document.getElementById('model-data')) history.replaceState(null, '', location.pathname); }
const s = settings();
const box = document.getElementById('bias') as HTMLInputElement;
box.checked = s.on;
const factor = (id: string) => (s.on ? factorOf(id, s.f, defaults) : 1);

function apply() {
  for (const row of document.querySelectorAll<HTMLElement>('[data-bias-row]')) {
    const raw = Number(row.dataset.raw), v = adj(raw, factor(row.dataset.biasRow!));
    row.dataset.now = String(v);
    const num = row.querySelector(':scope > .num')!;
    num.querySelector('b')!.textContent = pct(v);
    num.querySelector('s')!.hidden = pct(v) === pct(raw);
    // The strip keeps the original as a hollow dot, joined to the corrected one.
    const lane = row.querySelector<HTMLElement>(':scope > .lane');
    if (lane) {
      const a = familyX(raw) * 100, b = familyX(v) * 100, moved = pct(v) !== pct(raw);
      let was = lane.querySelector<HTMLElement>('.was');
      if (!was) { was = document.createElement('span'); was.className = 'was'; was.style.left = `${a.toFixed(2)}%`; lane.insertBefore(was, lane.querySelector('.at')); }
      was.hidden = !moved;
      lane.querySelector<HTMLElement>('.at')!.style.left = `${b.toFixed(2)}%`;
      const link = lane.querySelector<HTMLElement>('.r90')!;
      link.style.left = `${Math.min(a, b).toFixed(2)}%`; link.style.width = `${Math.abs(a - b).toFixed(2)}%`;
    }
  }
  // The list stays in order of the figures it shows.
  for (const list of document.querySelectorAll<HTMLElement>('[data-bias-sort]')) {
    const val = (li: Element) => Number(li.querySelector<HTMLElement>('[data-bias-row]')?.dataset.now ?? 0);
    const sorted = [...list.children].sort((a, b) => val(b) - val(a));
    if (sorted.some((li, i) => li !== list.children[i])) list.append(...sorted);
  }
  // The visitor's own half-life counts with the switch on, like their own factors.
  const half = s.on && s.h ? s.h / 10 : data.halfLife;
  const head = poolOf(data.sources.map((x) => adj(x.raw, factor(x.id))), data.sources.map((x) => weightOf(x.age, half)));
  for (const el of document.querySelectorAll<HTMLElement>('[data-headline]')) {
    const [whole, frac] = (head * 100).toPrecision(2).split('.');
    el.firstChild!.textContent = frac ? `${whole}.${frac}` : whole;
  }
  for (const el of document.querySelectorAll<HTMLElement>('[data-headline-like]')) { const like = likeText(nearest(data.comparisons, head)); el.textContent = like ? `${like}.` : ''; }
  const f = Object.fromEntries(data.sources.map((x) => [x.who, factor(x.id)]));
  for (const fig of document.querySelectorAll('figure.plot')) fig.dispatchEvent(new CustomEvent('retrace', { detail: { f, half } }));
}
box.addEventListener('change', () => { s.on = box.checked; keep({ ...settings(), on: s.on }); apply(); });
// Changed on another page or tab: follow it.
addEventListener('storage', () => { Object.assign(s, settings()); box.checked = s.on; apply(); });
addEventListener('pageshow', (e) => { if (e.persisted) { Object.assign(s, settings()); box.checked = s.on; apply(); } });
if (s.on) apply();
document.documentElement.classList.remove('bias-pending');
// The switch slides only when the visitor moves it.
requestAnimationFrame(() => requestAnimationFrame(() => box.classList.add('ready')));
