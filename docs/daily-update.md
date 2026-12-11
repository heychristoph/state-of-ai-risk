# Daily update

What the scheduled run does each morning. One thread, cloud only, no subagents, no pull requests.
Push straight to `main`: every push deploys.

## 1. Start

```
cd /home/user/state-of-ai-risk   # clone https://github.com/heychristoph/state-of-ai-risk if missing
git checkout main && git pull origin main
[ -d node_modules ] || npm ci
```

Note the date of the last reading in `data/history.json`. Evidence is searched from that date on.

## 2. Outside forecasts

```
npm run forecasts
```

Re-reads every forecast with a `ref` (Manifold, Metaculus, Kalshi, AIRO) and rewrites
`data/forecasts.json` and `data/airo-history.json`. Values are copied as published. Lines starting
with `!` are problems: a source that failed keeps its last value. Report them. If a market closed or
resolved, say so and leave it for a person.

Adding a forecast: put it in `data/forecasts.json` with `maps` (the steps it bears on, or
`headline`). Give it `pool` only when all of these hold:

- it asks about the same event as the step, at face value, with no conversion by us
- at least 50 forecasters or traders, or a named panel
- for `headline`: it is the single question from that source closest to the site's event, and has `by`

Everything else is context: `maps` without `pool`. One source has one vote, so several pooled
questions from one source are averaged first. Never pool a figure built by multiplying questions.

## 3. Evidence

For every step that is not `sameAs` (31 of them), search the web for sources published since the
last reading. The step's `evidence` field in `data/families/*.json` says what kind of source counts.
Start with the steps at the top of "Where the weight sits" on the home page.

What counts: a dated, public, primary source that bears on one step. An incident report, an
evaluation, a safety or system card, a law or bill, a deployment, an official statistic. Commentary
on old evidence does not count. News that is only alarming or reassuring does not count.

For each item that counts, open the page, confirm the publication date, and append an entry to
`data/log.json` (shape: `Entry` in `src/engine/types.ts`):

- `id`: `<today>-<short-slug>`, `date`: today, `published`: the source's own date
- `step`: `family.step`. For a `sameAs` step, log against the step it points to
- `kind`: `evidence`, with `direction` (`up` or `down`) and `strength`
- `summary`: what it shows and why it bears on this step, two or three plain sentences
- `by`: your model id

Strength, the same for every step:

- `weak` (odds x1.11): one source, indirect, or a proposal rather than a fact. Status `applied`.
- `moderate` (odds x1.28): a primary source that documents the thing the step asks about, or
  several independent sources. Status `applied`.
- `strong` (odds x1.65): the step's own event happened, or was ruled out. Status `proposed`. A
  person applies it.

Limits, enforced by `npm run check`: one source moves a step once, a step moves at most 0.5 log-odds
a day, the log is append-only and in date order. Never edit or delete an entry. Correct a mistake
with a new entry.

Question resolutions: if a step's 12-month question has clearly resolved, add an entry with
`kind: resolution`, `outcome`, status `proposed`. A person applies it.

Never invent a source. Every entry needs a URL opened in this run. If nothing qualifies, log
nothing.

## 4. Reading

```
npm run compute
npm run check
npm run build
npm run og      # redraws the share image, public/og.png, from the built site
npm run build
```

`compute` writes today's reading into `data/history.json`. `check` must pass. If it fails, fix the
data it names. Do not edit the checks to make them pass.

## 5. Publish

```
git add -A && git commit -m "Daily reading <date>" && git push origin main
```

## 6. Report

One reply in the thread, opening with "Daily run, 5:47 AM". Very short bullets, no emojis:

- the combined figure and our step model, and the change since yesterday
- what moved and why, with links
- anything waiting for a person: proposed entries, closed markets, importer problems

If nothing moved and nothing waits, one line.

## Not part of the daily run

- `npm run backfill` rebuilds the dashed weekly trace before the first reading from
  `data/backfill.json` and `data/forecast-history.json` (`npx tsx scripts/fetch-history.ts`). Run it
  only after adding backfill evidence or changing a baseline.
- Changing a baseline or a range's width is a person's decision, logged as a `revision`.
- Nothing outward: no posting questions to markets, no contacting anyone, no domain changes.

## AI forecasters on every step

Outside AI forecasters are asked our steps as written, so every step can have independent votes.

- `npm run bot-questions` writes each step and each 12-month question as a self-contained question,
  `data/bot-questions.json`. A step's earlier steps are its condition.
- `python3 scripts/ask-futuresearch.py [steps|questions|all] [--limit N]` asks FutureSearch and stores
  each answer in `data/forecasts.json` as source `bot`. A step answer is pooled into that step as one
  vote. Needs `FUTURESEARCH_API_KEY` and `pip install futuresearch`. It skips what is already answered,
  so it is not part of the daily run. Re-ask by deleting the entries, at most monthly.
- Then `npm run compute`, `npm run check`, build as above.
- `python3 scripts/ask-bots.py [steps|questions|all] [--limit N] [--dry]` does the same with Lightning Rod
  (`LIGHTNINGROD_API_KEY`) and with frontier models through Cloudflare AI Gateway
  (`CLOUDFLARE_AI_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`), each prompted with the Metaculus template bot's
  prompt. One vote per forecaster. Check `BOT_MODELS` against the gateway's model catalog first.
