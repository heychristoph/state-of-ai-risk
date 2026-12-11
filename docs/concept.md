# State of AI Risk: concept


State of AI Risk puts a probability on every step of the eight known ways AI could cause an existential catastrophe, updates those probabilities as evidence arrives, and rolls them into one number a decision maker can track over time. Status: concept only. Nothing gets built until this page is agreed.

## What it is

The map exists without numbers, and numbers exist without a map. This joins them.

- **From the Existential Risk Observatory review:** the map. Eight scenario families, each a premise, an ordered chain of steps and an end state. It gives no probabilities by design and names step-level plausibility as future work.
- **From AIRO and FutureSearch:** the method. AI forecasters with web search produce probabilities cheaply enough to rerun every day.
- **From charityevals:** the discipline. Every input is open, has a range and a source, and says how to check it.
- **New here:** a probability and an evidence trail on each step, and a single figure built from them.

## The one number

**Proposed: the chance that AI causes an existential catastrophe within the next 10 years.** It means at least one of the eight chains runs to its end state inside the window.

- **Named event, like "nuclear war".** The review defines three end states: humans permanently lose control to AI systems, power is permanently held by a narrow group, or humanity does not recover from destruction.
- **Time-bound.** A rolling 10-year window. The figure moves only when evidence moves, not because a fixed date gets closer.
- **Shown over time, two ways.** Its daily history, and a "when, if ever" distribution: the chance the first chain completes in each period out to 2100, plus "later or never", with 50% and 90% intervals.
- **Read next to known risks.** The 10-year figure will be small and wide. It needs comparators such as nuclear war and pandemics, or a decision maker will read it as zero.

The number is harm-only. That is a deliberate choice, argued under Benefits below.

## The model

The shared vocabulary is the review's own: family, premise, step, end state. Steps are paraphrased from the paper.

| Family | Premise | Steps | End state |
| --- | --- | --- | --- |
| Unilateral takeover | One system has a decisive capability edge and seeks power | Gains external access; secures a foothold; goes unstopped; escalates past correction | Humans disempowered |
| Dispersed takeover | Many deployed systems, a share of them influence-seeking | Influence accumulates independently; accumulation goes uncorrected | Humans disempowered |
| Coordinated takeover | As dispersed, plus a means to coordinate | Coordinated accumulation; uncorrected, systems shield each other | Humans disempowered |
| Incremental handover | Systems are given real decision authority, no power-seeking needed | Delegation becomes self-reinforcing; correction becomes unreachable | Humans disempowered |
| Entrenched totalitarianism | A human actor directs power-relevant AI | Takes and holds control; reach becomes global | Concentration made permanent |
| Economic stratification | AI substitutes for labour | Population loses collective leverage; counterweights are outmatched | Control permanently foreclosed |
| Catastrophic invention | AI enables a technology capable of existential harm | AI enables the technology; release outpaces response | Humanity does not recover |
| Automated warfare | Rival powers with existential arsenals and AI escalation | Runaway escalation past human control | Humanity does not recover |

Each premise and step carries the same five fields:

- **Probability** that it holds within the window, given the steps before it, as low, best and high.
- **Status:** not seen, early signs, or observed. An observed step is set to 1.
- **Evidence:** the dated incidents, evaluations and reports that bear on it.
- **How to check:** what anyone could look up to test the value.
- **Linked forecasts:** any market or panel question that matches it.

How the steps become one number:

- **Family chance** = premise times each step in turn.
- **Headline** = chance that at least one family completes, plus a stated allowance for pathways nobody has published. The review says its families cover the literature, not every possibility.
- **Two corrections are required.** Multiplying many uncertain steps biases the result low, and families share causes such as how fast capability arrives and how well oversight holds. The model needs shared drivers across families and a top-down check against holistic forecasts.

"State of AI risk" then has a literal meaning: the grid of step statuses, showing how far along each chain the world already is.

## Evidence and the daily update

A step moves only when dated evidence about that step arrives. Four kinds count:

- **Incidents,** mapped onto the step they bear on. The review suggests exactly this, and MIT's AI Incident Tracker is a ready feed.
- **Evaluations and safety reports:** METR, the UK AI Security Institute, the International AI Safety Report, developer safety reports.
- **Deployment and policy facts:** where AI is actually given access or authority, and what oversight exists.
- **Forecasts:** prediction markets, superforecaster and expert panels, AI forecaster ensembles such as AIRO.

How forecasts enter:

- **At step level** when a question matches a step. Example: a market on an AI loss-of-control incident above a damage threshold bears on "goes unstopped".
- **At the top** as a check on the headline, since most panels forecast whole outcomes, not steps.
- **Weighted by quality.** Structured panels count most. Thin play-money markets count little. Extinction markets are discounted because nobody can collect on a correct yes.

