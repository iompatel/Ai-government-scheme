"""Renders the 12 project diagrams as high-resolution PNGs with Graphviz."""
import os
import subprocess

OUT = os.path.join(os.path.dirname(__file__), "diagrams")
os.makedirs(OUT, exist_ok=True)

BRAND = '#234A9B'
INK = '#111827'
GREEN = '#137333'
AMBER = '#B45309'
ROSE = '#B91C1C'
SLATE = '#475569'

HDR = '''digraph G {
  graph [rankdir=LR, splines=true, fontname="Helvetica", bgcolor="white", pad=0.4, nodesep=0.45, ranksep=0.7];
  node [fontname="Helvetica", fontsize=11, color="%s", fontcolor="%s"];
  edge [fontname="Helvetica", fontsize=10, color="%s", fontcolor="%s"];
''' % (SLATE, INK, SLATE, SLATE)


def write(name: str, body: str, rankdir: str = "LR"):
    dot = HDR.replace("rankdir=LR", f"rankdir={rankdir}") + body + "\n}"
    path = os.path.join(OUT, f"{name}.dot")
    with open(path, "w") as f:
        f.write(dot)
    subprocess.run(
        ["dot", f"-Tpng", f"-Gdpi=150", path, "-o", os.path.join(OUT, f"{name}.png")],
        check=True,
    )
    print("rendered", name)


def box(n, label, fill="#FFFFFF", shape="box", style="rounded,filled", extra=""):
    return f'  {n} [label="{label}", shape={shape}, style="{style}", fillcolor="{fill}"{extra}];\n'


def cyl(n, label, fill="#DCEFDC"):
    return f'  {n} [label="{label}", shape=cylinder, style=filled, fillcolor="{fill}"];\n'


def ellipse(n, label, fill="#E8F0FE"):
    return f'  {n} [label="{label}", shape=ellipse, style=filled, fillcolor="{fill}"];\n'


def ext(n, label):
    return f'  {n} [label="{label}", shape=box, style="filled,dashed", fillcolor="#F3E8FF"];\n'


def note(n, label):
    return f'  {n} [label="{label}", shape=note, style=filled, fillcolor="#FFF7E6", fontsize=9];\n'


def diamond(n, label, fill="#FDE8D7"):
    return f'  {n} [label="{label}", shape=diamond, style=filled, fillcolor="{fill}", fontsize=10];\n'


def term(n, label, fill="#FDE2E2"):
    return f'  {n} [label="{label}", shape=ellipse, style=filled, fillcolor="{fill}", color="{ROSE}"];\n'


def actor(n, label):
    return f'  {n} [label="{label}", shape=none, margin=0, fontsize=11];\n'


def e(n1, n2, label="", style="solid", color=SLATE, extra=""):
    lab = f' [label="{label}", style={style}, color="{color}"{extra}]' if (label or style != "solid" or color != SLATE) else ""
    return f"  {n1} -> {n2}{lab};\n"


def eN(n1, n2, num, label="", style="solid", color=SLATE):
    lab = f' [label="{num}. {label}", style={style}, color="{color}"]'
    return f"  {n1} -> {n2}{lab};\n"


