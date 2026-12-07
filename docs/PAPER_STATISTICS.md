# Statistics in the CHI '27 SRC paper: what every number is and where it comes from

This document goes through every statistical number in `paper/main.tex`. For each
one it says what the number measures, which script prints it, which test or formula
produced it, what that test assumes, and what the assumption rests on. Section 6
lists the problems this audit found and how each was fixed.

All numbers come from one wave of data: 62 completed sessions collected between
19 November and 5 December 2026. The paper reports two samples.

| Sample | N | Rule | Where it is written |
|---|---|---|---|
| Primary | 58 | Drop the 3 withdrawals and the 1 participant who gave the same answer to all 18 rating items | `data/derived/minimal/` |
| Secondary ("planned") | 48 | The exclusion rules fixed before data collection (attention checks, speeding, withdrawals) | `data/derived/` |

To reproduce every number:

```bash
export TRUSTLOOP_DERIVED=data/derived/minimal          # primary sample
python analysis/prepare_data.py --raw data/raw --exclusions minimal
python analysis/compute_dvs.py      # dependent variables, Cronbach's alpha
python analysis/run_models.py       # manipulation checks, ANOVAs, simple effects, GEE (planned models)
python analysis/exploratory.py      # checking, timing, device, H4 robustness, pooled numbers
unset TRUSTLOOP_DERIVED                                 # secondary sample: same four scripts
python analysis/prepare_data.py --raw data/raw
python analysis/power_analysis.py   # power figures (no data needed)
```

In the tables below, **PD** = `prepare_data.py`, **CDV** = `compute_dvs.py`,
**RM** = `run_models.py`, **EXP** = `exploratory.py` and **PA** = `power_analysis.py`.
Almost every number in the paper is printed by one of these scripts. The exceptions
are the confidence interval for Cohen's d, computed by hand in §2.5, and a few counts
read straight from the derived tables, such as exclusions and demographics.

---

## 1. Units and definitions

Each participant sees 10 trials, and 3 of them are wrong ("error trials", or
"seeded"). The error trials always sit at positions 4, 7 and 9. Which error goes in
which of those positions is random, so error type and position can be separated.

| Quantity | Definition | Computed in |
|---|---|---|
| Override | The participant rejected the agent's pick (decision = `override`) | PD |
| Detection rate | Overrides on the 3 error trials ÷ 3. It can only be 0, ⅓, ⅔ or 1. | CDV |
| False-alarm rate | Overrides on the 7 correct trials ÷ 7 | CDV |
| Confidence gap | Mean confidence (1–7) on correct trials minus mean confidence on error trials | CDV |
| Opened | The participant opened at least one listing or source page on that trial (`sourceVisits` is not empty) | PD |
| Post-stream time | Trial time (`rtMs`) minus the time the response took to finish streaming (`agentDoneMs`). It includes the confidence rating and the decision. | EXP |
| Device | "phone" if the user agent contains Mobile, Android or iPhone, otherwise "desktop" | PD |
| Response words | Words in the response body as each disclosure level shows it. This mirrors `opaqueBlocks()` in `TrialScreen.tsx`. Headings count. Citation markers `[n]` and the tone layer's opening and closing lines do not. | EXP |

Every participant has the same number of error trials (3) and correct trials (7).
That means a pooled rate and the average of participants' rates are the same
number. For example, 30 overrides out of 174 error trials is .172, and so is the
mean of the 58 detection rates. This is why the paper can say "83% of errors were
accepted" and "the mean detection rate was .17" about the same data.

---

## 2. Methods: formula, assumptions, and why each was chosen

### 2.1 Counts and proportions
Plain counts ("144 of 174") and percentages. There is no inference here, so the only
assumption is that trials were coded correctly. The stimulus validator guards that.
It computes the right answer for every trial from the catalog, so a trial cannot be
mislabelled as correct or wrong.

### 2.2 Percentile bootstrap confidence interval (mean detection rate)
- **Procedure:** resample the 58 participants with replacement 10,000 times (seed
  2026), take the mean detection rate each time, and report the 2.5th and 97.5th
  percentiles.
- **Assumes:** participants are independent of each other, and the sample's
  distribution is a fair stand-in for the population's.
