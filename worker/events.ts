// Visitor analytics: what the page script (src/lib/analytics.ts) may send to POST /api/event, and how
// one event becomes one Analytics Engine data point. Everything here is an allow-list: unknown events
// are dropped, unknown fields ignored, every string is cut to a short, plain token. Nothing that
// identifies a person or device is written: no IP address, no user agent, no free text. The two random
// ids (visitor, session) are only accepted when the event says the visitor opted in.

export const EVENTS = ['page_view', 'session_start', 'step_change', 'model_reset', 'link_copy', 'propose_click', 'outbound_click'] as const;
export type EventName = (typeof EVENTS)[number];

/** The data point layout. Analytics Engine columns are positional, so this order is the schema. */
export const BLOBS = [
  'event', // blob1
  'path', // blob2: page path, no query string or hash
  'family', // blob3: family id on family pages
  'tier', // blob4: "anon" (no consent) or "consent"
  'visitor', // blob5: random id kept in localStorage, consent only
  'session', // blob6: random id per tab, consent only
  'key', // blob7: what was acted on: a step key, a link host
  'detail', // blob8: how: "higher" / "lower", link kind
  'referrer', // blob9: referring site's host name, page views only
  'country', // blob10: two-letter country from Cloudflare, consent only
] as const;

export type DataPoint = { indexes: [string]; blobs: string[]; doubles: number[] };

const TOKEN = /[^a-z0-9_.:\-/]/gi;
export function token(v: unknown, max = 80): string {
  return typeof v === 'string' ? v.replace(TOKEN, '').slice(0, max) : '';
}

const ID = /^[a-z0-9]{16,32}$/i;
const HOST = /^[a-z0-9.-]{1,100}$/i;

/** Turns a posted body into a data point, or undefined to drop it. */
export function toDataPoint(body: unknown, country?: string): DataPoint | undefined {
  if (!body || typeof body !== 'object') return undefined;
  const b = body as Record<string, unknown>;
  const event = token(b.e, 40) as EventName;
  if (!EVENTS.includes(event)) return undefined;
  const path = typeof b.p === 'string' && b.p.startsWith('/') ? token(b.p.split(/[?#]/)[0], 200) || '/' : '/';
  const consent = b.c === 1;
  const visitor = consent && typeof b.v === 'string' && ID.test(b.v) ? b.v : '';
  const session = consent && typeof b.s === 'string' && ID.test(b.s) ? b.s : '';
  const referrer = event === 'page_view' && typeof b.r === 'string' && HOST.test(b.r) ? b.r.toLowerCase() : '';
  const n = typeof b.n === 'number' && Number.isFinite(b.n) ? Number(b.n.toPrecision(2)) : 0;
  const blobs = [event, path, token(b.f), consent ? 'consent' : 'anon', visitor, session, token(b.k, 100), token(b.d, 40), referrer, consent && country && /^[A-Z]{2}$/.test(country) ? country : ''];
  // The index is the sampling key: per session with consent, otherwise per event name.
  return { indexes: [session || `anon:${event}`], blobs, doubles: [n] };
}
