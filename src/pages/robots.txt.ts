import meta from '../../data/meta.json';
import { site } from '../lib/site';
// While the draft flag is set every page carries noindex, so no sitemap is advertised.
export const GET = () => new Response(`User-agent: *\nAllow: /\n${meta.draft ? '' : `Sitemap: ${site.url}/sitemap.xml\n`}`, { headers: { 'content-type': 'text/plain' } });
