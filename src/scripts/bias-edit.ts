// The sliders that set a source's bias correction, on the Bias page. The same settings as the
// "Correct for bias" switch: kept in this browser and in the link.
import { pct } from '../engine/model';
import { ONE, adj, factorOf, keep, pack, poolOf, settings, times, toF, unpack, weightOf } from '../lib/adjust';

type Data = { sources: { who: string; id: string; raw: number; def: number; age: number }[]; halfLife: number };
const data = JSON.parse(document.getElementById('bias-data')!.textContent!) as Data;
const defaults = Object.fromEntries(data.sources.map((s) => [s.id, s.def]));
const linked = unpack(location.hash, defaults);
if (linked) { keep(linked); if (!document.getElementById('model-data')) history.replaceState(null, '', location.pathname); }
let s = settings();
const reset = document.querySelector<HTMLButtonElement>('#bias-reset'), copy = document.querySelector<HTMLButtonElement>('#bias-copy');

function render() {
  for (const row of document.querySelectorAll<HTMLElement>('[data-bias-edit]')) {
    const key = row.dataset.biasEdit!, i = s.f[key] ?? defaults[key], slider = row.querySelector<HTMLInputElement>('input')!;
    row.classList.toggle('changed', key in s.f);
    if (document.activeElement !== slider) slider.value = String(i);
    row.querySelector('.num')!.textContent = times(toF(i));
  }
  for (const el of document.querySelectorAll<HTMLElement>('[data-bias-fig]')) {
    const x = data.sources.find((k) => k.id === el.dataset.biasFig)!;
    el.textContent = pct(adj(x.raw, factorOf(x.id, s.f, defaults)));
    const was = el.parentElement!.querySelector('s');
    if (was) was.hidden = el.textContent === pct(x.raw);
    el.classList.toggle('mine', x.id in s.f);
  }
  // On the charts, each hollow dot is its forecast corrected by the curve at its own level (data-k, relative to the
  // defaults), scaled by how far the visitor moved the sliders.
  for (const fig of document.querySelectorAll<HTMLElement>('[data-calib]')) {
    const k = JSON.parse(fig.dataset.scale!) as { L: number; R: number; W: number; H: number; T: number; B: number; MIN: number; MAX: number }, f = fig.dataset.calib!.split(',').reduce((a, key) => a * toF(s.f[key] ?? defaults[key]), 1);
    const x = (p: number) => k.L + ((Math.log(Math.min(Math.max(p, k.MIN), k.MAX)) - Math.log(k.MIN)) / (Math.log(k.MAX) - Math.log(k.MIN))) * (k.W - k.L - k.R);
    const y = (p: number) => k.H - k.B - ((Math.log(Math.min(Math.max(p, k.MIN), k.MAX)) - Math.log(k.MIN)) / (Math.log(k.MAX) - Math.log(k.MIN))) * (k.H - k.T - k.B);
    // The curve and the source's own forecast on it follow the sliders the same way.
    const cv = fig.querySelector<SVGPathElement>('.cv');
    if (cv) cv.setAttribute('d', (JSON.parse(cv.dataset.curve!) as [number, number][]).map(([p, r], i) => `${i ? 'L' : 'M'}${x(p).toFixed(1)} ${y(adj(p, r * f)).toFixed(1)}`).join(''));
    // The source's forecast sits on the curve (filled); its corrected value is the hollow dot at the same height, on the diagonal.
    for (const el of fig.querySelectorAll<SVGElement>('.fc')) {
      const c = adj(Number(el.dataset.p), Number(el.dataset.k) * f), cy = y(c).toFixed(1), cx = x(c).toFixed(1);
      if (el instanceof SVGCircleElement) { el.setAttribute('cy', cy); if (el.classList.contains('to')) el.setAttribute('cx', cx); } else { el.setAttribute('y1', cy); el.setAttribute('y2', cy); el.setAttribute('x2', cx); }
    }
    fig.classList.toggle('mine', fig.dataset.calib!.split(',').some((key) => key in s.f));
    const fo = fig.querySelector<SVGElement>('.fo'), dot = fig.querySelector<SVGElement>('circle.fc:not(.to)');
    if (fo && dot) fo.style.visibility = Math.abs(f - 1) < 1e-9 ? '' : 'hidden';
  }
  const half = s.h ? s.h / 10 : data.halfLife;
  const mine = poolOf(data.sources.map((x) => adj(x.raw, factorOf(x.id, s.f, defaults))), data.sources.map((x) => weightOf(x.age, half))), changed = Object.keys(s.f).length > 0 || !!s.h;
  for (const row of document.querySelectorAll<HTMLElement>('[data-half-life]')) {
    const slider = row.querySelector<HTMLInputElement>('input')!;
    row.classList.toggle('changed', !!s.h);
    if (document.activeElement !== slider) slider.value = String(s.h ?? data.halfLife * 10);
    row.querySelector('.num')!.textContent = `${Number(half.toFixed(1))} years`;
  }
  for (const el of document.querySelectorAll<HTMLElement>('[data-bias-avg]')) { el.textContent = pct(mine); el.classList.toggle('mine', changed); }
  if (reset) reset.disabled = !changed;
}
// Near a mark, a dragged slider lands on it; a click on a mark goes there.
const SNAP = 0.012;
function wire(row: HTMLElement, marks: number[], set: (i: number) => void) {
  const slider = row.querySelector<HTMLInputElement>('input')!, span = Number(slider.max) - Number(slider.min), step = Number(slider.step);
  let dragging = false;
  slider.addEventListener('pointerdown', () => (dragging = true));
  addEventListener('pointerup', () => (dragging = false));
  slider.addEventListener('input', () => {
    let i = Number(slider.value);
    const near = marks.find((m) => Math.abs(m - i) <= (dragging ? SNAP * span : step / 2));
    if (near !== undefined) { i = near; slider.value = String(i); }
    set(i);
  });
  for (const b of row.querySelectorAll<HTMLButtonElement>('.marks button')) b.addEventListener('click', () => { slider.value = b.dataset.to!; set(Number(b.dataset.to)); });
}
for (const row of document.querySelectorAll<HTMLElement>('[data-bias-edit]')) {
  const key = row.dataset.biasEdit!;
  wire(row, [defaults[key], ONE], (i) => {
    s = settings();
    if (i === defaults[key]) delete s.f[key]; else s.f[key] = i;
    keep(s);
    render();
  });
}
for (const row of document.querySelectorAll<HTMLElement>('[data-half-life]')) {
  wire(row, [data.halfLife * 10], (i) => {
    s = settings();
    if (i === data.halfLife * 10) delete s.h; else s.h = i;
    keep(s);
    render();
  });
}
reset?.addEventListener('click', () => { s = { on: settings().on, f: {} }; keep(s); render(); });
copy?.addEventListener('click', async () => {
  try { await navigator.clipboard.writeText(`${location.origin}${location.pathname}#${pack(settings(), defaults)}`); copy.textContent = 'Link copied'; } catch { copy.textContent = 'Could not copy'; }
  setTimeout(() => (copy.textContent = 'Copy link'), 2000);
});
addEventListener('storage', () => { s = settings(); render(); });
render();
if (!document.getElementById('bias')) document.documentElement.classList.remove('bias-pending');