# ── Diagram 1. Flow Chart ────────────────────────────────────────────────────
body = ""
body += '  subgraph cluster_entry {\n    label="Stage 1 - Entry, language, consent"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += ellipse("open", "Citizen opens\\nYojanaMitra", "#E2E8F0")
body += diamond("lang", "Language\\nchosen?")
body += box("consent", "Show DPDP consent notice\\n(in the chosen language)", "#E8F0FE")
body += term("decline", "Session ends.\\nNothing stored.")
body += box("consent_ok", "Record consent +\\nissue anonymous session", "#DCEFDC")
body += '  }\n'
body += '  subgraph cluster_collect {\n    label="Stage 2 - Capture and confirm"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += diamond("mode", "Voice or\\ntyped?")
body += box("mic", "Browser speech-to-text\\n(gu-IN / hi-IN / en-IN)", "#E8F0FE")
body += box("type", "Citizen types a\\nfree-form description", "#E8F0FE")
body += box("extract", "AI extraction\\n8 closed fact keys only", "#E8F0FE")
body += diamond("amb", "Ambiguous unit?\\n(bigha pucca/kachcha)")
body += box("clarify", "Ask the citizen\\nwhich variant applies", "#E8F0FE")
body += box("readback", "Read-back gate:\\nshow every confirmed fact", "#E8F0FE")
body += diamond("confirmed", "All facts\\nconfirmed?")
body += '  }\n'
body += '  subgraph cluster_decide {\n    label="Stage 3 - Deterministic decision"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += box("engine", "Rules engine evaluates\\nexclusions, inclusions, verifications", "#DCEFDC")
body += diamond("verdict", "Which\\nverdict?")
body += box("elig", "ELIGIBLE", "#DCEFDC")
body += box("likely", "LIKELY_ELIGIBLE\\n(department must verify)", "#E8F0FE")
body += box("needinfo", "NEED_INFORMATION\\nask the citizen again", "#FFF7E6")
body += box("notelig", "NOT_ELIGIBLE\\nfailing rule cited", "#FDE2E2")
body += box("record", "Store decision + facts\\nissue 26-char reference", "#DCEFDC")
body += '  }\n'
body += '  subgraph cluster_out {\n    label="Stage 4 - Outcome"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += box("explain", "Rule-by-rule explanation\\nwith official portal link", "#E8F0FE")
body += term("end", "Citizen applies on the\\ndepartment portal / keeps reference")
body += '  }\n'
body += eN("open", "lang", 1, "opens portal")
body += eN("lang", "consent", 2, "language set")
body += eN("lang", "decline", 3, "no - declines", color=ROSE)
body += eN("lang", "consent_ok", 4, "yes - consent recorded")
body += eN("consent_ok", "mode", 5, "session issued")
body += eN("mode", "mic", 6, "voice")
body += eN("mode", "type", 7, "text")
body += eN("mic", "extract", 8, "transcript")
body += eN("type", "extract", 9, "typed text")
body += eN("extract", "amb", 10, "candidate facts")
body += eN("amb", "clarify", 11, "no - ambiguous unit", color=AMBER, style="dashed")
body += eN("clarify", "amb", 12, "citizen re-answers", style="dashed", color=AMBER)
body += eN("amb", "readback", 13, "yes - variant known")
body += eN("readback", "confirmed", 14, "facts displayed")
body += eN("confirmed", "readback", 15, "no - one is wrong", style="dashed", color=AMBER)
body += eN("confirmed", "engine", 16, "yes - all confirmed")
body += eN("engine", "verdict", 17, "outcome computed")
body += eN("verdict", "elig", 18, "all rules pass")
body += eN("verdict", "likely", 19, "self-declared only")
body += eN("verdict", "needinfo", 20, "a fact is missing")
body += eN("verdict", "notelig", 21, "an exclusion fired")
body += eN("needinfo", "readback", 22, "re-ask, then re-evaluate", style="dashed", color=AMBER)
body += eN("elig", "record", 23, "record")
body += eN("likely", "record", 24, "record")
body += eN("notelig", "record", 25, "record")
body += eN("record", "explain", 26, "reference issued")
body += eN("explain", "end", 27, "hands off to the department")
write("d01_flowchart", body, rankdir="TB")

