// Lets a visitor change any step, on a path page or on Your model. The page runs the same engine
// as the build, in the browser. Changes are kept in this browser so they carry across pages, can
// be shared as a link, and never reach the server.
import { run, logit, expit, pct, type Result, type Row } from '../engine/model';
import { track } from '../lib/analytics';
import { likeText, nearest, type Comparison } from '../lib/compare';
import { keep, pack, settings } from '../lib/adjust';

type Data = { rows: Row[]; defaults: Result; family?: string; /** Where this browser keeps the visitor's numbers: the AI model by default. */ store?: string; comparisons: Comparison[]; /** Source id -> default bias factor, where the page also carries the bias settings. */ bias?: Record<string, number> };
const data = JSON.parse(document.getElementById('model-data')!.textContent!) as Data;
const base = new Map(data.rows.map((r) => [r.key, r]));
const LO = logit(0.001), HI = logit(0.999);
const toSlider = (p: number) => Math.round(((logit(p) - LO) / (HI - LO)) * 1000);
const fromSlider = (v: number) => expit(LO + (v / 1000) * (HI - LO));
const clampP = (p: number) => Math.min(0.999, Math.max(0.001, p));
/** Percent as typed into a field: enough digits to be exact, no trailing zeros. */
const field = (p: number) => String(Number((p * 100).toPrecision(3)));
const fit = (n: HTMLInputElement) => (n.style.width = `${n.value.length + 0.2}ch`);
const KEY = data.store ?? 'stateofairisk:mine';
const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
/** The steps with a number of their own, in page order. */
const own = data.rows.filter((r) => !r.sameAs);

/** key -> the visitor's number, only for steps they changed. */
const mine = new Map<string, number>();
const one = <T extends HTMLElement>(sel: string) => document.querySelector<T>(sel);
const total = one('[data-total]'), hint = one('[data-hint]'), figure = one('[data-fam-figure]');
const reset = one<HTMLButtonElement>('#reset')!, copy = one<HTMLButtonElement>('#copy')!;

const accept = (key: string, p: number) => {
  const b = base.get(key);
  if (b && !b.sameAs && Number.isFinite(p) && p > 0 && p < 1 && Math.abs(p - b.value) > 1e-9) mine.set(key, clampP(p));
};
const save = () => {
  try { localStorage.setItem(KEY, JSON.stringify(Object.fromEntries(mine))); } catch { /* private mode */ }
};
function load() {
  mine.clear();
  try {
    for (const [k, p] of Object.entries(JSON.parse(localStorage.getItem(KEY) ?? '{}') as Record<string, number>)) accept(k, p);
  } catch { /* nothing stored */ }
  // A shared link carries every step's number and wins over what is stored: see `link`. Older
  // links spelled out the changed steps, "family.step=4.17&...".
  // The bias settings follow a "~" and are read by their own script.
  const h = location.hash.slice(1).split('~')[0];
  const packed = h[0] === '1' && h.length === 1 + 2 * own.length && [...h].every((c) => B64.includes(c));
  if (location.hash.includes('~b') && !packed) history.replaceState(null, '', location.pathname);
  if (packed || h.includes('=')) {
    mine.clear();
    if (packed) own.forEach((r, i) => {
      const code = B64.indexOf(h[1 + 2 * i]) * 64 + B64.indexOf(h[2 + 2 * i]), e = Math.floor(code / 900);
      accept(r.key, ((code % 900) + 100) / 10 ** (5 - e));
    });
    else for (const part of h.replace(/^m:/, '').split('&')) {
      const [k, v] = part.split('=');
      accept(decodeURIComponent(k ?? ''), Number(v) / 100);
    }
    save();
    history.replaceState(null, '', location.pathname);
  }
}
/**
 * The link holds every step's number, changed or not, so it still gives the same result after a
 * default changes. A version character, then two characters per step in page order: the three
 * significant figures the field shows (100 to 999) and which decade they are in.
 */
const link = () => `${location.origin}${location.pathname}#1${own.map((r) => {
  const v = Number(field(mine.get(r.key) ?? r.value)), e = v < 1 ? 0 : v < 10 ? 1 : 2;
  const code = e * 900 + Math.round(v * 10 ** (3 - e)) - 100;
  return B64[Math.floor(code / 64)] + B64[code % 64];
}).join('')}${data.bias ? pack(settings(), data.bias) : ''}`;

