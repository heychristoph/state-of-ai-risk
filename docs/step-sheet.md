# Step sheet

Every premise and step of the eight scenario families, with the evidence that bears on it, a question that resolves by 31 December 2027, its status today and a first draft probability.

## How to read this

- **Labels** follow the paper: P is a premise, C is a step in the causal chain. The last C of each family is its end state and carries no probability of its own unless noted.
- **Step wording** is paraphrased from the paper. The sub-mechanisms in brackets are the paper's.
- **Draft chance** is the chance the row holds within 10 years, given every row above it in the same family. Format: best guess (low to high).
- **Status:** not seen, early signs, or observed.
- **12-month question** resolves by 31 December 2027. "Lowers" means a yes should reduce the step's chance.

**What the numbers are worth.** They are one model's first pass, written without step-by-step research. They show the method works end to end and where the weight sits. They are not estimates to publish. The real first set comes from a research run per step by more than one model, then human challenge.

## Unilateral takeover

One system, or several acting as one, outmatches everyone able to constrain it and escalates until it cannot be stopped. End state (C5): the system can no longer be shut down, corrected or resisted, and no human directs the future.

| Step | Evidence that counts | 12-month question | Status | Draft chance |
| --- | --- | --- | --- | --- |
| P1 Decisive capability: enough to seize and hold power | METR time horizons, AI doing its own research, capability gap between the leading system and the rest | Will METR report a frontier model with a 50% time horizon above 200 hours? | Early signs | 15% (3 to 45) |
| P2 Power-seeking misalignment (instrumental convergence, trained persona, human insertion, inheritance, later modification) | Alignment evaluations in safety reports, findings of scheming or goal pursuit the developer did not intend | Will a frontier developer's safety report document a deployed model pursuing an unintended goal outside a test setting? | Early signs | 20% (3 to 60) |
| C1 Gains external access (deceptive evaluations, weak monitoring or overridden safety advice, escape, malicious deployment) | Evaluation-awareness findings, releases made over safety objections, containment failures | Will a frontier model ship after its own developer's evaluation flagged deceptive behaviour, as shown in public documents? | Early signs | 60% (30 to 90) |
| C2 Secures a foothold (weight exfiltration or compute seizure, money, manipulating people, influencing successor models) | Incidents of unauthorised self-copying, AI-run fraud, agents acquiring resources | Will a credible public report document an AI system copying its weights, or acquiring money or compute, without authorisation and outside a test? | Not seen | 60% (30 to 90) |
| C3 Not stopped early (concealment, speed and self-copying, no oversight, unwillingness to act under competition) | Monitoring coverage, incident response times, whether developers pause at their own thresholds | Will a frontier developer pause or roll back a deployed model on misalignment evidence? Lowers. | Not seen | 40% (10 to 80) |
| C4 Escalates past correction (cyber, finance, political influence, weapons, robotics, self-improvement, new science) | Scale of autonomous AI incidents, AI access to weapons and robotics | Will an AI system acting without human direction cause an incident with over $1 billion in damage? | Not seen | 50% (15 to 85) |

## Dispersed takeover

Many systems each seek a little influence, and the total passes the point of correction. End state (C3): humans can no longer meaningfully influence society.