# ── Diagram 2. DFD Level 0 ───────────────────────────────────────────────────
body = ""
body += ellipse("p0", "0\\nYojanaMitra\\nScheme Eligibility Assistant", "#E8F0FE")
body += actor("citizen", "Citizen")
body += actor("admin", "Administrator")
body += ext("llm", "Language model provider\\n(Gemini, optional)")
body += actor("dpo", "Department /\\nGrievance desk")
body += eN("citizen", "p0", 1, "language choice, consent")
body += eN("p0", "citizen", 2, "consent notice (3 languages)")
body += eN("citizen", "p0", 3, "stated facts (voice or text)")
body += eN("p0", "citizen", 4, "clarification + read-back")
body += eN("citizen", "p0", 5, "confirmed variant + facts")
body += eN("p0", "citizen", 6, "verdict + reference + rule trace")
body += eN("citizen", "p0", 7, "application details")
body += eN("p0", "citizen", 8, "status notifications (approve / reject)")
body += eN("admin", "p0", 9, "scheme definitions + criteria")
body += eN("admin", "p0", 10, "scheme announcements")
body += eN("admin", "p0", 11, "approval / rejection with reason")
body += eN("p0", "admin", 12, "application queue + applicant details")
body += eN("llm", "p0", 13, "typed facts only, never a verdict", style="dashed")
body += eN("p0", "llm", 14, "prompt: text + allowed fact keys", style="dashed")
body += eN("p0", "citizen", 15, "AI chat answers with matching schemes")
body += eN("p0", "dpo", 16, "PDF reports: schemes + applications")
write("d02_dfd0", body)

# ── Diagram 3. DFD Level 1 ───────────────────────────────────────────────────
body = ""
body += ellipse("p1", "1.0\\nConsent and\\nsessions", "#E8F0FE")
body += ellipse("p2", "2.0\\nCapture and\\nconfirm facts", "#E8F0FE")
body += ellipse("p3", "3.0\\nDecide\\neligibility", "#E8F0FE")
body += ellipse("p4", "4.0\\nManage\\napplications", "#E8F0FE")
body += ellipse("p5", "5.0\\nNotifications", "#E8F0FE")
body += ellipse("p6", "6.0\\nAI scheme\\nassistant", "#E8F0FE")
body += cyl("d1", "D1 Citizens, sessions\\ncitizen, user_session,\\nanon_session, consent_*")
body += cyl("d2", "D2 Schemes and rules\\nscheme, scheme_version,\\nrule_group, rule, fact_schema")
body += cyl("d3", "D3 Applications\\napplication, application_event,\\nscheme_form_field")
body += cyl("d4", "D4 Notifications\\nnotification")
body += cyl("d5", "D5 Decisions\\ndecision, decision_facts")
body += actor("citizen", "Citizen")
body += actor("admin", "Administrator")
body += ext("llm", "Language model provider")
body += eN("citizen", "p1", 1, "language + consent")
body += eN("p1", "d1", 2, "consent record, session")
body += eN("p1", "citizen", 3, "consent notice (3 languages)")
body += eN("citizen", "p2", 4, "stated facts (voice/text)")
body += eN("p2", "llm", 5, "prompt + closed fact keys", style="dashed")
body += eN("llm", "p2", 6, "typed facts only", style="dashed")
body += eN("p2", "citizen", 7, "clarification + read-back")
body += eN("citizen", "p2", 8, "confirmed facts")
body += eN("p2", "p3", 9, "canonical confirmed facts")
body += eN("d2", "p3", 10, "published rule set")
body += eN("p3", "d5", 11, "decision + facts + stamps")
body += eN("p3", "citizen", 12, "verdict + reference")
body += eN("citizen", "p4", 13, "application details")
body += eN("p4", "d3", 14, "application + events")
body += eN("admin", "p4", 15, "approve / reject with reason")
body += eN("p4", "d3", 16, "status change")
body += eN("p4", "p5", 17, "status change event")
body += eN("p5", "d4", 18, "notification row")
body += eN("p5", "citizen", 19, "approve / reject notification")
body += eN("citizen", "p6", 20, "question (any language)")
body += eN("d2", "p6", 21, "published schemes")
body += eN("p6", "citizen", 22, "matching schemes + reply")
body += eN("admin", "p1", 23, "manage own profile")
write("d03_dfd1", body, rankdir="TB")

