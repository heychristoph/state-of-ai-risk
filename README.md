# State of AI Risk

A probability on every step of the eight known ways AI could cause an existential catastrophe, updated as evidence arrives and rolled into one number: the chance of an AI-caused existential catastrophe within the next 10 years.

Status: in preparation. Every number in this repository is a draft.

## Where things are

```
data/families/*.json     the eight scenario families: premises, steps, ranges, 12-month questions
data/sources.json        cited sources
docs/concept.md          what this is and why
docs/step-sheet.md       the first full pass over all 35 rows, with the roll-up
docs/reference/          the reference calculation for the ranges
src/                     the Astro site
worker/                  the Cloudflare Worker (analytics endpoint) and the .com redirect
.github/workflows/       CI and the manual deploys
brand/                   logo masters
```

## Run it

```
npm install
npm run dev        # site at localhost:4321
npm run build      # build to dist/
```

## Credits

The eight scenario families and their step structure come from the Existential Risk Observatory, the MIT AI Risk Initiative and the Future of Life Institute: [Existential Risk Scenarios from AI: A Systematic Review](https://existentialriskobservatory.org/papers_and_reports/Existential_Risk_Scenarios_from_AI_A_Systematic_Review.pdf) (2026), used under CC BY 4.0. Step wording is paraphrased. The probabilities are ours. The review's authors have not reviewed or endorsed this project.

Code MIT. Data and text CC BY 4.0.
