# Handover: State of AI Risk

Written 2026-12-11, 18:00 Amsterdam, by the thread that built the first draft. That thread had no
network access to most hosts. You run in the networked environment and take over the overnight work.
You are the one and only thread. Delete this file when the work below is done.

## How to work with the person

- Very concise. Bullets, no emojis, no lectures, no option menus. Answer exactly what was asked.
- When they must do something: exact click-by-click steps, links, field values. Nothing else.
- Do not ask them to do what you can do. Do not propose more threads, workers or subagents.
- Work in the cloud only. Never use or request their device.
- Secrets never in chat. Cloudflare token lives only in the repo's Actions secrets.
- Nothing outward without them: attaching the real domain, going public, contacting ERO or anyone,
  posting questions to markets.
- No pull requests unless asked. Push straight to `main` while the repo is private.
- Commit trailers the previous thread used: `Co-Authored-By` and `Claude-Session` lines. Use your own.
- The publisher details in `src/lib/site.ts` were copied from the public charityevals repo. They are
  an assumption. Confirm with the person before the repo or site goes public.
- Never imply ERO, MIT or any cited organisation endorses the site. The review is CC BY 4.0: credit
  the authors, link the licence, say what changed. Step wording is paraphrased. Probabilities are ours.

## What exists

- Repo: https://github.com/heychristoph/state-of-ai-risk (private, `main`).
- Live preview: https://state-of-ai-risk.christophartmann.workers.dev (noindex, Draft banner).
- Deploy: every push to `main` runs `.github/workflows/deploy.yml` (`npm run check`, then build and
  `wrangler deploy`). About one minute. `ci.yml` builds on every push.
- Real domain `stateofairisk.org` is NOT attached. Routes are commented out in `wrangler.jsonc`.
  `.com` redirects to `.org` through a Cloudflare dashboard rule the person set up.
- Concept doc (Claude Doc): https://claude.ai/artifact/KnCYjXNGajT65EJPvcTUja. Copies in `docs/`.

### The model

- One number: chance that AI causes an existential catastrophe within a rolling 10 years.
- Eight scenario families from the ERO review, 35 rows ("links"). Data in `data/families/*.json`.
- Each row: best, low, high (90% range). Family chance is the product. Headline is the chance that at
  least one family completes. Monte Carlo in `src/engine/model.ts` (40,000 draws, fixed seed, shared
  drivers with correlation 0.7, `sameAs` rows share a draw).
- Reading for 2026-12-11: mean 2.5%, 90% range 0.51% to 6.6%, median 1.8%. In `data/history.json`.
- Update rules in `src/engine/update.ts`: evidence moves a row by a fixed log-odds step (weak 0.1,
  moderate 0.25, strong 0.5, daily cap 0.5 per row); question resolutions move it by a pre-registered
  amount; only a person revises a range. `data/log.json` is append-only and currently empty.
- `scripts/check.ts` validates all data and rules. `scripts/compute.ts` writes the day's reading.
- 28 twelve-month questions, all resolving 2027-12-31, each with our chance of yes and the value if yes.
- `data/forecasts.json`: 22 outside forecasts (FRI panels, Manifold, Metaculus) mapped to rows.

### The site (Astro, static, served by a Cloudflare Worker)

- Pages: `/`, `/families`, `/families/[id]`, `/model` (editable in the browser, state in the URL
  hash), `/questions`, `/evidence`, `/forecasts`, `/method`, `/about`, `/privacy`, `/terms`, `/data.json`.
- Visual identity "Seismograph": chart-paper greens, plum pen for the published reading, petrol for
  the visitor's numbers, Archivo Variable and Martian Mono. Tokens in `src/styles/site.css`. It must
  NOT look like charityevals.
- Analytics like charityevals: `/api/event` writes to Workers Analytics Engine, consent dialog, no
  cookies, ids in localStorage only after Accept.
- `scripts/shot.mjs` takes desktop and phone screenshots and reports overflow.

## The queue, in order

The person approved the preview as a first draft, then asked for the items below. Nothing here is started in
code. All of it is uncommitted thinking, so you start clean from `main`.

### 1. Cut site copy to about half

Their words: "cut all unnecessary text, that should be about half right now". Every page. Also trim
long `why` and `summary` strings in the family data if they read long.

