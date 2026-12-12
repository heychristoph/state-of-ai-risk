// Writes the one question outside AI forecasters are asked, the headline over our window:
// data/bot-questions.json. Usage: npm run bot-questions
import { writeFileSync } from 'node:fs';
import { load } from '../src/lib/model';
import { longDate } from '../src/lib/format';

const m = load();
const start = m.meta.firstReading;
const end = `${Number(start.slice(0, 4)) + m.meta.windowYears}${start.slice(4)}`;
const states = m.families.map((f, i) => `(${i + 1}) ${f.name}: ${f.summary} End state: ${f.end ? f.end.text : f.steps.at(-1)!.text}`).join(' ');
const out = [{
  key: 'headline',
  question: `Will AI cause an existential catastrophe between ${longDate(start)} and ${longDate(end)}? This resolves yes if at least one of the following end states is reached in that period. ${states}`,
  resolves: end,
}];
writeFileSync('data/bot-questions.json', JSON.stringify(out, null, 2) + '\n');
console.log('bot questions: 1 headline question');
