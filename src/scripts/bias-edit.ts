// The sliders that set a source's bias correction, on the Bias page and on Your model. The same
// settings as the "Correct for bias" switch: kept in this browser and in the link.
import { pct } from '../engine/model';
import { adj, keep, pack, poolOf, settings, times, toF, unpack } from '../lib/adjust';

type Data = { sources: { who: string; id: string; raw: number; def: number }[] };
const data = JSON.parse(document.getElementById('bias-data')!.textContent!) as Data;
const defaults = Object.fromEntries(data.sources.map((s) => [s.id, s.def]));
const linked = unpack(location.hash, defaults);
if (linked) { keep(linked); if (!document.getElementById('model-data')) history.replaceState(null, '', location.pathname); }
let s = settings();
const reset = document.querySelector<HTMLButtonElement>('#bias-reset'), copy = document.querySelector<HTMLButtonElement>('#bias-copy');

function render() {
  for (const row of document.querySelectorAll<HTMLElement>('[data-bias-edit]')) {
    const id = row.dataset.biasEdit!, i = s.f[id] ?? defaults[id], slider = row.querySelector<HTMLInputElement>('input')!;
    row.classList.toggle('changed', id in s.f);
    if (document.activeElement !== slider) slider.value = String(i);
    row.querySelector('[data-bias-f]')!.textContent = times(toF(i));
    row.querySelector('.num')!.textContent = pct(adj(Number(row.dataset.raw), toF(i)));
  }
  const mine = poolOf(data.sources.map((x) => adj(x.raw, toF(s.f[x.id] ?? x.def)))), changed = Object.keys(s.f).length > 0;
  for (const el of document.querySelectorAll<HTMLElement>('[data-bias-avg]')) { el.textContent = pct(mine); el.classList.toggle('mine', changed); }
  if (reset) reset.disabled = !changed;
}
for (const row of document.querySelectorAll<HTMLElement>('[data-bias-edit]')) {
  const id = row.dataset.biasEdit!, slider = row.querySelector<HTMLInputElement>('input')!;
  slider.addEventListener('input', () => {
    const i = Number(slider.value);
    s = settings();
    if (i === defaults[id]) delete s.f[id]; else s.f[id] = i;
    keep(s);
    render();
  });
}
reset?.addEventListener('click', () => { s = { ...settings(), f: {} }; keep(s); render(); });
copy?.addEventListener('click', async () => {
  try { await navigator.clipboard.writeText(`${location.origin}${location.pathname}#${pack(settings(), defaults)}`); copy.textContent = 'Link copied'; } catch { copy.textContent = 'Could not copy'; }
  setTimeout(() => (copy.textContent = 'Copy link'), 2000);
});
addEventListener('storage', () => { s = settings(); render(); });
render();
