# Daily update

What the scheduled run does each morning. One thread, cloud only, no subagents, no pull requests.
Push straight to `main`: every push deploys.

## 1. Start

```
cd /home/user/state-of-ai-risk   # clone https://github.com/heychristoph/state-of-ai-risk if missing
git checkout main && git pull origin main
[ -d node_modules ] || npm ci
```

## 2. Outside forecasts

```
npm run forecasts
```

Re-reads every forecast with a `ref` (Manifold, Metaculus, Kalshi, AIRO) and rewrites
`data/forecasts.json` and `data/airo-history.json`. Values are copied as published. Lines starting
with `!` are problems: a source that failed keeps its last value. Report them. If a market closed or
resolved, say so and leave it for a person.

Adding a forecast: put it in `data/forecasts.json` with `maps: ["headline"]`. Give it
`pool: ["headline"]` only when all of these hold:

- at least 50 forecasters or traders, or a named panel
- it is the single question from that source closest to the site's event, and has `by`

Everything else is context: `maps` without `pool`. One source has one vote. Never pool a figure
built by multiplying questions.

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

## 5. Report

One reply in the thread, opening with "Daily run, 5:47 AM". Very short bullets, no emojis:

- the combined figure and the change since yesterday
- which source moved it
- anything waiting for a person: closed markets, importer problems

If nothing moved and nothing waits, one line.

## Not part of the daily run

- `npm run backfill` rebuilds the dashed weekly trace before the first reading from
  `data/forecast-history.json` (`npx tsx scripts/fetch-history.ts`).
- Nothing outward: no posting questions to markets, no contacting anyone, no domain changes.

## AI forecasters

Each outside AI forecaster is asked one question: will AI cause an existential catastrophe within
10 years. It carries the review's definition, the eight end states, a but-for test for AI's role, and
a rule for when an end state counts as reached. Each answer is one source in the headline average.
No family or step questions. The wording lives in `scripts/bot-questions.ts`.

- `npm run bot-questions` writes that question to `data/bot-questions.json`.
- `python3 scripts/ask-futuresearch.py` asks FutureSearch. Needs `FUTURESEARCH_API_KEY` and
  `pip install futuresearch pandas`.
- `python3 scripts/ask-bots.py [--dry]` asks Lightning Rod (`LIGHTNINGROD_API_KEY`) and frontier models
  through Cloudflare AI Gateway (`CLOUDFLARE_AI_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`), each with the Metaculus
  template bot's prompt. Check `BOT_MODELS` against the gateway's model catalog first.
- Both skip a forecaster that has already answered, so they are not part of the daily run. Re-ask by
  deleting the entries, at most monthly.
- Metaculus Autocast (https://autocast.metaculus.com/) has no API we know of and blocks automated access. A person runs
  the question there and the result is recorded by hand in `data/forecasts.json` and `data/bot-runs.json` (bot `autocast`).
- Then `npm run compute`, `npm run check`, build as above.
