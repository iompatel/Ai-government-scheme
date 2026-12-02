import re
import json
import datetime
import logging
from decimal import Decimal, InvalidOperation
from .config import GEMINI_API_KEY
from .db import get_connection
from .ai_client import generate_json

logger = logging.getLogger("yojanamitra")

_FACT_KEYS = (
    "land_holding", "land_unit", "land_variant", "annual_income",
    "social_category", "occupation", "is_income_tax_payer", "state_code",
)
_LAND_UNITS = {"vigha", "bigha", "acre", "hectare", "guntha"}
_LAND_VARIANTS = {"pucca", "kachcha"}
_SOCIAL_CATEGORIES = {"GEN", "OBC", "SC", "ST", "EWS"}
_OCCUPATIONS = {"farmer", "student", "labourer"}
_STATE_CODES = {
    "GJ", "RJ", "MH", "MP", "UP", "DL", "KA", "TN", "PB", "HR", "BR",
    "JH", "WB", "OD", "CH", "UK", "HP", "AS", "KL", "AP", "TS", "GA", "TR",
}
_INDIC_DIGITS = str.maketrans(
    "०१२३४५६७८९૦૧૨૩૪૫૬૭૮૯",
    "01234567890123456789",
)


def _empty_facts() -> dict:
    return {key: None for key in _FACT_KEYS}


def _normalise_number(value, *, maximum: Decimal) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = Decimal(str(value).replace(",", ""))
    except (InvalidOperation, ValueError):
        return None
    if not number.is_finite() or number < 0 or number > maximum:
        return None
    return float(number)


def _normalise_gemini_facts(payload: dict) -> dict:
    """Keep only the closed fact vocabulary and reject invalid model values."""
    facts = _empty_facts()
    facts["land_holding"] = _normalise_number(
        payload.get("land_holding"), maximum=Decimal("100000000")
    )
    facts["annual_income"] = _normalise_number(
        payload.get("annual_income"), maximum=Decimal("1000000000000")
    )

    land_unit = str(payload.get("land_unit") or "").strip().lower()
    if land_unit in _LAND_UNITS:
        facts["land_unit"] = land_unit
    land_variant = str(payload.get("land_variant") or "").strip().lower()
    if land_variant in _LAND_VARIANTS:
        facts["land_variant"] = land_variant
    category = str(payload.get("social_category") or "").strip().upper()
    if category in _SOCIAL_CATEGORIES:
        facts["social_category"] = category
    occupation = str(payload.get("occupation") or "").strip().lower()
    if occupation in _OCCUPATIONS:
        facts["occupation"] = occupation
    if isinstance(payload.get("is_income_tax_payer"), bool):
        facts["is_income_tax_payer"] = payload["is_income_tax_payer"]
    state_code = str(payload.get("state_code") or "").strip().upper()
    if state_code in _STATE_CODES:
        facts["state_code"] = state_code
    return facts


def _contains_term(text: str, term: str) -> bool:
    """Match Latin terms on boundaries; allow suffixes in Indic scripts."""
    term = term.strip().lower()
    if not term:
        return False
    if re.fullmatch(r"[a-z0-9][a-z0-9 .'-]*", term):
        return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text) is not None
    return term in text


def _contains_any(text: str, terms: list[str]) -> bool:
    return any(_contains_term(text, term) for term in terms)


def _contains_state_term(normalised_text: str, original_text: str, term: str) -> bool:
    """Two-letter codes must be explicit, not common words such as AS or UP."""
    clean = term.strip()
    if re.fullmatch(r"[a-zA-Z]{2}", clean):
        return (
            normalised_text.strip() == clean.lower()
            or re.search(
                rf"\b(?:[Ii]n|[Ff]rom|[Ss]tate)\s+{re.escape(clean.upper())}\b", original_text
            ) is not None
        )
    return _contains_term(normalised_text, clean)

def extract_facts(text: str, lang: str = "en-IN") -> dict:
    """Extracts raw candidate facts from natural language.
    Does NOT convert units and does NOT decide verdicts.
    """
    if GEMINI_API_KEY:
        try:
            return _extract_gemini(text, lang)
        except Exception as exc:
            logger.warning("Gemini extraction failed; using deterministic fallback: %s", exc)
    
    return _extract_heuristic(text, lang)

