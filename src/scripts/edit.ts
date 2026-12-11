// Lets a visitor change any step on a family page. The page runs the same engine as the build, in
// the browser. Edits are kept in this browser so they carry across family pages, can be shared as
// a link, and never reach the server.
import { run, moveTo, logit, expit, pct, type Row, type Stat } from '../engine/model';
import { track } from '../lib/analytics';

type Data = { rows: Row[]; published: { total: Stat; families: Record<string, Stat> }; names: Record<string, string>; repo: string; family: string };
const data = JSON.parse(document.getElementById('model-data')!.textContent!) as Data;
const base = new Map(data.rows.map((r) => [r.key, r]));
const LO = logit(0.001), HI = logit(0.999);
const toSlider = (p: number) => Math.round(((logit(p) - LO) / (HI - LO)) * 1000);
const fromSlider = (v: number) => expit(LO + (v / 1000) * (HI - LO));
const clampP = (p: number) => Math.min(0.999, Math.max(0.001, p));
/** Percent as typed into a field: enough digits to be exact, no trailing zeros. */
const field = (p: number) => String(Number((p * 100).toPrecision(3)));
const KEY = 'stateofairisk:mine';

/** key -> the visitor's best guess, only for steps they changed. */
const mine = new Map<string, number>();
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const bar = $('yours'), total = $('yours-total'), reset = $<HTMLButtonElement>('reset'), copy = $<HTMLButtonElement>('copy'), propose = $<HTMLAnchorElement>('propose');
const figure = document.querySelector<HTMLElement>('[data-fam-figure]')!;

const accept = (key: string, p: number) => {
  const b = base.get(key);
  if (b && !b.sameAs && Number.isFinite(p) && p > 0 && p < 1 && Math.abs(p - b.range.best) > 1e-9) mine.set(key, clampP(p));
};
function load() {
  mine.clear();
  try {
    for (const [k, p] of Object.entries(JSON.parse(localStorage.getItem(KEY) ?? '{}') as Record<string, number>)) accept(k, p);
  } catch { /* nothing stored */ }
  // A shared link carries its numbers after "#m:" and wins over what is stored.
  if (location.hash.startsWith('#m:')) {
    mine.clear();
    for (const part of location.hash.slice(3).split('&')) {
      const [k, v] = part.split('=');
      accept(decodeURIComponent(k ?? ''), Number(v) / 100);
    }
    save();
    history.replaceState(null, '', location.pathname);
  }
}
const save = () => {
  try { localStorage.setItem(KEY, JSON.stringify(Object.fromEntries(mine))); } catch { /* private mode */ }
};
const link = () => `${location.origin}${location.pathname}#m:${[...mine].map(([k, p]) => `${encodeURIComponent(k)}=${field(p)}`).join('&')}`;

function render() {
  const rows = data.rows.map((r) => (mine.has(r.key) ? { ...r, range: moveTo(r.range, mine.get(r.key)!) } : r));
  const changed = mine.size > 0;
  const res = changed ? run(rows, { draws: 10_000 }) : undefined;
  bar.hidden = !changed;
  if (res) total.textContent = pct(res.total.mean);
  const fam = res ? res.families[data.family].mean : data.published.families[data.family].mean;
  const moved = !!res && Math.abs(fam - data.published.families[data.family].mean) / data.published.families[data.family].mean > 0.02;
  figure.textContent = pct(moved ? fam : data.published.families[data.family].mean);
  figure.classList.toggle('mine', moved);
  for (const el of document.querySelectorAll<HTMLElement>('[data-row]')) {
    const key = el.dataset.row!, b = base.get(key)!;
    const p = mine.get(key) ?? b.range.best;
    el.classList.toggle('changed', mine.has(key));
    const s = el.querySelector<HTMLInputElement>('[data-slider]')!, n = el.querySelector<HTMLInputElement>('[data-number]')!;
    if (document.activeElement !== s) s.value = String(toSlider(p));
    if (document.activeElement !== n) n.value = field(p);
  }
  if (changed) {
    const lines = [...mine].map(([k, p]) => `- ${data.names[k]}: ${pct(base.get(k)!.range.best)} to ${pct(p)}`);
    const body = `Proposed changes:\n\n${lines.join('\n')}\n\nStep model with these changes: ${pct(res!.total.mean)} (published ${pct(data.published.total.mean)}).\n\nLink: ${link()}\n\nEvidence for each change (a dated source that bears on that step):\n\n`;
    propose.href = `${data.repo}/issues/new?title=${encodeURIComponent('Proposed change to ' + mine.size + ' step' + (mine.size === 1 ? '' : 's'))}&body=${encodeURIComponent(body)}`;
  }
}

let pending: ReturnType<typeof setTimeout> | undefined;
const sent = new Map<string, ReturnType<typeof setTimeout>>();
function set(key: string, p: number) {
  const b = base.get(key)!;
  p = clampP(p);
  if (Math.abs(p - b.range.best) < 1e-9) mine.delete(key);
  else mine.set(key, p);
  save();
  clearTimeout(pending);
  pending = setTimeout(render, 60);
  // Only the value a visitor settles on is counted, 1.5 s after the last move.
  clearTimeout(sent.get(key));
  sent.set(key, setTimeout(() => track('step_change', { key, detail: p > b.range.best ? 'higher' : p < b.range.best ? 'lower' : 'default', value: p }), 1500));
}

for (const el of document.querySelectorAll<HTMLElement>('[data-row]')) {
  const key = el.dataset.row!;
  const s = el.querySelector<HTMLInputElement>('[data-slider]')!, n = el.querySelector<HTMLInputElement>('[data-number]')!;
  s.addEventListener('input', () => {
    n.value = field(fromSlider(Number(s.value)));
    set(key, Number(n.value) / 100);
  });
  n.addEventListener('input', () => {
    const p = Number(n.value) / 100;
    if (!Number.isFinite(p) || p <= 0 || p >= 1) return;
    s.value = String(toSlider(clampP(p)));
    set(key, p);
  });
  n.addEventListener('blur', render);
}
reset.addEventListener('click', () => {
  mine.clear();
  save();
  render();
  track('model_reset');
});
copy.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(link());
    copy.textContent = 'Link copied';
  } catch {
    copy.textContent = 'Could not copy';
  }
  setTimeout(() => (copy.textContent = 'Copy link'), 2000);
  track('link_copy');
});
propose.addEventListener('click', () => track('propose_click', { value: mine.size }));
load();
render();