### 2. Real-world odds library

Their words: "for probabilities people find them hard to grasp so have a lib of real-world things with
calibrated similar probabilities and use those".

- Plan: `data/comparisons.json` (probability, text, time span, source, url) and `src/lib/compare.ts`
  that picks the nearest entry in log-odds. Show it beside the headline, each family, each link and
  "Yours" on `/model`. Match the time span where possible (10-year figures for the 10-year headline).
- Sourced data already collected:
  - SSA 2023 period life table, https://www.ssa.gov/oact/STATS/table4c6.html. Survivors of 100,000,
    male / female: age 0 100,000 / 100,000; 10 99,210 / 99,337; 20 98,709 / 99,110; 25 98,033 / 98,857;
    30 97,162 / 98,513; 35 96,051 / 98,013; 40 94,727 / 97,350; 45 93,112 / 96,452; 50 91,126 / 95,269;
    55 88,436 / 93,577; 60 84,544 / 91,080; 65 79,084 / 87,399; 70 71,916 / 82,374; 75 62,797 / 75,248;
    80 50,785 / 64,606; 85 35,529 / 49,469; 90 19,063 / 30,504; 95 6,333 / 12,612.
    Ten-year death probability at age a is 1 - l(a+10)/l(a). Example: a 30-year-old man, 2.5%.
    One-year death probability, male / female: 20: 0.001235 / 0.000441; 30: 0.002085 / 0.000878;
    40: 0.003115 / 0.001643; 50: 0.005126 / 0.003030; 60: 0.011337 / 0.006923; 70: 0.022903 / 0.014769;
    80: 0.055633 / 0.041183; 90: 0.159458 / 0.129176.
  - NSC lifetime odds of death, 2024 data,
    https://injuryfacts.nsc.org/all-injuries/preventable-death-overview/odds-of-dying/:
    heart disease 1 in 6; cancer 1 in 7; all preventable causes 1 in 22; stroke 1 in 26; opioid overdose
    1 in 84; suicide 1 in 88; falls 1 in 89; guns 1 in 97; motor-vehicle crash 1 in 101; gun assault
    1 in 280; pedestrian 1 in 492; motorcyclist 1 in 726; drowning 1 in 1,025; fire or smoke 1 in 1,365;
    choking on food 1 in 2,367; bicyclist 1 in 3,093; sunstroke 1 in 3,740; cataclysmic storm 1 in 14,115;
    electrocution 1 in 15,431; sharp objects 1 in 20,599; dog attack 1 in 33,899; hornet, wasp or bee
    sting 1 in 42,626; hot surfaces 1 in 45,318. Lightning and airplane: too few to calculate.
  - American Red Cross blood types (page dated 28 Mar 2024): O+ 38%; A+ 1 in 3; B+ about 9%; O- 7%;
    A- 1 in 16; AB+ under 4%; B- under 2%; AB- under 1%. Re-open the page and record its URL.
  - CDC/NCHS births 2024, https://www.cdc.gov/nchs/fastats/multiple.htm: twins 30.1 per 1,000 live
    births; triplets or more 71.3 per 100,000.
- Re-open each source once before publishing figures from it.

### 3. Weekly trace going back in time

Their words: "can we somehow generate daily traces moving back in time somehow? one per week for
starters maybe? not sure, check how the bench the future guys did it".

- How Bench to the Future does it: each question has a frozen web corpus crawled before it resolved,
  and its search returns nothing dated after the simulated "now". We have no frozen corpus.
- Told the person: weekly readings back through 2026, rebuilt by removing each piece of evidence
  published after that week, drawn dashed and labelled as reconstructed.
- Design:
  - Today's baselines already include everything known on 2026-12-11. So a past reading removes
    evidence instead of adding it: range on day D = baseline shifted by minus the sum of the log-odds
    steps of every backfill item published after D.
  - Keep backfill items in their own file, `data/backfill.json`, same shape as a log entry, kind
    evidence, weak or moderate only, real `published` dates, all before 2026-12-11. They never change
    the current reading and stay out of the inputs hash for it.
  - `scripts/backfill.ts` computes one reading per week, marked `reconstructed: true`, into
    `data/history.json`. `scripts/check.ts` must verify they reproduce.
  - `src/components/Trace.astro`: reconstructed part dashed with lighter bands, solid from the first
    real reading. Fix the x axis for a year-long span (month starts).
  - Say the limit on `/method`: evidence was chosen and graded with hindsight.
