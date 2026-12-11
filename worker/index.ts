// The site's Worker. Static pages are served by Cloudflare straight from the build; this code only
// runs for /api/*. One endpoint: POST /api/event, visitor analytics written to Workers Analytics
// Engine (worker/events.ts, src/lib/analytics.ts, the privacy page).
import { toDataPoint, type DataPoint } from './events';

interface Env {
  ASSETS: { fetch(request: Request): Promise<Response> };
  EVENTS?: { writeDataPoint(point: DataPoint): void };
}

const MAX_EVENT_BODY = 2_000;
const BOT = /bot|crawl|spider|slurp|headless|lighthouse|preview|monitor/i;

/**
 * Always answers 204 with no body, so the page learns nothing and never waits. The request's IP
 * address and user agent are not recorded; the user agent is only read to drop crawlers.
 */
async function event(request: Request, env: Env): Promise<Response> {
  const done = new Response(null, { status: 204, headers: { 'Cache-Control': 'no-store' } });
  if (request.method !== 'POST') return new Response('Method not allowed', { status: 405, headers: { Allow: 'POST' } });
  // Same-site only: browsers mark cross-site requests, and nobody else's page should write here.
  const site = request.headers.get('Sec-Fetch-Site');
  if (site && site !== 'same-origin') return done;
  if (BOT.test(request.headers.get('User-Agent') ?? '')) return done;
  const text = await request.text();
  if (text.length > MAX_EVENT_BODY) return done;
  let body: unknown;
  try {
    body = JSON.parse(text);
  } catch {
    return done;
  }
  const cf = (request as Request & { cf?: { country?: string } }).cf;
  const point = toDataPoint(body, cf?.country);
  if (point) env.EVENTS?.writeDataPoint(point);
  return done;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const { pathname } = new URL(request.url);
    if (pathname === '/api/event') return event(request, env);
    if (pathname.startsWith('/api/')) return new Response('Not found', { status: 404 });
    return env.ASSETS.fetch(request);
  },
};
