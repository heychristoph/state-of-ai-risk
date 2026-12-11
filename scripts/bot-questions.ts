// Writes every step and every 12-month question as a self-contained question an outside
// AI forecaster can answer: data/bot-questions.json. Usage: npm run bot-questions
import { writeFileSync } from 'node:fs';
import { load } from '../src/lib/model';
import { longDate } from '../src/lib/format';

const m = load();
const start = m.meta.firstReading;
const end = `${Number(start.slice(0, 4)) + m.meta.windowYears}${start.slice(4)}`;
const out: { key: string; kind: 'step' | 'question'; question: string; condition: string | null; resolves: string }[] = [];
for (const f of m.families) {
  const before: string[] = [];
  for (const s of f.steps) {
    const text = s.endState && !s.text ? f.end : s.text;
    if (!s.sameAs) {
      out.push({
        key: s.key,
        kind: 'step',
        question: `Will the following become true at some point between ${longDate(start)} and ${longDate(end)}? "${s.name}: ${text}" Context: this is one step of the scenario "${f.name}" (${f.summary}) by which AI could cause an existential catastrophe.`,
        condition: before.length ? `All of the following have become true by then: ${before.map((b, i) => `(${i + 1}) ${b}`).join(' ')}` : null,
        resolves: end,
      });
      if (s.question) out.push({ key: `${s.key}?`, kind: 'question', question: `${s.question.text} Resolves yes if this happens between ${longDate(start)} and ${longDate(s.question.resolves)}.`, condition: null, resolves: s.question.resolves });
    }
    before.push(`${s.name}: ${text}`);
  }
}
writeFileSync('data/bot-questions.json', JSON.stringify(out, null, 2) + '\n');
console.log(`bot questions: ${out.filter((q) => q.kind === 'step').length} steps, ${out.filter((q) => q.kind === 'question').length} 12-month questions`);
