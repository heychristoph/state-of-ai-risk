// Everything the site shows, as one JSON file: the steps with their current ranges, the reading,
// the history, the log and the outside forecasts. CC BY 4.0.
import type { APIRoute } from 'astro';
import { load } from '../lib/model';
import { review, site } from '../lib/site';

export const GET: APIRoute = () => {
  const m = load();
  const body = {
    about: `${site.name}. Chance that AI causes an existential catastrophe within ${m.meta.windowYears} years.`,
    licence: 'CC BY 4.0. Scenario families and step structure from: ' + review.title + ', ' + review.authors + ' (' + review.year + '), CC BY 4.0. Probabilities are this site\'s.',
    draft: m.meta.draft,
    reading: m.history.at(-1),
    combined: m.combined,
    families: m.families.map((f) => ({
      id: f.id, name: f.name, group: f.group, summary: f.summary, scenariosInReview: f.scenarios, endState: f.end?.text ?? null, chance: m.result.families[f.id],
      steps: f.steps.map((r) => ({ id: r.id, key: r.key, name: r.name, text: r.text, status: r.status, sameAs: r.sameAs ?? null, driver: r.driver ?? null, range: r.range, ours: r.ours, votes: r.votes, why: r.why, evidenceThatCounts: r.evidence, question: r.question ? { ...r.question, ifNo: r.ifNo, resolved: r.resolved ?? null } : null })),
    })),
    history: m.history,
    log: m.log,
    evidenceBeforeFirstReading: m.backfill,
    otherForecasts: m.forecasts,
  };
  return new Response(JSON.stringify(body, null, 1), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
};