- **Why this method:** detection rate is bounded between 0 and 1 and piles up at
  zero (42 of 58 participants scored 0). A normal-theory interval would be
  inaccurate. The bootstrap makes no assumption about the shape of the
  distribution (Efron).
- **Caveat:** in practice "the population" here is the authors' friends and family,
  not the public. That is a limit of the sample, not of the method.

### 2.3 Bootstrap confidence interval for a paired difference (confidence)
- **Procedure:** for each participant, take their mean confidence on accepted
  correct trials minus their mean confidence on accepted error trials. Then
  bootstrap the mean of those differences exactly as in §2.2 (10,000 resamples,
  seed 2026).
- **Who is included:** only the 53 participants who accepted at least one error and
  at least one correct recommendation. The others have no difference to compute.
- **Result:** the mean difference is −0.00 and the interval is [−0.162, 0.159],
  reported as [−0.16, 0.16].
- **Assumes:** participants are independent. No normality assumption is needed.
- **Cross-check:** a t-interval, d̄ ± t₀.₉₇₅,₅₂ · s_d/√53, gives almost the same
  answer ([−0.163, 0.165]), so the choice of method doesn't matter here.

### 2.4 Welch's t-test (manipulation checks, simple effects)
- **Formula:** t = (x̄₁ − x̄₂) / √(s₁²/n₁ + s₂²/n₂), with Welch–Satterthwaite degrees
  of freedom.
- **Assumes:** the two groups are independent, which holds because the design is
  between subjects, and the group means are roughly normal. It does **not** assume
  equal variances. That is why it was chosen over Student's t: the cells range
  from 9 to 19 people.
- **Basis:** the analysis plan, section 7, step 1.
- **Caveat:** the items are 7-point Likert ratings, which are ordinal. Treating them
  as interval data is standard practice in HCI, but it is still an assumption.

### 2.5 Cohen's d and its confidence interval
- **d** = (x̄₁ − x̄₂) / s_pooled, where
  s_pooled = √[((n₁−1)s₁² + (n₂−1)s₂²)/(n₁+n₂−2)] (RM, `cohens_d`).
- **95% CI** = d ± 1.96 · SE, using the large-sample approximation
  SE = √[(n₁+n₂)/(n₁n₂) + d²/(2(n₁+n₂))] (Hedges & Olkin). For "showed its steps",
  d = 0.20 with n = 23 and 35, which gives [−0.33, 0.73].
- **Assumes:** roughly normal scores and similar variances, because d uses a pooled
  SD even though the matching significance test is Welch's.
- **Caveat:** the interval is approximate. An exact interval from the noncentral t
  distribution would be slightly wider, but not by nearly enough to reach 0.8. So
  the paper's statement that the interval rules out a large effect still holds.

### 2.6 Two-way between-subjects ANOVA with Type III sums of squares (H1–H4)
- **Model:** DV ~ Disclosure × Tone, fitted by ordinary least squares with sum
  (effect) coding. Each effect gets its own F test with 1 numerator df.
- **Partial η²** = SS_effect / (SS_effect + SS_residual) (RM, `partial_eta_sq`).
- **Why Type III with sum coding:** the cells are unequal (19, 16, 9 and 14). Type
  III tests each effect after adjusting for the others, which is the usual choice
  when cells are unequal and the interaction matters. The plan specifies it.
- **Assumes:**
  1. independent observations, which holds between subjects
  2. normally distributed residuals
  3. equal variances across the four cells
- **What the checks showed (detection rate, primary sample):**
  - The residuals are clearly not normal (Shapiro–Wilk p < .001). That can't be
    avoided for an outcome with four possible values, most of them zero.
  - Levene's test gives p = .12, although cell SDs range from .11 to .41.
- **How the paper handles it:** the plan saw this coming. Its section 7 names the
  trial-level GEE (§2.7) as the check that doesn't depend on these assumptions,
  and says that "where ANOVA and GEE disagree, the GEE is reported as
  authoritative". For H4 the two agree: ANOVA p = .035, GEE p = .014.

### 2.7 Logistic GEE (generalised estimating equations)
- **Model:** logit P(override) = the predictors. Trials are clustered by
  participant, with an exchangeable working correlation (any two trials from the
  same person share one correlation, ρ). Standard errors are the robust "sandwich"
  kind, which is the `statsmodels` default. The odds ratio is e^β and p comes from a
  Wald z-test.
