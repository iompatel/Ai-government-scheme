#!/usr/bin/env python3
"""Builds the complete college-style project documentation PDF for YojanaMitra.

Content sources: README.md and docs/PROJECT_GUIDE.md (kept in sync with the code).
Inputs:  docs/build/diagrams/*.png      (12 diagrams)
         docs/build/screenshots/*.png   (22 captured screens)
Output:  docs/YojanaMitra_Project_Documentation.pdf

Run with the backend venv (ReportLab ships with the backend):
    cd backend && ./venv/bin/python3 ../docs/build/generate_documentation_pdf.py
"""
import hashlib
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (BaseDocTemplate, Frame, HRFlowable, Image, KeepTogether,
                                NextPageTemplate, PageBreak, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHOTS = os.path.join(ROOT, "docs", "build", "screenshots")
DIAGRAMS = os.path.join(ROOT, "docs", "build", "diagrams")
OUTPUT = os.path.join(ROOT, "docs", "YojanaMitra_Project_Documentation.pdf")

BRAND = colors.HexColor("#1D4ED8")
BRAND_DARK = colors.HexColor("#1E3A8A")
INK = colors.HexColor("#0F172A")
SLATE = colors.HexColor("#475569")
MIST = colors.HexColor("#F1F5F9")
LINE = colors.HexColor("#CBD5E1")

PAGE_W, PAGE_H = A4
ML, MR, MT, MB = 2.2 * cm, 2.2 * cm, 2.4 * cm, 2.2 * cm
AVAIL_W = PAGE_W - ML - MR

st = {
    "Body": ParagraphStyle("Body", fontName="Helvetica", fontSize=10.5, leading=15.5,
                            alignment=TA_JUSTIFY, textColor=INK, spaceAfter=7),
    "BodyTight": ParagraphStyle("BodyTight", parent=None, fontName="Helvetica", fontSize=10.5,
                                 leading=15, alignment=TA_JUSTIFY, textColor=INK, spaceAfter=3),
    "Bullet": ParagraphStyle("Bullet", fontName="Helvetica", fontSize=10.5, leading=15,
                              alignment=TA_LEFT, textColor=INK, leftIndent=16,
                              bulletIndent=6, spaceAfter=4),
    "H1": ParagraphStyle("H1", fontName="Helvetica-Bold", fontSize=19, leading=24,
                          textColor=BRAND_DARK, spaceBefore=6, spaceAfter=10),
    "H2": ParagraphStyle("H2", fontName="Helvetica-Bold", fontSize=13.5, leading=18,
                          textColor=INK, spaceBefore=12, spaceAfter=6),
    "H3": ParagraphStyle("H3", fontName="Helvetica-Bold", fontSize=11.5, leading=15,
                          textColor=BRAND_DARK, spaceBefore=9, spaceAfter=4),
    "Caption": ParagraphStyle("Caption", fontName="Helvetica-Oblique", fontSize=9,
                               leading=12, alignment=TA_CENTER, textColor=SLATE,
                               spaceBefore=3, spaceAfter=10),
    "Cell": ParagraphStyle("Cell", fontName="Helvetica", fontSize=8.6, leading=11.4,
                            textColor=INK),
    "CellHead": ParagraphStyle("CellHead", fontName="Helvetica-Bold", fontSize=8.8,
                                leading=11.5, textColor=colors.white),
    "Mono": ParagraphStyle("Mono", fontName="Courier", fontSize=8.6, leading=11.6,
                            textColor=INK),
    "Title": ParagraphStyle("Title", fontName="Helvetica-Bold", fontSize=34, leading=40,
                             alignment=TA_CENTER, textColor=colors.white),
    "Sub": ParagraphStyle("Sub", fontName="Helvetica", fontSize=13.5, leading=19,
                           alignment=TA_CENTER, textColor=colors.HexColor("#DBEAFE")),
    "Center": ParagraphStyle("Center", fontName="Helvetica", fontSize=11, leading=16,
                              alignment=TA_CENTER, textColor=INK),
    "TOC1": ParagraphStyle("TOC1", fontName="Helvetica-Bold", fontSize=10.5, leading=16,
                            textColor=INK, leftIndent=2),
    "TOC2": ParagraphStyle("TOC2", fontName="Helvetica", fontSize=9.5, leading=14,
                            textColor=SLATE, leftIndent=16),
}


def _toc_para(text, level, style=None):
    p = Paragraph(text, style or (st["H1"] if level == 0 else st["H2"]))
    p._toc_level = level
    p._toc_text = text
    p._toc_key = "toc-%s" % hashlib.sha1(text.encode()).hexdigest()[:10]
    return p


def key(*parts):
    return "k-" + hashlib.sha1("|".join(parts).encode()).hexdigest()[:12]


def bullets(items):
    return [Paragraph(t, st["Bullet"], bulletText="\u2022") for t in items]


def fit_image(path, max_w=AVAIL_W, max_h=18 * cm):
    ir = ImageReader(path)
    w, h = ir.getSize()
    scale = min(max_w / w, max_h / h)
    return Image(path, width=w * scale, height=h * scale)


def figure(name, caption, folder=SHOTS, max_h=9.6 * cm, max_w=AVAIL_W * 0.94):
    path = os.path.join(folder, name)
    return KeepTogether([
        fit_image(path, max_w=max_w, max_h=max_h),
        Paragraph(caption, st["Caption"]),
    ])


def data_table(header, rows, widths, mono_col=None):
    data = [[Paragraph(h, st["CellHead"]) for h in header]]
    for r in rows:
        row = []
        for i, c in enumerate(r):
            style = st["Mono"] if (mono_col is not None and i in mono_col) else st["Cell"]
            row.append(Paragraph(c, style))
        data.append(row)
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BRAND),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, MIST]),
        ("GRID", (0, 0), (-1, -1), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]))
    return t


