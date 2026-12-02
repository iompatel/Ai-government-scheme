#!/usr/bin/env python3
"""
eval_metrics.py -- the scoring code for EVALUATION-PLAN v1.0.

Written before the data exists, deliberately. An evaluation plan whose metrics
have never been computed is a paragraph of intentions; the earlier document set
promised "100% accuracy (7/7)" and had no code that could compute anything else.

Every function here is exercised against a hand-checkable case in
review_build/verify_corrected.py Part D, so the scorer is trusted for the same
reason the review is: it was run, not described.

  wer()                  ASR word error rate, per language
  extraction_prf()       precision / recall / F1 over (fact_key, value) pairs
  hallucination_rate()   facts asserted that the audio never contained
  ConfusionMatrix        the 4x4 verdict matrix, with asymmetric harm weighting
  mcnemar_exact()        Arm A vs Arm B on the same inputs, paired
  sample_size_*()        how many cases each claim actually needs
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

VERDICTS = ("eligible", "likely_eligible", "need_information", "not_eligible")


# ---------------------------------------------------------------------------
# 1. Speech recognition
# ---------------------------------------------------------------------------
def _levenshtein(a: list[str], b: list[str]) -> tuple[int, int, int, int]:
    """Returns (distance, substitutions, deletions, insertions)."""
    n, m = len(a), len(b)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    op = [[""] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        d[i][0], op[i][0] = i, "D"
    for j in range(1, m + 1):
        d[0][j], op[0][j] = j, "I"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if a[i - 1] == b[j - 1]:
                d[i][j], op[i][j] = d[i - 1][j - 1], "="
            else:
                sub, dele, ins = d[i - 1][j - 1] + 1, d[i - 1][j] + 1, d[i][j - 1] + 1
                best = min(sub, dele, ins)
                d[i][j] = best
                op[i][j] = "S" if best == sub else ("D" if best == dele else "I")
    s = de = ins = 0
    i, j = n, m
    while i > 0 or j > 0:
        o = op[i][j] if i > 0 and j > 0 else ("D" if j == 0 else "I")
        if o == "=":
            i, j = i - 1, j - 1
        elif o == "S":
            s += 1
            i, j = i - 1, j - 1
        elif o == "D":
            de += 1
            i -= 1
        else:
            ins += 1
            j -= 1
    return d[n][m], s, de, ins


def wer(reference: str, hypothesis: str) -> dict:
    """Word error rate. Reported per language, never pooled.

    Pooling hides the case that matters: Gujarati and code-mixed
    Hindi-English are the weakest inputs for every ASR system on the market,
    and an aggregate dominated by English will look fine while the users the
    project exists for are being misheard.
    """
    ref, hyp = reference.split(), hypothesis.split()
    dist, s, d, i = _levenshtein(ref, hyp)
    return {"wer": dist / len(ref) if ref else 0.0, "sub": s, "del": d, "ins": i,
            "ref_words": len(ref)}


def corpus_wer(pairs: list[tuple[str, str]]) -> float:
    """Corpus WER is total errors over total reference words -- NOT the mean of
    per-utterance WERs, which over-weights short utterances."""
    errs = words = 0
    for r, h in pairs:
        x = wer(r, h)
        errs += x["sub"] + x["del"] + x["ins"]
        words += x["ref_words"]
    return errs / words if words else 0.0


# ---------------------------------------------------------------------------
# 2. Fact extraction
# ---------------------------------------------------------------------------
def extraction_prf(gold: dict, pred: dict) -> dict:
    """Precision, recall and F1 over (fact_key, normalised value) pairs.

    A fact extracted with the right key and the wrong value counts as one false
    positive AND one false negative. That is deliberate: a wrong income is worse
    than a missing income, because a missing one triggers a question and a wrong
    one triggers a verdict.
    """
    g = {(k, str(v).strip().casefold()) for k, v in gold.items() if v is not None}
    p = {(k, str(v).strip().casefold()) for k, v in pred.items() if v is not None}
    tp, fp, fn = len(g & p), len(p - g), len(g - p)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": prec, "recall": rec, "f1": f1}


def micro_prf(cases: list[tuple[dict, dict]]) -> dict:
    tp = fp = fn = 0
    for gold, pred in cases:
        r = extraction_prf(gold, pred)
        tp, fp, fn = tp + r["tp"], fp + r["fp"], fn + r["fn"]
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": prec, "recall": rec,
            "f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0}


def hallucination_rate(cases: list[tuple[dict, dict]]) -> dict:
    """Fraction of asserted facts that the reference transcript did not support.

    Tracked separately from precision because it is the failure the whole
    architecture exists to prevent. The design claim is 'zero-hallucination
    entitlement guidance'; zero is a measurable claim and this measures it.
    """
    asserted = unsupported = 0
    per_key = Counter()
    for gold, pred in cases:
        for k, v in pred.items():
            if v is None:
                continue
            asserted += 1
            if k not in gold or str(gold[k]).strip().casefold() != str(v).strip().casefold():
                unsupported += 1
                per_key[k] += 1
    return {"asserted": asserted, "unsupported": unsupported,
            "rate": unsupported / asserted if asserted else 0.0,
            "worst_keys": per_key.most_common(3)}


# ---------------------------------------------------------------------------
# 3. Verdict quality
# ---------------------------------------------------------------------------
# Harm is asymmetric and the metric must say so. A citizen wrongly told
# NOT_ELIGIBLE walks away from money they are entitled to and never complains,
# because they have no way to know. A citizen wrongly told ELIGIBLE loses a day
# and a bus fare. Both are real; they are not equal; and a single "accuracy"
# number treats them as if they were.
HARM = {
    ("eligible", "not_eligible"): 10.0,        # denied an entitlement
    ("eligible", "need_information"): 1.0,     # asked a needless question
    ("eligible", "likely_eligible"): 2.0,      # sent to an office unnecessarily
    ("likely_eligible", "not_eligible"): 10.0,
    ("likely_eligible", "eligible"): 4.0,      # overpromised
    ("likely_eligible", "need_information"): 1.0,
    ("not_eligible", "eligible"): 4.0,         # wasted trip, false hope
    ("not_eligible", "likely_eligible"): 3.0,
    ("not_eligible", "need_information"): 1.0,
    ("need_information", "eligible"): 6.0,     # decided on facts we did not have
    ("need_information", "likely_eligible"): 4.0,
    ("need_information", "not_eligible"): 8.0,
}


@dataclass
class ConfusionMatrix:
    labels: tuple = VERDICTS
    counts: Counter = field(default_factory=Counter)

    def add(self, gold: str, pred: str):
        assert gold in self.labels and pred in self.labels, (gold, pred)
        self.counts[(gold, pred)] += 1

    @property
    def n(self):
        return sum(self.counts.values())

    def accuracy(self):
        return sum(self.counts[(l, l)] for l in self.labels) / self.n if self.n else 0.0

    def per_class(self, label):
        tp = self.counts[(label, label)]
        fp = sum(self.counts[(g, label)] for g in self.labels if g != label)
        fn = sum(self.counts[(label, p)] for p in self.labels if p != label)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        return {"support": tp + fn, "precision": prec, "recall": rec,
                "f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0}

    def macro_f1(self):
        return sum(self.per_class(l)["f1"] for l in self.labels) / len(self.labels)

    def false_denial_rate(self):
        """The number to put on the front page. Of citizens who were actually
        entitled, what fraction were told no?"""
        entitled = [l for l in ("eligible", "likely_eligible")]
        denom = sum(self.counts[(g, p)] for g in entitled for p in self.labels)
        num = sum(self.counts[(g, "not_eligible")] for g in entitled)
        return num / denom if denom else 0.0

    def harm_score(self):
        """Mean weighted harm per case. Lower is better; 0.0 is perfect."""
        return (sum(HARM.get((g, p), 0.0) * c for (g, p), c in self.counts.items())
                / self.n) if self.n else 0.0

    def render(self):
        w = max(len(l) for l in self.labels) + 2
        out = [" " * w + "".join(f"{l[:14]:>16}" for l in self.labels) + "   (pred ->)"]
        for g in self.labels:
            out.append(f"{g:<{w}}" + "".join(
                f"{self.counts[(g, p)]:>16}" for p in self.labels))
        return "\n".join(out)


# ---------------------------------------------------------------------------
# 4. Arm A vs Arm B -- the comparison the project's premise depends on
# ---------------------------------------------------------------------------
def mcnemar_exact(a_correct: list[bool], b_correct: list[bool]) -> dict:
    """Paired comparison on identical inputs, exact binomial (no chi-square
    approximation, because the discordant counts will be small).

    Arm A: LLM extracts facts, the deterministic engine decides.
    Arm B: the same LLM is asked to judge eligibility directly.
    The whole architecture rests on A beating B. Nothing in the delivered
    documents tests it, so the premise is currently an assertion.
    """
    assert len(a_correct) == len(b_correct)
    b_only = sum(1 for a, b in zip(a_correct, b_correct) if b and not a)
    a_only = sum(1 for a, b in zip(a_correct, b_correct) if a and not b)
    n = a_only + b_only
    if n == 0:
        return {"a_only": 0, "b_only": 0, "p_value": 1.0,
                "note": "no discordant pairs; the arms are indistinguishable here"}
    k = min(a_only, b_only)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
    return {"a_only": a_only, "b_only": b_only, "discordant": n, "p_value": p}


# ---------------------------------------------------------------------------
# 5. How many cases a claim actually needs
# ---------------------------------------------------------------------------
def sample_size_zero_failures(max_error: float, conf: float = 0.95) -> int:
    """With zero observed failures, cases needed to bound the error rate."""
    return math.ceil(math.log(1 - conf) / math.log(1 - max_error))


def sample_size_proportion(p: float, half_width: float, conf: float = 0.95) -> int:
    """Cases needed for a confidence interval of +/- half_width around p."""
    z = {0.90: 1.645, 0.95: 1.960, 0.99: 2.576}[conf]
    return math.ceil(z * z * p * (1 - p) / (half_width * half_width))


def clopper_pearson_lower(k: int, n: int, alpha: float = 0.05) -> float:
    """Exact one-sided lower bound. For k == n this is alpha ** (1/n)."""
    if n == 0:
        return 0.0
    if k == n:
        return alpha ** (1.0 / n)
    lo, hi = 0.0, k / n
    for _ in range(200):
        mid = (lo + hi) / 2
        tail = sum(math.comb(n, i) * mid ** i * (1 - mid) ** (n - i)
                   for i in range(k, n + 1))
        lo, hi = (lo, mid) if tail > alpha else (mid, hi)
    return (lo + hi) / 2