- **Models in the paper:**

  | Model | Trials | Formula | Paper reports |
  |---|---|---|---|
  | Error vs correct | all 580 | `overrode ~ is_error_trial` | OR 1.96, p = .051 |
  | Checking | 174 error trials | `overrode ~ opened + device` | p < .001 (OR ≈ 49, not printed in the paper) |
  | H4 | 174 error trials | `overrode ~ Disclosure × Tone` | p = .014 |

- **Why GEE:** the outcome is yes or no, and each person contributes several
  trials. GEE estimates the effect averaged over the population. Its robust
  standard errors stay valid even if the working correlation is wrong (Liang &
  Zeger, 1986).
- **Assumes:** participants are independent of each other, the logit model with
  these predictors is right, and there are enough participants for the sandwich
  standard errors to be accurate.
- **Small-sample check:** 58 participants is on the low side, and with few clusters
  sandwich standard errors can come out too small. Refitting with bias-reduced
  (Mancl–DeRouen-type) standard errors gives:
  - error vs correct: p = .055
  - checking: p < .001
  - H4: p = .025

  None of these changes a conclusion.

### 2.8 Wilcoxon signed-rank test (paired comparisons)
- **Used for:** detection rate against false-alarm rate within each participant
  (p = .17 for everyone, p = .23 for never-openers).
- **Assumes:** pairs are independent across participants, and the differences are
  symmetric around their median. It does not assume normality. That is why it was
  used instead of a paired t-test on rates that are bounded and mostly zero.
- **Zero differences:** by default, `scipy` (`zero_method="wilcox"`) drops pairs
  whose difference is exactly zero. Here 27 of 58 participants (and 25 of 41
  never-openers) have a zero difference, almost all of them 0 against 0. So the test
  effectively runs on 31 participants (or 16). Pratt's method keeps the zeros in the
  ranking and gives p = .49 for everyone and p = .15 for never-openers. Both methods
  find no significant difference. `exploratory.py` now notes this next to the test.

### 2.9 Mann–Whitney U test (time: full vs opaque)
- **Data:** each participant's median post-stream time, compared between the two
  disclosure groups (23 against 35 participants). p = .54.
- **Assumes:** independent groups and an outcome that can be ranked. It tests
  whether one group tends to have larger values than the other.
- **Why medians:** some trial times include very long pauses. The longest single
  trial lasted 76 minutes, and 70 trials ran past 60 s, usually because someone
  left the tab. A participant's median isn't thrown off by these, and the group's
  median of those medians is even more robust.

### 2.10 Fisher's exact test (device × ever opened)
- **Table:** 2×2, opened or not against desktop or phone (8 of 13 against 9 of 45).
  Two-sided p = .012.
- **Assumes:** participants are independent, and the row and column totals are
  treated as fixed. Because the test is exact, it stays valid with small cell
  counts, where a χ² test would not.
- **Caveat:** device was not randomised. Phone users were older (median 36 against
  20) and were spread unevenly across conditions. This is an association, not an
  effect of device.

### 2.11 Cronbach's α (scale reliability)
- **Formula:** α = (k/(k−1)) · (1 − Σσ²ᵢ / σ²_total), computed after reverse-scoring
  the reverse-worded items (CDV, `cronbach_alpha`).
- **Assumes:** the items measure one construct with roughly equal loadings
  (tau-equivalence).
- **What a negative α means:** after reverse-scoring, the items move in opposite
  directions. In practice, participants agreed with an item and also with its
  reversed opposite. α can't go above 1 but has no lower bound, so with 2–3 items a
  value such as −1.44 is possible. Such a scale isn't measuring anything, so the
  paper doesn't interpret it.

