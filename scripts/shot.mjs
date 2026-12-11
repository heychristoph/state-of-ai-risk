import { chromium } from 'playwright-core';
const [,, base, out, ...pages] = process.argv;
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] });
for (const [name, w, h] of [['desktop', 1360, 850], ['mobile', 390, 800]]) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  const pg = await ctx.newPage();
  pg.on('console', (m) => m.type() === 'error' && console.log('console error', m.text()));
  for (const p of pages) {
    await pg.goto(base + p, { waitUntil: 'networkidle' });
    const over = await pg.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    if (over > 0) console.log('OVERFLOW', name, p, over);
    await pg.screenshot({ path: `${out}/${name}-${(p.replace(/\//g, '_') || 'home')}.png`, fullPage: true });
  }
  await ctx.close();
}
await b.close();
