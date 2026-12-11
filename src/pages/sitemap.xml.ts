import { load } from '../lib/model';
import { site } from '../lib/site';
export const GET = () => {
  const m = load();
  const paths = ['/', '/families', ...m.families.map((f) => `/families/${f.id}`), '/model', '/questions', '/forecasts', '/evidence', '/method', '/about', '/privacy', '/terms'];
  const day = m.history.at(-1)?.date;
  const urls = paths.map((p) => `<url><loc>${new URL(p, site.url).href}</loc>${day ? `<lastmod>${day}</lastmod>` : ''}</url>`).join('');
  return new Response(`<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${urls}</urlset>`, { headers: { 'content-type': 'application/xml' } });
};
