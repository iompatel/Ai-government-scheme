# EVALUATION-PLAN v1.0 — how YojanaMitra would know whether it works

**Scoring code:** `corrected/05_eval_metrics.py`, verified against hand-computed
cases in `review_build/verify_corrected.py` Part D.
**Replaces:** the single KPI row "Golden Corpus Accuracy — 100% (7/7 Pass)".

## The problem with the current number

Seven test cases, all written by the same person who wrote the schemes and the
rules, all passing. That is not a quality claim; it is the absence of one, formatted
as a percentage.

Run the exact binomial: seven successes out of seven bounds the true accuracy, at
95% confidence, only at **65.2%**. A system that gets a third of real cases wrong
would produce 7/7 about one time in ten. To support a claim of "under 1% error" with
zero observed failures takes **299** cases; to support "under 5%" takes **59**. The
distance between the number in the PRD and a number that means something is
**292 test cases**, and none of them is hard to write — the hard part is admitting
the current figure does not do the work it appears to do.

Worse, accuracy is the wrong headline even at scale. In a worked example where
accuracy reads 83%, the fraction of genuinely entitled citizens who were refused is
12.9%. Those are the same data. One of those numbers is the point of the system.

## Five things that must be measured separately

The pipeline is speech → text → facts → verdict, and each stage fails differently.
A single end-to-end number lets a good engine hide a bad extractor, which is exactly
backwards for this architecture: the engine is the part that was designed to be
provably correct, and the extractor is the part that cannot be.

### 1. Speech recognition, reported per language and never pooled

Metric: corpus word error rate — total substitutions, deletions and insertions over
total reference words. Not the mean of per-utterance rates, which over-weights
short utterances and would flatter a system on exactly the inputs where it fails.

Strata, each scored on its own: `en-IN`, `hi-IN`, `gu-IN`, and code-mixed
Hindi-English and Gujarati-English. Pooling is prohibited because an aggregate
dominated by English will look acceptable while the rural Gujarati speakers the
project exists for are being misheard. Gujarati and code-mix are the weakest case
for every ASR system available, including the browser Web Speech API the TRD
selects, and that weakness is the project's central technical risk.

Corpus: at least 200 real utterances per stratum, recorded by people who are not on
the project team, in the acoustic conditions the PRD describes — a CSC kiosk with
background noise, not a quiet room. Reference transcripts produced by a native
speaker, with a second speaker adjudicating disagreements.

Gate: publish the number per stratum. There is no pass mark to set honestly before
the first measurement exists, and inventing one now would repeat the mistake this
document is correcting. What *is* a hard gate: **no stratum ships without a measured
WER**, because "we support Gujarati" with no number behind it is a claim to a
citizen, not a note to a developer.

One number to watch specifically: `do bigha` (two bigha) misrecognised as
`20 bigha` is a 50% WER on a two-word utterance and a tenfold error in a land
holding. It is the single most consequential recognition error in this domain, and it
should be a named test case rather than something discovered in production.

### 2. Fact extraction, scored as precision, recall and F1

Unit of scoring: the `(fact_key, normalised value)` pair. A fact extracted with the
right key and the wrong value counts as **both** a false positive and a false
negative. That is deliberate and it is the asymmetry that matters: a missing income
triggers a question, and a wrong income triggers a verdict.

Report micro-averaged precision, recall and F1 over the whole corpus, plus per-key
figures, because the keys are not equally dangerous. `land_holding`,
`annual_income` and `is_income_tax_payer` decide most verdicts; `occupation`
usually does not.

Corpus: 139 human-labelled transcripts is enough to bound an F1 near 0.90 to
±0.05 at 95% confidence — that is where the number comes from, not from a round
figure. Label from the reference transcript, not from the audio, so extraction error
is separated from recognition error.

### 3. Hallucination rate, tracked as its own number

Definition: the fraction of asserted facts that the reference transcript does not
support, reported with the three worst-offending fact keys.

This deserves its own line because the PRD's opening promise is
"zero-hallucination entitlement guidance". Zero is a measurable claim and it should
be measured rather than asserted. The architecture makes the claim plausible — the
model never invents an income threshold, because thresholds live in the database —
but the model can still invent a *citizen's* income, and that is the same harm from
the citizen's point of view.