def _extract_gemini(text: str, lang: str) -> dict:
    prompt = f"""
    You are a strictly constrained factual entity extractor for Indian welfare schemes.
    The citizen may write or speak in ANY Indian language or script — Gujarati, Hindi,
    English, Marathi, Tamil, Bengali, Hinglish (mixed script), transliteration, or numerals
    in any script. Understand the meaning, not the words.
    Citizen text as a JSON string: {json.dumps(text, ensure_ascii=False)}
    Stated UI language (may be wrong): {json.dumps(lang)}

    Allowed fact keys:
    - land_holding: float or null
    - land_unit: string or null ('vigha', 'bigha', 'acre', 'hectare', 'guntha')
    - land_variant: string or null ('pucca', 'kachcha')
    - annual_income: float in rupees per year or null (convert lakh/लाख/લાખ = 100000, crore/करोड़/કરોડ = 10000000)
    - social_category: string or null ('GEN', 'OBC', 'SC', 'ST', 'EWS')
    - occupation: string or null ('farmer', 'student', 'labourer')
    - is_income_tax_payer: boolean or null
    - state_code: two letter code or null — supported: 'GJ', 'RJ', 'MH', 'MP', 'UP', 'DL', 'KA', 'TN', 'PB', 'HR', 'BR', 'JH', 'WB', 'OD', 'CH', 'UK', 'HP', 'AS', 'KL', 'AP', 'TS', 'GA', 'TR'

    Return JSON only with keys: land_holding, land_unit, land_variant, annual_income, social_category, occupation, is_income_tax_payer, state_code.
    Do not guess or assume. If a detail is not present, return null for it.
    """
    return _normalise_gemini_facts(generate_json(prompt, max_output_tokens=350))

