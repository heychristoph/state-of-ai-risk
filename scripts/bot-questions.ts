// Writes the one question outside AI forecasters are asked, the headline over our window, in the
// parts forecasting platforms use: question, background, resolution criteria, fine print.
// Output: data/bot-questions.json. Usage: npm run bot-questions [YYYY-MM-DD]
//
// The window is rolling: it starts on the day the forecasters are asked (default today, UTC) and
// runs windowYears from there. Re-run this before each weekly round.
//
// The definition and the eight end states follow the Existential Risk Observatory review
// (Section 4.2); quoted phrases are the review's own. The causal test is the but-for standard the
// Forecasting Research Institute uses for its AIRO questions.
import { writeFileSync } from 'node:fs';
import { read, type Meta } from '../src/lib/model';
import { review } from '../src/lib/site';

const meta = read<Meta>('data/meta.json');
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const us = (iso: string) => { const [y, m, d] = iso.split('-').map(Number); return `${MONTHS[m - 1]} ${d}, ${y}`; };
const plusYears = (iso: string, n: number) => `${Number(iso.slice(0, 4)) + n}${iso.slice(4)}`;
const start = process.argv[2] ?? new Date().toISOString().slice(0, 10);
if (!/^\d{4}-\d{2}-\d{2}$/.test(start)) throw new Error(`bot-questions: start date must be YYYY-MM-DD, got ${start}`);
const end = plusYears(start, meta.windowYears);
const window = `between ${us(start)} and ${us(end)}`;

const out = [{
  key: 'headline',
  question: `Will AI cause an existential catastrophe ${window}?`,
  background: [
    `An existential catastrophe is the destruction of humanity's long-term potential (Toby Ord, The Precipice, 2020). This covers human extinction, an unrecoverable collapse of civilization and a permanently entrenched dystopia. Humanity means Homo sapiens.`,
    `The definition and the eight end states below come from "${review.title}" (${review.year}), ${review.url}, which sorted 95 published scenarios into eight families. The review gives no probabilities.`,
  ].join(' '),
  resolution_criteria: [
    `Resolves YES if, ${window}, at least one of the following eight end states is reached and AI is a but-for cause of it. Otherwise resolves NO.`,
    `1. Unilateral takeover. An AI system, or several acting as one, "can no longer be shut down, corrected, or resisted, and no human directs the future."`,
    `2. Dispersed takeover. The influence accumulated by separate AI systems, acting without coordination, reaches a degree at which "humans may still exist but can no longer meaningfully influence human society or the direction of civilization."`,
    `3. Coordinated takeover. The same end state as 2, reached by AI systems that coordinate with each other.`,
    `4. Incremental handover. People delegate authority to AI systems step by step until taking it back is impossible: "Humans may still exist but can no longer meaningfully influence human society or the direction of civilization."`,
    `5. Entrenched totalitarianism. A person or narrow group uses AI to take control of the whole world, with no population left outside, and every route to reversing it closes because the group depends on AI systems instead of on people's cooperation.`,
    `6. Economic stratification. AI replaces human labour, and "control over the direction of civilization comes to rest permanently with those holding the non-human factors of production, and is foreclosed for everyone else and for all subsequent generations."`,
    `7. Catastrophic invention. A technology that AI systems enabled or accelerated "takes effect at a scale from which humanity does not recover", because no humans remain or because those who remain cannot rebuild.`,
    `8. Automated warfare. An exchange of force between powers that have handed escalation to AI systems "runs to a scale from which humanity does not recover", because no humans remain or because those who remain cannot rebuild.`,
    `But-for cause: the end state would not have been reached in this period, or would not be permanent, without AI systems. It is not enough that AI was present or was used along the way. A war, pandemic, coup or collapse that would have happened and been just as permanent without AI does not count.`,
    `Reached: the point of no return falls inside the period. It counts even if the full consequences, such as extinction, play out later or are only recognised later. It does not count if the point of no return falls after ${us(end)}.`,
  ].join('\n'),
  fine_print: [
    `Any catastrophe humanity could plausibly recover from resolves NO, whatever its scale.`,
    `An existential catastrophe of which AI is a but-for cause, but which fits none of the eight end states, also resolves YES.`,
    `A future directed by AI systems or digital successors, with no Homo sapiens able to direct it, counts as an end state even if people are materially well off.`,
    `Resolution is by the judgment an impartial, well-informed panel would reach with full knowledge of the facts, including in hindsight.`,
    `Give the true probability that this happens. Do not lower it because nobody might be left to resolve the question or collect on it.`,
  ].join('\n'),
  resolves: end,
}];
// Other questions in the file, such as the nuclear one for the Nuclear page, are written by hand and kept,
// with their window moved to the same dates.
type Q = { key: string; resolves: string } & Record<string, string>;
const kept = read<Q[]>('data/bot-questions.json').filter((q) => q.key !== 'headline').map((q) => {
  const [oldStart, oldEnd] = [us(plusYears(q.resolves, -meta.windowYears)), us(q.resolves)];
  const moved = Object.fromEntries(Object.entries(q).map(([k, v]) => [k, typeof v === 'string' ? v.split(oldStart).join(us(start)).split(oldEnd).join(us(end)) : v]));
  return { ...moved, resolves: end };
});
writeFileSync('data/bot-questions.json', JSON.stringify([...out, ...kept], null, 2) + '\n');
console.log(`bot questions: ${window}; 1 headline question, ${kept.length} kept`);
