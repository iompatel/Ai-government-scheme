import unittest
from decimal import Decimal
from app.engine import (
    Fact, Rule, RuleGroup, evaluate, resolve_area,
    UnknownOperator, NeedInformation,
    ELIGIBLE, LIKELY_ELIGIBLE, NEED_INFORMATION, NOT_ELIGIBLE
)
from app.config import generate_crockford_ulid

class TestYojanaMitraEngine(unittest.TestCase):

    def test_i1_unknown_operator_raises(self):
        rule = Rule("land_holding", "invalid_operator", {"low": 2})
        group = RuleGroup("inclusion", rules=[rule])
        with self.assertRaises(UnknownOperator):
            evaluate([group], {"land_holding": Fact(Decimal(1), confirmed=True)})

    def test_i2_missing_fact_yields_need_information(self):
        rule = Rule("annual_income", "num_lte", {"low": "200000"})
        group = RuleGroup("inclusion", rules=[rule])
        res = evaluate([group], {}) # No income provided
        self.assertEqual(res["verdict"], NEED_INFORMATION)

    def test_i3_ambiguous_land_unit_yields_need_information(self):
        # RJ bigha with variant=None is ambiguous (pucca vs kachcha)
        fact = Fact(Decimal("3"), unit_code="bigha", variant=None, confirmed=True)
        rule = Rule("land_holding", "num_lte", {"low": "2"}, unit_code="hectare")
        group = RuleGroup("inclusion", rules=[rule])
        res = evaluate([group], {"land_holding": fact, "state_code": Fact("RJ", confirmed=True)})
        self.assertEqual(res["verdict"], NEED_INFORMATION)
        self.assertTrue(any("different areas" in q for q in res["questions"]))

    def test_i4_unconfirmed_sensitive_fact_yields_need_information(self):
        # Sensitive fact from extraction that has NOT been confirmed
        fact = Fact(Decimal("150000"), source="extraction", confirmed=False)
        rule = Rule("annual_income", "num_lte", {"low": "200000"})
        group = RuleGroup("inclusion", rules=[rule])
        res = evaluate([group], {"annual_income": fact})
        self.assertEqual(res["verdict"], NEED_INFORMATION)

    def test_i5_exclusion_dominance(self):
        # Taxpayer exclusion outranks matching small land holding
        excl_rule = Rule("is_income_tax_payer", "bool_is", {"boolean": True})
        inc_rule = Rule("land_holding", "num_lte", {"low": "2"}, unit_code="hectare")
        
        excl_group = RuleGroup("exclusion", rules=[excl_rule])
        inc_group = RuleGroup("inclusion", rules=[inc_rule])

        facts = {
            "is_income_tax_payer": Fact(True, confirmed=True),
            "land_holding": Fact(Decimal("1"), unit_code="hectare", confirmed=True)
        }
        res = evaluate([excl_group, inc_group], facts)
        self.assertEqual(res["verdict"], NOT_ELIGIBLE)

    def test_i6_all_four_verdicts_reachable(self):
        verdicts_seen = set()
        
        # 1. ELIGIBLE
        inc = RuleGroup("inclusion", rules=[Rule("occupation", "text_eq_ci", {"text_set": ["farmer"]})])
        v1 = evaluate([inc], {"occupation": Fact("farmer", confirmed=True)})["verdict"]
        verdicts_seen.add(v1)

        # 2. LIKELY_ELIGIBLE (via verification group)
        ver = RuleGroup("verification", rules=[Rule("land_holding", "num_gt", {"low": "0"}, unit_code="hectare")])
        v2 = evaluate([inc, ver], {"occupation": Fact("farmer", confirmed=True), "land_holding": Fact(Decimal("1"), unit_code="hectare", confirmed=True)})["verdict"]
        verdicts_seen.add(v2)

        # 3. NOT_ELIGIBLE
        v3 = evaluate([inc], {"occupation": Fact("doctor", confirmed=True)})["verdict"]
        verdicts_seen.add(v3)

        # 4. NEED_INFORMATION
        v4 = evaluate([inc], {})["verdict"]
        verdicts_seen.add(v4)

        self.assertEqual(verdicts_seen, {ELIGIBLE, LIKELY_ELIGIBLE, NEED_INFORMATION, NOT_ELIGIBLE})

    def test_i7_crockford_base32_ulid(self):
        ulid = generate_crockford_ulid()
        self.assertEqual(len(ulid), 26)
        valid_chars = set("0123456789ABCDEFGHJKMNPQRSTVWXYZ")
        self.assertTrue(all(c in valid_chars for c in ulid))

if __name__ == "__main__":
    unittest.main()