def _extract_heuristic(text: str, lang: str) -> dict:
    raw = text.lower().translate(_INDIC_DIGITS)
    facts = _empty_facts()

    # 1. State resolution via curated aliases. Multi-word states must remain
    # intact; splitting on whitespace misses "Uttar Pradesh" and native forms.
    conn = get_connection()
    try:
        aliases = conn.execute(
            "SELECT alias_norm, state_code FROM state_alias ORDER BY length(alias_norm) DESC"
        ).fetchall()
        for row in aliases:
            if _contains_state_term(raw, text, row["alias_norm"]):
                facts["state_code"] = row["state_code"]
                break
    finally:
        conn.close()

    if not facts["state_code"]:
        for code, terms in _STATE_WORDS.items():
            if any(_contains_state_term(raw, text, term) for term in terms):
                facts["state_code"] = code
                break

    # 2. Occupation
    if _contains_any(raw, _OCCUPATION_WORDS["farmer"]):
        facts["occupation"] = "farmer"
    elif _contains_any(raw, _OCCUPATION_WORDS["student"] + ["college", "school", "degree", "भणવું", "पढ़ाई"]):
        facts["occupation"] = "student"
    elif _contains_any(raw, _OCCUPATION_WORDS["labourer"]):
        facts["occupation"] = "labourer"

    # 3. Land holding & unit
    land_match = re.search(
        r'(\d[\d,]*(?:\.\d+)?)\s*'
        r'(vigha|bigha|acre|hectare|guntha|વીઘા|વિઘા|બીઘા|એકર|હેક્ટર|હેક્ટેર|'
        r'वीघा|विघा|बीघा|एकड़|एकर|हेक्टेयर|गुंठा|गुन्ठा)',
        raw,
    )
    if land_match:
        facts["land_holding"] = float(land_match.group(1).replace(",", ""))
        u = land_match.group(2)
        if u in ["vigha", "વીઘા", "વિઘા", "वीघा", "विघा"]:
            facts["land_unit"] = "vigha"
        elif u in ["bigha", "બીઘા", "बीघा"]:
            facts["land_unit"] = "bigha"
        elif u in ["acre", "એકર", "एकड़", "एकर"]:
            facts["land_unit"] = "acre"
        elif u in ["hectare", "હેક્ટર", "હેક્ટેર", "हेक्टेयर"]:
            facts["land_unit"] = "hectare"
        elif u in ["guntha", "गुंठा", "गुन्ठा"]:
            facts["land_unit"] = "guntha"
        
        # Check variant if mentioned
        if _contains_any(raw, _LAND_VARIANT_WORDS["pucca"]):
            facts["land_variant"] = "pucca"
        elif _contains_any(raw, _LAND_VARIANT_WORDS["kachcha"]):
            facts["land_variant"] = "kachcha"

    # 4. Income
    inc_lakh = re.search(r'(\d[\d,]*(?:\.\d+)?)\s*(?:lakh|lac|લાખ|लाख)', raw)
    if inc_lakh:
        facts["annual_income"] = float(Decimal(inc_lakh.group(1).replace(",", "")) * 100000)
    else:
        inc_crore = re.search(r'(\d[\d,]*(?:\.\d+)?)\s*(?:crore|karod|करोड़|करोड|કરોડ)', raw)
        if inc_crore:
            facts["annual_income"] = float(Decimal(inc_crore.group(1).replace(",", "")) * 10000000)
        inc_num = re.search(
            r'(?:annual\s+income|income|aavak|aavuk|આવક|आय|कमाई|rs|inr|₹)'
            r'\s*(?:is|है|છે|[:=])?\s*(?:rs\.?|inr|₹)?\s*(\d[\d,]{3,}(?:\.\d+)?)',
            raw,
        )
        if inc_num:
            facts["annual_income"] = float(inc_num.group(1).replace(",", ""))

    # 5. Social category. Boundary-aware matching is essential: raw substring
    # checks made "student" look like ST and "school" look like SC.
    for category in ("OBC", "SC", "ST", "EWS", "GEN"):
        if _contains_any(raw, _CATEGORY_WORDS[category]):
            facts["social_category"] = category
            break

    # 6. Tax payer status. Negative phrases run first because phrases such as
    # "not a taxpayer" also contain the positive word "taxpayer".
    tax_negative = [
        "not a taxpayer", "not an income tax payer", "not income tax payer",
        "not an income taxpayer", "non taxpayer", "non-taxpayer", "do not pay tax",
        "don't pay tax", "dont pay tax", "no income tax", "no tax", "tax nathi",
        "आयकर नहीं", "करदाता नहीं", "टैक्स नहीं", "टैक्स नहीं भरता", "टैक्स नहीं भरती",
        "आयकर नहीं भरता", "आयकर नहीं भरती", "ટેક્સ નથી", "ટેક્સ ભરતો નથી",
        "ટેક્સ ભરતી નથી", "ટેક્સ ભરતા નથી", "આવકવેરો નથી", "આવકવેરો ભરતો નથી",
    ]
    tax_positive = [
        "income tax payer", "income taxpayer", "taxpayer", "pay income tax", "pay tax",
        "tax bhari", "आयकरदाता", "करदाता", "आयकर भरता", "आयकर भरती", "टैक्स भरता",
        "टैक्स भरती", "કરદાતા", "ટેક્સ પેયર", "ટેક્સ ભરું", "ટેક્સ ભરતો", "ટેક્સ ભરતી",
    ]
    if _contains_any(raw, tax_negative):
        facts["is_income_tax_payer"] = False
    elif _contains_any(raw, tax_positive):
        facts["is_income_tax_payer"] = True
    return facts


# ---------------------------------------------------------------------------
# Application form answers: the citizen may reply in ANY language. The AI
# converts the reply into the field's canonical value; deterministic
# multilingual heuristics take over when no AI key is configured.
# ---------------------------------------------------------------------------

_YES_WORDS = ["yes", "haan", "han", "हाँ", "हां", "હા", "true", "1", "karu", "karo", "કરું", "કરુ"]
_NO_WORDS = ["no", "na", "nahi", "nahin", "नहीं", "नही", "ना", "ના", "નહીં", "false", "0", "nathi", "નથી"]

_CATEGORY_WORDS = {
    "SC": ["sc", "scheduled caste", "dalit", "अनुसूचित जाति", "एससी", "અનુસૂચિત જાતિ", "એસસી"],
    "ST": ["st", "scheduled tribe", "adivasi", "जनजाति", "एसटी", "આદિવાસી", "જનજાતિ", "એસટી"],
    "OBC": ["obc", "other backward", "backward", "पिछड़ा वर्ग", "ओबीसी", "પાછળા વર્ગ", "બક્ષી", "baxi", "ઓબીસી"],
    "EWS": ["ews", "economically weaker", "आर्थिक रूप से कमजोर", "આર્થિક રીતે નબળા"],
    "GEN": ["general", "gen", "unreserved", "open", "सामान्य", "સામાન્ય", "जनरल"],
}