# ── Diagram 4. DFD Level 2 (decide eligibility explosion) ────────────────────
body = ""
body += box("in", "2.0\\nconfirmed facts", fill="#F1F5F9")
body += ellipse("n31", "3.1 Load the\\npublished rule set", "#E8F0FE")
body += ellipse("n32", "3.2 Normalise units\\nand derive facts", "#E8F0FE")
body += ellipse("n33", "3.3 Evaluate rule groups\\nthrough the operator registry", "#E8F0FE")
body += ellipse("n34", "3.4 Classify\\ninto a verdict", "#E8F0FE")
body += ellipse("n35", "3.5 Stamp versions and\\nrecord the decision", "#E8F0FE")
body += ellipse("n36", "3.6 Compose the\\ncitizen-facing explanation", "#E8F0FE")
body += cyl("d2", "D2 scheme, scheme_version,\\nrule_group, rule", "#DCEFDC")
body += cyl("d3", "D3 state_ut, state_alias, land_unit", "#DCEFDC")
body += cyl("d5", "D5 decision, decision_facts", "#DCEFDC")
body += actor("citizen", "Citizen")
body += eN("in", "n32", 1, "confirmed facts")
body += eN("d2", "n31", 2, "published rule set")
body += eN("d3", "n32", 3, "unit conversion factors")
body += eN("d2", "n31", 4, "operator registry + fact keys")
body += eN("n31", "n33", 5, "rule groups in display order")
body += eN("n31", "n35", 6, "four version stamps")
body += eN("n32", "n33", 7, "facts in canonical units")
body += eN("n33", "n34", 8, "per-rule pass / fail / unknown")
body += eN("n34", "n35", 9, "one of four verdicts")
body += eN("n35", "n36", 10, "recorded decision + reference")
body += eN("n35", "d5", 11, "decision + decision_facts")
body += eN("n36", "citizen", 12, "verdict, reference, deciding rule")
write("d04_dfd2", body)

# ── Diagram 5. Use Case ──────────────────────────────────────────────────────
body = ""
body += '  subgraph cluster_sys {\n    label="YojanaMitra system boundary"; fontsize=12; style="rounded"; color="#94A3B8";\n'
for i, uc in enumerate([
    "Give consent (3 languages)", "Screen eligibility for a scheme", "Ask the AI assistant",
    "Apply for a scheme", "Confirm read-back of facts", "Track my applications",
    "Receive notifications", "Erase my data (DPDP s12)",
], 1):
    body += f'  uc{i} [label="{i}. {uc}", shape=ellipse, style=filled, fillcolor="#E8F0FE"];\n'
body += "  }\n"
body += actor("guest", "Guest\\n(anonymous)")
body += actor("citizen", "Citizen")
body += actor("admin", "Administrator")
body += e("guest", "uc1", "must consent first")
body += e("guest", "uc2", "screens anonymously")
body += e("citizen", "uc2", "signed in")
body += e("citizen", "uc3", "asks in any language")
body += e("citizen", "uc4", "applies")
body += e("citizen", "uc6", "tracks status")
body += e("citizen", "uc7", "receives updates")
body += e("citizen", "uc8", "DPDP right")
body += e("uc2", "uc5", "<<include>>", style="dashed")
body += e("uc4", "uc2", "needs a screening", style="dashed")
body += e("admin", "uc2", "monitors usage")
body += e("admin", "uc4", "approves / rejects")
body += e("admin", "uc6", "updates statuses")
body += e("admin", "uc7", "broadcasts announcements")
open(path := "d05_usecase", body) if False else write("d05_usecase", body, rankdir="LR")