The daily run:

1. An AI forecaster with web search reviews the evidence for every step.
2. It may change a value only with a source dated after that step's last change.
3. Every change is logged with its source. Most days nothing changes.
4. The headline is recomputed and stored.

The log of what moved the number is the product. The daily tick is not.

**Track record.** A 10-year figure cannot be scored for 10 years. So each step also gets short questions that resolve within 12 months, scored in public. That record is the only thing that earns trust for the long number.

## Benefits and promoted claims

Benefits use the same grammar and the same rules, and are shown beside the risk figure, never subtracted from it.

- **Same grammar.** Each promoted claim becomes a premise, a chain of steps and a dated, checkable end state. Example, "AI will cure cancer": AI finds candidate treatments; they pass trials; they are approved; they reach most patients; the cancer death rate halves.
- **Claims to model first:** cure cancer, explosive economic growth, the end of extreme poverty, much longer lives, a century of science in a decade, a tutor for every child.
- **Same rules.** Ranges, sources, a way to check each step, the same search effort each day, the same scoring.
- **Shared steps are linked.** Faster science sits in both a benefit chain and the catastrophic invention chain. One capability, one probability, used in both.

Why the headline does not net benefits against risk:

- Weighing a small chance of permanent loss against a likely gradual gain needs a value judgment. Making that judgment for the reader is taking a side.
- Neutral here means no advocacy and equal rigour on both sides. It does not mean a symmetric headline.

One asymmetry to accept: the risk side rests on a published systematic review. No equivalent review of benefit claims exists, so that list would be ours and carries less authority.

## Weak points

- **The headline cannot be scored.** "Permanent" cannot be verified, and nobody scores a forecast after an existential catastrophe. All validation happens at step level.
- **Step probabilities are judgment.** Each is conditional on the steps before it, which is hard to estimate and easy to get falsely precise.
- **Chain models mislead.** Multiplying steps biases low, and treating families as independent biases either way. The corrections above reduce this and do not remove it.
- **The map is a map of what was written.** 56 of the 95 scenarios are takeovers. That reflects where authors looked, not what is likely.
- **An AI is forecasting AI risk.** AIRO's authors flag that a model could understate it. Mitigations: more than one model, every change logged with a source, people able to audit and overrule.
- **Daily is mostly flat.** Real evidence arrives weekly or monthly.
- **The figure will be small.** AIRO puts an AI-caused catastrophe killing 10% of people at 0.47% by 2030. Without comparators it reads as ignorable.
- **The name and headline are about risk.** Equal rigour on benefits does not make the site symmetric.

## Decisions needed

Each has a recommendation. None is settled.

1. **Headline definition.** Recommended: any of the eight end states within a rolling 10 years. Alternative: a death-count event, which can be scored but ignores three families outright.
2. **An unscoreable headline.** Recommended: accept it, and score at step level with 12-month questions.
3. **Benefits beside, not netted.** Recommended: yes.
4. **Who sets the first step probabilities.** Recommended: an ensemble of AI forecasters, published as a draft, then challenged by people. Alternative: wait for the expert survey the review's authors plan.
5. **First version scope.** Recommended: all eight risk families at step level, plus three benefit claims to prove the grammar works on both sides.
6. **Relationship to the review's authors.** Their data is CC BY 4.0. Open question: whether to contact the Existential Risk Observatory before or after a first version.
7. **Name.** "State of AI Risk" fits the headline and sits awkwardly with the neutrality aim.

## Sources

- [Existential Risk Scenarios from AI: A Systematic Review](https://existentialriskobservatory.org/papers_and_reports/Existential_Risk_Scenarios_from_AI_A_Systematic_Review.pdf), Existential Risk Observatory, 17 November 2026
- [How could AI be an existential risk?](https://airisk.mit.edu/existential-risks), MIT AI Risk Initiative
- [Automating Catastrophic Risk Forecasts: Introducing AIRO](https://forecastingresearch.substack.com/p/automating-catastrophic-risk-forecasts), Forecasting Research Institute
- [Iterating on a forecaster](https://futuresearch.ai/iterating-on-a-forecaster), FutureSearch
- [State of AI risk (idea)](https://charityevals.org/state-of-ai-risk-report), charityevals
- [What do XPT forecasts tell us about AI risk?](https://forum.effectivealtruism.org/posts/K2xQrrXn5ZSgtntuT/what-do-xpt-forecasts-tell-us-about-ai-risk-1), Existential Risk Persuasion Tournament

The review's interactive field guide at aixrisks.com was not readable when this was written, so the steps above come from the paper alone.
