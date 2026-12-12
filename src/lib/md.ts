// The small part of Markdown that forecasters' write-ups use, as HTML: headings, lists two levels
// deep, tables, code blocks, bold, links and bare addresses. Everything else is escaped text.
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const host = (u: string) => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return u; } };
const inline = (s: string) => esc(s)
  .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, t, u) => `<a href="${u}" rel="nofollow">${t}</a>`)
  .replace(/(^|[\s(])(https?:\/\/[^\s),]+[^\s),.;])/g, (_, pre, u) => `${pre}<a href="${u}" rel="nofollow">${host(u)}</a>`)
  .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
  .replace(/\*([^*\s][^*]*)\*/g, '<em>$1</em>')
  .replace(/`([^`]+)`/g, '$1');

export function md(text: string): string {
  const out: string[] = [];
  let depth = 0;
  const close = (to: number) => { while (depth > to) { out.push('</ul>'); depth--; } };
  let code = false, table = false;
  for (const raw of text.split('\n')) {
    if (raw.trim().startsWith('```')) { close(0); code = !code; continue; }
    if (code) { out.push(`<p class="mono">${esc(raw)}</p>`); continue; }
    if (raw.trim() === '---') continue;
    const cells = raw.trim().startsWith('|') ? raw.trim().replace(/^\||\|$/g, '').split('|').map((c) => c.trim()) : null;
    if (cells) {
      close(0);
      if (cells.every((c) => /^:?-+:?$/.test(c))) continue;
      if (!table) { out.push('<table>'); table = true; out.push(`<tr>${cells.map((c) => `<th>${inline(c)}</th>`).join('')}</tr>`); }
      else out.push(`<tr>${cells.map((c) => `<td>${inline(c)}</td>`).join('')}</tr>`);
      continue;
    }
    if (table) { out.push('</table>'); table = false; }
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
  if (table) out.push('</table>');
  return out.join('\n').replace(/<\/a><a /g, '</a> <a ');
}