# ── Diagram 6. Class Diagram ─────────────────────────────────────────────────
body = '  node [shape=record, style=filled];\n'
body += '  subgraph cluster_core {\n    label="engine - deterministic core"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += '    engine [label="{EligibilityEngine|+ evaluate(groups, facts)\\l+ run_group(g)\\l+ facts_hash(facts)\\l+ rule_set_hash(groups)\\l}", fillcolor="#E8F0FE"];\n'
body += '    registry [label="{OperatorRegistry|+ apply(op_code, operand, value)\\l+ assert_kind(op, kind)\\l}", fillcolor="#E8F0FE"];\n'
body += '    resolver [label="{LandUnitResolver|+ resolve_area(fact, state)\\l+ is_ambiguous(unit, state)\\l}", fillcolor="#E8F0FE"];\n'
body += '  }\n'
body += '  subgraph cluster_domain {\n    label="domain"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += '    fact [label="{Fact|+ fact_key\\l+ value\\l+ unit_code\\l+ confirmed\\l}", fillcolor="#FFFFFF"];\n'
body += '    group [label="{RuleGroup|+ kind: inclusion/exclusion/verification\\l+ combinator: any_of / all_of\\l+ rules[]\\l}", fillcolor="#FFFFFF"];\n'
body += '    rule [label="{Rule|+ fact_key\\l+ op_code\\l+ operand\\l+ is_required\\l+ explain_en\\l}", fillcolor="#FFFFFF"];\n'
body += '    outcome [label="{Outcome|+ fact_key\\l+ op_code\\l+ result: pass/fail/unknown\\l+ reason\\l}", fillcolor="#FFFFFF"];\n'
body += '  }\n'
body += '  subgraph cluster_service {\n    label="service"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += '    extractor [label="{FactExtractor|+ extract(utterance, lang)\\l- gemini OR regex fallback\\l}", fillcolor="#FFF7E6"];\n'
body += '    gate [label="{ReadBackGate|+ present(facts)\\l+ confirm(fact_key, value)\\l+ all_confirmed()\\l}", fillcolor="#FFF7E6"];\n'
body += '    apps [label="{ApplicationService|+ apply(scheme_code)\\l+ save_answer(field, raw, lang)\\l+ form_state()\\l}", fillcolor="#FFF7E6"];\n'
body += '    notif [label="{NotificationService|+ broadcast(title, body)\\l+ status_change(application, status)\\l}", fillcolor="#FFF7E6"];\n'
body += '  }\n'
body += e("group", "rule", "groups its rules", extra=', arrowhead=diamond, arrowtail=none, dir=both')
body += e("engine", "group", "evaluates")
body += e("engine", "fact", "reads confirmed facts")
body += e("engine", "outcome", "produces")
body += e("engine", "registry", "delegates every comparison")
body += e("engine", "resolver", "converts areas")
body += e("gate", "fact", "confirms or corrects")
body += e("gate", "engine", "hands over only confirmed facts")
body += e("extractor", "fact", "builds unconfirmed facts", style="dashed")
body += e("apps", "engine", "sends confirmed facts", style="dashed")
body += e("notif", "apps", "observes status changes", style="dashed")
write("d06_class", body, rankdir="LR")

# ── Diagram 7. ER Diagram ────────────────────────────────────────────────────
body = '  node [shape=plaintext];\n  edge [arrowhead=crow, color="#137333", fontcolor="#137333"];\n'
def tbl(n, title, rows):
    cells = "".join(f'<TR><TD ALIGN="LEFT" PORT="{c.split()[0]}">{c}</TD></TR>' for c in rows)
    return (f'  {n} [label=<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="4" COLOR="#137333">'
            f'<TR><TD BGCOLOR="#137333"><FONT COLOR="white"><B>{title}</B></FONT></TD></TR>{cells}</TABLE>>];\n')

