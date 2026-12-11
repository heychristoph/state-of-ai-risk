import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://stateofairisk.org',
  // No trailing slash: /method is built as method.html, which Cloudflare serves at /method directly.
  trailingSlash: 'never',
  build: { format: 'file', inlineStylesheets: 'always' },
  devToolbar: { enabled: false },
  redirects: { '/evidence': '/method', '/families': '/', '/forecasts': '/', '/questions': '/' },
});
