// Screenshots of built pages at desktop and phone width, for checking layout by eye.
// Usage: node scripts/shot.mjs http://localhost:4321 /tmp/shots / /families /model
// Set CONSENT=ask to see the consent dialog; by default it is answered so pages are visible.
import { chromium } from 'playwright-core';
const [, , base, out, ...pages] = process.argv;
const b = await chromium.launch({ executablePath: process.env.CHROME ?? '/usr/bin/google-chrome', args: ['--no-sandbox'] });
for (const [name, w, h] of [['desktop', 1360, 850], ['mobile', 390, 800]]) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, reducedMotion: 'reduce' });
  if (process.env.CONSENT !== 'ask') await ctx.addInitScript(() => localStorage.setItem('stateofairisk:consent', JSON.stringify({ analytics: false, at: Date.now() })));
  const pg = await ctx.newPage();
  pg.on('console', (m) => m.type() === 'error' && !/api\/event|404/.test(m.text()) && console.log('console error', m.text()));
  pg.on('pageerror', (e) => console.log('page error', e.message));
  for (const p of pages) {
    await pg.goto(base + p, { waitUntil: 'networkidle' });
    const over = await pg.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    if (over > 0) console.log('OVERFLOW', name, p, over);
    await pg.screenshot({ path: `${out}/${name}-${p.replace(/\//g, '_') || 'home'}.png`, fullPage: true });
  }
  await ctx.close();
}
await b.close();
