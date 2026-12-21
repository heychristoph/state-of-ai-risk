# Daily update

What runs each morning. It is the GitHub Action `.github/workflows/daily.yml` (Actions > Daily): it
runs the commands below, commits to `main` and deploys. No judgment is involved. The job goes red when
a check fails (nothing is published) or a source could not be read (that source keeps its last value).
The steps below are the same thing by hand.

## 1. Start

```
cd /home/user/state-of-ai-risk   # clone https://github.com/heychristoph/state-of-ai-risk if missing
git checkout main && git pull origin main
[ -d node_modules ] || npm ci
```

## 2. Outside forecasts

```
npm run forecasts
npm run nuclear
```

`forecasts` re-reads every forecast with a `ref` (Manifold, Metaculus, Kalshi, AIRO) and rewrites
`data/forecasts.json` and `data/airo-history.json`. Values are copied as published. Lines starting
with `!` are problems: a source that failed keeps its last value. Report them. If a market closed or
resolved, say so and leave it for a person.

Adding a forecast: put it in `data/forecasts.json` with `maps: ["headline"]`. Give it
`pool: ["headline"]` only when all of these hold:

- at least 50 forecasters or traders, or a named panel
- it is the single question from that source closest to the site's event, and has `by`

Everything else is context: `maps` without `pool`. One source has one vote. Never pool a figure
built by multiplying questions.

`nuclear` re-reads the Nuclear page's Manifold and Metaculus figures and writes its reading for
today into `data/nuclear/`.

These rules are for the AI headline. The Nuclear page (`data/nuclear/forecasts.json`) is a comparison
and takes the most comparable figures that exist, so it is looser on purpose: its Metaculus vote is
the product of two questions (shown as ours on the page), and its Manifold markets have fewer than 50
traders.

The step model is not part of the daily run. Its defaults in `data/families/*.json` are not tracked
day by day. When a person changes a default, they update its `why` and `updated`.

## 3. Reading


```
npm run compute
npm run check
npm run build
npm run og      # redraws the share image, public/og.png, from the built site
npm run build
```

`compute` writes today's headline into `data/history.json`. `check` must pass. If it fails, fix the
data it names. Do not edit the checks to make them pass.

## 4. Publish

```
git add -A && git commit -m "Daily reading <date>" && git push origin main
```

## Not part of the daily run

- `npm run backfill` rebuilds the dashed weekly trace before the first reading from
  `data/forecast-history.json` (`npx tsx scripts/fetch-history.ts`).
- Nothing outward: no posting questions to markets, no contacting anyone, no domain changes.

## AI forecasters

Asked every week, all three, for both the AI question and the nuclear question. Each new run is
added to `data/bot-runs.json` (or `data/nuclear/bot-runs.json`) with its date; the forecast entry
takes the new value and `read` date. Earlier runs stay on the forecaster's page.

Each outside AI forecaster is asked one question: will AI cause an existential catastrophe within
10 years. It carries the review's definition, the eight end states, a but-for test for AI's role, and
a rule for when an end state counts as reached. Each answer is one source in the headline average.
No family or step questions. The wording lives in `scripts/bot-questions.ts`.

- `npm run bot-questions` writes that question to `data/bot-questions.json`. Run it first each week: the
  window is rolling, from the day of asking to 10 years later (`npm run bot-questions -- 2026-12-21` for
  another start date). It moves the nuclear question's dates too. All three forecasters get the same dates.
- `python3 scripts/ask-futuresearch.py` asks FutureSearch. Needs `FUTURESEARCH_API_KEY` and
  `pip install futuresearch pandas`.
- It skips a question it has already answered, so it is not part of the daily run. Re-ask by
  deleting the entries.
- Metaculus Autocast (https://autocast.metaculus.com/) and Prophet Arena Ask (https://www.prophetarena.co/ask) have no API
  for asking a question. A person runs the question there and the result is recorded by hand in
  `data/forecasts.json` and `data/bot-runs.json` (bot `autocast` or `prophet-arena`), with the model used.
- Then `npm run compute`, `npm run check`, build as above.
