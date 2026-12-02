import json
import uuid
import hashlib
from decimal import Decimal
from .db import get_connection, init_db
from .auth import hash_password
from .config import ENGINE_VERSION, OPERATOR_REGISTRY_VERSION, UNIT_TABLE_VERSION

def seed_all():
    init_db()
    conn = get_connection()
    c = conn.cursor()

    # 1. state_ut (23 states)
    states = [
        ('GJ', 24, 'Gujarat'),
        ('RJ', 8, 'Rajasthan'),
        ('MH', 27, 'Maharashtra'),
        ('MP', 23, 'Madhya Pradesh'),
        ('UP', 9, 'Uttar Pradesh'),
        ('DL', 7, 'Delhi'),
        ('KA', 29, 'Karnataka'),
        ('TN', 33, 'Tamil Nadu'),
        ('PB', 3, 'Punjab'),
        ('HR', 6, 'Haryana'),
        ('BR', 10, 'Bihar'),
        ('JH', 20, 'Jharkhand'),
        ('WB', 19, 'West Bengal'),
        ('OD', 21, 'Odisha'),
        ('CH', 22, 'Chhattisgarh'),
        ('UK', 5, 'Uttarakhand'),
        ('HP', 2, 'Himachal Pradesh'),
        ('AS', 18, 'Assam'),
        ('KL', 32, 'Kerala'),
        ('AP', 28, 'Andhra Pradesh'),
        ('TS', 36, 'Telangana'),
        ('GA', 30, 'Goa'),
        ('TR', 16, 'Tripura'),
    ]
    c.executemany("INSERT OR IGNORE INTO state_ut (state_code, lgd_code, name_en) VALUES (?, ?, ?);", states)

    # 2. state_alias (extraction: any spelling or script a citizen may use)
    aliases = [
        ('gujarat', 'GJ', 'curated'), ('gujrat', 'GJ', 'observed'), ('gj', 'GJ', 'observed'),
        ('ગુજરાત', 'GJ', 'curated'), ('गुजरात', 'GJ', 'curated'),
        ('rajasthan', 'RJ', 'curated'), ('rajsthan', 'RJ', 'observed'), ('rj', 'RJ', 'observed'),
        ('રાજસ્થાન', 'RJ', 'curated'), ('राजस्थान', 'RJ', 'curated'),
        ('maharashtra', 'MH', 'curated'), ('mh', 'MH', 'observed'),
        ('મહારાષ્ટ્ર', 'MH', 'curated'), ('महाराष्ट्र', 'MH', 'curated'),
        ('madhya pradesh', 'MP', 'curated'), ('mp', 'MP', 'observed'), ('मध्य प्रदेश', 'MP', 'curated'),
        ('મધ્ય પ્રદેશ', 'MP', 'curated'),
        ('uttar pradesh', 'UP', 'curated'), ('up', 'UP', 'observed'), ('उत्तर प्रदेश', 'UP', 'curated'),
        ('ઉત્તર પ્રદેશ', 'UP', 'curated'),
        ('delhi', 'DL', 'curated'), ('dl', 'DL', 'observed'), ('दिल्ली', 'DL', 'curated'), ('દિલ્હી', 'DL', 'curated'),
        ('karnataka', 'KA', 'curated'), ('ka', 'KA', 'observed'), ('कर्नाटक', 'KA', 'curated'),
        ('bengaluru', 'KA', 'observed'),
        ('tamil nadu', 'TN', 'curated'), ('tn', 'TN', 'observed'), ('तमिलनाडु', 'TN', 'curated'),
        ('chennai', 'TN', 'observed'),
        ('punjab', 'PB', 'curated'), ('pb', 'PB', 'observed'), ('पंजाब', 'PB', 'curated'), ('ਪੰਜਾਬ', 'PB', 'curated'),
        ('haryana', 'HR', 'curated'), ('hr', 'HR', 'observed'), ('हरियाणा', 'HR', 'curated'),
        ('bihar', 'BR', 'curated'), ('br', 'BR', 'observed'), ('बिहार', 'BR', 'curated'), ('બિહાર', 'BR', 'curated'),
        ('patna', 'BR', 'observed'),
        ('jharkhand', 'JH', 'curated'), ('jh', 'JH', 'observed'), ('झारखंड', 'JH', 'curated'),
        ('रांची', 'JH', 'observed'),
        ('west bengal', 'WB', 'curated'), ('bengal', 'WB', 'observed'), ('wb', 'WB', 'observed'),
        ('पश्चिम बंगाल', 'WB', 'curated'), ('પશ્ચિમ બંગાળ', 'WB', 'curated'), ('kolkata', 'WB', 'observed'),
        ('odisha', 'OD', 'curated'), ('orissa', 'OD', 'observed'), ('od', 'OD', 'observed'),
        ('उड़ीसा', 'OD', 'curated'), ('ओडिशा', 'OD', 'curated'), ('ઓડિશા', 'OD', 'curated'),
        ('chhattisgarh', 'CH', 'curated'), ('छत्तीसगढ़', 'CH', 'curated'), ('છત્તીસગઢ', 'CH', 'curated'),
        ('raipur', 'CH', 'observed'),
        ('uttarakhand', 'UK', 'curated'), ('uk', 'UK', 'observed'), ('उत्तराखंड', 'UK', 'curated'),
        ('ઉત્તરાખંડ', 'UK', 'curated'), ('dehradun', 'UK', 'observed'),
        ('himachal pradesh', 'HP', 'curated'), ('himachal', 'HP', 'curated'), ('hp', 'HP', 'observed'),
        ('हिमाचल', 'HP', 'curated'), ('हिमाचल प्रदेश', 'HP', 'curated'), ('હિમાચલ', 'HP', 'curated'),
        ('shimla', 'HP', 'observed'),
        ('assam', 'AS', 'curated'), ('as', 'AS', 'observed'), ('असम', 'AS', 'curated'), ('આસામ', 'AS', 'curated'),
        ('guwahati', 'AS', 'observed'),
        ('kerala', 'KL', 'curated'), ('kl', 'KL', 'observed'), ('केरल', 'KL', 'curated'), ('કેરળ', 'KL', 'curated'),
        ('andhra pradesh', 'AP', 'curated'), ('ap', 'AP', 'observed'), ('आंध्र प्रदेश', 'AP', 'curated'),
        ('આંધ્ર પ્રદેશ', 'AP', 'curated'),
        ('telangana', 'TS', 'curated'), ('ts', 'TS', 'observed'), ('तेलंगाना', 'TS', 'curated'),
        ('hyderabad', 'TS', 'observed'),
        ('goa', 'GA', 'curated'), ('ga', 'GA', 'observed'), ('गोवा', 'GA', 'curated'), ('ગોવા', 'GA', 'curated'),
        ('tripura', 'TR', 'curated'), ('tr', 'TR', 'observed'), ('त्रिपुरा', 'TR', 'curated'),
        ('agartala', 'TR', 'observed'),
    ]
    c.executemany("INSERT OR IGNORE INTO state_alias (alias_norm, state_code, source) VALUES (?, ?, ?);", aliases)

    # 3. rule_operator
    operators = [
        ('num_lte', 2, 'numeric', 'num_lte', '1.0.0'),
        ('num_gte', 2, 'numeric', 'num_gte', '1.0.0'),
        ('num_lt', 2, 'numeric', 'num_lt', '1.0.0'),
        ('num_gt', 2, 'numeric', 'num_gt', '1.0.0'),
        ('num_between', 2, 'numeric', 'num_between', '1.0.0'),
        ('text_eq_ci', 2, 'text', 'text_eq_ci', '1.0.0'),
        ('text_in_ci', 2, 'set', 'text_in_ci', '1.0.0'),
        ('bool_is', 2, 'boolean', 'bool_is', '1.0.0'),
        ('date_before', 2, 'date', 'date_before', '1.0.0'),
        ('date_after', 2, 'date', 'date_after', '1.0.0'),
    ]
    c.executemany("INSERT OR IGNORE INTO rule_operator (op_code, arity, operand_kind, engine_symbol, introduced_in) VALUES (?, ?, ?, ?, ?);", operators)

    # 4. land_unit
    units = [
        ('hectare', None, 'default', 10000.000000, 0, 'SI / BIS'),
        ('acre', None, 'default', 4046.856422, 0, 'SI / BIS'),
        ('sq_m', None, 'default', 1.000000, 0, 'SI'),
        ('vigha', 'GJ', 'default', 1618.742500, 0, 'Gujarat Revenue Manual'),
        ('guntha', 'GJ', 'default', 101.171411, 0, 'Gujarat Revenue Manual'),
        ('bigha', 'RJ', 'kachcha', 1618.742500, 1, 'Rajasthan Land Revenue Act s.4'),
        ('bigha', 'RJ', 'pucca', 2529.285156, 1, 'Rajasthan Land Revenue Act s.4'),
    ]
    c.executemany("INSERT OR IGNORE INTO land_unit (unit_code, state_code, variant, sq_m_per_unit, is_ambiguous, authority) VALUES (?, ?, ?, ?, ?, ?);", units)

    # 5. fact_schema
    facts = [
        ('land_holding', 'numeric', 'area', 0, 180),
        ('annual_income', 'numeric', 'currency', 1, 180),
        ('social_category', 'text', None, 1, 180),
        ('disability_percent', 'numeric', None, 1, 180),
        ('occupation', 'text', None, 0, 180),
        ('is_income_tax_payer', 'boolean', None, 0, 180),
        ('state_code', 'text', None, 0, 180),
        ('date_of_birth', 'date', None, 1, 180),
    ]
    c.executemany("INSERT OR IGNORE INTO fact_schema (fact_key, operand_kind, unit_dimension, is_sensitive, retention_days) VALUES (?, ?, ?, ?, ?);", facts)

    # 6. consent_notice
    notices = [
        ('notice-2026-08-v3', 'en-IN', 'YojanaMitra screens welfare scheme eligibility. Your declared facts are retained for 180 days solely for screening and audit replay under DPDP Act 2023. You may request immediate erasure at any time.', '2026-08-01'),
        ('notice-2026-08-v3', 'hi-IN', 'योजनामित्र सरकारी योजनाओं की पात्रता जांचता है। आपके तथ्य डीपीडीपी अधिनियम 2023 के तहत केवल जांच और ऑडिट के लिए 180 दिनों तक रखे जाते हैं। आप किसी भी समय डेटा हटाने का अनुरोध कर सकते हैं।', '2026-08-01'),
        ('notice-2026-08-v3', 'gu-IN', 'યોજનામિત્ર સરકારી યોજનાઓની પાત્રતા ચકાસે છે. તમારા જાહેર કરેલા તથ્યો DPDP એક્ટ 2023 હેઠળ માત્ર ચકાસણી અને ઓડિટ માટે 180 દિવસ રાખવામાં આવે છે. તમે કોઈપણ સમયે ડેટા ડિલીટ કરવાની વિનંતી કરી શકો છો.', '2026-08-01'),
    ]
    c.executemany("INSERT OR IGNORE INTO consent_notice (notice_id, lang, body_text, effective_from) VALUES (?, ?, ?, ?);", notices)

    # Helper to insert full scheme with rules
    def add_scheme(code, name, ministry, state, category, benefit, url, groups):
        c.execute("""
        INSERT OR IGNORE INTO scheme (scheme_code, name_en, ministry, jurisdiction, category, benefit_summary, official_url)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """, (code, name, ministry, state, category, benefit, url))
        
        row = c.execute("SELECT scheme_id FROM scheme WHERE scheme_code = ?", (code,)).fetchone()
        sid = row['scheme_id']

        # Seeding runs on every startup; skip schemes that already have a
        # published version, otherwise rule groups duplicate on each restart.
        existing = c.execute(
            "SELECT 1 FROM scheme_version WHERE scheme_id = ? AND lifecycle_state = 'published' LIMIT 1;",
            (sid,)
        ).fetchone()
        if existing:
            return

        rules_payload = []
        for g_kind, comb, explain, rules_list in groups:
            r_tuples = [(r[0], r[1], r[2], r[3]) for r in rules_list]
            rules_payload.append([g_kind, comb, r_tuples])
        
        rules_hash = hashlib.sha256(json.dumps(rules_payload, sort_keys=True).encode()).hexdigest()

        # Insert scheme_version
        c.execute("""
        INSERT OR IGNORE INTO scheme_version 
        (scheme_id, version_number, lifecycle_state, rules_hash, operator_registry_version, source_citation, effective_from, created_by, approved_by, approved_at)
        VALUES (?, 1, 'published', ?, ?, 'Official Gazette', '2026-01-01', 'system-seed', 'admin@yojanamitra.in', datetime('now'));
        """, (sid, rules_hash, OPERATOR_REGISTRY_VERSION))

        v_row = c.execute("SELECT scheme_version_id FROM scheme_version WHERE scheme_id = ? AND version_number = 1", (sid,)).fetchone()
        sv_id = v_row['scheme_version_id']

        for idx, (g_kind, comb, explain, rules_list) in enumerate(groups):
            c.execute("""
            INSERT OR IGNORE INTO rule_group (scheme_version_id, group_kind, combinator, display_order, explain_en)
            VALUES (?, ?, ?, ?, ?);
            """, (sv_id, g_kind, comb, idx, explain))
            
            rg_row = c.execute("SELECT rule_group_id FROM rule_group WHERE scheme_version_id = ? AND display_order = ?", (sv_id, idx)).fetchone()
            rg_id = rg_row['rule_group_id']

            for r in rules_list:
                fact_k, op_c, operand, u_code, is_req, exp_r = r
                c.execute("""
                INSERT OR IGNORE INTO rule (rule_group_id, fact_key, op_code, value_num_low, value_num_high, value_text_set, value_bool, value_date, unit_code, is_required, explain_en)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """, (
                    rg_id, fact_k, op_c, 
                    operand.get('low'), operand.get('high'),
                    json.dumps(operand.get('text_set')) if 'text_set' in operand else None,
                    operand.get('boolean'), operand.get('date'),
                    u_code, 1 if is_req else 0, exp_r
                ))

    # Seed Scheme 1: PM-KISAN (Central Agriculture)
    add_scheme(
        code="PM-KISAN",
        name="Pradhan Mantri Kisan Samman Nidhi",
        ministry="Ministry of Agriculture & Farmers Welfare",
        state=None,
        category="agriculture",
        benefit="Direct income support of ₹6,000 per year in three equal installments of ₹2,000 directly into bank accounts.",
        url="https://pmkisan.gov.in",
        groups=[
            ("exclusion", "any_of", "Institutional and tax exclusions", [
                ("is_income_tax_payer", "bool_is", {"boolean": True}, None, True, "Income tax payers are excluded from PM-KISAN.")
            ]),
            ("inclusion", "any_of", "Landholder farmer criteria", [
                ("occupation", "text_in_ci", {"text_set": ["farmer", "khedut", "kisan", "agriculturalist"]}, None, True, "Must be an active cultivator/farmer."),
            ]),
            ("verification", "all_of", "Aadhaar eKYC and Land Records verification", [
                ("land_holding", "num_gt", {"low": "0"}, "hectare", True, "Cultivable land holding verified with state 7/12 land records."),
            ])
        ]
    )

    # Seed Scheme 2: GJ-SFS (Gujarat Small Farmer Assistance)
    add_scheme(
        code="GJ-SFS",
        name="Gujarat Small & Marginal Farmers Subsidy Scheme",
        ministry="Department of Agriculture, Farmers Welfare & Co-operation, Gujarat",
        state="GJ",
        category="agriculture",
        benefit="Up to ₹25,000 capital subsidy for farm implements, drip irrigation, and tractor accessories.",
        url="https://ikhedut.gujarat.gov.in",
        groups=[
            ("exclusion", "any_of", "Non-resident or tax payer", [
                ("is_income_tax_payer", "bool_is", {"boolean": True}, None, True, "Tax payers are excluded."),
            ]),
            ("inclusion", "all_of", "Small farmer land threshold (<= 2 hectare)", [
                ("state_code", "text_eq_ci", {"text_set": ["GJ"]}, None, True, "Citizen must be domiciled in Gujarat."),
                ("occupation", "text_in_ci", {"text_set": ["farmer", "khedut"]}, None, True, "Must be a farmer in Gujarat."),
                ("land_holding", "num_lte", {"low": "2"}, "hectare", True, "Land holding must not exceed 2 hectares (Small/Marginal farmer)."),
            ])
        ]
    )

    # Seed Scheme 3: MYSY-GJ (Mukhyamantri Yuva Swavalamban Yojana)
    add_scheme(
        code="MYSY-GJ",
        name="Mukhyamantri Yuva Swavalamban Yojana",
        ministry="Education Department, Government of Gujarat",
        state="GJ",
        category="education",
        benefit="50% tuition fee subsidy up to ₹2,00,000 per year for medical/engineering higher education, plus boarding assistance.",
        url="https://mysy.guj.nic.in",
        groups=[
            ("inclusion", "all_of", "Income ceiling and Gujarat domicile", [
                ("state_code", "text_eq_ci", {"text_set": ["GJ"]}, None, True, "Must be resident student of Gujarat."),
                ("annual_income", "num_lte", {"low": "600000"}, None, True, "Annual household income must be ≤ ₹6,00,000."),
            ]),
            ("verification", "all_of", "Academic marksheet verification", [
                ("occupation", "text_in_ci", {"text_set": ["student", "vidyarthi"]}, None, True, "Must be actively enrolled in recognized diploma/degree program with ≥ 80 percentile."),
            ])
        ]
    )

    # Seed Scheme 4: PM-JAY (Ayushman Bharat)
    add_scheme(
        code="PM-JAY",
        name="Ayushman Bharat - Pradhan Mantri Jan Arogya Yojana",
        ministry="National Health Authority (NHA)",
        state=None,
        category="healthcare",
        benefit="Free health cover of ₹5,00,000 per family per year for secondary and tertiary cashless hospitalization.",
        url="https://pmjay.gov.in",
        groups=[
            ("exclusion", "any_of", "Formal salaried or tax exclusion", [
                ("is_income_tax_payer", "bool_is", {"boolean": True}, None, True, "Tax paying households are not eligible.")
            ]),
            ("inclusion", "any_of", "Deprivation criteria", [
                ("annual_income", "num_lte", {"low": "250000"}, None, True, "Annual family income ≤ ₹2,50,000 (BPL/Vulnerable)."),
                ("social_category", "text_in_ci", {"text_set": ["SC", "ST", "OBC", "EWS"]}, None, True, "Eligible marginalized demographic."),
            ])
        ]
    )

    # Seed Scheme 5: PMAY-G (Housing for Rural Poor)
    add_scheme(
        code="PMAY-G",
        name="Pradhan Mantri Awas Yojana - Gramin",
        ministry="Ministry of Rural Development",
        state=None,
        category="housing",
        benefit="Financial grant of ₹1,20,000 in plains and ₹1,30,000 in hilly areas for pucca house construction.",
        url="https://pmayg.nic.in",
        groups=[
            ("exclusion", "any_of", "Pucca house owners & tax payers", [
                ("is_income_tax_payer", "bool_is", {"boolean": True}, None, True, "Tax payers are disqualified."),
            ]),
            ("inclusion", "all_of", "Homeless or kutcha house criteria", [
                ("annual_income", "num_lte", {"low": "180000"}, None, True, "Annual household income must be ≤ ₹1,80,000."),
            ])
        ]
    )

    # Seed Scheme 6: KCC (Kisan Credit Card)
    add_scheme(
        code="KCC",
        name="Kisan Credit Card Scheme",
        ministry="Ministry of Finance & RBI",
        state=None,
        category="finance",
        benefit="Subsidized collateral-free institutional credit up to ₹3,00,000 at an effective interest rate of 4% per annum.",
        url="https://agricoop.nic.in",
        groups=[
            ("inclusion", "all_of", "Active farmer/allied sector", [
                ("occupation", "text_in_ci", {"text_set": ["farmer", "khedut", "fisherman", "dairy"]}, None, True, "Must be an active farmer or animal husbandry operator."),
            ])
        ]
    )

    # Seed Scheme 7: SSY (Sukanya Samriddhi Yojana)
    add_scheme(
        code="SSY",
        name="Sukanya Samriddhi Account Yojana",
        ministry="Ministry of Finance",
        state=None,
        category="women",
        benefit="Highest government sovereign interest rate (8.2% p.a.) with complete Section 80C tax exemption for girl child education & marriage.",
        url="https://www.indiapost.gov.in",
        groups=[
            ("inclusion", "any_of", "Target girl child benefit", [
                ("social_category", "text_in_ci", {"text_set": ["GEN", "OBC", "SC", "ST", "EWS"]}, None, True, "Open to all citizen families."),
            ])
        ]
    )

    # Demo accounts (password for every account: Yojana@123)
    demo_accounts = [
        # name, email, role, mobile, gender
        ("Priya Sharma", "admin@yojanamitra.in", "admin", "+91 98250 11001", "female"),
        ("Vikram Chaudhary", "citizen@yojanamitra.in", "citizen", "+91 98250 11004", "male"),
    ]
    for name, email, role, mobile, gender in demo_accounts:
        c.execute("""
        INSERT OR IGNORE INTO citizen (citizen_id, email_norm, password_hash, display_name, role, mobile_e164, gender)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """, (str(uuid.uuid4()), email, hash_password("Yojana@123"), name, role, mobile, gender))

    # State-wise schemes for the newer states, so the state filter has content
    add_scheme(
        code="RJ-YUVA",
        name="Mukhyamantri Yuva Sambal Yojana",
        ministry="Department of Higher Education, Rajasthan",
        state="RJ",
        category="finance",
        benefit="Unemployment allowance of ₹2,500–₹3,500 per month for educated unemployed youth of Rajasthan.",
        url="https://sso.rajasthan.gov.in",
        groups=[
            ("inclusion", "all_of", "Rajasthan educated youth", [
                ("state_code", "text_eq_ci", {"text_set": ["RJ"]}, None, True, "Must be a resident of Rajasthan."),
                ("occupation", "text_in_ci", {"text_set": ["student", "labourer"]}, None, True, "Open to students and job-seeking youth."),
                ("is_income_tax_payer", "bool_is", {"boolean": False}, None, True, "Applicant or family must not be an income-tax payer."),
            ])
        ]
    )
    add_scheme(
        code="BR-CCC",
        name="Bihar Student Credit Card Yojana",
        ministry="Department of Education, Government of Bihar",
        state="BR",
        category="education",
        benefit="Education loan of up to ₹4,00,000 at a concessional rate for higher studies for Bihar students.",
        url="https://www.7nishchay-yuvaupmission.bihar.gov.in",
        groups=[
            ("inclusion", "all_of", "Bihar student criteria", [
                ("state_code", "text_eq_ci", {"text_set": ["BR"]}, None, True, "Must be a resident of Bihar."),
                ("occupation", "text_in_ci", {"text_set": ["student"]}, None, True, "Must be a student pursuing higher education."),
            ])
        ]
    )
    add_scheme(
        code="WB-KANYA",
        name="Kanyashree Prakalpa",
        ministry="Department of Women & Child Development, Government of West Bengal",
        state="WB",
        category="women",
        benefit="Conditional cash transfer for girls: annual scholarship and one-time grant at 18 to delay marriage and keep girls in school.",
        url="https://wbkanyashree.gov.in",
        groups=[
            ("inclusion", "all_of", "West Bengal girl child support", [
                ("state_code", "text_eq_ci", {"text_set": ["WB"]}, None, True, "Must be a resident of West Bengal."),
                ("annual_income", "num_lte", {"low": "120000"}, None, True, "Annual family income must be ₹1,20,000 or less."),
            ])
        ]
    )
    add_scheme(
        code="UP-KANYA",
        name="Kanya Sumangala Yojana",
        ministry="Department of Women & Child Development, Government of Uttar Pradesh",
        state="UP",
        category="women",
        benefit="₹25,000 total financial assistance paid in stages for the girl child's education and health, up to two girls per family.",
        url="https://mksy.up.gov.in",
        groups=[
            ("inclusion", "all_of", "UP girl child criteria", [
                ("state_code", "text_eq_ci", {"text_set": ["UP"]}, None, True, "Must be a resident of Uttar Pradesh."),
                ("annual_income", "num_lte", {"low": "300000"}, None, True, "Annual family income must be ₹3,00,000 or less."),
            ])
        ]
    )
    add_scheme(
        code="MH-LADKI",
        name="Lek Ladki Yojana",
        ministry="Department of Women & Child Development, Government of Maharashtra",
        state="MH",
        category="women",
        benefit="Phased financial support totalling about ₹1,01,000 for a girl child's birth and education in yellow/orange ration-card families.",
        url="https://womenchild.maharashtra.gov.in",
        groups=[
            ("inclusion", "all_of", "Maharashtra girl child criteria", [
                ("state_code", "text_eq_ci", {"text_set": ["MH"]}, None, True, "Must be a resident of Maharashtra."),
                ("annual_income", "num_lte", {"low": "100000"}, None, True, "Annual family income must be ₹1,00,000 or less."),
            ])
        ]
    )

    # Official application form structure per scheme. Fields sourced from the
    # account profile fill themselves; fact fields are asked by the AI until
    # every required one is answered.
    STATE_OPTIONS = ["GJ", "RJ", "MH", "MP", "UP", "DL", "KA", "TN", "PB", "HR"]
    CATEGORY_OPTIONS = ["GEN", "OBC", "SC", "ST", "EWS"]

    def add_form_fields(code, fields):
        row = c.execute("SELECT scheme_id FROM scheme WHERE scheme_code = ?;", (code,)).fetchone()
        if not row:
            return
        sid = row["scheme_id"]
        existing = c.execute("SELECT 1 FROM scheme_form_field WHERE scheme_id = ? LIMIT 1;", (sid,)).fetchone()
        if existing:
            return
        for order, (fkey, label, kind, stype, skey, required, options) in enumerate(fields):
            c.execute("""
            INSERT INTO scheme_form_field
            (scheme_id, field_key, label_en, value_kind, source_type, source_key, options_json, required, display_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (sid, fkey, label, kind, stype, skey,
                  json.dumps(options) if options else None, 1 if required else 0, order))

    COMMON_IDENTITY = [
        ("name", "Full name", "text", "profile", "name", True, None),
        ("email", "Email address", "text", "profile", "email", True, None),
        ("mobile", "Mobile number", "text", "profile", "mobile", True, None),
        ("gender", "Gender", "select", "profile", "gender", True, ["male", "female", "other"]),
        ("state_code", "State", "select", "fact", "state_code", True, STATE_OPTIONS),
        ("date_of_birth", "Date of birth", "date", "fact", "date_of_birth", True, None),
    ]

    add_form_fields("PM-KISAN", COMMON_IDENTITY + [
        ("occupation", "Occupation", "select", "fact", "occupation", True, ["farmer", "student", "labourer"]),
        ("land_holding", "Land holding (size and unit)", "land", "fact", "land_holding", True, None),
        ("is_income_tax_payer", "Do you pay income tax?", "bool", "fact", "is_income_tax_payer", True, None),
    ])
    add_form_fields("GJ-SFS", COMMON_IDENTITY + [
        ("occupation", "Occupation", "select", "fact", "occupation", True, ["farmer", "student", "labourer"]),
        ("land_holding", "Land holding (size and unit)", "land", "fact", "land_holding", True, None),
        ("is_income_tax_payer", "Do you pay income tax?", "bool", "fact", "is_income_tax_payer", True, None),
    ])
    add_form_fields("KCC", COMMON_IDENTITY + [
        ("occupation", "Occupation", "select", "fact", "occupation", True, ["farmer", "student", "labourer"]),
        ("land_holding", "Land holding (size and unit)", "land", "fact", "land_holding", True, None),
    ])
    add_form_fields("MYSY-GJ", COMMON_IDENTITY + [
        ("occupation", "Occupation", "select", "fact", "occupation", True, ["farmer", "student", "labourer"]),
        ("annual_income", "Annual family income (₹)", "number", "fact", "annual_income", True, None),
        ("social_category", "Social category", "select", "fact", "social_category", True, CATEGORY_OPTIONS),
    ])
    add_form_fields("PM-JAY", COMMON_IDENTITY + [
        ("annual_income", "Annual family income (₹)", "number", "fact", "annual_income", True, None),
        ("social_category", "Social category", "select", "fact", "social_category", True, CATEGORY_OPTIONS),
    ])
    add_form_fields("PMAY-G", COMMON_IDENTITY + [
        ("annual_income", "Annual family income (₹)", "number", "fact", "annual_income", True, None),
        ("social_category", "Social category", "select", "fact", "social_category", True, CATEGORY_OPTIONS),
    ])
    add_form_fields("SSY", COMMON_IDENTITY + [
        ("social_category", "Social category", "select", "fact", "social_category", True, CATEGORY_OPTIONS),
    ])
    add_form_fields("RJ-YUVA", COMMON_IDENTITY + [
        ("occupation", "Occupation", "select", "fact", "occupation", True, ["farmer", "student", "labourer"]),
        ("is_income_tax_payer", "Do you pay income tax?", "bool", "fact", "is_income_tax_payer", True, None),
    ])
    add_form_fields("BR-CCC", COMMON_IDENTITY + [
        ("occupation", "Occupation", "select", "fact", "occupation", True, ["farmer", "student", "labourer"]),
    ])
    add_form_fields("WB-KANYA", COMMON_IDENTITY + [
        ("annual_income", "Annual family income (₹)", "number", "fact", "annual_income", True, None),
    ])
    add_form_fields("UP-KANYA", COMMON_IDENTITY + [
        ("annual_income", "Annual family income (₹)", "number", "fact", "annual_income", True, None),
    ])
    add_form_fields("MH-LADKI", COMMON_IDENTITY + [
        ("annual_income", "Annual family income (₹)", "number", "fact", "annual_income", True, None),
    ])

    # Migration for databases seeded before supervised portal filling: email is
    # useful on most official forms and is already verified by account login.
    # Existing scheme fields are retained; INSERT OR IGNORE only adds the gap.
    c.execute("""
        INSERT OR IGNORE INTO scheme_form_field
            (scheme_id, field_key, label_en, value_kind, source_type, source_key,
             options_json, required, display_order)
        SELECT scheme_id, 'email', 'Email address', 'text', 'profile', 'email',
               NULL, 1, 1
        FROM scheme;
    """)

    conn.commit()
    conn.close()
    print("Seeding complete: Reference data, operators, units, notices, and 12 demo schemes populated.")

if __name__ == "__main__":
    seed_all()