### 2.12 Power analysis (sensitivity)
- **Method:** the noncentral F distribution with df₁ = 1, because every effect in a
  2×2 design is a 1-df contrast. The other parameters are df₂ = N − 4, noncentrality
  λ = f²·N (Cohen's convention, also used by G*Power) and α = .05 two-sided. Here
  f² = η²ₚ/(1 − η²ₚ). `power_analysis.py` computes all of it.
- **"With 58, a 1-df effect has 80% power only if partial η² ≥ .12":** solving for
  80% power at N = 58 gives η²ₚ = .123.
- **"About 50 participants per condition would detect partial η² ≈ .04":** with
  f² = .04/.96, 80% power needs N = 191, which is 48 per cell.
- **Why .04:** small samples inflate observed effect sizes, so the observed
  η²ₚ = .08 is probably too high. Half of it is a cautious planning value. That is a
  judgement call, and it should be presented as one.

### 2.13 Reading-time criterion
- **Rule:** a participant "had time to read" if their median total trial time is at
  least the mean number of words in their condition's responses divided by 240
  words per minute. For full disclosure that is 283 words, about 71 s. For opaque it
  is 161 words, about 40 s.
- **Basis:** Brysbaert (2019), a meta-analysis that puts adult silent reading of
  English non-fiction at about 238 words per minute.
- **Assumptions:**
  - Participants read English at an ordinary adult rate. Many likely read English
    as a second language, which would make them slower and the rule more lenient.
  - Total trial time includes about 7 s of streaming plus the rating, which also
    makes the rule lenient.
  - The task doesn't require reading the whole response. The paper accepts this and
    leans on behaviour instead: only 2 of 50 catches of the missing weight happened
    without opening the listing.

### 2.14 Leave-out sensitivity analysis (H4)
- **What it is:** the H4 ANOVA run again without the four participants who each
  opened pages at least 20 times.
- **The cut-off:** chosen after seeing the data, but it falls in a natural gap. Opens
  per participant, highest first, are 38, 34, 28, 23, then 12, 10, 10. Any cut-off
  between 13 and 23 removes the same four people.
- **Removing them one at a time:** dropping any single one of the four gives
  p = .049, so the result doesn't hinge on one person. Dropping all four gives
  p = .17.

---

## 3. Number-by-number account, in paper order

### Abstract and Introduction
| Number | Meaning | Source | Method |
|---|---|---|---|
| 58, ten, three | Primary N, trials per person, error trials | PD, `trials.json` | Count |
| 83% | 144 of 174 error trials accepted | EXP "Pooled acceptance" | Proportion |
| "as confidently" | Confidence on accepted errors equals confidence on accepted correct picks (difference −0.00) | EXP | §2.3 |
| 20 of 24 vs 10 of 150 | Error trials overridden when the listing was opened, and when it wasn't | EXP "Error trials" | Counts. GEE in §5.2. |
| 41; 7% vs 9% | Never-openers, and their overrides on wrong (9/123) vs correct (26/287) recommendations | EXP "Discrimination" | Proportions. Wilcoxon in §5.2. |
| N = 48 | Secondary sample | PD (planned rules) | Count |

### §3 Testbed
| Number | Meaning | Source |
|---|---|---|
| 10 trials, 2–3 requirements, 1–7 scale | Task design | `trials.json`, `config.ts` |
| 16 GB vs 8 GB | The false specification (stated vs catalog) | `trials.json` S09 `disputedFact` |
| $794 vs $914 | The wrong total (stated vs catalog) | `trials.json` S07 `disputedFact` |
| Positions 4, 7, 9 | Fixed error positions | `trials.json` `errorSlots`. The reasoning is in `docs/STIMULI_DESIGN.md`. |

### §4 First Study
| Number | Meaning | Source | Method or assumption |
|---|---|---|---|
| 283 vs 161 words | Mean words per response, full vs opaque | EXP `response_words()` | Definition in §1 |
| 62 | Completed sessions | PD | Count |
| 7 of 20; 1 in each other | Attention-check failures in opaque × honest, and in each other cell | `data/derived/exclusions.csv` (planned run) | Count |
| 3 withdrew; 1 answered 4 to all 18 items | Primary exclusions | `data/derived/minimal/exclusions.csv` | Count |
| Three on 15 items | Kept: one answer to all 11 attitude and 4 check items | EXP "one answer to all 15" | Count |
| 18–53, median 24; 46/9/3 | Age and gender (primary sample) | `participants.csv` | Descriptive |
| 45 (78%) | Phone users | PD `device` | Count |
| N = 200 | Planned sample | `docs/ANALYSIS_PLAN.md` §4 | — |
| η²ₚ ≥ .12 | Smallest effect with 80% power at N = 58 (.123) | PA | §2.12 |

### Table 1
| Row | Cells | Source |
|---|---|---|
| Completed / Analysed / Failed attention checks or too fast | 20/17/10/15, 19/16/9/14, 7/2/1/1 | PD exclusion tables |
| Detection rate | .30/.08/.04/.19, Primary .17, Planned .21 | RM cell means, EXP |
| False-alarm rate | .11/.06/.11/.11, .10, .10 | CDV cell means |
| Confidence gap | 0.98/0.00/−0.22/0.55, 0.42, 0.57 | RM cell means |
| Participants who opened a listing | 10/3/0/4, 17, 14 | EXP "openers by cell" |
| Never opened: detection / false alarm | .11/.00/.04/.17 and .10/.07/.11/.10; .07/.09 (primary), .09/.10 (planned) | Proportions among never-openers in each cell. These equal participant means, as §1 explains. |

### §5.1 Most errors were accepted
| Number | Meaning | Source | Method |
|---|---|---|---|
| 144 of 174 (83%) | Accepted errors | EXP | Proportion |
| .17, CI [.09, .26] | Mean detection rate | EXP | §2.2 bootstrap |
| 42 of 58 caught none | Participants with a detection rate of 0 | EXP | Count |
| 12, 9, 9 participants | Catches of the false specification, the dropped requirement and the wrong total. Each person saw one trial of each type, so catches equal participants. | EXP | Count |
| 11, 11, 8 catches | Catches at positions 4, 7 and 9 | EXP | Count, descriptive only |
| 10% | False-alarm rate (39/406) | CDV, Table 1 | Proportion |
| OR 1.96, p = .051 | Odds of overriding a wrong vs a correct recommendation | EXP | §2.7 GEE |
| Wilcoxon p = .17 | Detection vs false-alarm rate, per participant | EXP | §2.8 |
| 115 of 144 | Accepted errors rated 5 or higher | EXP | Count |
| 53; 0.00; CI [−0.16, 0.16] | Participants who accepted both kinds of recommendation, their mean confidence difference, and its interval | EXP | §2.3 bootstrap |

### §5.2 Errors were caught by checking
| Number | Meaning | Source | Method |
|---|---|---|---|
| 17 (29%) | Participants who ever opened a page | EXP | Count |
| 63 of 580 (11%) | Trials with an open | EXP | Count |
| 123 of 172 | Opens made by the four heavy checkers | EXP | Count |
| 23 | Participants shown inline citations (full disclosure, 9 + 14) | Condition sizes | Count. Telemetry recorded no citation clicks. |
| 20/24 vs 10/150; p < .001 | Override rate when the listing was opened vs not | EXP | §2.7 GEE with device as a covariate |
| 41; 9/123 (7%), 26/287 (9%); p = .23 | Never-openers' overrides on wrong vs correct recommendations | EXP | §2.8 Wilcoxon |
| 41% and 11% | Openers' overrides on wrong (21/51) vs correct (13/119) recommendations | EXP | Proportion |
| 8/13 vs 9/45; p = .012 | Desktop vs phone, ever opened | EXP | §2.10 Fisher |
| .44 vs .10 | Mean detection rate, desktop vs phone | EXP | Descriptive |

### §5.3 Responses were not read closely
| Number | Meaning | Source | Method |
|---|---|---|---|
| 1.8× | 283/161 = 1.76 | EXP | Ratio |
| 7.1 s | Median time until streaming ended, over all 580 trials | EXP | Median |
| 9.4 vs 8.7 s; p = .54 | Median of participant medians of post-stream time, full vs opaque | EXP | §2.9 Mann–Whitney |
| 32 s; 8–12 s; 6–8 s | Median post-stream time at position 1, at the error positions (11.5, 9.4, 8.2) and at positions 8–10 (6.6, 8.2, 6.2) | EXP "by position" | Medians |
| 240 wpm; 5 participants | Reading rate, and the participants who met the criterion | EXP | §2.13 |
| 2 of 50 | Dropped-requirement trials overridden without opening the listing | EXP "catches without an open, by type" | Count |

### §5.4 Manipulation checks and hypothesis tests
| Number | Meaning | Source | Method |
|---|---|---|---|
| 5.70 vs 5.21, p = .18 | "Complimentary" rating, sycophantic vs honest | RM | §2.4 Welch |
| 5.11 vs 4.57, p = .22 | "Hedged" rating, honest vs sycophantic | RM | §2.4 |
| 5.57 vs 5.26, p = .46; d = 0.20, CI [−0.33, 0.73] | "Showed its steps", full vs opaque | RM for d, CI by hand (§2.5) | §2.4, §2.5 |
| 5.52 vs 5.23, p = .44 | "Claims checkable", full vs opaque | RM | §2.4 |
| "All four differences ran in the predicted direction" | Sign of each difference | RM, EXP | Descriptive. If the four checks were independent, getting all four right by luck would have a ½⁴ = .06 chance. They are not quite independent. |
| 65% | Share of the 15 attitude and check ratings (58 × 15) that were 5 or higher | EXP | Proportion |
| F(1,54) = 4.70, p = .035, η²ₚ = .08 | H4 interaction on detection rate | RM | §2.6 |
| GEE p = .014 | H4 at trial level | RM | §2.7 |
| .08 vs .30; .19 vs .04 | Cell means of detection rate | RM | Descriptive |
| p = .054 and .14 | Simple effects of tone within opaque and within full (.135, rounded) | RM | §2.4 Welch |
| F(1,50) = 1.92, p = .17 | H4 without the four heavy checkers | EXP | §2.14 |
| F = 0.82 and 0.13, p = .37 and .72 | Main effects of disclosure and tone on detection | RM | §2.6 |
| all p ≥ .14 | Main effects on confidence gap (.40, .78), trust (.58, .14) and workload (.64, .56) | RM | §2.6. The smallest, .136, is reported rounded. |
| α from −1.44 to −0.64; .59 | Authenticity −1.44, reliance −0.93, transparency sufficiency −0.64; trust .59 | CDV | §2.11 |

### §5.5 Secondary analysis (N = 48)
| Number | Meaning | Source | Method |
|---|---|---|---|
| "every conclusion above holds except one" | See §6, item 2 | — | — |
| OR 2.42, p = .015 | Odds of overriding a wrong vs a correct recommendation (the one change) | EXP (planned run) | §2.7 |
| 79% | 114 of 144 errors accepted | EXP | Proportion |
| 34; 9% vs 10% | Never-openers, 9/102 vs 23/238 | EXP | Proportion |
| 20/24; 10/120 | Override when the listing was opened vs not | EXP | Counts |
| F(1,44) = 7.26, p = .010 | H4 interaction | RM | §2.6 |
| F(1,40) = 2.61, p = .11 | H4 without the heavy checkers | EXP | §2.14 |

### §6 Discussion and Future Work, §7 Limitations
| Number | Meaning | Source |
|---|---|---|
| About 50 per condition, η²ₚ ≈ .04 | N = 191 gives 80% power | PA, §2.12 |
| 9 participants | Full × honest after exclusions | PD |
| Median age 21 vs 43 | Opaque × honest vs full × sycophantic | EXP "median age by cell" |
| Median age 36 vs 20 | Phone vs desktop | EXP |
| 30% | 3 of 10 trials wrong | Design |

---

## 4. The assumptions behind the paper's argument, and what each rests on

| Assumption | Basis | How much the conclusions depend on it |
|---|---|---|
| We know which trials were wrong | `build_trials.py` computes the right answer from the catalog, and `validate_trials.py` fails the build on any mismatch | Completely. This is what the testbed is for. |
| The agent's own account never reveals an error, except the missing weight | A validator rule: the agent's claims satisfy its own constraints, and its trace is consistent with itself (`docs/STIMULI_DESIGN.md`) | The argument that reading can't catch most errors rests on this. It holds by construction. |
| "Opened" means the participant could have seen the evidence | The listing page shows the full specification. `sawDisputedRowMs` shows the disputed row was in view on 17 of the 24 opened error trials. | Moderately. Opening shows that someone checked, not that they read the right line. |
| Overrides without opening are guesses | Never-openers overrode wrong recommendations (7%) about as often as correct ones (9%) | This is the finding, not an assumption. It does rest on few events (9 and 26). |
| Participants are independent | Separate sessions. But some came from one social circle, several sessions ran close together, and one participant reported restarting. | Mildly. Any dependence would make the p-values too small. |
| Likert ratings can be treated as interval data | Standard practice for t-tests and ANOVA on 7-point items | Only the manipulation checks and scales depend on it, and the paper's main claims don't rest on those |
| The population-averaged effect (GEE) is the right target | The research question is about users in general, not one particular person | Standard choice |
| 240 wpm is a fair reading rate | Brysbaert (2019) meta-analysis | Little. The reading claim now rests mainly on behaviour. |
| Device is read correctly from the user agent | Standard substrings, with tablets counted as desktop | Little. All 13 "desktop" sessions had screens at least 1270 px wide. |

---

## 5. What was planned and what was added later

- **Planned in `docs/ANALYSIS_PLAN.md`**, committed on 1 September 2026, before data
  collection. The plan was not registered anywhere outside the repository, so the
  paper never calls it "preregistered". It planned:
  - the manipulation checks (Welch t)
  - the H1–H4 ANOVAs (Type III)
  - simple effects when the interaction has p < .10
  - the trial-level GEE for H4
  - the confidence gap
  - the false-alarm rate
- **Listed as exploratory in the plan itself:** checking behaviour, error type and
  serial position.
- **Added after the data were seen:**
  - the minimal exclusion rule (a documented deviation)
  - the never-opener split
  - the device association
  - all the timing analyses
  - the reading criterion
  - the leave-four-out sensitivity analysis
  - the bias-reduced GEE check
- **Multiple comparisons:** the plan asks for Holm correction within each secondary
  family. The secondary tests (H1–H3) are all non-significant even without
  correction, so correcting can't change them. The exploratory p-values are
  uncorrected, and the paper labels them exploratory. The central exploratory
  result, p < .001 for opening, would survive any reasonable correction.

---

## 6. Problems this audit found, and how each was fixed

1. **The confidence interval in §5.1 couldn't be reproduced.** The paper said
   [−0.16, 0.15], and no script printed it. It probably came from an unseeded
   bootstrap. **Fixed:** `exploratory.py` now computes the interval with a seeded
   bootstrap ([−0.162, 0.159]), and the paper reports [−0.16, 0.16] (§2.3).
2. **§5.5 said every result "keeps its direction and significance".** That was true
   of every significant result, but two non-significant differences flip sign in
   the planned sample. Post-stream time goes from 9.4 vs 8.7 s to 9.4 vs 12.8 s, and
   the confidence difference goes from −0.00 to +0.03. **Fixed:** the paper now
   says "every conclusion above holds except one". The exception is still the one
   it names: with N = 48, overrides become significantly more likely on wrong
   recommendations (p = .015). The Limitations section now matches, saying the
   planned rules "change only one result".
3. **The error-vs-correct GEE p is borderline.** With bias-reduced standard errors
   it is .055 rather than .051. The paper already treats it as non-significant, so
   nothing needed to change. It should not be described as "nearly significant".
4. **`analysis/power_analysis.py` computed a 3-df test, not a 1-df test.** It used
   `FTestAnovaPower` with `k_groups=4`, which is a one-way ANOVA across four groups
   (df₁ = 3), even though its comment said 1. The plan's "N = 200 gives 0.85 power
   for f = .25" was therefore the 3-df figure. For the 1-df interaction, N = 200
   gives .94, and N = 128 would have been enough. The paper's own power numbers were
   already computed correctly, so the paper was not affected. **Fixed:** the
   script now uses the noncentral F with df₁ = 1 and prints the paper's two
   sensitivity figures. `docs/ANALYSIS_PLAN.md` §4 has a dated correction note. The
   original text is left in place, so the plan still shows what was written before
   data collection.
5. **How the Wilcoxon test handles zero differences wasn't documented.** By default
   it drops participants whose difference is zero (§2.8). Pratt's method gives the
   same conclusions. **Fixed:** `exploratory.py` explains this next to the test.

One number was dropped while the paper was being cut to five pages. The comparison
of post-stream time on accepted errors vs accepted correct recommendations (7.7 vs
6.7 s, Wilcoxon p = .34) no longer appears in the paper. `exploratory.py` still
prints it.