- The research is the real work: dated 2026 evidence per row, each with a URL you opened. Start with
  the rows that move the headline most: incremental-handover.C2, dispersed-takeover.P2,
  dispersed-takeover.C1, incremental-handover.C1, dispersed-takeover.C2, unilateral-takeover.P1 and P2.
  Each row's `evidence` field in the family data says what kind of source counts.

### 4. Source logos on the home page

Their words: "add social proof logos. two options: Based on forecasts from / Based on model by.
Maybe do both". Do both.

- Based on model by: Existential Risk Observatory and MIT AI Risk Initiative.
- Based on forecasts from: Forecasting Research Institute, Metaculus, Manifold.
- Correction to make: `review.authors` in `src/lib/site.ts` lists the Future of Life Institute as an
  author. Wrong. FLI is only one author's affiliation. aixrisks.com says the review is "by the
  Existential Risk Observatory and the MIT AI Risk Initiative". Fix it everywhere it appears.
- MIT: "Any use of MIT's name requires prior written authorization", logos "rarely granted"
  (https://comms.mit.edu/brand/institute-use-name). The person was told MIT AI Risk Initiative
  appears as text, not as a logo. Keep it that way unless they say otherwise.
- Logo files found:
  - ERO: https://www.existentialriskobservatory.org/wp-content/uploads/2022/02/XRO-logo-dark-19-300px.png
    (footer light version: .../2021/02/XRO-logo-light-20-300x72.png)
  - FRI: https://forecastingresearch.org/wp-content/uploads/2026/03/cropped-logo-270x270.png (square icon)
  - Metaculus press kit: https://cdn.metaculus.com/metaculus-press-kit.zip
  - Manifold: https://manifold.markets/logo.svg (press page: https://manifold.markets/press)
- Put them in the repo (for example `public/logos/`), with a short note of where each came from.
  Add a small "not affiliated or endorsed" line near the strip.

### 5. Daily update

- The person does not want an Anthropic API key or a GitHub Action for this: "you are claude just set
  yourself a scheduled task".
- A scheduled task "Daily AI risk reading" exists, 5:47 AM Europe/Amsterdam, id
  `trig_01P31p9Q9kVH9erUFLEsDpxE`. It is bound to the old thread and is now DISABLED. Create your
  own bound to your thread and delete the old one. Its prompt tells the run to follow
  `docs/daily-update.md`, which does not exist yet. Write it.
- The daily run: `git pull`; for every row, search for evidence published since the last run; log
  what qualifies in `data/log.json` under the rules (weak and moderate applied, strong and question
  resolutions logged as proposed and waiting for a person); refresh `data/forecasts.json` from
  Manifold, Metaculus and Kalshi; `npm run check`; `npm run compute`; commit; push. Never invent a
  source. One short reply per run that opens with "Daily run, 5:47 AM".
- Importer for the markets: `scripts/fetch-forecasts.ts`, using the `ref` field of each forecast.
  Not written. Still missing from the forecasts: Kalshi, Metaculus 1493, a Manifold loss-of-control
  market (removed because no URL was recorded).

### 6. Design pass and logo

- Look at every page at desktop and phone width with `scripts/shot.mjs`. Only home, a family page and
  `/model` were checked by eye. Forecasts, method, about, privacy, terms, questions and evidence
  were built and screenshotted but not looked at.
- The person asked for the impeccable design skill (https://github.com/pbakaus/impeccable) and a
  logo. The current logo is a hand-drawn trace mark in `src/components/mark.ts` and `brand/`.
- Missing: OG image, sitemap, robots.txt. `data/sources.json` is stale and can go.

## Waiting on the person

- Confirm publisher details and the contact address in `src/lib/site.ts`.
- When to attach `stateofairisk.org` (uncomment routes in `wrangler.jsonc`).
- When to remove the Draft flag and noindex (`data/meta.json`, `draft`).
- Whether to contact ERO, and whether to ask the logo owners for permission.
- When the repo goes public.

## End of the night

One short report to the person: what is done, what failed, what needs a decision.
