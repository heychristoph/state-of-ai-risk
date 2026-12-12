// "Correct for bias" on the Nuclear page. The same switch and settings as the report page, but only
// each source's low-probability factor: the AI factor is about AI questions and does not apply here.
// A source's default is its low-probability curve at its own nuclear figure; a visitor who moved its
// slider on the Bias page shifts that curve by the same amount.
import { pct } from '../engine/model';
import { adj, keep, poolOf, settings, toF, weightOf } from '../lib/adjust';
import { likeText, nearest, type Comparison } from '../lib/compare';
import { familyX } from '../lib/format';

type Data = { sources: { who: string; id: string; raw: number; def: number; base: number }[]; ages: { who: string; age: number; raw: number; id?: string }[]; comparisons: Comparison[]; halfLife: number };
const data = JSON.parse(document.getElementById('nuclear-bias-data')!.textContent!) as Data;
const s = settings();
const box = document.getElementById('bias') as HTMLInputElement;
box.checked = s.on;
const factor = (id?: string) => {
  const x = data.sources.find((k) => k.id === id);
  return s.on && x ? toF(x.def + ((s.f[x.id] ?? x.base) - x.base)) : 1;
};

function apply() {
  for (const row of document.querySelectorAll<HTMLElement>('[data-bias-row]')) {
    const raw = Number(row.dataset.raw), v = adj(raw, factor(row.dataset.biasRow));
    row.dataset.now = String(v);
    const num = row.querySelector(':scope > .num')!;
    num.querySelector('b')!.textContent = pct(v);
    num.querySelector('s')!.hidden = pct(v) === pct(raw);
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
  for (const list of document.querySelectorAll<HTMLElement>('[data-bias-sort]')) {
    const val = (li: Element) => Number(li.querySelector<HTMLElement>('[data-bias-row]')?.dataset.now ?? 0);
    const sorted = [...list.children].sort((a, b) => val(b) - val(a));
    if (sorted.some((li, i) => li !== list.children[i])) list.append(...sorted);
  }
  const half = s.on && s.h ? s.h / 10 : data.halfLife;
  const head = poolOf(data.ages.map((x) => adj(x.raw, factor(x.id))), data.ages.map((x) => weightOf(x.age, half)));
  for (const el of document.querySelectorAll<HTMLElement>('[data-headline]')) {
    const [whole, frac] = (head * 100).toPrecision(2).split('.');
    el.firstChild!.textContent = frac ? `${whole}.${frac}` : whole;
  }
  for (const el of document.querySelectorAll<HTMLElement>('[data-headline-like]')) { const like = likeText(nearest(data.comparisons, head)); el.textContent = like ? `${like}.` : ''; }
  const f = Object.fromEntries(data.ages.map((x) => [x.who, factor(x.id)]));
  for (const fig of document.querySelectorAll('figure.plot')) fig.dispatchEvent(new CustomEvent('retrace', { detail: { f, half } }));
}
box.addEventListener('change', () => { s.on = box.checked; keep({ ...settings(), on: s.on }); apply(); });
addEventListener('storage', () => { Object.assign(s, settings()); box.checked = s.on; apply(); });
addEventListener('pageshow', (e) => { if (e.persisted) { Object.assign(s, settings()); box.checked = s.on; apply(); } });
if (s.on) apply();
document.documentElement.classList.remove('bias-pending');
requestAnimationFrame(() => requestAnimationFrame(() => box.classList.add('ready')));
