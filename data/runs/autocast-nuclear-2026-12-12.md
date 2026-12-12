# Metaculus Autocast: nuclear run 2026-12-12

The record as Autocast's public API returns it is in the .json file beside this one. This file is the same text, unchanged, in readable form.

- Question: Will nuclear war cause an existential catastrophe between December 11, 2026 and December 11, 2036?
- Record: https://autocast.metaculus.com/questions/bdf1724f-7e20-43c7-a1ed-7733f78386a8
- forecast_id: cmxkjhlsy07grp818rcg24sgt
- created_at: 2026-12-12T14:58:04.834Z
- model_tier: full
- model_name (API field): openrouter:anthropic/claude-opus-5-5
- requested_count: 3, usable_count: 3
- aggregate_pmf: [0.999, 0.001]
- Forecasters: Claude 0.001, GPT 0.001, Gemini 0.001
- Sources: 20, 70, 57 (117 distinct)
- Key factors:
  - Expert estimates put nuclear existential risk near 0.1% per century (down, high)
  - Survivors would likely rebuild even after a full war (down, high)
  - Full-scale great-power war around 2% this decade (down, high)
  - Limited and regional nuclear wars rarely threaten humanity (down, medium)
  - New START expired; arsenals growing without limits (up, medium)
  - Nuclear winter models project billions of famine deaths (up, medium)
  - Nuclear winter severity is disputed by rival models (down, low)
  - Collapse and dystopia pathways add to extinction risk (up, low)
  - Military AI may speed escalation and false alarms (up, low)

## Summary

