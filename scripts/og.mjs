// Photographs the built /og page into public/og.png, the image shown when the site is shared.
// Usage: npm run build && npm run og && npm run build
import { chromium } from 'playwright-core';
import { preview } from 'astro';
const server = await preview({ logLevel: 'error', server: { port: 4399 } });
const b = await chromium.launch({ executablePath: process.env.CHROME ?? '/opt/pw-browsers/chromium', args: ['--no-sandbox'] });
const pg = await b.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
await pg.goto('http://localhost:4399/og', { waitUntil: 'networkidle' });
await pg.evaluate(() => document.fonts.ready);
await pg.screenshot({ path: 'public/og.png' });
await b.close();
await server.stop();
console.log('wrote public/og.png');