_OCCUPATION_WORDS = {
    "farmer": ["farmer", "kisan", "khedut", "cultivator", "किसान", "खेती", "ખેડૂત", "ખેતી"],
    "student": ["student", "vidyarthi", "छात्र", "छात्रा", "વિદ્યાર્થી", "વિદ્યાર્થિની", "study", "padhu"],
    "labourer": ["labour", "labourer", "mazdoor", "kamdar", "मजदूर", "मजदुर", "મજૂર", "કામદાર", "કારીગર"],
}

_STATE_WORDS = {
    "GJ": ["gujarat", "gujrat", "gj", "ગુજરાત", "गुजरात", "અમદાવાદ", "सूरत", "સુરત"],
    "RJ": ["rajasthan", "rajsthan", "rj", "राजस्थान", "રાજસ્થાન", "जयपुर", "જયપુર"],
    "MH": ["maharashtra", "mh", "महाराष्ट्र", "महाराश्ट्र", "મહારાષ્ટ્ર", "मुंबई", "મુંબઈ", "पुणे"],
    "MP": ["madhya pradesh", "mp", "मध्य प्रदेश", "મધ્ય પ્રદેશ", "भोपाल", "ભોપાળ"],
    "UP": ["uttar pradesh", "up", "उत्तर प्रदेश", "ઉત્તર પ્રદેશ", "लखनऊ", "લખનૌ"],
    "DL": ["delhi", "dl", "दिल्ली", "દિલ્હી", "દિલ્લી"],
    "KA": ["karnataka", "ka", "कर्नाटक", "કર્ણાટક", "बेंगलुरु", "બેંગલુરુ", "bengaluru"],
    "TN": ["tamil nadu", "tn", "तमिलनाडु", "તમિલનાડુ", "चेन्नई", "ચેન્નાઈ", "chennai"],
    "PB": ["punjab", "pb", "पंजाब", "ਪੰਜਾਬ", "પંજાબ", "लुधियाना", "ludhiana"],
    "HR": ["haryana", "hr", "हरियाणा", "હરિયાણા", "गुरुग्राम", "gurugram"],
    "BR": ["bihar", "br", "बिहार", "બિહાર", "पटना", "patna"],
    "JH": ["jharkhand", "jh", "झारखंड", "ઝારખંડ", "रांची", "ranchi"],
    "WB": ["west bengal", "bengal", "wb", "पश्चिम बंगाल", "પશ્ચિમ બંગાળ", "कोलकाता", "kolkata"],
    "OD": ["odisha", "orissa", "od", "उड़ीसा", "ओडिशा", "ઓડિશા", "भुवनेश्वर", "bhubaneswar"],
    "CH": ["chhattisgarh", "छत्तीसगढ़", "છત્તીસગઢ", "रायपुर", "raipur"],
    "UK": ["uttarakhand", "uk", "उत्तराखंड", "ઉત્તરાખંડ", "देहरादून", "dehradun"],
    "HP": ["himachal pradesh", "himachal", "hp", "हिमाचल", "हिमाचल प्रदेश", "હિમાચલ", "शिमला", "shimla"],
    "AS": ["assam", "as", "असम", "આસામ", "गुवाहाटी", "guwahati"],
    "KL": ["kerala", "kl", "केरल", "કેરળ", "तिरुवनंतपुरम", "trivandrum"],
    "AP": ["andhra pradesh", "ap", "आंध्र प्रदेश", "આંધ્ર પ્રદેશ", "विजयवाड़ा", "vijayawada"],
    "TS": ["telangana", "ts", "तेलंगाना", "તેલંગાના", "हैदराबाद", "hyderabad"],
    "GA": ["goa", "ga", "गोवा", "ગોવા", "पणजी", "panaji"],
    "TR": ["tripura", "tr", "त्रिपुरा", "ત્રિપુરા", "अगरतला", "agartala"],
}