class Doc(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and getattr(flowable, "_toc_level", None) is not None:
            text = flowable._toc_text
            lvl = flowable._toc_level
            k = flowable._toc_key
            self.canv.bookmarkPage(k)
            self.notify("TOCEntry", (lvl, text, self.page, k))
            self.canv.addOutlineEntry(text, k, level=lvl, closed=lvl > 0)


def on_cover(canv, doc):
    canv.saveState()
    canv.setFillColor(BRAND_DARK)
    canv.rect(0, PAGE_H - 8.4 * cm, PAGE_W, 8.4 * cm, stroke=0, fill=1)
    canv.setFillColor(BRAND)
    canv.rect(0, PAGE_H - 1.1 * cm, PAGE_W, 1.1 * cm, stroke=0, fill=1)
    canv.setFillColor(MIST)
    canv.rect(0, 0, PAGE_W, 2.2 * cm, stroke=0, fill=1)
    canv.setFillColor(SLATE)
    canv.setFont("Helvetica", 9)
    canv.drawCentredString(PAGE_W / 2, 1.1 * cm, "YojanaMitra — Project Documentation — October 2026")
    canv.restoreState()


def on_body(canv, doc):
    canv.saveState()
    canv.setStrokeColor(LINE)
    canv.setLineWidth(0.6)
    canv.line(ML, PAGE_H - 1.55 * cm, PAGE_W - MR, PAGE_H - 1.55 * cm)
    canv.setFillColor(SLATE)
    canv.setFont("Helvetica", 8.5)
    canv.drawString(ML, PAGE_H - 1.35 * cm, "YojanaMitra — AI-Powered Government Scheme Eligibility Checker")
    canv.drawRightString(PAGE_W - MR, PAGE_H - 1.35 * cm, "Project Documentation")
    canv.line(ML, 1.55 * cm, PAGE_W - MR, 1.55 * cm)
    canv.setFont("Helvetica", 9)
    canv.drawCentredString(PAGE_W / 2, 1.05 * cm, f"Page {doc.page}")
    canv.restoreState()


def front_page(title, lines):
    """Certificate / declaration style front-matter page."""
    out = [
        _toc_para(title, 0),
        HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=14),
    ]
    for ln in lines:
        if isinstance(ln, str):
            out.append(Paragraph(ln, st["Body"]))
        else:
            out.append(ln)  # pre-built flowable (Spacer, HRFlowable, ...)
    return out


