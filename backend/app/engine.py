#!/usr/bin/env python3
"""
engine_reference.py -- the normative implementation of RULE-CONTRACT v1.0.0.

This file is the tie-breaker. Where the contract document, the DDL and this
module disagree, they are all wrong, and verify_corrected.py Part C fails the
build until they agree again. That mechanism exists because the defect it
prevents already happened: the Backend Schema Document enumerated the operator
'<=' while the App Flow Document told an officer to save 'less_than_or_equal',
and the engine silently returned False for the one it did not recognise.

Invariants, all enforced below and all tested:
  I1  An operator outside OPERATORS raises. It never evaluates to False.
  I2  A missing required fact yields NEED_INFORMATION, never NOT_ELIGIBLE.
  I3  An ambiguous unit yields NEED_INFORMATION, never a guessed conversion.
  I4  An unconfirmed sensitive fact yields NEED_INFORMATION. This -- not the
      output schema -- is the defence against a manipulated extraction.
  I5  Exclusions dominate: one satisfied exclusion is NOT_ELIGIBLE regardless
      of everything else.
  I6  All four verdicts are reachable.
  I7  Money and land are Decimal end to end. No float ever touches a threshold.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

ENGINE_VERSION = "3.0.0"
OPERATOR_REGISTRY_VERSION = "1.0.0"
UNIT_TABLE_VERSION = "1.0.0"
CONTRACT_VERSION = "1.0.0"

ELIGIBLE = "eligible"
LIKELY_ELIGIBLE = "likely_eligible"       # go verify with the department
NEED_INFORMATION = "need_information"     # go back and ask the citizen
NOT_ELIGIBLE = "not_eligible"
VERDICTS = (ELIGIBLE, LIKELY_ELIGIBLE, NEED_INFORMATION, NOT_ELIGIBLE)


class UnknownOperator(Exception):
    """I1. Raised, never swallowed."""


class OperandKindMismatch(Exception):
    """A numeric rule was handed text, or similar. A bug, not a verdict."""


# ---------------------------------------------------------------------------
# Operators. This dict IS the vocabulary. rule_operator rows in the DDL and
# the table in RULE-CONTRACT.md are generated from / checked against it.
# ---------------------------------------------------------------------------
def _num(x):
    if isinstance(x, Decimal):
        return x
    if isinstance(x, bool) or x is None:
        raise OperandKindMismatch(f"expected a number, got {x!r}")
    try:
        return Decimal(str(x))
    except InvalidOperation as e:
        raise OperandKindMismatch(f"not numeric: {x!r}") from e


def _ci(x):
    if not isinstance(x, str):
        raise OperandKindMismatch(f"expected text, got {x!r}")
    return " ".join(x.strip().casefold().split())


OPERATORS: dict[str, dict[str, Any]] = {
    "num_lte":     {"kind": "numeric", "fn": lambda a, b: _num(a) <= _num(b["low"])},
    "num_gte":     {"kind": "numeric", "fn": lambda a, b: _num(a) >= _num(b["low"])},
    "num_lt":      {"kind": "numeric", "fn": lambda a, b: _num(a) < _num(b["low"])},
    "num_gt":      {"kind": "numeric", "fn": lambda a, b: _num(a) > _num(b["low"])},
    "num_between": {"kind": "numeric",
                    "fn": lambda a, b: _num(b["low"]) <= _num(a) <= _num(b["high"])},
    "text_eq_ci":  {"kind": "text", "fn": lambda a, b: _ci(a) == _ci(b["text_set"][0])},
    "text_in_ci":  {"kind": "set",
                    "fn": lambda a, b: _ci(a) in {_ci(v) for v in b["text_set"]}},
    "bool_is":     {"kind": "boolean",
                    "fn": lambda a, b: bool(a) is bool(b["boolean"])},
    "date_before": {"kind": "date", "fn": lambda a, b: str(a) < str(b["date"])},
    "date_after":  {"kind": "date", "fn": lambda a, b: str(a) > str(b["date"])},
}

# fact_key -> (operand_kind, unit_dimension, is_sensitive)
FACT_SCHEMA: dict[str, tuple[str, str | None, bool]] = {
    "land_holding":        ("numeric", "area", False),
    "annual_income":       ("numeric", "currency", True),
    "social_category":     ("text", None, True),
    "disability_percent":  ("numeric", None, True),
    "occupation":          ("text", None, False),
    "is_income_tax_payer": ("boolean", None, False),
    "state_code":          ("text", None, False),
    "date_of_birth":       ("date", None, True),
}

# (unit_code, state_code or None, variant) -> (sq_m_per_unit, is_ambiguous)
LAND_UNITS: dict[tuple[str, str | None, str], tuple[Decimal, bool]] = {
    ("sq_m",    None, "default"): (Decimal("1"), False),
    ("hectare", None, "default"): (Decimal("10000"), False),
    ("acre",    None, "default"): (Decimal("4046.856422"), False),
    ("vigha",   "GJ", "default"): (Decimal("1618.7425"), False),
    ("guntha",  "GJ", "default"): (Decimal("101.171411"), False),
    ("bigha",   "RJ", "kachcha"): (Decimal("1618.7425"), True),
    ("bigha",   "RJ", "pucca"):   (Decimal("2529.285156"), True),
}


@dataclass
class Fact:
    """A fact carries its provenance and whether the citizen confirmed it.

    `confirmed` is the read-back gate. An extraction that the citizen has not
    seen and agreed to cannot decide anything sensitive, which is what stops a
    manipulated transcript from flipping a verdict (I4).
    """
    value: Any
    unit_code: str | None = None
    variant: str | None = None
    source: str = "extraction"            # 'extraction' | 'form' | 'official'
    confirmed: bool = False


@dataclass
class Rule:
    fact_key: str
    op_code: str
    operand: dict[str, Any]               # {'low','high','text_set','boolean','date'}
    unit_code: str | None = None          # the unit the THRESHOLD is expressed in
    is_required: bool = True
    explain_en: str = ""


@dataclass
class RuleGroup:
    kind: str                             # 'inclusion' | 'exclusion' | 'verification'
    combinator: str = "any_of"            # rules within a group
    rules: list[Rule] = field(default_factory=list)
    explain_en: str = ""


@dataclass
class Outcome:
    fact_key: str
    op_code: str
    group_kind: str
    result: str                           # 'pass' | 'fail' | 'unknown'
    reason: str = ""


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def sha256_of(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode()).hexdigest()


def resolve_area(fact: Fact, state_code: str | None) -> Decimal:
    """I3. Convert a land quantity to sq_m, or refuse."""
    unit = fact.unit_code
    if unit is None:
        raise NeedInformation("land_holding", "no unit was captured with the quantity")
    cands = [(k, v) for k, v in LAND_UNITS.items()
             if k[0] == unit and (k[1] == state_code or k[1] is None)]
    if not cands:
        raise NeedInformation(
            "land_holding",
            f"the unit {unit!r} has no recorded definition for state {state_code!r}")
    if fact.variant is None and (len(cands) > 1 or any(v[1] for _, v in cands)):
        variants = sorted(k[2] for k, _ in cands)
        raise NeedInformation(
            "land_holding",
            f"{unit!r} in {state_code} means different areas depending on local "
            f"usage ({', '.join(variants)}); ask which one")
    picked = [(k, v) for k, v in cands if fact.variant in (None, k[2])]
    if not picked:
        raise NeedInformation("land_holding",
                              f"no definition of {unit!r} variant {fact.variant!r}")
    return _num(fact.value) * picked[0][1][0]


class NeedInformation(Exception):
    def __init__(self, fact_key, question):
        super().__init__(question)
        self.fact_key, self.question = fact_key, question


def _threshold_in_sq_m(rule: Rule, key: str) -> Decimal:
    """Thresholds are stored with their own unit and normalised the same way."""
    if rule.unit_code is None:
        return _num(rule.operand[key])
    f = LAND_UNITS.get((rule.unit_code, None, "default"))
    if f is None:
        raise NeedInformation("rule_threshold",
                              f"rule threshold unit {rule.unit_code!r} is not national; "
                              f"a rule must not be written in an ambiguous unit")
    return _num(rule.operand[key]) * f[0]


def evaluate_rule(rule: Rule, facts: dict[str, Fact], state_code: str | None) -> Outcome:
    kind, dimension, sensitive = FACT_SCHEMA[rule.fact_key]
    spec = OPERATORS.get(rule.op_code)
    if spec is None:
        # I1. The whole point. Never `return False`.
        raise UnknownOperator(
            f"operator {rule.op_code!r} is not in registry "
            f"{OPERATOR_REGISTRY_VERSION} (known: {sorted(OPERATORS)})")

    fact = facts.get(rule.fact_key)
    if fact is None or fact.value is None:
        return Outcome(rule.fact_key, rule.op_code, "", "unknown",
                       "the citizen has not told us this yet")
    if sensitive and not fact.confirmed and fact.source == "extraction":
        # I4. An unread-back sensitive fact decides nothing.
        return Outcome(rule.fact_key, rule.op_code, "", "unknown",
                       f"{rule.fact_key} was heard but not yet confirmed by the citizen")

    left = fact.value
    operand = dict(rule.operand)
    if dimension == "area":
        left = resolve_area(fact, state_code)
        for k in ("low", "high"):
            if operand.get(k) is not None:
                operand[k] = _threshold_in_sq_m(rule, k)
    ok = spec["fn"](left, operand)
    return Outcome(rule.fact_key, rule.op_code, "", "pass" if ok else "fail",
                   rule.explain_en)


def evaluate(groups: list[RuleGroup], facts: dict[str, Fact]) -> dict[str, Any]:
    """Returns a verdict plus everything needed to replay it."""
    state = facts.get("state_code")
    state_code = state.value if state else None
    outcomes: list[Outcome] = []
    questions: list[str] = []

    def run(group: RuleGroup):
        res = []
        for r in group.rules:
            try:
                o = evaluate_rule(r, facts, state_code)
            except NeedInformation as ni:
                o = Outcome(r.fact_key, r.op_code, group.kind, "unknown", ni.question)
                questions.append(ni.question)
            o.group_kind = group.kind
            if o.result == "unknown" and o.reason and o.reason not in questions:
                questions.append(o.reason)
            outcomes.append(o)
            res.append(o.result)
        if group.combinator == "any_of":
            return ("pass" if "pass" in res else
                    "unknown" if "unknown" in res else "fail")
        return ("fail" if "fail" in res else
                "unknown" if "unknown" in res else "pass")

    # I5. Exclusions first and they dominate. An exclusion whose fact is
    # unknown cannot be waved through either -- it becomes a question.
    excl = [run(g) for g in groups if g.kind == "exclusion"]
    if "pass" in excl:
        verdict = NOT_ELIGIBLE
    elif "unknown" in excl:
        verdict = NEED_INFORMATION
    else:
        inc = [run(g) for g in groups if g.kind == "inclusion"]
        if "fail" in inc:
            verdict = NOT_ELIGIBLE
        elif "unknown" in inc:
            verdict = NEED_INFORMATION
        else:
            ver = [run(g) for g in groups if g.kind == "verification"]
            # A verification group is not something the citizen can answer;
            # it is something the department must check. Hence LIKELY_ELIGIBLE.
            verdict = LIKELY_ELIGIBLE if ver else ELIGIBLE

    rule_payload = [[g.kind, g.combinator,
                     [(r.fact_key, r.op_code, r.operand, r.unit_code) for r in g.rules]]
                    for g in groups]
    return {
        "verdict": verdict,
        "outcomes": [o.__dict__ for o in outcomes],
        "questions": questions if verdict == NEED_INFORMATION else [],
        "engine_version": ENGINE_VERSION,
        "operator_registry_version": OPERATOR_REGISTRY_VERSION,
        "unit_table_version": UNIT_TABLE_VERSION,
        "contract_version": CONTRACT_VERSION,
        "rule_set_hash": sha256_of(rule_payload),
        "facts_hash": sha256_of({k: [str(v.value), v.unit_code, v.variant]
                                 for k, v in sorted(facts.items())}),
    }