function render() {
  const res = run(data.rows.map((r) => (mine.has(r.key) ? { ...r, value: mine.get(r.key)! } : r)));
  const changed = mine.size > 0;
  if (total) total.textContent = pct(res.total);
  for (const [sel, v] of [['[data-live-low]', res.low], ['[data-live-high]', res.high]] as const) document.querySelectorAll(sel).forEach((el) => (el.textContent = pct(v)));
  if (hint) {
    const like = likeText(nearest(data.comparisons, res.total));
    hint.textContent = `${like ? `${like}. ` : ''}${changed ? `${mine.size} step${mine.size === 1 ? '' : 's'} changed.` : ''}`;
  }
  if (figure && data.family) figure.textContent = pct(res.families[data.family]);
  for (const el of document.querySelectorAll<HTMLElement>('[data-fam-value]')) el.textContent = pct(res.families[el.dataset.famValue!]);
  reset.disabled = !changed;
  // The rail: the chance that every step so far holds, down to the end state.
  for (const list of document.querySelectorAll<HTMLElement>('[data-steps]')) {
    let so = 1, moved = false;
    for (const li of list.children) {
      const key = li.querySelector<HTMLElement>('[data-row]')?.dataset.row;
      if (key) { so *= mine.get(key) ?? base.get(key)!.value; moved ||= mine.has(key); }
      const node = li.querySelector<HTMLElement>('[data-sofar]')!;
      node.textContent = pct(so);
      node.classList.toggle('changed', moved);
    }
  }
  for (const el of document.querySelectorAll<HTMLElement>('[data-row]')) {
    const key = el.dataset.row!, p = mine.get(key) ?? base.get(key)!.value;
    el.classList.toggle('changed', mine.has(key));
    const s = el.querySelector<HTMLInputElement>('[data-slider]')!, n = el.querySelector<HTMLInputElement>('[data-number]')!;
    if (document.activeElement !== s) s.value = String(toSlider(p));
    if (document.activeElement !== n) { n.value = field(p); fit(n); }
  }
}

let pending: ReturnType<typeof setTimeout> | undefined;
const sent = new Map<string, ReturnType<typeof setTimeout>>();
function set(key: string, p: number) {
  const b = base.get(key)!;
  p = clampP(p);
  if (Math.abs(p - b.value) < 1e-9) mine.delete(key);
  else mine.set(key, p);
  save();
  clearTimeout(pending);
  pending = setTimeout(render, 60);
  // Only the value a visitor settles on is counted, 1.5 s after the last move.
  clearTimeout(sent.get(key));
  sent.set(key, setTimeout(() => track('step_change', { key, detail: p > b.value ? 'higher' : p < b.value ? 'lower' : 'default', value: p }), 1500));
}

for (const el of document.querySelectorAll<HTMLElement>('[data-row]')) {
  const key = el.dataset.row!;
  const s = el.querySelector<HTMLInputElement>('[data-slider]')!, n = el.querySelector<HTMLInputElement>('[data-number]')!;
  s.addEventListener('input', () => {
    n.value = field(fromSlider(Number(s.value)));
    fit(n);
    set(key, Number(n.value) / 100);
  });
  n.addEventListener('input', () => {
    fit(n);
    const p = Number(n.value) / 100;
    if (!Number.isFinite(p) || p <= 0 || p >= 1) return;
    s.value = String(toSlider(clampP(p)));
    set(key, p);
  });
  n.addEventListener('blur', render);
  // The controls sit in the row that opens the explainer. Using them must not open it.
  for (const c of [s, n]) {
    c.addEventListener('click', (e) => e.preventDefault());
    c.addEventListener('keyup', (e) => { if (e.key === ' ' || e.key === 'Enter') e.preventDefault(); });
  }
}
reset.addEventListener('click', () => {
  mine.clear();
  if (data.bias) { keep({ on: settings().on, f: {} }); dispatchEvent(new Event('storage')); }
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
load();
render();