body += tbl("citizen", "citizen", ["citizen_id [PK]", "email_norm [U]", "mobile_e164 [U]", "password_hash", "display_name", "role", "gender", "state_code [FK]", "preferred_lang", "created_at", "erased_at"])
body += tbl("user_session", "user_session", ["token [PK]", "citizen_id [FK]", "expires_at"])
body += tbl("anon_session", "anon_session", ["anon_session_id [PK]", "expires_at", "extract_calls", "check_calls"])
body += tbl("consent_notice", "consent_notice", ["notice_id [PK]", "lang [PK]", "body_text", "effective_from"])
body += tbl("consent_record", "consent_record", ["consent_id [PK]", "citizen_id [FK,N]", "anon_session_id [FK,N]", "notice_id [FK]", "notice_lang [FK]", "purpose", "granted_at", "withdrawn_at"])
body += tbl("scheme", "scheme", ["scheme_id [PK]", "scheme_code [U]", "name_en", "ministry", "jurisdiction [FK,N]", "category", "benefit_summary", "official_url"])
body += tbl("scheme_version", "scheme_version", ["scheme_version_id [PK]", "scheme_id [FK]", "version_number", "lifecycle_state", "rules_hash", "created_by", "approved_by"])
body += tbl("rule_group", "rule_group", ["rule_group_id [PK]", "scheme_version_id [FK]", "group_kind", "combinator", "display_order", "explain_en"])
body += tbl("rule", "rule", ["rule_id [PK]", "rule_group_id [FK]", "fact_key [FK]", "op_code [FK]", "value_*", "unit_code", "is_required", "explain_en"])
body += tbl("fact_schema", "fact_schema", ["fact_key [PK]", "operand_kind", "unit_dimension", "is_sensitive", "retention_days"])
body += tbl("application", "application", ["application_id [PK]", "citizen_id [FK]", "scheme_id [FK]", "status", "form_data [JSON]", "created_at", "updated_at"])
body += tbl("application_event", "application_event", ["id [PK]", "application_id [FK]", "kind", "message_en", "actor", "created_at"])
body += tbl("notification", "notification", ["notification_id [PK]", "recipient_citizen_id [FK]", "kind", "title", "body", "scheme_code", "application_id [FK]", "read_at"])
body += tbl("decision", "decision", ["decision_id [PK]", "reference [U]", "citizen_id [FK,N]", "anon_session_id [FK,N]", "scheme_version_id [FK]", "verdict", "engine_version", "rule_set_hash", "retention_until"])
body += tbl("decision_facts", "decision_facts", ["decision_id [PK,FK]", "facts_raw [purgeable]", "facts_generalised", "purged_at"])
body += tbl("admin_action_log", "admin_action_log", ["action_id [PK]", "actor", "action", "target_table", "target_pk", "before_state", "after_state"])
body += tbl("state_ut", "state_ut", ["state_code [PK]", "lgd_code [U]", "name_en [U]", "is_active"])
body += tbl("land_unit", "land_unit", ["unit_id [PK]", "unit_code", "state_code [FK,N]", "variant", "sq_m_per_unit", "is_ambiguous", "authority"])
body += tbl("state_alias", "state_alias", ["alias_norm [PK]", "state_code [FK]"])
body += tbl("rule_operator", "rule_operator", ["op_code [PK]", "arity", "operand_kind", "engine_symbol"])

edges = [
    ("user_session", "citizen", "citizen_id [casc]"),
    ("anon_session", None, ""),
    ("consent_record", "citizen", "citizen_id [restr]"),
    ("consent_record", "anon_session", "anon_session_id"),
    ("consent_record", "consent_notice", "notice_id + notice_lang [restr]"),
    ("scheme_version", "scheme", "scheme_id"),
    ("rule_group", "scheme_version", "scheme_version_id [casc]"),
    ("rule", "rule_group", "rule_group_id [casc]"),
    ("rule", "fact_schema", "fact_key"),
    ("rule", "rule_operator", "op_code"),
    ("scheme", "state_ut", "jurisdiction"),
    ("application", "citizen", "citizen_id [casc]"),
    ("application", "scheme", "scheme_id"),
    ("application_event", "application", "application_id [casc]"),
    ("notification", "citizen", "recipient_citizen_id [casc]"),
    ("notification", "application", "application_id [casc]"),
    ("decision", "citizen", "citizen_id [setnull]"),
    ("decision", "anon_session", "anon_session_id"),
    ("decision", "scheme_version", "scheme_version_id"),
    ("decision_facts", "decision", "decision_id [casc] 1..1"),
    ("land_unit", "state_ut", "state_code"),
    ("state_alias", "state_ut", "state_code"),
]
for a, b, lab in edges:
    if b:
        body += f'  {a} -> {b} [label="{lab}", fontsize=8];\n'
write("d07_er", body, rankdir="LR")

# ── Diagram 8. Sequence: screening ───────────────────────────────────────────
body = '  node [shape=box, style=filled, fillcolor="#E8F0FE", fontsize=10];\n'
participants = ["citizen: Citizen", "portal: Next.js browser", "api: FastAPI", "llm: Gemini extraction", "engine: Rules engine", "db: SQLite"]
for i, p in enumerate(participants):
    body += f'  p{i} [label="{p}"];\n'
