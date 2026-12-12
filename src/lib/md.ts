// The small part of Markdown that forecasters' write-ups use, as HTML: headings, lists two levels
// deep, bold, links and bare addresses. Everything else is escaped text.
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const host = (u: string) => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return u; } };
const inline = (s: string) => esc(s)
  .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, t, u) => `<a href="${u}" rel="nofollow">${t}</a>`)
  .replace(/(^|[\s(])(https?:\/\/[^\s),]+[^\s),.;])/g, (_, pre, u) => `${pre}<a href="${u}" rel="nofollow">${host(u)}</a>`)
  .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');

export function md(text: string): string {
  const out: string[] = [];
  let depth = 0;
  const close = (to: number) => { while (depth > to) { out.push('</ul>'); depth--; } };
  for (const raw of text.split('\n')) {
    const item = raw.match(/^(\s*)[-*] (.*)$/);
    if (item) {
      const want = item[1].length >= 2 ? 2 : 1;
      while (depth < want) { out.push('<ul>'); depth++; }
      close(want);
      out.push(`<li>${inline(item[2])}</li>`);
      continue;
    }
    close(0);
    const line = raw.trim();
    if (!line) continue;
    const h = line.match(/^#{1,6} (.*)$/);
    out.push(h ? `<h4>${inline(h[1])}</h4>` : `<p>${inline(line)}</p>`);
  }
  close(0);
  return out.join('\n');
}