_LAND_UNIT_WORDS = {
    "vigha": ["vigha", "વીઘા", "વિઘા", "बीघा गुजरात"],
    "bigha": ["bigha", "बीघा", "બીઘા"],
    "acre": ["acre", "एकड़", "એકર"],
    "hectare": ["hectare", "hect", "हेक्टेयर", "હેક્ટર", "હેક્ટેર"],
    "guntha": ["guntha", "गुंठा", "ગુંઠા"],
}

_LAND_VARIANT_WORDS = {
    "pucca": ["pucca", "pakka", "पक्का", "પક્કા", "પક્કો"],
    "kachcha": ["kachcha", "kaccha", "कच्चा", "કાચ્ચા", "કચ્ચો"],
}


def parse_field_answer(value_kind: str, label: str, raw_text: str, lang: str = "en-IN",
                       options: list | None = None) -> dict:
    """Converts a free-language reply into a canonical field value.

    Returns {'value': ..., 'display': ..., 'parser': 'gemini'|'heuristic'}.
    Raises ValueError when the reply does not answer the field.
    """
    if GEMINI_API_KEY:
        try:
            return _parse_with_gemini(value_kind, label, raw_text, lang, options)
        except Exception as exc:
            logger.warning("Gemini field parsing failed; using deterministic fallback: %s", exc)
    return _parse_heuristic(value_kind, raw_text, options)


def _parse_with_gemini(value_kind: str, label: str, raw_text: str, lang: str,
                       options: list | None) -> dict:
    options_line = ""
    if options:
        options_line = f"Allowed values: {json.dumps(options)}. "
    prompt = f"""
    You are parsing a citizen's reply for one field of a government scheme application.
    The citizen may reply in ANY language or script. Understand the meaning.
    Field as JSON string: {json.dumps(label, ensure_ascii=False)} (expected type: {value_kind}). {options_line}
    Citizen's reply as JSON string: {json.dumps(raw_text, ensure_ascii=False)}

    Return JSON only: {{"value": <parsed>, "display": "<short value in the citizen's own language>"}}
    Rules:
    - number: plain digits only; convert lakh/लाख/લાખ ×100000, crore/करोड़/કरोડ ×10000000; rupees per year
    - date: YYYY-MM-DD
    - bool: true or false
    - select: exactly one of the allowed values
    - land: {{"value": <number>, "unit_code": "vigha|bigha|acre|hectare|guntha", "variant": "pucca|kachcha|default"}}
    - If the reply does not answer this field, return {{"value": null, "display": null}}.
    """
    parsed = generate_json(prompt, max_output_tokens=220)
    if parsed.get("value") is None:
        raise ValueError("not answerable")
    value = _validate_gemini_field_value(value_kind, parsed["value"], options)
    display = parsed.get("display")
    if not isinstance(display, str) or not display.strip():
        display = str(value)
    return {"value": value, "display": display.strip()[:120], "parser": "gemini"}


def _validate_gemini_field_value(value_kind: str, value, options: list | None):
    """Apply the same closed contracts to AI output as to user/API input."""
    if value_kind == "number":
        number = _normalise_number(value, maximum=Decimal("1000000000000"))
        if number is None:
            raise ValueError("invalid number")
        return number
    if value_kind == "bool":
        if not isinstance(value, bool):
            raise ValueError("invalid boolean")
        return value
    if value_kind == "date":
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("invalid date")
        try:
            parsed_date = datetime.date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("invalid date") from exc
        if parsed_date.year < 1900 or parsed_date > datetime.date.today():
            raise ValueError("date out of range")
        return value
    if value_kind == "select":
        for option in options or []:
            if str(option).casefold() == str(value).strip().casefold():
                return option
        raise ValueError("invalid option")
    if value_kind == "land":
        if not isinstance(value, dict):
            raise ValueError("invalid land value")
        number = _normalise_number(value.get("number", value.get("value")), maximum=Decimal("100000000"))
        unit_code = str(value.get("unit_code") or "").strip().lower()
        variant = str(value.get("variant") or "default").strip().lower()
        if number is None or unit_code not in _LAND_UNITS or variant not in (_LAND_VARIANTS | {"default"}):
            raise ValueError("invalid land value")
        return {"number": number, "unit_code": unit_code, "variant": variant}
    if not isinstance(value, str) or not value.strip():
        raise ValueError("invalid text")
    return value.strip()[:500]