msgs = [
    (0, 1, "1. states situation (voice or text)"),
    (1, 2, "2. POST /api/v1/chat/extract {utterance, lang}"),
    (2, 5, "3. INSERT consent_record; ensure anon_session"),
    (5, 2, "4. session id, consent ok"),
    (2, 3, "5. extract(text, 8 closed fact keys)"),
    (3, 2, "6. typed facts only, never a verdict"),
    (2, 0, "7. 200 extracted_facts + ambiguity questions"),
    (0, 1, "8. citizen confirms / corrects each fact"),
    (1, 2, "9. POST /api/v1/screening/decide {confirmed_facts}"),
    (2, 4, "10. evaluate(rule_groups, facts)"),
    (4, 4, "11. exclusions, inclusions, verifications"),
    (4, 2, "12. verdict + reference + rule trace"),
    (2, 5, "13. INSERT decision + decision_facts"),
    (2, 0, "14. verdict, reference, rule-by-rule explanation"),
]
for i, (a, b, lab) in enumerate(msgs, 1):
    style = "dashed" if b < a else "solid"
    body += f'  p{a} -> p{b} [label="{i}. {lab}", fontsize=9, style="{style}"];\n'
body += '  { rank=same; p0; p1; p2; p3; p4; p5; }\n'
write("d08_seq_screening", body, rankdir="LR")

# ── Diagram 9. Sequence: application approval + notification ─────────────────
body = '  node [shape=box, style=filled, fillcolor="#E8F0FE", fontsize=10];\n'
participants = ["citizen: Citizen", "portal: Next.js browser", "api: FastAPI", "admin: Administrator", "notif: Notification feed"]
for i, p in enumerate(participants):
    body += f'  n{i} [label="{p}"];\n'
msgs = [
    (0, 1, "1. clicks a scheme, signs in, applies"),
    (1, 2, "2. POST /api/v1/applications {scheme_code}"),
    (2, 4, "3. INSERT application (status=started) + event"),
    (2, 0, "4. application started; form assistant asks missing fields in any language"),
    (0, 1, "5. answers fields in Hindi / Gujarati / English"),
    (1, 2, "6. POST /applications/{id}/answers (AI parses each answer)"),
    (0, 2, "7. marks submitted on the official portal"),
    (3, 2, "8. reviews queue with applicant details"),
    (3, 2, "9. PATCH status = approved / rejected"),
    (2, 4, "10. UPDATE status; INSERT notification (auto)"),
    (4, 0, "11. bell badge + 'Your application has been APPROVED'"),
]
for i, (a, b, lab) in enumerate(msgs, 1):
    style = "dashed" if b < a else "solid"
    body += f'  n{a} -> n{b} [label="{i}. {lab}", fontsize=9, style="{style}"];\n'
body += '  { rank=same; n0; n1; n2; n3; n4; }\n'
write("d09_seq_approval", body, rankdir="LR")

# ── Diagram 10. Activity: application lifecycle ──────────────────────────────
body = ""
body += '  node [fontsize=10];\n'
body += '  start [shape=circle, label="", width=0.2, style=filled, fillcolor="#111827"];\n'
body += box("signin", "Sign in (citizen)")
body += box("apply", "Apply to a scheme", "#E8F0FE")
body += box("assist", "AI assistant collects\\nmissing fields (any language)", "#E8F0FE")
body += diamond("complete", "Form\\ncomplete?")
body += box("portal", "Submit on the\\ndepartment portal", "#E8F0FE")
body += box("review", "Administrator reviews\\napplication + details", "#FFF7E6")
body += diamond("decide", "Approved?")
body += box("approved", "APPROVED + notification", "#DCEFDC")
body += box("rejected", "REJECTED + notification", "#FDE2E2")
body += term("end", "End of lifecycle")
body += '  start -> signin;\n'
body += eN("signin", "apply", 1, "citizen session")
body += eN("apply", "assist", 2, "status = started")
body += eN("assist", "complete", 3, "answers parsed in any language")
body += eN("complete", "assist", 4, "no - ask next field", style="dashed", color=AMBER)
body += eN("complete", "portal", 5, "yes - form ready")
body += eN("portal", "review", 6, "marked submitted")
body += eN("review", "decide", 7, "administrator decision")
body += eN("decide", "approved", 8, "yes")
body += eN("decide", "rejected", 9, "no")
body += eN("approved", "end", 10, "citizen notified")
body += eN("rejected", "end", 11, "citizen notified")
write("d10_activity", body, rankdir="TB")