The forecast sits at about **0.1%**, because a nuclear war must be both large and **unrecoverable** to count. [**Expert and superforecaster estimates**](#key-factor-521eef36-ad80-472b-ab52-005ed7a96bb2) put nuclear existential risk near **0.1% per century**, and [**survivors would likely rebuild**](#key-factor-d8ca1449-02a1-43aa-a2d6-8ddef11813d3) even after a full exchange. A [**full-scale war this decade**](#key-factor-f9e4ba44-a4c2-4dda-a868-ffc57d62d0f1) is judged at only about **1–3%**. Pushing upward are the [**February 2026 expiry of New START**](#key-factor-1009a8e5-69de-4c1e-8acf-709fb4a8f1dd) and growing arsenals, plus [**nuclear winter models projecting billions of famine deaths**](#key-factor-fe99496a-580f-473d-95a9-a3c2497f40e1). Multiplying war odds by a roughly 2–5% chance of an existential outcome gives about 0.1%.

---

## Claude: YES 0.001

My forecast is about 0.1%. Experts and forecasters judge that even a large nuclear war would very probably leave survivors who could rebuild. The chance of nuclear weapons being used in this decade is much higher than that, maybe a few percent to 10%.

**Starting estimates.**
- Toby Ord puts the chance of an existential catastrophe from nuclear war at 1 in 1,000 by 2120 ([static1.squarespace.com](https://static1.squarespace.com/static/635693acf15a3e2a14a56a4a/t/64f0a7838ccbf43b6b5ee40c/1693493128111/XPT.pdf)).
- In the 2022 Existential Risk Persuasion Tournament (XPT), the median superforecaster gave 0.074% for nuclear war cutting the population below 5,000 by 2100. Nuclear experts gave 0.55% ([forum.effectivealtruism.org](https://forum.effectivealtruism.org/posts/YyBoSSaWpNacLnCji/what-do-xpt-forecasts-tell-us-about-nuclear-risk)).
- For a nearer horizon, the superforecaster median was 0.01% by 2050 ([forum.effectivealtruism.org](https://forum.effectivealtruism.org/posts/YyBoSSaWpNacLnCji/what-do-xpt-forecasts-tell-us-about-nuclear-risk)).
- 80,000 Hours puts overall nuclear existential risk at roughly 1 in 10,000, and thinks most published estimates overstate how severe nuclear winter would be ([80000hours.org](https://80000hours.org/problem-profiles/nuclear-security/)).

Spread over a 10-year window, these give roughly 0.01% (superforecasters) to about 0.07% (domain experts) for extinction alone. This question counts more than extinction: unrecoverable collapse and a permanently entrenched dystopia also qualify. That could perhaps double the extinction-only figures.

**Chance of nuclear use.** Metaculus forecasters give 33% that a nuclear weapon is detonated as an act of war by 2050 [Q4779]. That works out to a few percent per decade. But most of those scenarios are limited or regional uses, which could not be existential. Only a full US–Russia exchange, possibly also involving China, followed by a severe nuclear winter could plausibly cause unrecoverable collapse. Even then, most analysts expect parts of humanity to survive and eventually recover.

**Current conditions push the risk up somewhat.**
- New START expired in February 2026, leaving no binding limits on US and Russian strategic arsenals for the first time since 1972 ([news.un.org](https://news.un.org/en/story/2026/11/1168903)).
- China's arsenal is moving toward rough parity with the US and Russia ([foi.se](https://www.foi.se/en/foi/news-and-pressroom/news/2026-11-24-russias-nuclear-doctrine-at-a-crossroads.html)).
- Russia is warning of escalation with NATO around Kaliningrad and the Baltic ([tass.com](https://tass.com/politics/2231325)).
- SIPRI finds that military AI is likely to make existing nuclear escalation risks worse ([sipri.org](https://www.sipri.org/publications/2026/other-publications/reducing-risk-nuclear-escalation-age-military-artificial-intelligence)).

Partly offsetting this, the November 2026 Shenzhen summit produced a joint US–Russia–China pledge to hold talks on reducing nuclear risk. It had no timetable or specific measures ([foreignpolicy.com](https://foreignpolicy.com/2026/11/25/shenzhen-summit-trump-xi-putin-nuclear?tpcc=recirc_latest062921)).

**Bottom line.** Combining roughly 1–3% for a full-scale great-power exchange this decade with roughly 2–5% for that exchange being existential gives about 0.03–0.15%. Raising that a little for today's tensions, I land at about 0.1%.

```json
{"yes": 0.001}
```

Sources:
- S1 https://news.un.org/en/story/2026/11/1168903
- S2 https://ecfr.eu/article/from-declaration-to-feasibility-america-china-russia-and-the-future-of-nuclear-talks
- S3 https://hcss.nl/report/europes-nuclear-iq-stable-deterrence-requires-effective-arms-control
- S4 https://ecfr.eu/article/from-photo-ops-to-feasibility-america-china-russia-and-the-future-of-nuclear-talks
- S5 https://foreignpolicy.com/2026/11/25/shenzhen-summit-trump-xi-putin-nuclear?tpcc=recirc_latest062921
- S6 https://tass.com/politics/2231325
- S7 https://www.foi.se/en/foi/news-and-pressroom/news/2026-11-24-russias-nuclear-doctrine-at-a-crossroads.html
- S8 https://www.sipri.org/publications/2026/other-publications/reducing-risk-nuclear-escalation-age-military-artificial-intelligence
- S9 https://slguardian.org/nuclear-arms-control-why-china-holds-the-key/
- S10 https://thehill.com/policy/defense/6238111-trump-china-russia-nuclear-dialogue-hurdles
- S11 https://forecastingresearch.org/wp-content/uploads/pdf/existential-risk-persuasion-tournament.pdf
- S12 https://forecastingresearch.org/pdf/existential-risk-persuasion-tournament.pdf
- S13 https://forum.effectivealtruism.org/posts/YyBoSSaWpNacLnCji/what-do-xpt-forecasts-tell-us-about-nuclear-risk
- S14 https://static1.squarespace.com/static/635693acf15a3e2a14a56a4a/t/64f0a7838ccbf43b6b5ee40c/1693493128111/XPT.pdf
- S15 https://forum.effectivealtruism.org/posts/6KNSCxsTAh7wCoHko/nuclear-war-tail-risk-has-been-exaggerated
- S16 https://forecastingresearch.org/research/nuclear-risk
- S17 https://opennuclear.org/sites/default/files/2024-10/ForecastingNuclearRisk_241029.pdf
- S18 https://fm-prod.effectivealtruism.org/posts/6KNSCxsTAh7wCoHko/nuclear-war-tail-risk-has-been-exaggerated
- S19 https://forum.effectivealtruism.org/posts/j8nyJ3pv5Q4rz4Bg2/nuclear-weapons-problem-profile
- S20 https://80000hours.org/problem-profiles/nuclear-security/

---

## GPT: YES 0.001

## Reasoning

The decisive distinction is between a devastating nuclear war and an **irreversible** loss of humanity’s long-term potential. Even a collapse lasting generations resolves NO if recovery remains plausible.

- **War risk:** Metaculus forecasters put a 10% probability on a substantial nuclear exchange by 2070, using a threshold that does not require extinction or permanent collapse [Q3517](https://www.metaculus.com/questions/3517/). As a rough judgment rather than a mechanical extrapolation, I assign about **3%** to an exchange of sufficient scale to threaten civilization during this decade.
- **Consequences:** In a modeled large US–Russia exchange, two climate models found severe nuclear winter after an assumed injection of 150 million tonnes of soot ([agupubs.onlinelibrary.wiley.com](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019JD030509)). How much soot actual fires would put into the upper atmosphere remains highly uncertain ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0379711223001455)).
- **Recovery:** Research identifies several island nations as potentially resilient to nuclear winter, although loss of trade and essential supplies could still cause societal breakdown there ([onlinelibrary.wiley.com](https://onlinelibrary.wiley.com/doi/10.1111/risa.14072)). The possibility of recovery is the main reason my existential-risk forecast is much lower than my war forecast.
- **Calibration:** Toby Ord estimated a 2% chance that a full-scale nuclear war would end human potential, alongside a 5% chance of such a war over a century ([80000hours.org](https://80000hours.org/podcast/episodes/toby-ord-the-precipice-existential-risk-future-humanity)). I use an illustrative **3% conditional risk** for an exchange severe enough to threaten civilization, allowing for uncertainty about cascading collapse and permanent political lock-in. That conditional estimate is highly speculative; not every exchange counted by [Q3517](https://www.metaculus.com/questions/3517/) would be full-scale.

Multiplying the two illustrative estimates gives roughly **0.09%**, rounded to **0.1%**. This is above a simple ten-year scaling of Ord’s century estimate; the difference reflects my higher near-term war assumption and uncertainty about indirect paths to permanence. It includes nuclear-war-caused catastrophes reached during the window even if their ultimate consequences occur later.

```json
{"yes": 0.001}
```

Sources:
- S1 https://www.sciencedirect.com/science/article/abs/pii/S0016328715000403
- S2 https://pmc.ncbi.nlm.nih.gov/articles/PMC7228299
- S3 https://api.repository.cam.ac.uk/server/api/core/bitstreams/b3ceff1f-359f-4944-a4a5-d038a7faaf6b/content
- S4 https://ora.ox.ac.uk/objects/uuid:2f6b2c70-aaa6-42ee-a758-6ae19f98c18d/files/rhh63sz01h
- S5 http://gcrinstitute.org/papers/020_nuclear-winter.pdf
- S6 https://www.globalprioritiesinstitute.org/wp-content/uploads/Shulman-and-Thornley-How-much-should-governments-pay-to-prevent-catastrophes-longtermisms-limited-role.pdf
- S7 https://gcrinstitute.org/papers/043_nuclear-impacts.pdf
- S8 https://toda.org/publications/policy-briefs-and-reports/report-187-full-text
- S9 https://adaptresearchwriting.com/wp-content/uploads/2023/11/231117-v1-nzcat-resilience-nuclear-gcrs-1.pdf
- S10 https://link.springer.com/article/10.1007/s13753-025-00657-y
- S11 http://www.sipri.org/media/press-release/2026/increasing-focus-nuclear-weapons-amid-heightened-escalation-risks-new-sipri-yearbook-out-now
- S12 https://www.sipri.org/yearbook/2026/08
- S13 https://www.sipri.org/sites/default/files/YB26%2008%20World%20Nuclear%20Forces.pdf
- S14 https://www.sipri.org/sites/default/files/2026-06/yb26_summary_en_1.pdf
- S15 https://www.sipri.org/publications/2026/other-publications/reducing-risk-nuclear-escalation-age-military-artificial-intelligence
- S16 https://docs-library.unoda.org/Treaty_on_the_Prohibition_of_Nuclear_Weapons_-FirstReview_Conference_(2026)/[ADVANCE_UNEDITED]_TPNW_2026_6_-_Report_of_the_SAG_on_the_status_and_developments_regarding_nuclear_weapons.pdf
- S17 https://www.sipri.org/commentary/essay/2026/after-new-start-expires-europe-needs-step-arms-control
- S18 https://en.politis.com.cy/news/world/1071295/how-many-nuclear-weapons-exist-and-which-nine-countries-hold-them
- S19 https://fas.org/initiative/status-world-nuclear-forces/?itid=lk_inline_enhanced-template
- S20 https://nuclear.academy/situation/nuclear-forces-and-arms-control
- S21 https://esd.copernicus.org/articles/17/1573/2026
- S22 https://www.jhuapl.edu/sites/default/files/2024-10/NuclearWinter-WEB.pdf
- S23 https://www.sciencedirect.com/science/article/abs/pii/S0379711223001455
- S24 https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2020JD033056
- S25 https://esd.copernicus.org/articles/17/1573/2026/esd-17-1573-2026.pdf
- S26 https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019JD030509
- S27 https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2019JD030509
- S28 https://www.nature.com/articles/s43016-+022-00573-0
- S29 https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2018JD028922
- S30 https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019JD031281
- S31 https://www.pnas.org/doi/full/10.1073/pnas.1919049117
- S32 https://agupubs.onlinelibrary.wiley.com/doi/full/10.1002/2017JD027331
- S33 https://www.nature.com/articles/s43247-020-00088-1
- S34 https://www.tandfonline.com/doi/full/10.1080/13623699.2025.2560274
- S35 https://agupubs.onlinelibrary.wiley.com/doi/10.1002/2013EF000205
- S36 https://www.nature.com/articles/s44407-026-00064-7
- S37 https://agupubs.onlinelibrary.wiley.com/doi/full/10.1002/2013ef000205
- S38 https://esd.copernicus.org/articles/17/1573/2026/esd-17-1573-2026.html
- S39 https://iopscience.iop.org/article/10.1088/1748-9326/adcfb5
- S40 https://www.tobyord.com/writing/the-precipice-revisited
- S41 https://forum.effectivealtruism.org/posts/YyBoSSaWpNacLnCji/what-do-xpt-forecasts-tell-us-about-nuclear-risk
- S42 https://80000hours.org/podcast/episodes/toby-ord-the-precipice-existential-risk-future-humanity
- S43 https://onlinelibrary.wiley.com/doi/10.1111/padr.12423
- S44 https://80000hours.org/problem-profiles/nuclear-security/
- S45 https://forecastingresearch.org/wp-content/uploads/pdf/existential-risk-persuasion-tournament.pdf
- S46 https://forecastingresearch.org/pdf/existential-risk-persuasion-tournament.pdf
- S47 https://futureoflife.org/podcast/he-precipice-existential-risk-and-the-future-of-humanity-with-toby-ord
- S48 https://www.edge.org/conversation/toby_ord-we-have-the-power-to-destroy-ourselves-without-the-wisdom-to-ensure-that-we
- S49 https://forecastingresearch.org/s/NuclearRisk.pdf
- S50 https://development.opennuclear.org/sites/default/files/2024-10/ForecastingNuclearRisk_241029.pdf
- S51 https://forum.effectivealtruism.org/posts/j8nyJ3pv5Q4rz4Bg2/nuclear-weapons-problem-profile
- S52 https://forecastingresearch.org/research/nuclear-risk
- S53 https://static1.squarespace.com/static/635693acf15a3e2a14a56a4a/t/64f0a7838ccbf43b6b5ee40c/1693493128111/XPT.pdf
- S54 https://forecastingresearch.org/pdf/nuclear-risk.pdf
- S55 https://rethinkpriorities.org/research-area/how-likely-is-a-nuclear-exchange-between-the-us-and-russia
- S56 https://rethinkpriorities.org/wp-content/uploads/2019/06/RethinkPriorities%E2%80%94HowlikelyisanuclearexchangebetweentheUSandRussia_.pdf
- S57 https://opennuclear.org/sites/default/files/2024-10/Can%20Humanity%20Achieve%20a%20Century%20of%20Nuclear%20Peace__v1.pdf
- S58 https://opennuclear.org/sites/default/files/2024-10/ForecastingNuclearRisk_241029.pdf
- S59 https://gcrinstitute.org/wp-content/uploads/2020/07/042_nuclear-probability.pdf
- S60 https://pdf.stafforini.com/baum-2018-model-probability-nuclear.pdf
- S61 https://www.jhuapl.edu/sites/default/files/2022-12/OnAssessingRiskNuclearWar.pdf
- S62 https://www-ee.stanford.edu/~hellman/publications/84.pdf
- S63 https://globalchallenges.org//app/uploads/2023/06/New-models-of-nuclear-war-risk-assessment-2017.pdf
- S64 https://www.sciencedirect.com/science/article/abs/pii/S2211912424000695
- S65 https://onlinelibrary.wiley.com/doi/10.1002/gch2.70146
- S66 https://www.tandfonline.com/doi/full/10.1080/10408398.2024.2431207
- S67 https://onlinelibrary.wiley.com/doi/10.1111/risa.14072
- S68 https://nzmj.org.nz/journal/vol-136-no-1574/food-security-during-nuclear-winter-a-preliminary-agricultural-sector-analysis-for-aotearoa-new-zealand
- S69 https://journal.hep.com.cn/ijodrs/EN/10.1007/s13753-025-00657-y
- S70 https://www.nationalacademies.org/read/27515/chapter/9

---

## Gemini: YES 0.001

To forecast whether nuclear war will cause an existential catastrophe between December 11, 2026 and December 11, 2036, I decompose the probability into two core components: (1) the 10-year probability of a large-scale nuclear war capable of threatening global civilization, and (2) the conditional probability that such a war crosses the threshold of an *existential catastrophe*—human extinction, an unrecoverable collapse of civilization, or a permanently entrenched dystopia—rather than a horrific but ultimately recoverable disaster.

### 1. Base Rates and Expert/Forecasting Anchors

Long-term quantitative estimates of nuclear existential risk are consistently very low when scaled to a 10-year horizon:

* **Toby Ord (*The Precipice*, 2020)**—whose exact definition of existential catastrophe governs this question—estimated the probability of an existential catastrophe from nuclear war over the entire next century (2020–2120) at **0.10%** ([80000hours.org](https://80000hours.org/problem-profiles/nuclear-security/)). At a uniform hazard rate, this corresponds to **0.01%** per decade.
* **Existential Risk Persuasion Tournament (XPT, 2022)** elicited forecasts from 88 superforecasters and 13 nuclear domain experts ([forum.effectivealtruism.org](https://forum.effectivealtruism.org/posts/6KNSCxsTAh7wCoHko/nuclear-war-tail-risk-has-been-exaggerated)). For *nuclear extinction* (human population falling below 5,000), median forecasts were:
  * **Superforecasters:** 0.001% by 2030, 0.01% by 2050, and 0.074% by 2100 (~0.001%–0.01% per decade) ([forum.effectivealtruism.org](https://forum.effectivealtruism.org/posts/6KNSCxsTAh7wCoHko/nuclear-war-tail-risk-has-been-exaggerated)).
  * **Nuclear domain experts:** 0.02% by 2030, 0.12% by 2050, and 0.55% by 2100 (~0.025%–0.07% per decade) ([forum.effectivealtruism.org](https://forum.effectivealtruism.org/posts/6KNSCxsTAh7wCoHko/nuclear-war-tail-risk-has-been-exaggerated)).
  * **General x-risk experts:** 0.03% by 2030, 0.17% by 2050, and 0.70% by 2100 ([forum.effectivealtruism.org](https://forum.effectivealtruism.org/posts/6KNSCxsTAh7wCoHko/nuclear-war-tail-risk-has-been-exaggerated)).
* **Metaculus upper bound:** The Metaculus crowd places a **2%** probability on human extinction from *all* causes combined before 2100 [Q578], implying ~0.27% per decade across AI, bio, nuclear, and all other risks combined.

Importantly, the XPT extinction figures exclude non-extinction existential catastrophes (unrecoverable civilizational collapse and permanently entrenched dystopia) ([80000hours.org](https://80000hours.org/problem-profiles/nuclear-security/)), which are plausibly several times more likely than literal extinction following a nuclear war.

### 2. Probability of a Large-Scale Superpower Nuclear War (2026–2036)

Only a large-scale nuclear exchange involving major arsenals (primarily the United States, Russia, and/or China) has the destructive capacity and soot-injection potential to threaten human civilization globally; limited tactical use or a regional exchange (e.g., India–Pakistan) would be devastating but lacks the scale to cause an unrecoverable global collapse on its own ([onlinelibrary.wiley.com](https://onlinelibrary.wiley.com/doi/full/10.1111/risa.14072), [publications.pik-potsdam.de](https://publications.pik-potsdam.de/rest/items/item_34546_1/component/file_34547/content?download=true)).

Multiple forecasting sources converge on a roughly **1% to 3%** probability of a major superpower nuclear war over the next decade:
* **Metaculus [Q8608]** assigns a **2%** probability to a US–Russia nuclear exchange by 2035 conditional on New START not being renewed or replaced after February 2026 (~2.5% per decade).
* **Metaculus [Q3517]** assigns a **10%** probability to a global thermonuclear war by 2070 (~2.4% per decade).
* **XPT (2022)** forecasts for a *nuclear catastrophe* killing >10% of humanity within 5 years were **0.5%** by 2030 (superforecasters, ~0.6%/decade) and **1.0%** by 2030 (domain experts, ~1.25%/decade) ([forecastingresearch.org](https://forecastingresearch.org/research/nuclear-risk)).
* By contrast, forecasts for *any* non-test nuclear detonation are much higher—**24%** by 2035 [Q3150] and **33%** by 2050 [Q4779]—reflecting terrorism, tactical use, or regional conflicts that are far less likely to escalate to existential scale.

**Current 2026 geopolitical and technological drivers** tilt near-term superpower war risk modestly above post-Cold War averages:
* **Arms-control erosion and arsenal expansion:** The 2010 New START Treaty expired in February 2026 without a formal successor ([congress.gov](https://www.congress.gov/crs-product/IN12717)), though Russia stated it would continue observing central limits as long as the US did ([congress.gov](https://www.congress.gov/crs-product/IF12672)). As of 2026, Russia (4,400 military stockpile; ~1,796 deployed) and the US (3,700 military stockpile; ~1,670–1,770 deployed) still hold ~83% of global usable warheads ([sipri.org](https://www.sipri.org/media/press-release/2026/increasing-focus-nuclear-weapons-amid-heightened-escalation-risks-new-sipri-yearbook-out-now), [fas.org](https://fas.org/issues/nuclear-weapons/status-world-nuclear-forces)), while China has rapidly expanded its stockpile to over 600 warheads ([docs-library.unoda.org](https://docs-library.unoda.org/Treaty_on_the_Prohibition_of_Nuclear_Weapons_-FirstReview_Conference_%282026%29/%5BADVANCE_UNEDITED%5D_TPNW_2026_6_-_Report_of_the_SAG_on_the_status_and_developments_regarding_nuclear_weapons.pdf), [fas.org](https://fas.org/issues/nuclear-weapons/status-world-nuclear-forces)). The Bulletin of the Atomic Scientists moved the Doomsday Clock to 85 seconds to midnight in January 2026 ([thebulletin.org](https://thebulletin.org/doomsday-clock)).
* **Active flashpoints:** Russia's war in Ukraine remains ongoing as of December 2026 with no clear end date ([lemonde.fr](https://www.lemonde.fr/en/international/article/2026/12/10/putin-vows-to-take-all-of-donetsk-refuses-to-say-when-ukraine-war-will-end_6800257_4.html)), and US–China tensions over Taiwan and East China Sea patrols persist ([cfr.org](https://www.cfr.org/global-conflict-tracker/conflict/confrontation-over-taiwan)). At the same time, mutual deterrence has held for over 81 years, and in November 2026 the leaders of the US, Russia, and China jointly reiterated that "a nuclear war cannot be won and must never be fought" ([nytimes.com](https://www.nytimes.com/2026/11/19/world/europe/trump-xi-putin-nuclear-weapons-ukraine.html)).
* **Military AI in NC3 and ISR:** SIPRI and Arms Control Association assessments in late 2026 highlight that integrating AI into intelligence, early warning, and decision-support systems risks accelerating crisis timelines, introducing automation bias, and threatening perceived second-strike survivability—including Chinese fears that US AI could erode Beijing's nuclear deterrent ([sipri.org](https://www.sipri.org/publications/2026/other-publications/reducing-risk-nuclear-escalation-age-military-artificial-intelligence), [armscontrol.org](https://www.armscontrol.org/act/2026-11/features/mitigating-risks-ai-integration-nuclear-weapons-operations), [nytimes.com](https://www.nytimes.com/2026/11/23/world/asia/china-us-nuclear-ai.html)).

Weighing these drivers against historical deterrence stability, I estimate the probability of a large-scale superpower nuclear war during 2026–2036 at approximately **2.0%** (plausible range 1.5%–3.0%).

### 3. Conditional Probability of Existential Catastrophe Given Full-Scale Nuclear War

Even conditional on a full-scale superpower nuclear war, an existential catastrophe is far from certain, because the resolution criteria stipulate that *any catastrophe humanity could plausibly recover from resolves NO, whatever its scale*:

1. **Human extinction (~0.2%–0.5% conditional):** Severe nuclear winter models (e.g., 150 Tg of stratospheric soot from a full-scale US–Russia war) project an ~80% decline in global agricultural production over 7–12 years, risking mass starvation for ~5 billion people ([iopscience.iop.org](https://iopscience.iop.org/article/10.1088/1748-9326/adcfb5), [sciencedirect.com](https://www.sciencedirect.com/science/article/pii/S2950117226000105), [onlinelibrary.wiley.com](https://onlinelibrary.wiley.com/doi/full/10.1111/risa.14072)). However, even under these worst-case models, 1–3 billion people survive, particularly in Southern Hemisphere agricultural exporters and island refuges (Australia, New Zealand, Argentina, Uruguay) ([onlinelibrary.wiley.com](https://onlinelibrary.wiley.com/doi/full/10.1111/risa.14072)). Moreover, substantial scientific debate persists: Los Alamos modeling (Reisner et al.) argues earlier soot-injection and cooling estimates are overly pessimistic ([florianjehn.github.io](https://florianjehn.github.io/Societal_Collapse/2026-02-11-nuclear_panel), [agupubs.onlinelibrary.wiley.com](https://agupubs.onlinelibrary.wiley.com/doi/10.1002/2017JD027331)), and resilient food adaptations could further buffer famine ([tandfonline.com](https://www.tandfonline.com/doi/full/10.1080/10408398.2024.2431207), [sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S2211912424000695)).
2. **Unrecoverable civilizational collapse (~1.5%–3.0% conditional):** A full-scale nuclear war combined with severe nuclear winter, ozone/UV-B depletion ([iopscience.iop.org](https://iopscience.iop.org/article/10.1088/1748-9326/adcfb5)), EMP damage, and global trade collapse ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S2211912424000695)) would devastate Northern Hemisphere industrial capacity. Nevertheless, surviving Southern Hemisphere nations retain modern scientific knowledge, universities, energy infrastructure, and industrial bases, making eventual recovery over decades or centuries the most likely outcome. Still, a non-trivial tail risk exists that cascading resource wars, infrastructure failure, or ecological collapse prevents recovery permanently.
3. **Permanently entrenched dystopia (~1.0%–2.0% conditional):** A superpower nuclear war during the 2026–2036 decade of rapid AI advancement could act as a but-for cause of permanent global authoritarian lock-in or an unrecoverable governance failure whose point of no return falls inside the window.

Combining these three pathways yields a conditional probability of existential catastrophe given a full-scale superpower nuclear war of roughly **4%** (plausible range 2%–6%).

### 4. Synthesis

Multiplying the 10-year probability of a full-scale superpower nuclear war (~2.0%) by the conditional probability of existential catastrophe (~4.0%) gives **0.08%** (0.0008), with regional/limited nuclear conflicts adding only a negligible increment (~0.003%) unless they escalate to a superpower exchange. This estimate sits cleanly between Ord's century-averaged baseline (0.01%/decade) and XPT superforecaster medians on the low end, and XPT nuclear domain expert estimates (adjusted for non-extinction existential catastrophes) on the high end, while reflecting the heightened post-New START and military-AI risk environment of 2026–2036.

```json
{"yes": 0.0008}
```

Sources:
- S1 https://forecastingresearch.org/pdf/nuclear-risk.pdf
- S2 https://forecastingresearch.org/research/nuclear-risk
- S3 https://rethinkpriorities.org/wp-content/uploads/2019/06/RethinkPriorities%E2%80%94HowlikelyisanuclearexchangebetweentheUSandRussia_.pdf
- S4 https://80000hours.org/problem-profiles/nuclear-security/
- S5 https://rethinkpriorities.org/research-area/how-likely-is-a-nuclear-exchange-between-the-us-and-russia
- S6 https://fm-prod.effectivealtruism.org/posts/PAYa6on5gJKwAywrF/how-likely-is-a-nuclear-exchange-between-the-us-and-russia-1
- S7 https://forum.effectivealtruism.org/posts/j8nyJ3pv5Q4rz4Bg2/nuclear-weapons-problem-profile
- S8 https://forum.effectivealtruism.org/posts/PAYa6on5gJKwAywrF/how-likely-is-a-nuclear-exchange-between-the-us-and-russia
- S9 https://pdf.stafforini.com/rodriguez-2019-how-likely-is.pdf
- S10 https://forecastingresearch.org/s/NuclearRisk.pdf
- S11 https://forecastingresearch.org/pdf/existential-risk-persuasion-tournament.pdf
- S12 https://forecastingresearch.org/wp-content/uploads/pdf/existential-risk-persuasion-tournament.pdf
- S13 https://fm-prod.effectivealtruism.org/posts/YyBoSSaWpNacLnCji/what-do-xpt-forecasts-tell-us-about-nuclear-risk
- S14 https://development.opennuclear.org/sites/default/files/2024-10/ForecastingNuclearRisk_241029.pdf
- S15 https://forum.effectivealtruism.org/posts/nn9ryA55sonAueeJ7/analysing-the-extreme-spread-in-existential-risk-survey
- S16 https://www.sipri.org/publications/2026/other-publications/reducing-risk-nuclear-escalation-age-military-artificial-intelligence
- S17 https://www.lemonde.fr/en/international/article/2026/12/10/putin-vows-to-take-all-of-donetsk-refuses-to-say-when-ukraine-war-will-end_6800257_4.html
- S18 https://www.armscontrol.org/act/2026-11/features/mitigating-risks-ai-integration-nuclear-weapons-operations
- S19 https://www.nytimes.com/2026/11/23/world/asia/china-us-nuclear-ai.html
- S20 https://www.sipri.org/publications/2026/other-publications/ai-chinese-indian-and-us-nuclear-postures-norms-and-systems
- S21 https://www.csis.org/analysis/ai-nuclear-decisionmaking-need-benchmarking
- S22 https://www.nytimes.com/2026/11/19/world/europe/trump-xi-putin-nuclear-weapons-ukraine.html
- S23 https://www.jiia.or.jp/eng/upload/eng/Hiroshima-Nuclear-Forecast-2026_en.pdf
- S24 https://www.cfr.org/global-conflict-tracker/conflict/confrontation-over-taiwan
- S25 https://www.apln.network/analysis/commentaries/after-the-summits-ai-for-good-in-arms-control-and-non-proliferation
- S26 https://www.congress.gov/crs-product/IN12717
- S27 https://www.sipri.org/media/press-release/2026/increasing-focus-nuclear-weapons-amid-heightened-escalation-risks-new-sipri-yearbook-out-now
- S28 https://www.armscontrol.org/factsheets/nuclear-weapons-who-has-what-glance?user_id=6a7083011b841451fa00fd64
- S29 https://docs-library.unoda.org/Treaty_on_the_Prohibition_of_Nuclear_Weapons_-FirstReview_Conference_(2026)/%5BADVANCE_UNEDITED%5D_TPNW_2026_6_-_Report_of_the_SAG_on_the_status_and_developments_regarding_nuclear_weapons.pdf
- S30 https://www.bpb.de/shop/zeitschriften/apuz/atomare-abschreckung-2026/583017/das-dritte-nuklearzeitalter-und-die-globale-ordnung
- S31 https://fas.org/issues/nuclear-weapons/status-world-nuclear-forces
- S32 https://thebulletin.org/doomsday-clock
- S33 https://www.congress.gov/crs-product/IF12672
- S34 https://www.congress.gov/crs-product/IF12672?googsrc=ai-uk
- S35 https://www.tandfonline.com/doi/full/10.1080/10408398.2024.2431207
- S36 https://www.sciencedirect.com/science/article/abs/pii/S2211912424000695
- S37 https://www.tandfonline.com/doi/full/10.1080/13623699.2025.2560274?src=
- S38 https://iopscience.iop.org/article/10.1088/1748-9326/adcfb5
- S39 https://www.pnas.org/doi/10.1073/pnas.1919049117
- S40 https://www.sciencedirect.com/science/article/pii/S2950117226000105
- S41 https://onlinelibrary.wiley.com/doi/full/10.1111/risa.14072
- S42 https://publications.pik-potsdam.de/rest/items/item_34546_1/component/file_34547/content?download=true
- S43 https://www.pnas.org/doi/full/10.1073/pnas.1919049117
- S44 https://www.sciencedirect.com/science/article/abs/pii/S2211912425000550
- S45 https://physicstoday.aip.org/features/willful-ignorance-of-the-global-impact-of-nuclear-war
- S46 https://florianjehn.github.io/Societal_Collapse/2026-02-11-nuclear_panel
- S47 https://www.tandfonline.com/doi/10.1080/13623699.2025.2560274
- S48 https://esd.copernicus.org/articles/17/1573/2026
- S49 https://agupubs.onlinelibrary.wiley.com/doi/10.1002/2017JD027331
- S50 https://link.springer.com/article/10.1007/s13753-025-00657-y
- S51 https://www.nature.com/articles/s44407-026-00064-7
- S52 https://www.nationalacademies.org/read/27515/chapter/10
- S53 https://forum.effectivealtruism.org/posts/YyBoSSaWpNacLnCji/what-do-xpt-forecasts-tell-us-about-nuclear-risk
- S54 https://static1.squarespace.com/static/635693acf15a3e2a14a56a4a/t/64f0a7838ccbf43b6b5ee40c/1693493128111/XPT.pdf
- S55 https://forum.effectivealtruism.org/posts/6KNSCxsTAh7wCoHko/nuclear-war-tail-risk-has-been-exaggerated
- S56 https://80000hours.org/podcast/episodes/ezra-karger-forecasting-existential-risks
- S57 https://forecastingresearch.org/research/near-term-xpt-accuracy