### 4. The four-state confusion matrix, with harm weighting

A 4×4 matrix over `ELIGIBLE`, `LIKELY_ELIGIBLE`, `NEED_INFORMATION`,
`NOT_ELIGIBLE`. Report accuracy, per-class precision and recall, macro F1, and two
numbers that belong on the front page:

**False-denial rate** — of citizens who were genuinely entitled, the fraction told
`NOT_ELIGIBLE`. This is the failure nobody reports, because a citizen refused an
entitlement has no way to know they were refused wrongly. Six of the eight defects
found in the earlier engine produced exactly this outcome. It is the number the
project should be judged on.

**Harm score** — mean cost per case, using an explicit weight for every off-diagonal
cell. Wrongly denying an entitled citizen is weighted 10; wrongly telling an
ineligible citizen to visit an office is weighted 4; a needless follow-up question
is weighted 1. The weights are arguable and they are written down in
`05_eval_metrics.py` so they can be argued with. What is not arguable is that a
single "accuracy" figure treats a denied pension and a redundant question as the
same event.

Gold labels come from a domain reviewer working from the scheme's gazette
notification, not from the system's own rule set. Grading a rule engine against the
rules it was given measures transcription, not correctness — and since the same
author wrote the schemes, the rules and the tests, a shared misreading of an
eligibility criterion currently passes every test that exists.

Corpus: the grid is at minimum 30 schemes × 4 verdicts = 120 cells, so seven tests
cover under 6% of it. Every scheme needs at least one case per reachable verdict,
plus boundary pairs — exactly at a threshold, one rupee under, one rupee over, one
square metre either side of a land ceiling.

### 5. Arm A vs Arm B — the comparison the whole design rests on

The project's founding claim is that extracting facts with an LLM and deciding with
a deterministic engine beats asking an LLM to judge eligibility directly. That claim
is stated in the PRD and the TRD and is never tested anywhere in the document set,
which makes it a belief rather than a finding.

Design: the same inputs through both arms. Arm A is the shipped pipeline. Arm B
gives the same model the same transcript plus the scheme's eligibility text and asks
for a verdict. Score both against the same domain-reviewer gold labels, and compare
with an exact McNemar test on the paired outcomes — exact rather than chi-square,
because the discordant counts will be small.

Report the four cells (both right, both wrong, A only, B only) and the p-value.
Eight discordant pairs favouring A against one favouring B gives p = 0.039, which is
the sort of result that would actually justify the architecture in a viva or a
procurement review.

Two secondary comparisons worth running once the harness exists: Arm A against a
no-model structured web form, which is the fallback path and also the honest
baseline for "did the AI help?"; and Arm A run twice on identical input, which should
be bit-identical and is a cheap continuous check on determinism.

## Replay parity, stated so it can be true

The current KPI — "Deterministic Replay Parity = 100.0%, absolute zero drift" —
cannot hold, because the audit row pins the engine version and nothing else, so a
department lawfully tightening a land ceiling registers as engine drift. Split it:

`as_decided` replay reconstructs the pinned rule set, operator registry and unit
table from the hashes on the decision row, and **must** match 100% of the time. Any
mismatch is a defect, and the corrected schema's `replay_result` CHECK constraint
refuses to record one as acceptable. This is the parity KPI.

`current_rules` replay asks "would this citizen qualify under today's rules?", is
expected to differ, and records the cause — `rule_amendment`, `engine_change`, or
`unit_table_change`. This is a policy-impact report and must never be quoted as
parity.

## What to publish, and where

A results page in the admin console, regenerated by the harness on every release,
carrying: WER per stratum with corpus size, extraction micro-F1 with per-key
breakdown, hallucination rate, the full 4×4 matrix, false-denial rate, harm score,
the Arm A/B table with its p-value, and `as_decided` parity. Each number next to its
sample size and its confidence interval, because a metric without an interval
invites exactly the 7/7 mistake again.

And one discipline that costs nothing: when a number cannot yet be measured, print
`not yet measured` rather than a target. The delivered document set lists targets in
a column headed "Target Benchmark" and a reader three months from now will
reasonably mistake them for results.