def _parse_heuristic(value_kind: str, raw_text: str, options: list | None) -> dict:
    raw = raw_text.lower().strip().translate(_INDIC_DIGITS)

    if value_kind == "number":
        lakh = re.search(r'(\d+(?:\.\d+)?)\s*(?:lakh|lac|लाख|લાખ)', raw)
        if lakh:
            v = float(Decimal(lakh.group(1)) * 100000)
            return {"value": v, "display": f"₹{v:,.0f}", "parser": "heuristic"}
        crore = re.search(r'(\d+(?:\.\d+)?)\s*(?:crore|karod|करोड़|करोड|કરોડ)', raw)
        if crore:
            v = float(Decimal(crore.group(1)) * 10000000)
            return {"value": v, "display": f"₹{v:,.0f}", "parser": "heuristic"}
        num = re.search(r'(\d[\d,]*(?:\.\d+)?)', raw.replace(",", ""))
        if num:
            v = float(num.group(1))
            display = f"₹{v:,.0f}" if v >= 1000 else str(v)
            return {"value": v, "display": display, "parser": "heuristic"}
        raise ValueError("no number found")

    if value_kind == "date":
        m = re.search(r'(\d{1,4})[/\-.](\d{1,2})[/\-.](\d{2,4})', raw)
        if m:
            a, b, c = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if a > 31:  # yyyy-mm-dd
                y, mo, d = a, b, c
            else:       # dd-mm-yyyy
                d, mo, y = a, b, c
            if y < 100:
                y += 2000
            try:
                parsed_date = datetime.date(y, mo, d)
            except ValueError:
                parsed_date = None
            if parsed_date and 1900 <= y <= datetime.date.today().year and parsed_date <= datetime.date.today():
                iso = parsed_date.isoformat()
                return {"value": iso, "display": iso, "parser": "heuristic"}
        raise ValueError("no date found")

    if value_kind == "bool":
        tokens = set(re.findall(r"[\w\u0900-\u097F\u0A80-\u0AFF]+", raw))
        if tokens & set(_YES_WORDS):
            return {"value": True, "display": "Yes", "parser": "heuristic"}
        if tokens & set(_NO_WORDS):
            return {"value": False, "display": "No", "parser": "heuristic"}
        raise ValueError("no yes/no found")

    if value_kind == "land":
        m = re.search(r'(\d+(?:\.\d+)?)', raw)
        if not m:
            raise ValueError("no number found")
        value = float(m.group(1))
        unit_code = "hectare"
        for code, words in _LAND_UNIT_WORDS.items():
            if any(w in raw for w in words):
                unit_code = code
                break
        variant = "default"
        for code, words in _LAND_VARIANT_WORDS.items():
            if any(w in raw for w in words):
                variant = code
                break
        display = f"{value:g} {unit_code}" + (f" ({variant})" if variant != "default" else "")
        return {"value": {"number": value, "unit_code": unit_code, "variant": variant},
                "display": display, "parser": "heuristic"}

    if value_kind == "select":
        candidates = options or []
        lowered = [str(o).lower() for o in candidates]
        for opt, low in zip(candidates, lowered):
            if low == raw or f" {low} " in f" {raw} " or raw == low:
                return {"value": opt, "display": str(opt), "parser": "heuristic"}
        # semantic matching for the well-known selects
        if any(w in raw for w in ["gujarat", "ગુજરાત", "गुजरात"]):
            return {"value": "GJ", "display": "Gujarat", "parser": "heuristic"}
        for code, words in _STATE_WORDS.items():
            if any(w in raw for w in words):
                return {"value": code, "display": code, "parser": "heuristic"}
        for code, words in _CATEGORY_WORDS.items():
            if any(w in raw for w in words):
                return {"value": code, "display": code, "parser": "heuristic"}
        for code, words in _OCCUPATION_WORDS.items():
            if any(w in raw for w in words):
                return {"value": code, "display": code.capitalize(), "parser": "heuristic"}
        raise ValueError("no matching option")

    # text
    text = raw_text.strip()
    if not text:
        raise ValueError("empty")
    return {"value": text, "display": text, "parser": "heuristic"}
