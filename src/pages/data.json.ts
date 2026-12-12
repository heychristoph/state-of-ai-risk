// What the site shows, as one JSON file: the headline, its history, the outside forecasts, the
// step model's defaults and the Nuclear page's data. The bias records stay in data/calibration. CC BY 4.0.
import type { APIRoute } from 'astro';
import { load, read } from '../lib/model';
import { loadNuclear } from '../lib/nuclear';
import { review, site } from '../lib/site';

export const GET: APIRoute = () => {
  const m = load();
  const nuc = loadNuclear();
  const body = {
    about: `${site.name}. Chance that AI causes an existential catastrophe within ${m.meta.windowYears} years.`,
    licence: 'CC BY 4.0. Scenario families and step structure from: ' + review.title + ', ' + review.authors + ' (' + review.year + '), CC BY 4.0. The step defaults are this site\'s.',
    draft: m.meta.draft,
    headline: m.combined,
    history: m.history,
    forecasts: m.forecasts,
    forecasterQuestion: read<unknown[]>('data/bot-questions.json')[0],
    forecasterRuns: read<unknown[]>('data/bot-runs.json'),
    comparisons: m.comparisons,
    meta: { windowYears: m.meta.windowYears, halfLifeYears: m.meta.halfLifeYears, firstReading: m.meta.firstReading },
    nuclear: { note: 'The Nuclear page: a comparison, built the same way.', headline: nuc.combined, history: nuc.history, forecasts: nuc.forecasts, forecasterQuestion: read<unknown[]>('data/bot-questions.json')[1], forecasterRuns: nuc.runs },
    stepModel: {
      note: 'A tool for working out your own number. Not part of the headline.',
      total: m.result.total, low: m.result.low, high: m.result.high,
      paths: m.families.map((f) => ({
        id: f.id, name: f.name, group: f.group, summary: f.summary, scenariosInReview: f.scenarios, endState: f.end?.text ?? null, chance: m.result.families[f.id],
        steps: f.steps.map((r) => ({ id: r.id, key: r.key, name: r.name, text: r.text, sameAs: r.sameAs ?? null, default: r.default, why: r.why, updated: r.updated })),
      })),
    },
  };
  return new Response(JSON.stringify(body, null, 1), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
};