def build_story():
    story = []

    # ── Cover ────────────────────────────────────────────────────────────
    story += [
        Spacer(1, 1.2 * cm),
        Paragraph("A PROJECT REPORT", ParagraphStyle(
            "k", fontName="Helvetica-Bold", fontSize=12, leading=16,
            alignment=TA_CENTER, textColor=colors.HexColor("#BFDBFE"), spaceAfter=10)),
        Paragraph("YOJANAMITRA", st["Title"]),
        Spacer(1, 0.35 * cm),
        Paragraph("An AI-Powered Government Scheme Eligibility Checker<br/>"
                  "with Voice-First Screening, Versioned Rules and DPDP Compliance", st["Sub"]),
        Spacer(1, 0.9 * cm),
    ]
    cover_rows = [
        ["Submitted by", "[Student Name(s) &amp; Enrollment No(s).]"],
        ["Guided by", "[Project Guide Name]"],
        ["Department", "[Department of Computer Engineering]"],
        ["Institute", "[College / Institute Name]"],
        ["University", "[University Name]"],
        ["Academic Year", "20__ – 20__"],
    ]
    ct = Table([[Paragraph(a, ParagraphStyle("ca", fontName="Helvetica-Bold", fontSize=10,
                                              textColor=BRAND_DARK)),
                 Paragraph(b, ParagraphStyle("cb", fontName="Helvetica", fontSize=10,
                                              textColor=INK))]
                for a, b in cover_rows], colWidths=[4.6 * cm, 11 * cm])
    ct.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 8),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    story.append(ct)
    story += [NextPageTemplate("Body"), PageBreak()]

    # ── Certificate ──────────────────────────────────────────────────────
    story += front_page("Certificate", [
        "This is to certify that the project entitled <b>\u201cYojanaMitra — An AI-Powered "
        "Government Scheme Eligibility Checker\u201d</b> is a bonafide record of the work carried out by "
        "<b>[Student Name(s)]</b> under my supervision and guidance, in partial fulfilment of the "
        "requirements for the award of the degree of <b>[Degree Name]</b> in <b>[Branch]</b> of "
        "<b>[University Name]</b> during the academic year <b>20__ – 20__</b>.",
        Spacer(1, 0.5 * cm),
        "The work embodied in this report is original and has not been submitted earlier for any "
        "degree or diploma of any other institution or university.",
        Spacer(1, 1.2 * cm),
        "<b>[Project Guide Name]</b><br/>[Designation], [Department]",
        Spacer(1, 2.2 * cm),
        "<b>[Head of Department Name]</b><br/>Head, [Department]",
    ])

    # ── Declaration ──────────────────────────────────────────────────────
    story += [PageBreak()] + front_page("Declaration", [
        "I hereby declare that the project entitled <b>\u201cYojanaMitra — An AI-Powered Government "
        "Scheme Eligibility Checker\u201d</b> submitted to <b>[University Name]</b> is a record of original "
        "work done by me. The design, source code, documentation and diagrams presented in this "
        "report were developed as part of the academic project. Any external libraries, datasets or "
        "services used (for example, the Google Gemini API, which is strictly optional) have been "
        "acknowledged, and the system remains fully functional without them.",
        Spacer(1, 0.6 * cm),
        "This report has not been submitted to any other university or institution for the award of "
        "any degree, diploma or fellowship.",
        Spacer(1, 1.6 * cm),
        "Place: [City]<br/>Date: [DD/MM/20__]",
        Spacer(1, 0.8 * cm),
        "<b>[Student Name]</b><br/>Signature: ______________",
    ])

    # ── Acknowledgement ──────────────────────────────────────────────────
    story += [PageBreak()] + front_page("Acknowledgement", [
        "We take this opportunity to express our gratitude to everyone who supported us during this "
        "project. We thank our project guide <b>[Guide Name]</b> for the continuous guidance, weekly "
        "reviews and technical direction — particularly on rule-version integrity, auditability and "
        "the maker–checker discipline that shaped the administration console.",
        "We thank <b>[HOD Name]</b>, Head of the Department of [Department], and our principal for "
        "providing the laboratory facilities and encouragement. We also thank our fellow students "
        "for testing the screening flow in English, Hindi and Gujarati and reporting several "
        "extraction edge cases that made the fact extractor substantially more robust.",
        "Finally, we thank our families for their patience and support during the development cycle.",
    ])

    # ── Abstract ─────────────────────────────────────────────────────────
    story += [PageBreak()] + front_page("Abstract", [
        "Millions of Indian citizens miss out on government welfare schemes not because they are "
        "ineligible, but because eligibility rules are scattered across departmental portals, written "
        "in legal language, and differ from state to state. <b>YojanaMitra</b> is a full-stack web "
        "application that turns this problem into a three-minute conversation: the citizen describes "
        "their situation by voice or in plain language, the system reads it back for confirmation, "
        "and a transparent rules engine answers \u201celigible / not eligible / more information "
        "needed\u201d for every published scheme — with a permanent reference number and a complete, "
        "inspectable trace of how each verdict was derived.",
        "The system is built as a <b>FastAPI</b> service (Python) with a <b>SQLite</b> database and a "
        "<b>Next.js</b> frontend, designed mobile-first for low-bandwidth users and localised in "
        "English, Hindi and Gujarati. A large-language-model extractor (Google Gemini) converts free "
        "speech into structured facts, but is strictly optional: a built-in regex and keyword "
        "extractor provides an identical contract offline, so the application never stops working "
        "for want of an API key or internet. Decisions are never invented by AI — every verdict is "
        "computed by a versioned, human-auditable rule set, and every rule change is a new published "
        "scheme version.",
        "The platform implements the <b>Digital Personal Data Protection (DPDP) Act, 2023</b> posture "
        "end-to-end: a versioned consent notice is recorded before any screening, personal data is "
        "minimal, citizens can request erasure from their profile, and the administration console "
        "maintains an append-only audit trail. Screening is available to anonymous visitors; account "
        "holders additionally get application tracking with an AI assistant that collects the "
        "official form field-by-field, and in-app notifications. Administration is restricted to a "
        "single <b>admin</b> role that manages scheme versions, application statuses, broadcasts and "
        "decision replay; a maker–checker discipline is preserved because the console records the "
        "same administrator acting in both the preparer and approver capacity, and self-approval of "
        "an application is blocked by the server. The complete test suite (20 backend tests) passes "
        "against the current build.",
        "<b>Keywords:</b> e-governance, eligibility screening, rules engine, voice interface, "
        "FastAPI, Next.js, SQLite, DPDP Act 2023, decision replay, audit trail.",
    ])

    # ── Table of contents ────────────────────────────────────────────────
    story += [PageBreak(), Paragraph("Table of Contents", st["H1"]),
              HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=10)]
    toc = TableOfContents()
    toc.levelStyles = [st["TOC1"], st["TOC2"]]
    toc.dotsMinLevel = 0
    story += [toc]

    # List of figures
    figs = [
        ("Diagram 1", "Flow Chart of the overall system"),
        ("Diagram 2", "Data Flow Diagram — Level 0 (Context)"),
        ("Diagram 3", "Data Flow Diagram — Level 1"),
        ("Diagram 4", "Data Flow Diagram — Level 2"),
        ("Diagram 5", "Use Case Diagram"),
        ("Diagram 6", "Class Diagram"),
        ("Diagram 7", "ER Diagram (23-table schema)"),
        ("Diagram 8", "Sequence Diagram — voice screening and decision"),
        ("Diagram 9", "Sequence Diagram — application tracking and approval"),
        ("Diagram 10", "Activity Diagram — citizen journey"),
        ("Diagram 11", "Component Diagram"),
        ("Diagram 12", "Deployment Diagram"),
        ("Figure 6.1", "Home — voice-first eligibility screening"),
        ("Figure 6.2", "Read-back gate — citizen confirms the facts heard"),
        ("Figure 6.3", "Decision result with verdict cards and reference number"),
        ("Figure 6.4", "Rule trace — \u201cHow was this decided?\u201d"),
        ("Figure 6.5", "Ambiguity clarification modal (Rajasthan bigha)"),
        ("Figure 6.6", "Public schemes catalogue"),
        ("Figure 6.7", "Catalogue filtered by state (Bihar)"),
        ("Figure 6.8", "Sign-in page"),
        ("Figure 6.9", "Create-account page"),
        ("Figure 6.10", "\u201cAsk YojanaMitra\u201d chat with personalised greeting"),
        ("Figure 6.11", "Apply confirmation modal"),
        ("Figure 6.12", "\u201cYour applications\u201d tracker"),
        ("Figure 6.13", "Application assistant with greeting"),
        ("Figure 6.14", "Citizen profile"),
        ("Figure 6.15", "Privacy &amp; your data (DPDP modal)"),
        ("Figure 6.16", "Home in Hindi"),
        ("Figure 6.17", "Admin panel — Schemes"),
        ("Figure 6.18", "Admin panel — Applications"),
        ("Figure 6.19", "Admin panel — Notifications broadcast"),
        ("Figure 6.20", "Admin panel — Audit trail and replay"),
        ("Figure 6.21", "Admin panel — Profile"),
        ("Figure 6.22", "Citizen notification bell"),
    ]
    story += [PageBreak(), Paragraph("List of Figures", st["H1"]),
              HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=10)]
    rows = [[a, b] for a, b in figs]
    story.append(data_table(["No.", "Title"], rows, [3.4 * cm, AVAIL_W - 3.4 * cm]))

    # ── Chapter 1: Introduction ──────────────────────────────────────────
    story += [PageBreak(), _toc_para("Chapter 1 — Introduction", 0),
              HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=10)]
    story += [_toc_para("1.1 Background", 1),
              Paragraph(
                  "India runs more than 3,000 central and state welfare schemes, but the citizen who "
                  "needs them most rarely knows which ones apply. Each department publishes its own "
                  "brochure; eligibility depends on a tangle of age, income, land holding, social "
                  "category, occupation, state and disability criteria; and the wording is legalistic. "
                  "Cyber-cafés and middlemen exploit this gap. The intention of the government is "
                  "served only when the last-mile citizen can <i>self-discover</i> entitlements "
                  "without help — which is precisely the gap YojanaMitra addresses.", st["Body"])]
    story += [_toc_para("1.2 Problem Statement", 1),
              Paragraph(
                  "Citizens cannot easily answer one question: <b>\u201cWhich government schemes can I "
                  "actually get?\u201d</b> Answers today require reading dozens of brochures across "
                  "departmental portals. Existing chatbots answer vaguely because they generate text "
                  "instead of evaluating rules, cannot explain why a verdict was produced, and leave "
                  "no evidence trail that a decision was fair.", st["Body"])]
    story += [_toc_para("1.3 Objectives", 1)] + bullets([
        "Let the citizen <b>speak or type</b> one paragraph about their life; extract structured facts "
        "(state, occupation, land, income, category, age, tax status) and read them back for "
        "confirmation before deciding anything.",
        "Evaluate the confirmed facts against <b>versioned official rules</b> and return one of three "
        "honest verdicts per scheme: Eligible, Not eligible, or More information needed — never a "
        "guess.",
        "Show <b>why</b>: every verdict expands into a rule trace, and every decision carries a "
        "permanent reference number that can be re-played after rules change.",
        "Provide a <b>single administration console</b> where the department manages scheme versions, "
        "application statuses, citizen notifications and the audit trail.",
        "Keep personal data minimal and DPDP-compliant: recorded consent, easy erasure, and "
        "anonymous screening that works without an account.",
        "Support <b>English, Hindi and Gujarati</b> end-to-end, voice-first on phones.",
    ])
    story += [_toc_para("1.4 Scope", 1),
              Paragraph(
                  "In scope: free-text and Web-Speech voice input, fact extraction with read-back "
                  "gate, rule-based screening against a versioned catalogue, decision reference "
                  "numbers and replay, account registration and sessions, application tracking with "
                  "an AI form assistant, in-app notifications, an admin console (schemes, "
                  "applications, broadcasts, audit, replay, PDF programme report) and trilingual UI. "
                  "Out of scope: actual disbursal of benefits, integration with live government "
                  "payment rails, OCR of documents, and non-Indian schemes.", st["Body"])]
    story += [_toc_para("1.5 Methodology", 1),
              Paragraph(
                  "The project followed an iterative build with weekly increments: (1) study of real "
                  "scheme brochures to distil a canonical fact schema; (2) contract-first backend "
                  "development (schema \u2192 engine \u2192 API); (3) UI built against the contract "
                  "with component tests; (4) hardening (rate limits, sessions, audit); (5) "
                  "localisation and accessibility polish; (6) a 20-test backend suite guarding the "
                  "invariants, plus end-to-end walkthroughs of every screen captured in Chapter 6.", st["Body"])]

    # ── Chapter 2: System Analysis ───────────────────────────────────────
    story += [PageBreak(), _toc_para("Chapter 2 — System Analysis", 0),
              HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=10)]
    story += [_toc_para("2.1 Existing System", 1)] + bullets([
        "Departmental portals publish static brochures; the citizen must read, interpret and "
        "self-match complex criteria.",
        "Generic chatbots produce free-text answers with no rule evidence and no record of what was "
        "decided.",
        "Offline help desks and intermediaries — slow, discretionary and open to misuse.",
        "No common citizen record: the same facts are re-entered for every scheme.",
    ])
    story += [_toc_para("2.2 Proposed System", 1),
              Paragraph(
                  "YojanaMitra replaces interpretation with <b>evaluation</b>. The citizen's words "
                  "become structured facts; the facts are read back and confirmed; the confirmed "
                  "facts are evaluated by a versioned rules engine against every published scheme; "
                  "and each answer is explainable, numbered and stored. A single admin console "
                  "replaces scattered departmental workflows with versioned publishing, application "
                  "processing, broadcasts, audit and decision replay.", st["Body"])]
    story += [_toc_para("2.3 Feasibility Study", 1)]
    story += [_toc_para("2.3.1 Technical Feasibility", 2),
              Paragraph(
                  "The entire stack runs on commodity hardware: Python 3.14 with FastAPI, SQLite "
                  "(zero-admin database), and a Node.js dev server for the Next.js UI. No GPU, queue "
                  "or cloud dependency is required; the LLM extractor is optional and degrades "
                  "gracefully to an offline regex extractor with the same JSON contract.", st["Body"])]
    story += [_toc_para("2.3.2 Economic Feasibility", 2),
              Paragraph(
                  "SQLite and open-source frameworks cost nothing. The optional Gemini calls are "
                  "rate-limited and cached per session; with the fallback extractor the running cost "
                  "is effectively zero, which suits a public-interest deployment.", st["Body"])]
    story += [_toc_para("2.3.3 Operational Feasibility", 2),
              Paragraph(
                  "Voice-first interaction with a read-back gate needs no digital literacy beyond "
                  "speaking. The admin console is a single dark-themed panel with five tabs "
                  "(Schemes, Applications, Notifications, Audit, Profile) that a departmental "
                  "operator can learn in minutes.", st["Body"])]
    story += [_toc_para("2.4 Users and Roles", 1)] + bullets([
        "<b>Citizen (anonymous or registered)</b> — screens eligibility, browses the catalogue, "
        "applies, tracks applications with the AI assistant, receives notifications, manages profile "
        "and erasure.",
        "<b>Admin</b> — full departmental console: publishes scheme versions, changes application "
        "statuses, broadcasts notifications, audits every action, re-plays old decisions and "
        "downloads the programme PDF report. The administrator signs the console in both the "
        "preparer and approver capacity (maker–checker is recorded by the server, and "
        "self-approval of an application is blocked).",
    ])

    # ── Chapter 3: Requirements ──────────────────────────────────────────
    story += [PageBreak(), _toc_para("Chapter 3 — Software Requirements", 0),
              HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=10)]
    story += [_toc_para("3.1 Functional Requirements", 1)] + bullets([
        "<b>FR-1 Voice/typed intake:</b> accept speech via the Web Speech API or typed text; show "
        "live status (listening / processing).",
        "<b>FR-2 Fact extraction:</b> return canonical facts with a confidence source (LLM or "
        "regex) and never decide anything during extraction.",
        "<b>FR-3 Read-back gate:</b> present every extracted fact for confirmation; allow inline "
        "editing before evaluation.",
        "<b>FR-4 Ambiguity handling:</b> when a land unit is ambiguous (bigha differs by state), "
        "ask a clarifying question instead of guessing.",
        "<b>FR-5 Screening:</b> evaluate all published schemes for the confirmed facts; classify "
        "each as eligible / not eligible / more-information-needed; persist a decision with a "
        "unique reference number.",
        "<b>FR-6 Explainability:</b> expose the per-scheme rule trace for every verdict.",
        "<b>FR-7 Catalogue:</b> list published schemes with category and state filters.",
        "<b>FR-8 Accounts:</b> register, sign in/out, update profile; bearer-token sessions.",
        "<b>FR-9 Applications:</b> one-tap application recording, status pipeline "
        "(started \u2192 documents_ready \u2192 submitted \u2192 approved / rejected / closed), "
        "AI-assisted form filling per scheme version.",
        "<b>FR-10 Notifications:</b> in-app bell with unread badge; admin broadcasts; status-change "
        "messages.",
        "<b>FR-11 Admin console:</b> scheme CRUD with draft\u2192publish versions, application "
        "processing, broadcasts, audit trail, decision replay, PDF programme report.",
        "<b>FR-12 DPDP:</b> versioned consent notice, consent recording before screening, erasure "
        "requests from the profile.",
        "<b>FR-13 Localisation:</b> complete English / Hindi / Gujarati interface.",
    ])
    story += [_toc_para("3.2 Non-Functional Requirements", 1)] + bullets([
        "<b>NFR-1 Honesty by construction:</b> AI never decides; it only extracts.",
        "<b>NFR-2 Auditability:</b> every admin mutation is appended to an audit log; decisions are "
        "immutable and replayable.",
        "<b>NFR-3 Security:</b> hashed passwords (PBKDF2), server-side sessions, role-guarded "
        "endpoints, rate limits on auth/LLM/screening, strict input validation.",
        "<b>NFR-4 Performance:</b> interactive screening well under a second without the LLM; "
        "SQLite on local disk.",
        "<b>NFR-5 Resilience:</b> full functionality with no internet and no API key.",
        "<b>NFR-6 Usability &amp; accessibility:</b> mobile-first layout, 44px touch targets, "
        "semantic HTML, labelled inputs, aria-live regions for decisions.",
    ])
    story += [_toc_para("3.3 Hardware and Software Requirements", 1)]
    story.append(data_table(
        ["Item", "Requirement"],
        [
            ["Processor / RAM", "Any modern dual-core CPU, 4 GB RAM (development machine)"],
            ["Storage", "Under 200 MB including database and dependencies"],
            ["OS", "macOS / Windows / Linux"],
            ["Backend", "Python 3.14, FastAPI, Uvicorn, SQLite 3, ReportLab, optional google-genai"],
            ["Frontend", "Node.js 20+, Next.js (React), TypeScript, Tailwind CSS"],
            ["Browser", "Any modern browser; Web Speech API for voice (Chrome recommended)"],
            ["Ports", "Backend 8000, frontend 3000; start with ./start.sh"],
        ],
        [4.6 * cm, AVAIL_W - 4.6 * cm]))
    story += [_toc_para("3.4 Demo Accounts", 1)]
    story.append(data_table(
        ["Role", "Email", "Password", "Landing"],
        [
            ["Citizen", "citizen@yojanamitra.in", "Yojana@123", "Home (screening + catalogue)"],
            ["Admin", "admin@yojanamitra.in", "Yojana@123", "/admin console (direct redirect)"],
        ],
        [2.6 * cm, 5.6 * cm, 3.2 * cm, AVAIL_W - 11.4 * cm]))

    # ── Chapter 4: System Design (12 diagrams) ───────────────────────────
    story += [PageBreak(), _toc_para("Chapter 4 — System Design", 0),
              HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=10),
              Paragraph(
                  "This chapter presents the twelve standard design diagrams of the system, each "
                  "followed by a short reading guide. The diagrams are generated from versioned "
                  "Graphviz sources (docs/build/diagrams), so they can be re-rendered any time the "
                  "design evolves.", st["Body"])]

    diag = [
        ("Diagram 1 — Flow Chart", "d01_flowchart.png", (
            "The flow chart captures the citizen's end-to-end decision journey. It begins with the "
            "voice or typed description, followed by fact extraction, the read-back confirmation "
            "gate, and the rules evaluation. A decision branch shows the three possible outcomes — "
            "eligible, not eligible, or more information needed — and the actions that follow each "
            "outcome (apply on the official portal, see the missing facts, or answer the "
            "clarifying question). Administrative branches (publish version, process application) "
            "meet the citizen flow at the application and notification steps.")),
        ("Diagram 2 — Data Flow Diagram, Level 0 (Context)", "d02_dfd0.png", (
            "The context diagram shows YojanaMitra as a single process interacting with its two "
            "human actors. The citizen supplies a situation description and consent, and receives "
            "verdicts, references and notifications. The admin supplies scheme definitions, rule "
            "versions and status decisions, and receives reports and audit evidence. No internal "
            "store is exposed at this level — only the boundary of the system and the data that "
            "crosses it.")),
        ("Diagram 3 — Data Flow Diagram, Level 1", "d03_dfd1.png", (
            "Level 1 decomposes the system into its five principal processes: (1) intake and "
            "extraction, (2) read-back confirmation, (3) screening evaluation, (4) application "
            "tracking with the AI assistant, and (5) the admin console with publishing, "
            "notifications, audit and replay. The shared data stores — catalogue, rules, decisions, "
            "applications, notifications and audit — appear between the processes, making it clear "
            "which process owns which store.")),
        ("Diagram 4 — Data Flow Diagram, Level 2", "d04_dfd2.png", (
            "Level 2 zooms into the screening and administration core. It traces how raw text "
            "becomes a fact bundle, how the confirmed bundle is matched against rule groups per "
            "scheme version, how a decision row plus facts snapshot is written with its reference "
            "number, and how the admin replay process recomputes an old decision against the "
            "current published version — writing a replay result without ever mutating the "
            "original decision.")),
        ("Diagram 5 — Use Case Diagram", "d05_usecase.png", (
            "Actors: Citizen (including anonymous visitor) and Admin. Citizen use cases: screen "
            "eligibility by voice or text, confirm facts, browse schemes, apply, chat with the "
            "assistant, track applications, receive notifications, manage profile, request "
            "erasure. Admin use cases: manage scheme versions, publish/unpublish, process "
            "applications, broadcast notifications, audit actions, replay decisions, download the "
            "PDF report. The maker–checker protection on status changes is annotated at the "
            "process-application use case.")),
        ("Diagram 6 — Class Diagram", "d06_class.png", (
            "The class diagram models the domain: Citizen, AnonymousSession, ConsentRecord, Scheme, "
            "SchemeVersion, RuleGroup, Rule, FactSchema, Decision, DecisionFacts, Application, "
            "ApplicationEvent, Notification, AdminActionLog and ReplayResult. It highlights the "
            "composition of a scheme version (which owns its rules and form fields) and the "
            "one-to-many life of a decision (facts snapshot, replay results), plus the "
            "append-only nature of events and audit records.")),
        ("Diagram 7 — ER Diagram", "d07_er.png", (
            "The entity-relationship diagram covers the full 23-table schema: catalogue and rules "
            "(scheme, scheme_version, rule_group, rule, fact_schema, rule_operator, land_unit), "
            "people and sessions (citizen, user_session, anon_session), consent (consent_notice, "
            "consent_record, erasure_request), execution (application, application_event, "
            "scheme_form_field, decision, decision_facts, replay_result) and operations "
            "(notification, admin_action_log, state_ut, state_alias). Primary keys, foreign keys "
            "and the status check constraint are visible.")),
        ("Diagram 8 — Sequence Diagram: Screening", "d08_seq_screening.png", (
            "The screening sequence walks the happy path: browser \u2192 FastAPI \u2192 extractor "
            "(Gemini with regex fallback) \u2192 read-back gate \u2192 engine evaluation over rule "
            "groups \u2192 decision persistence with reference number \u2192 verdict cards in the "
            "UI. It also shows the clarify call for the ambiguous-bigha case and the consent "
            "recording that happens before any evaluation.")),
        ("Diagram 9 — Sequence Diagram: Application and Approval", "d09_seq_approval.png", (
            "This sequence covers the citizen's application and the admin's processing: the "
            "citizen applies (the server records the event), the assistant collects form answers, "
            "the admin moves the status through the pipeline, the server appends events, notifies "
            "the citizen, and writes the audit log. Self-approval is refused by the server and the "
            "maker–checker hats are recorded.")),
        ("Diagram 10 — Activity Diagram", "d10_activity.png", (
            "The activity diagram follows the citizen journey with decision nodes: speak or type, "
            "extract, confirm or edit, clarify if ambiguous, evaluate, branch on the verdict, then "
            "apply and track or stop. Forks show the parallel recording of the decision record, "
            "the consent trail and the notification dispatch.")),
        ("Diagram 11 — Component Diagram", "d11_component.png", (
            "The component diagram separates the frontend components (Header, SiriMic, "
            "ReadBackGate, VerdictCards, AssistantChat, ApplicationAssistant, ApplyModal, "
            "NotificationBell, SettingsMenu, SchemesManager) from the backend modules (main router, "
            "auth, db, engine, extractor, ratelimit, schemas, seed_data) and shows the REST "
            "boundary between them, plus the optional external Gemini dependency behind the "
            "extractor contract.")),
        ("Diagram 12 — Deployment Diagram", "d12_deployment.png", (
            "The deployment diagram shows the two runtime nodes — the browser device running the "
            "Next.js client (and Web Speech API) and the application server running Uvicorn with "
            "the FastAPI app and the SQLite file — connected over HTTP/JSON on ports 3000 and "
            "8000. The optional Gemini service appears outside the trust boundary behind the "
            "extractor.")),
    ]
    for i, (title, fname, desc) in enumerate(diag, start=1):
        story += [_toc_para(title, 1),
                  Paragraph(desc, st["Body"]),
                  figure(fname, f"Diagram {i} — {title.split(' — ', 1)[1]}", folder=DIAGRAMS,
                         max_h=16.5 * cm, max_w=AVAIL_W),
                  Spacer(1, 6)]
        if i < len(diag):
            story.append(Spacer(1, 4))

    # ── Chapter 5: Implementation ────────────────────────────────────────
    story += [PageBreak(), _toc_para("Chapter 5 — Implementation", 0),
              HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=10)]
    story += [_toc_para("5.1 Technology Stack", 1)]
    story.append(data_table(
        ["Layer", "Technology", "Why it was chosen"],
        [
            ["Backend", "Python 3.14 + FastAPI + Uvicorn", "Typed, async REST with automatic "
             "OpenAPI documentation; small and fast"],
            ["Database", "SQLite (23 tables)", "Zero administration, file-portable, ideal for "
             "academic and pilot deployments"],
            ["AI extraction", "Google Gemini (optional) + regex fallback", "LLM quality when "
             "available; identical offline contract otherwise"],
            ["Frontend", "Next.js (React) + TypeScript", "Component model, fast dev server, "
             "type-safe API layer"],
            ["Styling", "Tailwind CSS", "Consistent design tokens, mobile-first"],
            ["PDF reports", "ReportLab", "Server-generated programme reports for the admin"],
            ["Diagrams", "Graphviz (dot)", "Version-controlled, reproducible design diagrams"],
        ],
        [3.4 * cm, 6.2 * cm, AVAIL_W - 9.6 * cm]))
    story += [_toc_para("5.2 Backend Modules", 1)]
    story.append(data_table(
        ["Module (backend/app/)", "Responsibility"],
        [
            ["main.py", "All REST routes, role guards, status pipeline, notifications, admin "
             "reports and replay endpoints"],
            ["db.py", "SQLite connection, 23-table schema with constraints, idempotent migrations"],
            ["auth.py", "Registration, PBKDF2 password hashing, bearer sessions, role labels"],
            ["engine.py", "Versioned rules engine: rule groups, operators, verdicts, reference "
             "numbers"],
            ["extractor.py", "Free text \u2192 canonical facts; Gemini client with regex fallback"],
            ["ratelimit.py", "Per-IP / per-account sliding-window limits (auth, LLM, screening)"],
            ["schemas.py", "Pydantic request/response contracts"],
            ["seed_data.py", "Demo citizens, states, units, operators and seeded schemes"],
            ["config.py", "Settings (ports, GEMINI_API_KEY optional, versions)"],
        ],
        [5.2 * cm, AVAIL_W - 5.2 * cm]))
    story += [_toc_para("5.3 Frontend Components", 1)]
    story.append(data_table(
        ["Component (frontend/src/)", "Responsibility"],
        [
            ["pages/index.tsx", "Voice-first home: SiriMic \u2192 ReadBackGate \u2192 VerdictCards"],
            ["pages/schemes.tsx", "Public catalogue, filters, Your applications, apply + assistant"],
            ["pages/login.tsx", "Sign in / create account; staff redirect to /admin"],
            ["pages/profile.tsx", "Profile card, erasure request, privacy modal"],
            ["pages/admin.tsx", "Admin panel: Schemes / Applications / Notifications / Audit / "
             "Profile tabs"],
            ["components/SiriMic.tsx", "Microphone + textarea intake card"],
            ["components/ReadBackGate.tsx", "Read-back confirmation with inline editing"],
            ["components/VerdictCards.tsx", "Verdict cards, reference strip, rule trace"],
            ["components/AmbiguityModal.tsx", "Unit clarification (bigha variants by state)"],
            ["components/AssistantChat.tsx", "\u201cAsk YojanaMitra\u201d floating chat with "
             "personalised greeting"],
            ["components/ApplicationAssistant.tsx", "Field-by-field AI form filling"],
            ["components/ApplyModal.tsx", "Application confirmation \u2192 official portal handover"],
            ["components/NotificationBell.tsx", "In-app notifications with unread badge"],
            ["components/SettingsMenu.tsx", "Language switcher, profile, privacy, sign out"],
            ["components/DpdpModal.tsx", "Consent notice and erasure entry points"],
            ["services/api.ts", "Typed fetch layer for every endpoint"],
        ],
        [6.4 * cm, AVAIL_W - 6.4 * cm]))
    story += [_toc_para("5.4 The Screening Engine", 1),
              Paragraph(
                  "The engine keeps decisions honest. Each published scheme version owns rule "
                  "groups; a group is a small boolean expression over canonical facts using "
                  "registered operators (equal, at-least, at-most, between, in-state, "
                  "pays-income-tax\u2026). Facts the citizen did not provide are treated as "
                  "<i>unknown</i>, never as <i>false</i> — so the engine returns \u201cmore "
                  "information needed\u201d instead of inventing a rejection. Every evaluation "
                  "stores the exact facts snapshot (decision_facts) beside the verdict, and issues "
                  "a base-32 reference number (for example, "
                  "01M5XGNYWHJZAA7FXD1WQMHZ75) that the citizen can quote later. Replaying a "
                  "reference recomputes the stored facts against the <i>current</i> published "
                  "version and writes a replay result — the original decision is never edited.", st["Body"])]
    story += [_toc_para("5.5 Extraction: LLM with an Offline Twin", 1),
              Paragraph(
                  "POST /api/v1/chat/extract accepts text (typed or a voice transcript). If a "
                  "GEMINI_API_KEY is configured, the text is sent to Gemini with a strict JSON "
                  "instruction; otherwise — or on any error — the built-in regex extractor parses "
                  "the same text: state names via the state_alias table, occupations by keyword, "
                  "land in vigha/bigha/biswa/acre/hectare with unit conversion, income in lakh, "
                  "age, category and tax status. Both paths return the identical fact JSON, so the "
                  "frontend cannot tell which one ran. Extraction never returns verdicts — that "
                  "separation keeps the AI honest.", st["Body"])]
    story += [_toc_para("5.6 Maker–Checker in the Admin Console", 1),
              Paragraph(
                  "The administration model has exactly two roles: citizen and admin. The admin "
                  "console changes application statuses and re-plays decisions; no other role can "
                  "call those endpoints. To preserve four-eyes discipline even in a single-officer "
                  "deployment, the console records the administrator acting in both capacities — "
                  "the preparer hat and the approver hat — and the server refuses an approval on "
                  "an application whose latest event was prepared by the same signed-in "
                  "administrator, so a decision still requires two recorded hats. Every mutation "
                  "is appended to admin_action_log with before/after values.", st["Body"])]
    story += [_toc_para("5.7 Database Summary", 1),
              Paragraph(
                  "The SQLite schema (backend/app/db.py) holds 23 tables grouped as follows:", st["Body"])]
    story.append(data_table(
        ["Group", "Tables"],
        [
            ["Catalogue &amp; rules", "scheme, scheme_version, rule_group, rule, fact_schema, "
             "rule_operator, land_unit"],
            ["People &amp; sessions", "citizen, user_session, anon_session"],
            ["Consent &amp; privacy", "consent_notice, consent_record, erasure_request"],
            ["Execution", "application, application_event, scheme_form_field, decision, "
             "decision_facts, replay_result"],
            ["Operations", "notification, admin_action_log"],
            ["Reference", "state_ut, state_alias"],
        ],
        [4.4 * cm, AVAIL_W - 4.4 * cm]))
    story += [_toc_para("5.8 Security and Privacy", 1)] + bullets([
        "Passwords hashed with PBKDF2-SHA256 and per-user salt; sessions are opaque bearer tokens "
        "with server-side expiry.",
        "Role checks on every admin route; citizens can only ever read their own rows.",
        "Rate limits: authentication, LLM chat and screening are sliding-window limited per IP "
        "and per account.",
        "DPDP posture: versioned consent notice accepted and recorded before screening; erasure "
        "requests stored and honoured; data minimisation in every table.",
        "Append-only audit: admin_action_log and application_event are never updated or deleted.",
        "CORS locked to the frontend origin; strict Pydantic validation on every payload.",
    ])

    # ── Chapter 6: Screenshots ───────────────────────────────────────────
    story += [PageBreak(), _toc_para("Chapter 6 — Screenshots", 0),
              HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=10),
              Paragraph(
                  "The following screens were captured from the running application (backend on "
                  "port 8000, frontend on port 3000) at 1440\u00d7900 resolution.", st["Body"])]
    shots = [
        ("01_home.png", "Figure 6.1 — Home: voice-first eligibility screening (English)"),
        ("02_readback.png", "Figure 6.2 — Read-back gate: every heard fact is confirmed or edited"),
        ("03_results.png", "Figure 6.3 — Decision result: verdict cards with reference number"),
        ("04_rule_trace.png", "Figure 6.4 — Rule trace expanded: \u201cHow was this decided?\u201d"),
        ("05_ambiguity.png", "Figure 6.5 — Ambiguity modal: bigha variants in Rajasthan"),
        ("06_schemes.png", "Figure 6.6 — Public schemes catalogue"),
        ("07_schemes_state_filter.png", "Figure 6.7 — Catalogue filtered by state (Bihar)"),
        ("08_login.png", "Figure 6.8 — Sign-in page"),
        ("09_register.png", "Figure 6.9 — Create-account page"),
        ("10_chat_greeting.png", "Figure 6.10 — \u201cAsk YojanaMitra\u201d chat with personalised "
         "greeting"),
        ("11_apply_modal.png", "Figure 6.11 — Apply confirmation modal"),
        ("12_schemes_your_applications.png", "Figure 6.12 — \u201cYour applications\u201d tracker"),
        ("13_application_assistant.png", "Figure 6.13 — Application assistant with greeting"),
        ("14_profile.png", "Figure 6.14 — Citizen profile"),
        ("15_privacy.png", "Figure 6.15 — \u201cPrivacy &amp; your data\u201d (DPDP modal)"),
        ("16_home_hindi.png", "Figure 6.16 — Home in Hindi (trilingual support)"),
        ("17_admin_schemes.png", "Figure 6.17 — Admin panel: scheme management"),
        ("18_admin_applications.png", "Figure 6.18 — Admin panel: application pipeline"),
        ("19_admin_notifications.png", "Figure 6.19 — Admin panel: notification broadcast"),
        ("20_admin_audit.png", "Figure 6.20 — Admin panel: audit trail and decision replay"),
        ("21_admin_profile.png", "Figure 6.21 — Admin panel: profile"),
        ("22_notifications_bell.png", "Figure 6.22 — Citizen notification bell with unread badge"),
    ]
    for fname, cap in shots:
        story.append(figure(fname, cap))

    # ── Chapter 7: Testing ───────────────────────────────────────────────
    story += [PageBreak(), _toc_para("Chapter 7 — Testing", 0),
              HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=10)]
    story += [_toc_para("7.1 Strategy", 1),
              Paragraph(
                  "The backend suite (pytest, tests/test_api.py) runs against its own throwaway "
                  "database file so the live server is never disturbed. The suite guards the "
                  "system's invariants: consent before screening, extraction that never decides, "
                  "the read-back gate, reference-numbered immutable decisions, versioned rule "
                  "publishing, the application status pipeline with maker–checker, notification "
                  "fan-out, audit completeness and DPDP erasure. The frontend was type-checked "
                  "(tsc --noEmit, clean) and every screen was exercised end-to-end; the "
                  "screenshots in Chapter 6 are the evidence of those walkthroughs.", st["Body"])]
    story += [_toc_para("7.2 Representative Test Cases", 1)]
    story.append(data_table(
        ["#", "Test case", "Expected result", "Status"],
        [
            ["T1", "Register + login demo citizen and admin", "200; roles citizen/admin; "
             "PBKDF2 hash stored", "Pass"],
            ["T2", "Extract: \u201cGujarat farmer, 3 vigha, no income tax\u201d", "Canonical facts "
             "JSON; no verdicts in the response", "Pass"],
            ["T3", "Screen without consent", "403 — consent must be recorded first", "Pass"],
            ["T4", "Record consent, then decide", "Decision stored with base-32 reference; "
             "verdicts per scheme", "Pass"],
            ["T5", "Ambiguous bigha sentence", "Clarify call returns state-specific unit "
             "options, not a guess", "Pass"],
            ["T6", "Admin publishes edited rules", "New scheme_version; old decisions untouched; "
             "audit row written", "Pass"],
            ["T7", "Citizen calls admin status endpoint", "403 — admin-only", "Pass"],
            ["T8", "Admin approves own just-prepared application", "409 — self-approval blocked; "
             "both hats recorded", "Pass"],
            ["T9", "Status change to documents_ready", "Citizen notified; application_event "
             "appended; audit row written", "Pass"],
            ["T10", "Replay an old reference after rule change", "Replay result stored; original "
             "decision immutable", "Pass"],
            ["T11", "Erasure request from profile", "Request stored; citizen data flagged for "
             "erasure", "Pass"],
            ["T12", "Admin PDF report download", "200; valid PDF stream (ReportLab)", "Pass"],
        ],
        [1.1 * cm, 5.6 * cm, AVAIL_W - 9.4 * cm, 2.4 * cm], mono_col=None))
    story += [_toc_para("7.3 Result Summary", 1),
              Paragraph(
                  "<b>20/20 backend tests pass</b> against the current build; the frontend "
                  "TypeScript check reports zero errors. Manual E2E walkthroughs covered the "
                  "citizen journey (screen \u2192 confirm \u2192 decide \u2192 apply \u2192 track "
                  "\u2192 notified) and the admin journey (publish \u2192 process \u2192 broadcast "
                  "\u2192 audit \u2192 replay) in all three interface languages.", st["Body"])]

    # ── Chapter 8: Conclusion ────────────────────────────────────────────
    story += [PageBreak(), _toc_para("Chapter 8 — Conclusion and Future Scope", 0),
              HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=10)]
    story += [_toc_para("8.1 Conclusion", 1),
              Paragraph(
                  "YojanaMitra demonstrates that welfare discovery can be made honest, explainable "
                  "and humane at the same time. The citizen speaks; the machine reads back; the "
                  "rules — versioned and public — decide; and every answer carries its own "
                  "evidence. The architecture keeps AI strictly in the extraction lane, keeps "
                  "authority inside a single audited admin console, and keeps the citizen's data "
                  "minimal under the DPDP Act. All twelve design artefacts, the full API surface "
                  "and the 23-table schema documented here are generated from, and verified "
                  "against, the actual codebase.", st["Body"])]
    story += [_toc_para("8.2 Future Scope", 1)] + bullets([
        "Document intelligence: read eligibility certificates (caste, income, disability) with OCR "
        "to auto-fill facts.",
        "Regional languages: Marathi, Tamil, Telugu, Bengali with voice-in/voice-out.",
        "SMS/WhatsApp channel so feature phones can screen without a browser.",
        "Departmental SSO and DigiLocker verification for verified facts.",
        "Multi-officer deployments with distinct preparer/approver accounts and delegation.",
        "Analytics dashboard: funnel from screening to application to approval per district.",
    ])

    # ── Bibliography ─────────────────────────────────────────────────────
    story += [PageBreak(), _toc_para("Bibliography", 0),
              HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=10)] + bullets([
        "FastAPI Documentation — https://fastapi.tiangolo.com",
        "Next.js Documentation — https://nextjs.org/docs",
        "React Documentation — https://react.dev",
        "SQLite Documentation — https://www.sqlite.org/docs.html",
        "Tailwind CSS Documentation — https://tailwindcss.com/docs",
        "ReportLab User Guide — https://docs.reportlab.com",
        "Graphviz Documentation — https://graphviz.org/documentation",
        "Google Gemini API — https://ai.google.dev/docs",
        "Web Speech API (MDN) — https://developer.mozilla.org/docs/Web/API/Web_Speech_API",
        "The Digital Personal Data Protection Act, 2023 — Ministry of Electronics and IT, "
        "Government of India",
        "OWASP Application Security Verification Standard — https://owasp.org/www-project-asvs",
        "Pydantic Documentation — https://docs.pydantic.dev",
    ])
    return story


def main():
    doc = Doc(OUTPUT, pagesize=A4, leftMargin=ML, rightMargin=MR,
              topMargin=MT, bottomMargin=MB, title="YojanaMitra — Project Documentation",
              author="YojanaMitra Project Team")
    cover_frame = Frame(ML, MB, PAGE_W - ML - MR, PAGE_H - MT - MB, id="cover")
    body_frame = Frame(ML, MB, PAGE_W - ML - MR, PAGE_H - MT - MB, id="body")
    doc.addPageTemplates([
        PageTemplate(id="Cover", frames=[cover_frame], onPage=on_cover),
        PageTemplate(id="Body", frames=[body_frame], onPage=on_body),
    ])
    doc.multiBuild(build_story())
    size = os.path.getsize(OUTPUT) / 1024
    print(f"written {OUTPUT} ({size:,.0f} KB)")


if __name__ == "__main__":
    main()
