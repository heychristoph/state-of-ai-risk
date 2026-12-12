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

## Credits

The eight scenario families and their step structure come from the Existential Risk Observatory and
the MIT AI Risk Initiative: [Existential Risk Scenarios from AI: A Systematic Review](https://existentialriskobservatory.org/papers_and_reports/Existential_Risk_Scenarios_from_AI_A_Systematic_Review.pdf)
(2026), used under CC BY 4.0. Step wording is paraphrased. The step defaults are ours. Nobody cited
here has reviewed or endorsed this project.

Code MIT. Data and text CC BY 4.0.
