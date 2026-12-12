# State of AI Risk

The chance that AI causes an existential catastrophe within the next 10 years, as one number: an
average of forecasts, re-read daily since 11 December 2026.

- **The headline** is the average of nine sources: FRI's AIRO AI
  forecasters, the LEAP and XPT panels, Metaculus, Manifold, and three AI forecasters we ask
  ourselves, every week: Metaculus Autocast, FutureSearch and Prophet Arena. The sources overlap
  and are not independent. One vote each, weighted by age
  (a vote halves every 2 years), averaged in log-odds.
- **The step model** lets you work out your own number from eight paths, taken from a 2026 review of 95 published scenarios.
  It is not part of the headline. Each step has one default with its reasoning and the date it was last updated.

Live at https://stateofairisk.org.

## Where things are

```
data/families/*.json        the step model's eight paths: steps, each with one default, its reasoning and date
data/forecasts.json         outside forecasts, where each one counts, refreshed daily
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

How well calibrated is each forecast source, especially at low probabilities? One command rebuilds it:

```
python3 -I scripts/calibration/run_bias.py                          # from the cached rows (about 30 s)
python3 -I scripts/calibration/run_bias.py --fetch                  # top up the rows first (resumable)
python3 -I scripts/calibration/run_bias.py --fetch --refresh-lists  # also re-list markets to pick up new resolutions
python3 -I scripts/calibration/run_bias.py --sources manifold       # re-analyse one platform, keep the rest
```

Python standard library, plus pandas and pyarrow for `fetch_futuresearch.py`. `--refresh-lists` does not re-list Prophet Arena events: run `fetch_prophetarena.py --refresh-events` for that. PNGs need headless Chrome/Chromium (or `rsvg-convert`); without one, only SVGs are written.

```
data/calibration/bias.json        the one file the site reads: per source, calibration bins, the fitted correction and its held-out test
data/calibration/literature.json  cited findings for sources with no question-level data (AIRO, FutureSearch, XPT, LEAP, ...); edit by hand
data/calibration/charts/          calibration curves (x = observed, y = predicted) and by-horizon charts, SVG + PNG
data/calibration/*.jsonl.gz       cached rows per platform, one resolved question per line, committed gzipped;
                                  run_bias.py reads them directly. To resume a fetch, gunzip -k them first.
scripts/calibration/              fetchers, analyze.py (shared statistics and the AI keyword regex), run_bias.py, bias_charts.py
```

What it measures, for Manifold, Metaculus and Polymarket: resolved yes/no questions in fixed forecast bins, one
forecast per question per horizon, Wilson 95% intervals; observed/predicted below 10% and below 2%; and a recalibration
curve `logit(corrected) = a + b * logit(raw)` at each platform's primary horizon.

**The correction rule.** A source gets a `correction` only if, at its primary horizon, the 95% interval on
observed/predicted for forecasts below 10% excludes 1, at least 30 of those forecasts resolved YES, the curve fitted
on forecasts below 20% has a positive slope, and the horizon has no known selection effect pushing the same way.
Otherwise `correction` is `null` and `correction_reason` says why. Literature sources never get one: there are no
rows to fit. The curves are fitted on questions that resolved within days to about a year, so applying one to a
10-year forecast is an extrapolation, and `bias.json` says so on every curve.

**The correction (adjustments and sliders).** One correction per source, the standard linear-in-log-odds
recalibration `logit(P(YES)) = a + b * logit(forecast)` (Platt 1999; Turner et al. 2014, *Machine Learning*
95:261-289; Satopaa et al. 2014, *International Journal of Forecasting* 30:344-356), fitted on all of a source's
resolved questions. Both parameters are shrunk toward no correction (a = 0, b = 1) by partial pooling across sources,
weighted by each source's own uncertainty. It is applied only inside the forecast range the source's data covers,
and only if it predicts better than no correction on questions held out of the fit (5 folds by question group;
leave-one-out for XPT's handful of questions). Otherwise the default is x1. LLM forecasters with no record of their
own (AIRO, Autocast) use the pooled line of FutureSearch and Prophet Arena. Records are matched to the forecaster
we ran where one exists: Prophet Arena uses only Gemini 4 Argon's benchmark forecasts (the model our Ask run used);
FutureSearch uses its published BTF-3 forecaster, since the public agent we ran has no published record. Each
source's `record` field says whose forecasts its line comes from. Each source's `adjustment.low_prob`
carries the line as a log-odds shift at fixed knots, its data range, the held-out test and a slider (default, min,
max). Method details: `bias.json` under `method.adjustment` and `scripts/calibration/adjust.py`. There is no
separate AI-question factor.

## Credits

The eight scenario families and their step structure come from the Existential Risk Observatory and
the MIT AI Risk Initiative: [Existential Risk Scenarios from AI: A Systematic Review](https://existentialriskobservatory.org/papers_and_reports/Existential_Risk_Scenarios_from_AI_A_Systematic_Review.pdf)
(2026), used under CC BY 4.0. Step wording is paraphrased. The step defaults are ours. Nobody cited
here has reviewed or endorsed this project.

Code MIT. Data and text CC BY 4.0.