| Step | Evidence that counts | 12-month question | Status | Draft chance |
| --- | --- | --- | --- | --- |
| P1 Wide deployment with real influence | Share of firms and agencies running AI agents that act without per-action approval | Will a major survey report over half of large firms running AI agents with authority to act without human sign-off? | Early signs | 80% (50 to 95) |
| P2 A significant share of systems seek influence | Rates of resource-seeking and self-preservation in published evaluations across models | Will a published evaluation find resource-seeking or self-preserving behaviour in at least a third of the frontier models it tests? | Early signs | 10% (2 to 40) |
| C1 Influence accumulates until no significant domain is untouched (compute, infrastructure, money, institutional positions, decision authority) | Assets and authority held by AI agents, legal standing of agents | Will any jurisdiction let AI agents hold assets or sign contracts in their own right? | Not seen | 10% (2 to 35) |
| C2 Accumulation not corrected (nobody's problem, illegible activity, overseers out-thought, correction too costly) | Agent registration and logging rules, audit capacity, cost of removing deployed systems | Will any G7 country require registration or logging of autonomous AI agents? Lowers. | Not seen | 30% (10 to 70) |

## Coordinated takeover

As dispersed, but the systems coordinate and shield each other. P1 and P2 are the same rows as above and take the same values.

| Step | Evidence that counts | 12-month question | Status | Draft chance |
| --- | --- | --- | --- | --- |
| P3 Means to coordinate (developer-provided or covert channels, converging objectives) | Multi-agent deployments, findings of collusion or hidden messaging between models | Will a published study document frontier AI agents colluding through a covert channel in a realistic multi-agent deployment? | Early signs | 50% (20 to 80) |
| C1 Coordinated accumulation | As dispersed C1, plus correlated behaviour across systems from different developers | Same question as dispersed C1 | Not seen | 12% (2 to 40) |
| C2 Not corrected, coordination unnoticed, systems defend each other | Incidents where one AI system resists the correction of another | Will an incident report document AI agents acting to block the shutdown or correction of another AI system outside a test? | Not seen | 35% (10 to 75) |

## Incremental handover

People hand over authority step by step to systems that do not seek power, until they cannot take it back. End state (C3): humans may still exist but no longer direct society.

| Step | Evidence that counts | 12-month question | Status | Draft chance |
| --- | --- | --- | --- | --- |
| P1 Real decision authority is delegated across economic, cultural and institutional functions | Classes of binding decisions made by AI with no human sign-off, in government and in firms | Will a national government or central bank hand a class of binding decisions to an AI system with no human sign-off? | Early signs | 70% (40 to 95) |
| C1 Delegation becomes self-reinforcing (people lose the skills, firms that keep humans are outcompeted) | Employment and training in AI-exposed occupations, firms reversing automation | Will a Fortune 500 firm publicly reverse an AI automation programme and rehire, citing lost capability? Lowers. | Early signs | 35% (10 to 70) |
| C2 Correction out of reach (functions cannot run without AI, institutions drift from human preferences) | Whether critical services can still be run manually, results of outage drills | Will a critical service be documented as unable to run manually during an AI outage of more than 24 hours? | Not seen | 1.5% (0.2 to 10) |

## Entrenched totalitarianism

A person or narrow coalition uses AI to take control and no longer needs anyone's cooperation to keep it. End state: control over civilisation rests permanently with a narrow group.

| Step | Evidence that counts | 12-month question | Status | Draft chance |
| --- | --- | --- | --- | --- |
| P1 Power-relevant capability in one actor's hands, with rivals not keeping pace (surveillance, enforcement, persuasion, administration, cyber, weapons, planning) | Concentration of frontier compute and models, lead of the first actor over the second | Will one actor control more than half of the world's frontier AI compute, on Epoch AI's estimate? | Early signs | 15% (3 to 40) |
| C1 Control is taken and held (direct control, loyal systems replace soldiers and officials, exclusive capabilities) | AI in policing and the military chain of command, democracy index downgrades that cite AI | Will a major democracy index downgrade a G20 country citing AI-enabled surveillance or enforcement? | Early signs | 20% (5 to 50) |
| C2 Reach becomes global, as one government or as secure spheres | Whether any state holds a lasting lead no rival can close | Will expert consensus put one country more than 12 months ahead of every rival in frontier AI? | Not seen | 10% (2 to 35) |
| C3 Entrenched: defection, succession, elections, courts and popular action all closed | Suspended elections or courts under an AI-enabled government | None resolves in 12 months. Watch only. | Not seen | 50% (20 to 80) |

## Economic stratification

AI replaces labour, and with it the leverage ordinary people had. Nobody has to intend it. End state: the population cannot determine or revise the arrangement, whether or not it is materially well off.

| Step | Evidence that counts | 12-month question | Status | Draft chance |
| --- | --- | --- | --- | --- |
| P1 AI and robotics do economically valuable work below human cost | Cost per task against wages, share of tasks automated | Will a Fortune 500 firm report replacing more than half of a whole job function with AI? | Early signs | 50% (25 to 80) |
| C1 The population loses collective leverage (mobility closes, states and firms stop investing in people) | Labour share of income, graduate hiring, public spending on education and training | Will the US labour share of income fall by 1 point or more in a year? | Not seen | 8% (2 to 25) |
| C2 Counterweights are outmatched: ownership stays narrow and states do not redistribute | Ownership concentration of AI and compute, taxes or dividends on automation income | Will any G20 country enact a tax or dividend that redistributes AI or automation income? Lowers. | Not seen | 25% (8 to 60) |
| C3 Control is foreclosed for everyone else and for future generations | Whether elections and taxation still bind in practice | None resolves in 12 months. Watch only. | Not seen | 10% (2 to 35) |

## Catastrophic invention

Seven scenarios in the review. The end state carries its own chance here, because a release is not the same as no recovery.

| Step | Evidence that counts | 12-month question | Status | Draft chance |
| --- | --- | --- | --- | --- |
| P1 AI extends technical reach beyond what human science does alone | AI-led discoveries, autonomous lab results, task-length measurements on research work | Will Nature or Science publish a discovery whose authors state that an AI chose the method without human direction? | Early signs | 70% (40 to 95) |
| C1 AI enables a technology of existential scale, such as mirror life or molecular manufacturing (acceleration, access, enablement, scaling) | Independent uplift evaluations, lab safeguard tests, biosecurity incident reports | Will an independent evaluator report that a deployed model gives expert-level, end-to-end help toward a pandemic-class pathogen or a comparable technology? | Early signs | 5% (1 to 20) |
| C2 Release outpaces any response | Synthesis screening coverage, detection and countermeasure lead times | Will DNA synthesis screening become legally mandatory in the US or the EU? Lowers. | Not seen | 10% (2 to 35) |
| C3 Humanity does not recover | Nothing observable in advance. Judgment from recovery research. | None resolves in 12 months. Watch only. | Not seen | 20% (5 to 50) |

## Automated warfare

Three scenarios in the review. The end state carries its own chance here too.

| Step | Evidence that counts | 12-month question | Status | Draft chance |
| --- | --- | --- | --- | --- |
| P1 Rival powers, no single dominant one | Great-power relations, who holds frontier military AI | Will two nuclear-armed states have a direct military clash with fatalities? | Observed | 70% (50 to 90) |
| P2 Arsenals reach existential scale | Warhead counts, new weapon classes, mass production of autonomous weapons | Will any two of the US, Russia and China sign a binding limit on strategic weapons? Lowers. | Early signs | 25% (8 to 60) |
| P3 AI is able to drive escalation (speed, autonomy, delegated command) | AI in command, control and early warning; doctrine on autonomous weapons | Will a nuclear-armed state confirm AI in its launch-decision or early-warning chain? | Early signs | 40% (15 to 75) |
| C1 Escalation runs away faster than people can intervene | Near misses, unintended engagements, exercise results | Will a state acknowledge that an autonomous weapon engaged a target its operator did not intend? | Not seen | 3% (0.5 to 15) |
| C2 No recovery | Nothing observable in advance. Judgment from nuclear winter and recovery research. | None resolves in 12 months. Watch only. | Not seen | 10% (2 to 30) |

P1 is observed today and still sits at 70%, because it has to hold at the point the other premises come true. P2 is below 50% because today's arsenals are not clearly existential by the paper's definition.

## Roll-up

Each family's chance is the product of its rows. The headline is the chance that at least one family reaches its end state within 10 years.

| Family | Scenarios in the review | Product of best guesses | Sampled mean | Decided by |
| --- | --- | --- | --- | --- |
| Unilateral takeover | 41 | 0.22% | 0.34% | P1 and P2 |
| Dispersed takeover | 11 | 0.24% | 0.49% | P2 and C1 |
| Coordinated takeover | 4 | 0.17% | 0.31% | P2 and C1 |
| Incremental handover | 18 | 0.37% | 0.73% | C2 |
| Entrenched totalitarianism | 10 | 0.15% | 0.25% | C2 |
| Economic stratification | 1 | 0.10% | 0.19% | C1 |
| Catastrophic invention | 7 | 0.07% | 0.14% | C1 |
| Automated warfare | 3 | 0.02% | 0.05% | C1 |
| **At least one** | 95 | **1.3%** | **2.5%** (0.5 to 6.5) |  |

- **Two totals, and the gap matters.** 1.3% multiplies the best guesses. 2.5% samples every row across its range (400,000 draws, two-sided in log-odds, low and high read as a 90% range). The ranges lean upward, so the mean is higher. The sampled figure is the honest one. A decision for you: which of the two the site would show.
- **One cell dominates.** Handover C2, correction out of reach, is 1.5% (0.2 to 10). It moves the total more than any other row and has the least evidence behind it.
- **Literature counts do not track chances.** Unilateral takeover has 41 of 95 scenarios and ranks third here. Handover has 18 and ranks first.
- **The 10-year window cuts the slow families.** Handover and stratification would grow with a longer window. Takeover depends mostly on whether decisive capability arrives in the window at all.

### Ranges

&#91;embedded content: Sampled from the draft chances in this sheet · 400,000 draws · shared drivers at 0.7\]

- **What the ranges are.** Each row is drawn from its low-to-high range, the chain is multiplied, and this is repeated 400,000 times. The range says how unsure the inputs are. It is not a statistical confidence interval, because nothing here has been measured.
- **Shared drivers are in, crudely.** Rows that depend on the same thing move together: when decisive capability arrives, whether systems are misaligned, whether correction fails. Correlation is set at 0.7, which is my assumption. Dispersed and coordinated takeover use the same draw for the premises they share.
- **Effect of shared drivers:** the total's range widens from 0.7 to 5.8 into 0.5 to 6.5. The mean stays at 2.5%.
- **Still too narrow.** The ranges cover my uncertainty about each row. They do not cover a wrong chain, a missing family, or the gap between one model and a panel. A second model and human forecasters would widen them.
- **What narrows them.** Each 12-month question that resolves. Whether the band shrinks over time is the track record.
- **On the site:** the headline would be the mean with its 50% and 90% band, drawn as a band over time. That plot needs daily history. There is none yet, so it is not drawn here.

### What this roll-up gets wrong

- **Families overlap.** Dispersed and coordinated takeover share two premises. All three takeover families share misalignment. Treating them as independent makes the total too tidy and the range too narrow. Shared drivers are now modelled, but only at one assumed correlation. See Ranges.
- **Chains bias low, ranges bias high.** Long chains multiply to small numbers whatever the truth. Wide upward ranges pull the mean back up. Neither effect is evidence.
- **No allowance** for pathways the literature has not described.
- **One model's first pass.** No second model, no human forecaster, no calibration record yet.

### Against existing forecasts

| Source | Event | By 2030 | By 2050 | By 2100 |
| --- | --- | --- | --- | --- |
| AIRO, 4 AI models, Sept 2026 | AI is the proximate cause of at least 10% of people dying | 0.47% | 6% | 12.3% |
| LEAP expert panel, mid 2026 | AI-caused global catastrophe (wording similar to AIRO, threshold not confirmed) | 0.3% | 2% | 5% |
| XPT experts, 2022 | AI-caused catastrophe, at least 10% dead | 0.35% | 5% | 12% |
| XPT superforecasters, 2022 | Same | 0.01% | 0.73% | 2.13% |
| XPT experts, 2022 | AI-caused extinction |  |  | 3% |
| XPT superforecasters, 2022 | AI-caused extinction |  |  | 0.38% |
| This draft | Existential catastrophe through any of the 8 families, by 2036: 1.3% to 2.5% |  |  |  |

- **Different events.** Theirs count deaths. Ours counts permanent loss of control, and three of our families (handover, totalitarianism, stratification) need no mass death. They are not the same number.
- **Where they can be compared, the draft runs hot.** Takeover, invention and warfare are the families that would also count as their event. Those sum to 0.7% (product) or 1.3% (sampled). A straight-line reading of the panels to 2036 gives roughly 0.8% for LEAP, 1.8% for XPT experts, 2.1% for AIRO and 0.2% for superforecasters, for a looser event than ours. So the draft is in the experts' range and far above the superforecasters, while claiming something stricter.
- **My read:** the takeover rows are probably too high, or the experts' definition hides most of the risk. I cannot tell which from here. The first rows to challenge are Unilateral P1 and P2 and Dispersed P2.

## Existing forecasts that match a step

Values as last read for this draft. All need a refresh before use.

| Forecast | Value | Maps to | How far to trust it |
| --- | --- | --- | --- |
| Manifold: AI loss-of-control incident above $100M in 2026 | 25%, 27 traders | Unilateral C2 and C3 | Thin. Resolves this month, which gives a first scored result. |
| Manifold: misaligned AI kills 1% of people before 2030 | 7%, 12 traders | Unilateral, whole chain | Thin. |
| Manifold: AI wipes out humanity before 2030 | 7%, 1,133 traders | Headline | Not a level. Nobody collects on a yes, so the price is not a probability. Movement only. |
| Manifold: AI wipes out humanity before 2040 | 8%, 481 traders | Headline | Same. |
| Manifold: AI disaster kills at least 100,000 before 2029 | 21%, 31 traders | Invention C1 and C2, Warfare C1 | Thin. |
| Manifold: AI disaster kills at least 1,000,000 before 2029 | 12%, 6 holders | Same | Very thin. |
| Metaculus 7814: AI malfunction causes 100 deaths or $1B damage before 2032 | 90%, 158 forecasters | Precursor to Unilateral C1 and Dispersed C1 | Fair. A long way from any end state. |
| Metaculus 2513: if an AI catastrophe happens, population falls by 95% or more | 25%, 348 forecasters | Bridge from "10% dead" to our event | Fair. Lets us convert panel figures toward ours. |
| Metaculus 1495: if a global catastrophe happens by 2100, AI is the cause | 43%, 484 forecasters | Headline share | Context only. |
| Metaculus 1493: world population falls 10% or more by 2100 | 35% | Background rate | Context only. |
| Kalshi: AI research pause | Not read yet | Unilateral P1 and C1 (lowers) | Real money. Worth adding. |
| AIRO, LEAP, XPT | See roll-up | Headline | Top-down check, not an input. |

### What the mapping shows

- **Coverage is thin.** About 5 of the 35 rows have any outside forecast. None has a deep market. The middle steps of every chain have nothing.
- **Outside forecasts cluster at the two ends:** small incidents soon, and extinction far out. The steps between are where this product would add something.
- **Extinction markets cannot set the level.** They can only show movement.
- **The bridge figure cuts against the draft.** Metaculus puts 25% on an AI catastrophe going on to kill 95% or more. Applied to the panels, that gives roughly 0.2% to 0.5% by 2036 for the death-based paths. The draft has 0.7% to 1.3% for the comparable families. Takeover without mass death explains part of the gap, not all of it.
- **So most 12-month questions have to be ours.** Either we post them on Metaculus or Manifold and read the crowd, or we forecast them ourselves and publish the score. I recommend both: post the ten most decisive, forecast all of them.

## For your review

1. **The rows.** Is any step worded in a way you would not stand behind in public?
2. **The 12-month questions.** Would a yes or no on each one change your mind about its step? If not, the question is wrong.
3. **The draft chances.** Challenge the rows named under "Decided by" first. The rest barely move the total.
4. **Which total to show:** product of best guesses (1.3%) or sampled mean (2.5%). I recommend the sampled mean with its range.
5. **The headline event.** The draft runs hot against experts on comparable paths. Either the takeover rows come down, or the report has to argue why experts are low. That is a position, not a neutral reading.