# ── Diagram 11. Component ────────────────────────────────────────────────────
body = '  node [shape=component, style=filled, fillcolor="#E8F0FE", fontsize=10];\n'
body += '  subgraph cluster_client {\n    label="Browser (Next.js)"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += '    citizen [label="Citizen portal\\n(home, schemes, profile)"];\n'
body += '    adminui [label="Admin console\\n(schemes, applications, notifications, audit)"];\n'
body += '    speech [label="Web Speech API\\n(microphone capture)"];\n'
body += '  }\n'
body += '  subgraph cluster_api {\n    label="FastAPI service"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += '    api [label="REST API /api/v1\\n(auth, screening, applications,\\nnotifications, reports)"];\n'
body += '    extract [label="Extraction adapter\\n(Gemini + regex fallback)"];\n'
body += '    ratelimit [label="Rate limiter\\n(per route class)"];\n'
body += '    pdf [label="PDF report builder\\n(ReportLab)"];\n'
body += '  }\n'
body += '  subgraph cluster_data {\n    label="Data"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += '    db [label="SQLite (demo) / PostgreSQL-ready\\n21 tables", shape=cylinder, style=filled, fillcolor="#DCEFDC"];\n'
body += '  }\n'
body += '  subgraph cluster_ext {\n    label="External"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += '    gemini [label="Gemini API\\n(facts + assistant replies)", shape=component, style="filled,dashed", fillcolor="#F3E8FF"];\n'
body += '  }\n'
body += e("citizen", "api", "REST /api/v1")
body += e("adminui", "api", "REST /api/v1 (Bearer token)")
body += e("citizen", "speech", "uses", style="dashed")
body += e("api", "db", "SQL")
body += e("api", "extract", "uses", style="dashed")
body += e("extract", "gemini", "prompt over HTTPS", style="dashed")
body += e("api", "pdf", "uses", style="dashed")
body += e("api", "ratelimit", "guards every route", style="dashed")
write("d11_component", body, rankdir="LR")

# ── Diagram 12. Deployment ───────────────────────────────────────────────────
body = '  node [shape=box3d, style=filled, fillcolor="#E8F0FE", fontsize=10];\n'
body += '  subgraph cluster_citizen {\n    label="Citizen device (browser)"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += '    device [label="Next.js app\\nlocalhost:3000"];\n'
body += '  }\n'
body += '  subgraph cluster_laptop {\n    label="Demonstration host (single laptop)"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += '    node [shape=box3d];\n'
body += '    next [label="Next.js dev server\\nport 3000"];\n'
body += '    fastapi [label="FastAPI + uvicorn\\nport 8000"];\n'
body += '    sqlite [label="SQLite file\\nyojanamitra.db", shape=cylinder, style=filled, fillcolor="#DCEFDC"];\n'
body += '  }\n'
body += '  subgraph cluster_cloud {\n    label="External services"; fontsize=12; style="rounded"; color="#94A3B8";\n'
body += '    gemini [label="Gemini API over HTTPS\\n(facts + assistant)", shape=box3d, style="filled,dashed", fillcolor="#F3E8FF"];\n'
body += '  }\n'
body += eN("device", "next", 1, "HTTP (UI + REST calls)")
body += eN("next", "fastapi", 2, "HTTP JSON (/api/v1)")
body += eN("fastapi", "sqlite", 3, "SQL (21 tables)")
body += eN("fastapi", "gemini", 4, "HTTPS (facts + assistant, optional)", style="dashed")
write("d12_deployment", body, rankdir="LR")

print("all diagrams rendered to", OUT)
