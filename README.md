# State of AI Risk

The chance that AI causes an existential catastrophe within the next 10 years, as one number that
updates daily.

- **The headline** is the average of every independent forecast we can find (FRI's AIRO AI
  forecasters, the LEAP and XPT panels, Metaculus, Manifold). One vote each,
  averaged in log-odds.
- **The step model** lets you work out your own number from the eight known ways it could happen.
  It is not part of the headline. Each step has one default with its reasoning and the date it was last updated.

Status: draft. Preview at https://state-of-ai-risk.christophartmann.workers.dev.

## Where things are

```
data/families/*.json        the step model's eight paths: steps, each with one default, its reasoning and date
data/forecasts.json         independent forecasts, where each one counts, refreshed daily
data/forecast-history.json  weekly past values of the pooled forecasts
data/history.json           the headline per day, plus rebuilt weekly readings before the first
data/comparisons.json       real-world odds shown beside probabilities, with sources
src/engine/                 the step model and the pooling rule (no dependencies)
src/                        the Astro site
scripts/                    check, compute, forecast importers, backfill, screenshots
docs/daily-update.md        what the daily run does
worker/                     the Cloudflare Worker (analytics endpoint)
```

## Run it

```
npm ci
npm run dev         # site at localhost:4321
npm run forecasts   # re-read Manifold, Metaculus, Kalshi and AIRO
npm run compute     # today's reading
npm run check       # every data rule, including that past readings reproduce
npm run build
```

Every push to `main` runs the checks and deploys.

## Bias analysis

How far off are the forecast sources at low probabilities, and on AI questions? One command rebuilds it:

```
python3 -I scripts/calibration/run_bias.py                          # from the cached rows (about 30 s)
python3 -I scripts/calibration/run_bias.py --fetch                  # top up the rows first (resumable)
python3 -I scripts/calibration/run_bias.py --fetch --refresh-lists  # also re-list markets to pick up new resolutions
python3 -I scripts/calibration/run_bias.py --sources manifold       # re-analyse one platform, keep the rest
```

Python standard library only. PNGs need headless Chrome/Chromium (or `rsvg-convert`); without one, only SVGs are written.

```
data/calibration/bias.json        the one file the site reads: per source, low-probability bias, AI-domain bias, correction
data/calibration/literature.json  cited findings for sources with no question-level data (AIRO, FutureSearch, XPT, LEAP, ...); edit by hand
data/calibration/charts/          calibration curves (x = observed, y = predicted), AI vs non-AI and by-horizon charts, SVG + PNG
data/calibration/*.jsonl.gz       cached rows per platform, one resolved question per line, committed gzipped;
                                  run_bias.py reads them directly. To resume a fetch, gunzip -k them first.
scripts/calibration/              fetchers, analyze.py (shared statistics and the AI keyword regex), run_bias.py, bias_charts.py
```

What it measures, for Manifold, Metaculus and Polymarket: resolved yes/no questions in fixed forecast bins, one
forecast per question per horizon, Wilson 95% intervals; observed/predicted below 10% and below 2%; the same for AI
and non-AI questions (AI = the platform's "Artificial Intelligence" category where it has one, or the shared keyword
regex in `analyze.py`); a logistic fit with an AI indicator and an AI x logit(p) interaction; and a recalibration
curve `logit(corrected) = a + b * logit(raw)` at each platform's primary horizon.

**The correction rule.** A source gets a `correction` only if, at its primary horizon, the 95% interval on
observed/predicted for forecasts below 10% excludes 1, at least 30 of those forecasts resolved YES, the curve fitted
on forecasts below 20% has a positive slope, and the horizon has no known selection effect pushing the same way.
Otherwise `correction` is `null` and `correction_reason` says why. Literature sources never get one: there are no
rows to fit. The curves are fitted on questions that resolved within days to about a year, so applying one to a
10-year forecast is an extrapolation, and `bias.json` says so on every curve.

**Adjustments and sliders.** Each source in `bias.json` also has an `adjustment` block with two separate
multipliers on the forecast's odds: `low_prob` (forecasts below 10%, all questions) and `ai_domain` (AI questions
relative to non-AI questions at the same forecast, fitted on all probability levels with an AI intercept
and slope, read off at a 2% forecast). Measured values are shrunk toward 1 (no correction) by
partial pooling, weighted by each source's own uncertainty, so there is no minimum event count: a source with few
events is pulled most of the way to 1. Sources without a measurement get a labelled `inferred` value and range from
the cited reasoning in `literature.json` (`inferred` block), or, for LLM forecasters, the pool of measured LLM
forecasters. Every multiplier carries a `slider` (default, min, max) for the site. Method details are in
`bias.json` under `method.adjustment` and in `scripts/calibration/adjust.py`.

## Credits

The eight scenario families and their step structure come from the Existential Risk Observatory and
the MIT AI Risk Initiative: [Existential Risk Scenarios from AI: A Systematic Review](https://existentialriskobservatory.org/papers_and_reports/Existential_Risk_Scenarios_from_AI_A_Systematic_Review.pdf)
(2026), used under CC BY 4.0. Step wording is paraphrased. The step defaults are ours. Nobody cited
here has reviewed or endorsed this project.

Code MIT. Data and text CC BY 4.0.
