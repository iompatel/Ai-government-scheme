#!/usr/bin/env python3
"""Build the requested numbered YojanaMitra project documentation PDF."""

from __future__ import annotations

import datetime
import hashlib
import html
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    HRFlowable,
    Image,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents


ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
ASSETS = ROOT / "docs" / "build" / "submission"
DIAGRAMS = ASSETS / "diagrams"
SCREENS = ASSETS / "screenshots"
REPORT_PREVIEWS = ASSETS / "report-previews"
OUTPUT = ROOT / "docs" / "YojanaMitra_Project_Documentation.pdf"

NAVY = colors.HexColor("#0F172A")
SLATE = colors.HexColor("#475569")
MUTED = colors.HexColor("#64748B")
TEAL = colors.HexColor("#155A58")
BLUE = colors.HexColor("#0369A1")
LIGHT = colors.HexColor("#F8FAFC")
MINT = colors.HexColor("#EFF8F7")
LINE = colors.HexColor("#CBD5E1")
AMBER = colors.HexColor("#B45309")

TODAY = datetime.date.today()
DATE_LONG = TODAY.strftime("%d %B %Y")


def register_fonts() -> None:
    regular = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
    bold = Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")
    italic = Path("/System/Library/Fonts/Supplemental/Arial Italic.ttf")
    if regular.exists() and bold.exists():
        pdfmetrics.registerFont(TTFont("YM", str(regular)))
        pdfmetrics.registerFont(TTFont("YMB", str(bold)))
        if italic.exists():
            pdfmetrics.registerFont(TTFont("YMI", str(italic)))
        pdfmetrics.registerFontFamily("YM", normal="YM", bold="YMB", italic="YMI" if italic.exists() else "YM")
    else:
        # Fallback for non-macOS rebuilds.
        pdfmetrics.registerFontFamily("Helvetica", normal="Helvetica", bold="Helvetica-Bold", italic="Helvetica-Oblique")


register_fonts()
FONT = "YM" if "YM" in pdfmetrics.getRegisteredFontNames() else "Helvetica"
BOLD = "YMB" if "YMB" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Bold"
ITALIC = "YMI" if "YMI" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Oblique"


def ptext(value: object) -> str:
    return html.escape(str(value)).replace("\n", "<br/>")


def make_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    styles: dict[str, ParagraphStyle] = {}
    styles["CoverKicker"] = ParagraphStyle(
        "CoverKicker", fontName=BOLD, fontSize=10, leading=13, textColor=BLUE,
        alignment=TA_CENTER, spaceAfter=12, uppercase=True,
    )
    styles["CoverTitle"] = ParagraphStyle(
        "CoverTitle", fontName=BOLD, fontSize=32, leading=37, textColor=NAVY,
        alignment=TA_CENTER, spaceAfter=14,
    )
    styles["CoverSub"] = ParagraphStyle(
        "CoverSub", fontName=FONT, fontSize=14, leading=20, textColor=SLATE,
        alignment=TA_CENTER, spaceAfter=10,
    )
    styles["Heading1"] = ParagraphStyle(
        "Heading1", fontName=BOLD, fontSize=21, leading=26, textColor=NAVY,
        spaceBefore=4, spaceAfter=10, keepWithNext=True,
    )
    styles["Heading2"] = ParagraphStyle(
        "Heading2", fontName=BOLD, fontSize=15, leading=20, textColor=TEAL,
        spaceBefore=10, spaceAfter=7, keepWithNext=True,
    )
    styles["Heading3"] = ParagraphStyle(
        "Heading3", fontName=BOLD, fontSize=11.5, leading=15, textColor=NAVY,
        spaceBefore=7, spaceAfter=5, keepWithNext=True,
    )
    styles["DataTableTitle"] = ParagraphStyle(
        "DataTableTitle", fontName=BOLD, fontSize=17, leading=22, textColor=NAVY,
        spaceAfter=7, keepWithNext=True,
    )
    styles["Body"] = ParagraphStyle(
        "Body", fontName=FONT, fontSize=9.5, leading=14.2, textColor=SLATE,
        alignment=TA_JUSTIFY, spaceAfter=7,
    )
    styles["BodySmall"] = ParagraphStyle(
        "BodySmall", fontName=FONT, fontSize=8, leading=11, textColor=SLATE,
        spaceAfter=4,
    )
    styles["Bullet"] = ParagraphStyle(
        "Bullet", fontName=FONT, fontSize=9.2, leading=13.5, textColor=SLATE,
        leftIndent=14, firstLineIndent=-8, bulletIndent=4, spaceAfter=4,
    )
    styles["Caption"] = ParagraphStyle(
        "Caption", fontName=FONT, fontSize=8.2, leading=11.5, textColor=MUTED,
        alignment=TA_CENTER, spaceBefore=6, spaceAfter=6,
    )
    styles["URL"] = ParagraphStyle(
        "URL", fontName=FONT, fontSize=8, leading=11, textColor=BLUE,
        alignment=TA_CENTER, spaceAfter=6,
    )
    styles["Callout"] = ParagraphStyle(
        "Callout", fontName=BOLD, fontSize=10.2, leading=15, textColor=NAVY,
        alignment=TA_CENTER,
    )
    styles["TableHeader"] = ParagraphStyle(
        "TableHeader", fontName=BOLD, fontSize=7.7, leading=10, textColor=colors.white,
    )
    styles["TableCell"] = ParagraphStyle(
        "TableCell", fontName=FONT, fontSize=7.3, leading=9.6, textColor=SLATE,
    )
    styles["TableCellBold"] = ParagraphStyle(
        "TableCellBold", fontName=BOLD, fontSize=7.3, leading=9.6, textColor=NAVY,
    )
    styles["Reference"] = ParagraphStyle(
        "Reference", fontName=FONT, fontSize=8.5, leading=12.5, textColor=SLATE,
        leftIndent=16, firstLineIndent=-16, spaceAfter=6,
    )
    styles["TOC0"] = ParagraphStyle(
        "TOC0", fontName=BOLD, fontSize=11, leading=17, leftIndent=0,
        textColor=NAVY, spaceBefore=4,
    )
    styles["TOC1"] = ParagraphStyle(
        "TOC1", fontName=FONT, fontSize=9, leading=14, leftIndent=18,
        textColor=SLATE,
    )
    return styles


ST = make_styles()


class CoverMark(Flowable):
    def __init__(self) -> None:
        super().__init__()
        self.width = 90
        self.height = 90

    def draw(self) -> None:
        c = self.canv
        c.setFillColor(NAVY)
        c.roundRect(5, 5, 80, 80, 18, fill=1, stroke=0)
        c.setStrokeColor(colors.white)
        c.setLineWidth(3)
        c.line(25, 28, 65, 28)
        c.line(30, 28, 30, 57)
        c.line(42, 28, 42, 57)
        c.line(55, 28, 55, 57)
        c.line(62, 28, 62, 57)
        c.line(24, 59, 66, 59)
        c.line(25, 60, 45, 72)
        c.line(65, 60, 45, 72)


class SubmissionDocTemplate(BaseDocTemplate):
    def __init__(self, filename: str) -> None:
        super().__init__(
            filename,
            pagesize=A4,
            leftMargin=1.7 * cm,
            rightMargin=1.7 * cm,
            topMargin=1.85 * cm,
            bottomMargin=1.65 * cm,
            title="YojanaMitra Project Documentation",
            author="YojanaMitra Project",
            subject="Project documentation, UML, data dictionary, screenshots and reports",
        )
        pw, ph = A4
        lw, lh = landscape(A4)
        portrait_frame = Frame(1.7 * cm, 1.65 * cm, pw - 3.4 * cm, ph - 3.5 * cm, id="portrait")
        landscape_frame = Frame(1.45 * cm, 1.5 * cm, lw - 2.9 * cm, lh - 3.15 * cm, id="landscape")
        self.addPageTemplates(
            [
                PageTemplate(id="Portrait", pagesize=A4, frames=[portrait_frame], onPage=self._page),
                PageTemplate(id="Landscape", pagesize=landscape(A4), frames=[landscape_frame], onPage=self._page),
            ]
        )

    def _page(self, canvas, doc) -> None:
        width, height = canvas._pagesize
        canvas.saveState()
        if doc.page == 1:
            canvas.setFillColor(NAVY)
            canvas.rect(0, height - 8, width, 8, fill=1, stroke=0)
            canvas.setFillColor(colors.HexColor("#F59E0B"))
            canvas.rect(0, height - 11, width / 3, 3, fill=1, stroke=0)
            canvas.setFillColor(colors.HexColor("#16A34A"))
            canvas.rect(width * 2 / 3, height - 11, width / 3, 3, fill=1, stroke=0)
        else:
            canvas.setStrokeColor(LINE)
            canvas.setLineWidth(0.5)
            canvas.line(1.45 * cm, height - 1.25 * cm, width - 1.45 * cm, height - 1.25 * cm)
            canvas.setFont(BOLD, 7.5)
            canvas.setFillColor(NAVY)
            canvas.drawString(1.45 * cm, height - 0.95 * cm, "YOJANAMITRA · PROJECT DOCUMENTATION")
            canvas.setFont(FONT, 7.5)
            canvas.setFillColor(MUTED)
            canvas.drawRightString(width - 1.45 * cm, height - 0.95 * cm, "Rules Engine v3.0.0")
            canvas.line(1.45 * cm, 1.13 * cm, width - 1.45 * cm, 1.13 * cm)
            canvas.drawString(1.45 * cm, 0.72 * cm, "Generated " + DATE_LONG)
            canvas.drawRightString(width - 1.45 * cm, 0.72 * cm, f"Page {doc.page}")
        canvas.restoreState()

    def afterFlowable(self, flowable) -> None:
        if not isinstance(flowable, Paragraph):
            return
        name = flowable.style.name
        if name not in ("Heading1", "Heading2"):
            return
        level = 0 if name == "Heading1" else 1
        text_value = flowable.getPlainText()
        key = "heading-" + hashlib.sha1(text_value.encode("utf-8")).hexdigest()[:16]
        self.canv.bookmarkPage(key)
        self.canv.addOutlineEntry(text_value, key, level=level, closed=False)
        self.notify("TOCEntry", (level, text_value, self.page, key))


def fit_image(path: Path, max_width: float, max_height: float) -> Image:
    image = ImageReader(str(path))
    width, height = image.getSize()
    scale = min(max_width / width, max_height / height)
    return Image(str(path), width=width * scale, height=height * scale)


def styled_table(data, widths, header=True, font_size=8, paddings=5) -> Table:
    table = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.45, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), paddings),
        ("RIGHTPADDING", (0, 0), (-1, -1), paddings),
        ("TOPPADDING", (0, 0), (-1, -1), paddings),
        ("BOTTOMPADDING", (0, 0), (-1, -1), paddings),
        ("FONTNAME", (0, 0), (-1, -1), FONT),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [colors.white, LIGHT]),
    ]
    if header:
        commands += [
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), BOLD),
        ]
    table.setStyle(TableStyle(commands))
    return table


def bullets(items: list[str]) -> list[Paragraph]:
    return [Paragraph("• " + ptext(item), ST["Bullet"]) for item in items]


TABLE_PURPOSES = {
    "state_ut": "Master list of supported Indian states/UTs, LGD codes and activation status.",
    "state_alias": "Multilingual and observed aliases used to normalise a spoken or typed state name.",
    "rule_operator": "Closed registry of deterministic operators available to the eligibility engine.",
    "land_unit": "State-specific land-unit conversion factors and ambiguity metadata.",
    "citizen": "Named accounts for citizens and administrators, including profile and soft-deactivation state.",
    "user_session": "Immutable login activity with last-seen, expiry, logout time and logout reason.",
    "application": "A citizen's tracked application for a scheme and its current workflow status.",
    "scheme_form_field": "Official application-form structure and profile/fact source mapping for each scheme.",
    "application_event": "Append-only application timeline for creation, answers, completion and status changes.",
    "anon_session": "Short-lived anonymous screening sessions and per-session AI/check budgets.",
    "consent_notice": "Versioned multilingual DPDP consent notices.",
    "consent_record": "Proof that a named or anonymous user granted a stated processing purpose.",
    "scheme": "Government-scheme catalogue metadata and official portal URL.",
    "scheme_version": "Governed and versioned scheme rule sets with maker-checker approval metadata.",
    "rule_group": "Inclusion, exclusion or verification groups within a scheme version.",
    "fact_schema": "Closed canonical fact vocabulary, sensitivity flag and retention period.",
    "rule": "Atomic eligibility predicates joined to a fact, operator and typed operand.",
    "decision": "Auditable eligibility result pinned to versions, hashes, outcomes and retention date.",
    "decision_facts": "Raw and generalised facts separated to support DPDP erasure without losing audit statistics.",
    "erasure_request": "OTP-authorised privacy-erasure receipt and legal-retention outcome.",
    "replay_result": "Outcome of replaying a historic decision as-decided or under current rules.",
    "admin_action_log": "Immutable audit trail for privileged administrative changes.",
    "notification": "Citizen notification feed for broadcasts and application status events.",
}


COLUMN_NOTES = {
    "citizen_id": "Stable UUID of the citizen/account; nullable only where anonymous processing is allowed.",
    "anon_session_id": "Opaque identifier for an anonymous screening session.",
    "email_norm": "Lower-cased, normalised email used for account lookup and uniqueness.",
    "mobile_e164": "Optional normalised mobile number; unique when present.",
    "password_hash": "PBKDF2-HMAC-SHA256 hash with per-password salt; never stores plaintext.",
    "display_name": "Human-readable account name.",
    "role": "Authorisation role constrained to citizen or admin.",
    "erased_at": "Soft-deactivation/privacy timestamp; NULL means the account is active.",
    "token": "Opaque random bearer token stored server-side; never shown in admin responses.",
    "last_seen_at": "Most recent successful authenticated request for this session.",
    "logged_out_at": "Timestamp at which the session was signed out or revoked.",
    "logout_reason": "Reason for logout, such as user_logout or admin_deactivated.",
    "rules_hash": "SHA-256 digest of the canonical rule payload.",
    "facts_hash": "SHA-256 digest of the confirmed canonical facts.",
    "rule_outcomes": "JSON array containing each rule's deterministic result and explanation.",
    "facts_raw": "JSON of confirmed raw facts; purgeable under the erasure workflow.",
    "facts_generalised": "Non-identifying/generalised bands retained for lawful statistics and replay metadata.",
    "form_data": "JSON object containing collected official application-form answers.",
    "official_url": "HTTPS URL of the responsible government department portal.",
    "reference": "Unique 26-character Crockford Base32 decision reference.",
    "request_id": "Correlation UUID for one privileged administrative action.",
}


def describe_column(table: str, name: str) -> str:
    if name in COLUMN_NOTES:
        return COLUMN_NOTES[name]
    label = name.replace("_", " ")
    if name == "id" or name.endswith("_id"):
        return f"Identifier linking this record to the related {label.removesuffix(' id')} entity."
    if name.endswith("_at"):
        return f"UTC date/time for {label.removesuffix(' at')}."
    if name.endswith("_code"):
        return f"Canonical code used for {label.removesuffix(' code')} lookup and integration."
    if name.startswith("is_"):
        return f"Boolean indicator showing whether {label[3:]} is true."
    if name.endswith("_json"):
        return f"JSON-encoded values for {label.removesuffix(' json')}."
    if name in ("created_by", "approved_by", "actor"):
        return f"Identity responsible for the {label.replace('_by', '')} action."
    if name in ("created_at", "updated_at", "decided_at", "issued_at", "expires_at"):
        return f"UTC timestamp representing {label}."
    return f"Stores the {label} value for this {table.replace('_', ' ')} record."


def build_schema() -> list[dict]:
    temp_dir = Path(tempfile.mkdtemp(prefix="yojanamitra-data-dictionary-"))
    db_path = temp_dir / "dictionary.db"
    env = os.environ.copy()
    env.update({"DATABASE_URL": f"sqlite:///{db_path}", "GEMINI_API_KEY": ""})
    subprocess.run(
        [sys.executable, "-m", "app.seed_data"], cwd=BACKEND, env=env,
        check=True, stdout=subprocess.DEVNULL,
    )
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    tables = []
    names = [row["name"] for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )]
    for name in names:
        columns = conn.execute(f'PRAGMA table_info("{name}")').fetchall()
        fks = {row["from"]: f'{row["table"]}.{row["to"]}' for row in conn.execute(f'PRAGMA foreign_key_list("{name}")')}
        unique_columns: set[str] = set()
        for idx in conn.execute(f'PRAGMA index_list("{name}")'):
            if idx["unique"]:
                unique_columns.update(row["name"] for row in conn.execute(f'PRAGMA index_info("{idx["name"]}")'))
        fields = []
        for column in columns:
            constraints = []
            if column["pk"]:
                constraints.append("PK")
            if column["name"] in fks:
                constraints.append("FK → " + fks[column["name"]])
            if column["name"] in unique_columns:
                constraints.append("UNIQUE")
            if column["notnull"]:
                constraints.append("NOT NULL")
            if column["dflt_value"] is not None:
                constraints.append("DEFAULT " + str(column["dflt_value"]))
            fields.append(
                {
                    "name": column["name"],
                    "type": column["type"] or "ANY",
                    "constraints": "; ".join(constraints) or "—",
                    "description": describe_column(name, column["name"]),
                }
            )
        row_count = conn.execute(f'SELECT COUNT(*) AS n FROM "{name}"').fetchone()["n"]
        tables.append({"name": name, "purpose": TABLE_PURPOSES.get(name, "Application data table."), "fields": fields, "rows": row_count})
    conn.close()
    return tables


ADMIN_SHOTS = [
    ("admin-01-users.png", "7.1.1 Users and activity dashboard", "http://localhost:3000/admin (Users tab)", "Summary cards, account status, active sessions, search/filter controls and per-user application counts."),
    ("admin-02-create-user.png", "7.1.2 Create user", "http://localhost:3000/admin (Users → Create user)", "Administrator provisions a citizen or administrator with validated identity, role and profile fields."),
    ("admin-03-user-detail-applications.png", "7.1.3 User profile and scheme applications", "http://localhost:3000/admin (Users → View)", "User-wise profile, account controls, application history, status editor and PDF download action."),
    ("admin-04-user-detail-sessions.png", "7.1.4 Login and logout session history", "http://localhost:3000/admin (Users → View → Sessions)", "Immutable session activity shows login, last activity, logout, active/expired state and a non-secret session fingerprint."),
    ("admin-05-schemes.png", "7.1.5 Scheme administration", "http://localhost:3000/admin (Schemes tab)", "Catalogue lifecycle management for adding, editing, publishing, unpublishing and safely deleting schemes."),
    ("admin-06-applications.png", "7.1.6 All applications", "http://localhost:3000/admin (Applications tab)", "Cross-user application register with applicant details, scheme, date and administrator-controlled status."),
    ("admin-07-notifications.png", "7.1.7 Notification centre", "http://localhost:3000/admin (Notifications tab)", "Targeted or broadcast messages plus the sent-notification audit list."),
    ("admin-08-audit.png", "7.1.8 Decision replay", "http://localhost:3000/admin (Audit tab)", "Replays a 26-character decision reference either exactly as decided or under today's published rules."),
    ("admin-09-profile.png", "7.1.9 Administrator profile", "http://localhost:3000/admin (Profile tab)", "Administrator account profile and permitted self-service fields."),
]

CLIENT_SHOTS = [
    ("client-01-home.png", "7.2.1 Eligibility assistant home", "http://localhost:3000/", "Voice/text-first entry point with public-service positioning and a plain-language explanation of the screening process."),
    ("client-02-readback.png", "7.2.2 Confirm extracted facts", "http://localhost:3000/ (confirmation state)", "Read-back gate prevents AI or speech-recognition output from becoming a decision input until the citizen confirms it."),
    ("client-03-results.png", "7.2.3 Eligibility results", "http://localhost:3000/ (result state)", "Scheme-by-scheme verdict cards, reference number, official links and explainable rule outcomes."),
    ("client-04-ai-assistant.png", "7.2.4 Grounded scheme assistant", "http://localhost:3000/ (Ask YojanaMitra)", "Floating multilingual assistant answers from the published catalogue and never invents schemes."),
    ("client-05-schemes.png", "7.2.5 Public scheme catalogue", "http://localhost:3000/schemes", "Searchable and state-filtered scheme catalogue showing department, category, benefit and official action."),
    ("client-06-login.png", "7.2.6 Sign in", "http://localhost:3000/login", "Shared login form; server-side role checks decide whether the user reaches citizen or administrator functions."),
    ("client-07-register.png", "7.2.7 Citizen registration", "http://localhost:3000/login (Create account tab)", "Open registration creates citizen accounts only; administrator accounts are department-provisioned."),
    ("client-08-my-applications.png", "7.2.8 My applications", "http://localhost:3000/schemes (signed in)", "Citizen application cards show the current status and provide access to the application assistant."),
    ("client-09-application-assistant.png", "7.2.9 AI application assistant", "http://localhost:3000/schemes (application assistant)", "One-question-at-a-time collection of missing official form fields in English, Hindi or Gujarati."),
    ("client-10-apply-modal.png", "7.2.10 Official portal hand-off", "http://localhost:3000/schemes (Apply modal)", "Confirms the scheme and clearly separates YojanaMitra tracking from final departmental submission."),
    ("client-11-profile.png", "7.2.11 Citizen profile", "http://localhost:3000/profile", "Account identity and state data used to pre-fill application forms."),
    ("client-12-privacy.png", "7.2.12 Privacy and erasure", "http://localhost:3000/profile (Settings → Privacy)", "Multilingual DPDP notice, retention information and OTP-authorised data-erasure workflow."),
    ("client-13-notifications.png", "7.2.13 Notification feed", "http://localhost:3000/schemes (Notifications)", "Citizen receives broadcasts and automatic application-status notifications."),
]

REPORT_SHOTS = [
    ("yojanamitra-schemes-report.png", "7.3.1 Scheme catalogue report", "http://localhost:8000/api/v1/admin/reports/pdf?type=schemes", "Printable catalogue with code, scheme, ministry, category, jurisdiction and lifecycle status."),
    ("yojanamitra-applications-report.png", "7.3.2 Applications report", "http://localhost:8000/api/v1/admin/reports/pdf?type=applications", "Printable cross-user application register with applicant contact data and current status."),
    ("yojanamitra-users-report.png", "7.3.3 User accounts report", "http://localhost:8000/api/v1/admin/reports/pdf?type=users", "Printable account register with role, active state, application count, session count and last login."),
    ("yojanamitra-user-vikram-chaudhary.png", "7.3.4 User-wise activity report", "http://localhost:8000/api/v1/admin/users/{user_id}/report.pdf", "Individual PDF containing profile, scheme applications, statuses and login/logout session history."),
]


def add_cover(story: list) -> None:
    story += [Spacer(1, 2.4 * cm), Table([[CoverMark()]], colWidths=[90], hAlign="CENTER"), Spacer(1, 0.7 * cm)]
    story += [
        Paragraph("PROJECT DOCUMENTATION", ST["CoverKicker"]),
        Paragraph("YojanaMitra", ST["CoverTitle"]),
        Paragraph("AI-Assisted Government Scheme Eligibility &amp; Administration System", ST["CoverSub"]),
        Spacer(1, 0.6 * cm),
        HRFlowable(width="42%", thickness=2, color=TEAL, spaceBefore=4, spaceAfter=22, hAlign="CENTER"),
    ]
    info = Table(
        [
            [Paragraph("Project", ST["TableCellBold"]), Paragraph("YojanaMitra · v3.0.0", ST["TableCell"])],
            [Paragraph("Document", ST["TableCellBold"]), Paragraph("System documentation, UML, data dictionary, screenshots and reports", ST["TableCell"])],
            [Paragraph("Version", ST["TableCellBold"]), Paragraph("1.0 · Final", ST["TableCell"])],
            [Paragraph("Date", ST["TableCellBold"]), Paragraph(DATE_LONG, ST["TableCell"])],
        ],
        colWidths=[4 * cm, 10.5 * cm],
        hAlign="CENTER",
    )
    info.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), MINT),
        ("GRID", (0, 0), (-1, -1), 0.5, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    story += [info, Spacer(1, 2 * cm), Paragraph("A current, code-aligned project record", ST["Caption"]), PageBreak()]


def add_index(story: list) -> None:
    story += [Paragraph("INDEX", ST["Heading1"]), HRFlowable(width="100%", thickness=1.5, color=TEAL, spaceAfter=12)]
    toc = TableOfContents()
    toc.levelStyles = [ST["TOC0"], ST["TOC1"]]
    story += [toc, PageBreak()]


def add_brief(story: list) -> None:
    story += [Paragraph("4. Brief of System", ST["Heading1"])]
    story += [Paragraph(
        "YojanaMitra is a multilingual civic-service web application that helps Indian citizens discover and screen government schemes using voice or text. The language model is restricted to converting a citizen's statement into a closed set of structured facts; a deterministic, versioned rules engine produces the eligibility verdict. Every decision receives a replayable reference, rule hash and engine version so the result remains explainable and auditable.", ST["Body"])]
    story += [Paragraph(
        "The same platform includes a protected administrator console for user administration, account status management, scheme governance, application monitoring, login/logout session review, notifications, decision replay and printable PDF reporting. Final legal eligibility and payment remain with the responsible government department; YojanaMitra is a screening and assistance layer.", ST["Body"])]

    metrics = [
        [Paragraph("23", ST["Callout"]), Paragraph("12", ST["Callout"]), Paragraph("3", ST["Callout"]), Paragraph("23", ST["Callout"])],
        [Paragraph("Supported states", ST["Caption"]), Paragraph("Seeded schemes", ST["Caption"]), Paragraph("UI languages", ST["Caption"]), Paragraph("Database tables", ST["Caption"])],
    ]
    metric_table = Table(metrics, colWidths=[4.25 * cm] * 4)
    metric_table.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, LINE),
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 7),
    ]))
    story += [Spacer(1, 5), metric_table, Spacer(1, 8)]

    story += [Paragraph("4.1 Problem statement", ST["Heading2"])]
    story += [Paragraph(
        "Scheme information is distributed across multiple departmental portals and often uses formal eligibility language. Citizens may not know which facts matter, which local units apply or where to submit an application. Departments also require a transparent way to govern changing rules, audit prior decisions and monitor application support activity.", ST["Body"])]

    story += [Paragraph("4.2 Objectives", ST["Heading2"])]
    story += bullets([
        "Accept a natural-language situation in English, Hindi or Gujarati, including voice input where the browser supports speech recognition.",
        "Extract only canonical facts, present them for citizen confirmation and never let the AI decide eligibility.",
        "Evaluate confirmed facts through deterministic, versioned rules and explain each outcome in plain language.",
        "Guide a signed-in citizen from scheme discovery to the responsible official portal while tracking application progress.",
        "Provide strict administrator-only controls for users, sessions, schemes, applications, notifications, replay and PDF exports.",
        "Apply privacy-by-design controls aligned with India's Digital Personal Data Protection Act, 2023.",
    ])

    story += [Paragraph("4.3 Primary actors and access", ST["Heading2"])]
    actor_rows = [
        ["Actor", "Access and responsibilities"],
        ["Guest", "Browse schemes, run anonymous screening, confirm extracted facts and inspect explainable results."],
        ["Citizen", "All guest functions plus profile, applications, application assistant, status tracking, notifications and erasure request."],
        ["Administrator", "Create/manage users; inspect sessions and applications; manage schemes; update status; notify; replay decisions; export PDFs."],
        ["Department portal", "External official destination where the citizen completes legal submission and departmental verification."],
    ]
    story += [styled_table(actor_rows, [3.2 * cm, 13.8 * cm], font_size=8.3), PageBreak()]

    story += [Paragraph("4.4 Functional modules", ST["Heading2"])]
    module_rows = [
        ["Module", "Key functions"],
        ["Eligibility assistant", "Anonymous session, consent, voice/text capture, AI/offline extraction, ambiguity resolution, read-back and deterministic verdict."],
        ["Scheme catalogue", "Published scheme search, category/state filter, benefits, official source and safe portal hand-off."],
        ["Application assistant", "Profile pre-fill, one-field-at-a-time multilingual answers, form completion, event timeline and portal submission marker."],
        ["User administration", "Create/edit accounts, assign role, deactivate/reactivate, revoke sessions, protect last admin and preserve audit history."],
        ["Application administration", "View every applicant, inspect user-wise history, update status and automatically notify the citizen."],
        ["Scheme governance", "Draft, version, publish, unpublish and preserve historical rule versions for replay."],
        ["Audit and reports", "Decision replay, admin action logging, programme PDFs and profile/application/session user-wise PDFs."],
        ["Privacy", "Purpose-bound consent, retention, rate limits, security headers and OTP-authorised raw-fact erasure."],
    ]
    story += [styled_table(module_rows, [4 * cm, 13 * cm], font_size=8)]

    story += [Paragraph("4.5 Architecture and technology stack", ST["Heading2"])]
    stack_rows = [
        ["Layer", "Technology", "Responsibility"],
        ["Presentation", "Next.js 16, React, TypeScript, Tailwind CSS", "Responsive citizen and administrator interfaces; typed API client and accessibility semantics."],
        ["API", "FastAPI, Pydantic v2", "Strict request validation, role enforcement, rate limiting, orchestration and PDF endpoints."],
        ["Decision core", "Pure Python, Decimal arithmetic", "Closed operators, unit conversion, version-pinned deterministic evaluation and replay."],
        ["AI assistance", "Gemini when configured + offline fallback", "Fact extraction and grounded catalogue chat only; never final eligibility."],
        ["Persistence", "SQLite with foreign keys and constraints", "23-table relational model, versioning, consent, audit, sessions and application events."],
        ["Reporting/testing", "ReportLab, unittest, Playwright", "Printable PDF output, API integration tests and isolated full-stack browser verification."],
    ]
    story += [styled_table(stack_rows, [3 * cm, 4.2 * cm, 9.8 * cm], font_size=7.8), PageBreak()]

    story += [Paragraph("4.6 End-to-end workflow", ST["Heading2"])]
    workflow = [
        ("1", "Capture", "Citizen speaks or types a situation; an anonymous session and purpose-bound consent are recorded."),
        ("2", "Extract", "Gemini or the deterministic fallback maps the statement to at most eight canonical facts."),
        ("3", "Confirm", "The read-back gate lets the citizen correct every fact before evaluation."),
        ("4", "Decide", "The rules engine evaluates the current published scheme versions with exact decimal/unit handling."),
        ("5", "Explain", "Verdict cards show rule outcomes, missing facts, official links and a replayable 26-character reference."),
        ("6", "Apply", "A signed-in citizen opens the official portal; YojanaMitra records and assists the tracked application."),
        ("7", "Administer", "Administrators review user/application activity, update status, notify and export reports."),
    ]
    flow_data = [["Step", "Stage", "Description"]] + [[n, stage, desc] for n, stage, desc in workflow]
    story += [styled_table(flow_data, [1.2 * cm, 3 * cm, 12.8 * cm], font_size=8)]

    story += [Paragraph("4.7 Security, privacy and audit controls", ST["Heading2"])]
    security_rows = [
        ["Control", "Implementation"],
        ["Authentication", "PBKDF2-HMAC-SHA256 password hashes; opaque random server-side sessions with 24-hour expiry."],
        ["Authorisation", "Citizen/admin role model; every privileged endpoint independently calls the administrator guard."],
        ["Account deletion", "Safe deactivation and active-session revocation preserve application and audit records; reactivation is supported."],
        ["Session audit", "Login, last-seen, expiry, logout and reason are retained; bearer tokens never appear in admin output."],
        ["Input/network", "Strict schemas, closed fact keys, request-size limits, origin allow-list, rate limiting and security headers."],
        ["Privacy", "Multilingual notice, purpose records, 180-day fact retention and OTP-authorised erasure of raw facts."],
        ["Decision audit", "Version/hash pinning, append-only outcomes and exact/current-rule replay modes."],
    ]
    story += [styled_table(security_rows, [3.4 * cm, 13.6 * cm], font_size=8)]

    story += [Paragraph("4.8 System boundaries", ST["Heading2"])]
    story += bullets([
        "YojanaMitra is a screening and application-assistance system; final legal approval belongs to the department.",
        "No Aadhaar/document upload is implemented in this build, reducing sensitive-data exposure.",
        "The demo uses SQLite and in-memory rate counters; a multi-worker production deployment should move these concerns to managed infrastructure.",
        "Administrator-generated PDFs are protected API resources and require a valid administrator session.",
    ])


def add_diagram(story: list, number: str, title_value: str, filename: str, explanation: str, max_height: float = 14.8 * cm) -> None:
    story += [NextPageTemplate("Landscape"), PageBreak(), Paragraph(f"{number} {title_value}", ST["Heading2"]),
              fit_image(DIAGRAMS / filename, 25.7 * cm, max_height),
              Paragraph(explanation, ST["Caption"]), NextPageTemplate("Portrait")]


def add_uml(story: list) -> None:
    story += [Paragraph("5. UML Diagrams", ST["Heading1"]), Paragraph(
        "The following diagrams are regenerated from the current implementation. They include the latest administrator user-management, immutable session activity, application status and user-wise PDF features.", ST["Body"])]
    story += bullets([
        "Use Case — actor goals and protected administrative responsibilities.",
        "Class — core domain entities and coordinating services.",
        "Activity (Swimlane) — responsibility transfer from citizen input to departmental administration.",
        "Sequence — request/response chronology across client, API, extractor, rules and database.",
        "State Chart — valid lifecycle of a tracked scheme application.",
    ])
    add_diagram(story, "5.1", "Use Case Diagram", "use_case.png", "Guest, citizen, administrator and external department-portal interactions. Dashed arrows indicate included behaviour or external hand-off.")
    add_diagram(story, "5.2", "Class Diagram", "class_diagram.png", "Core domain objects and service dependencies. Solid arrows are domain associations; dashed arrows represent service dependencies.")
    add_diagram(story, "5.3", "Activity Diagram (Swimlane)", "activity_swimlane.png", "End-to-end eligibility and application flow, with each horizontal lane showing the component or actor responsible for that activity.")
    add_diagram(story, "5.4", "Sequence Diagram", "sequence_diagram.png", "Chronological exchange for extraction, confirmation, deterministic screening, application recording and administrator status notification.", 15.7 * cm)
    add_diagram(story, "5.5", "State Chart Diagram", "state_chart.png", "Application states and administrator/citizen transitions. Approved and rejected cases are ultimately archived as closed.")
    story.append(PageBreak())


def add_data_dictionary(story: list, schema: list[dict]) -> None:
    story += [Paragraph("6. Data Dictionary", ST["Heading1"]), Paragraph(
        "The live schema contains 23 application tables. The dictionary below is generated from SQLite PRAGMA metadata so primary keys, foreign keys, nullability, defaults and uniqueness remain aligned with the implementation.", ST["Body"])]
    story += [Paragraph("6.1 Database conventions", ST["Heading2"])]
    story += bullets([
        "SQLite TEXT stores UUIDs, ISO date/time values, language codes and JSON payloads unless a more specific type is shown.",
        "Foreign-key enforcement is enabled on every connection; selected child records cascade while audit-bearing relationships restrict or null the parent link.",
        "Soft account deactivation uses citizen.erased_at so application/session history remains reportable.",
        "Sensitive raw decision facts are separated from the immutable decision envelope to support lawful erasure.",
    ])
    overview = [["Table", "Purpose", "Seed rows", "Fields"]]
    for table in schema:
        overview.append([table["name"], table["purpose"], str(table["rows"]), str(len(table["fields"]))])
    story += [styled_table(overview, [3.2 * cm, 10.8 * cm, 1.5 * cm, 1.5 * cm], font_size=7.4), PageBreak()]

    for index, table in enumerate(schema, start=1):
        story += [Paragraph(f"6.{index + 1} Table: {ptext(table['name'])}", ST["DataTableTitle"])]
        meta = Table(
            [[Paragraph("Purpose", ST["TableCellBold"]), Paragraph(ptext(table["purpose"]), ST["TableCell"])],
             [Paragraph("Seed/reference rows", ST["TableCellBold"]), Paragraph(str(table["rows"]), ST["TableCell"])],
             [Paragraph("Number of fields", ST["TableCellBold"]), Paragraph(str(len(table["fields"])), ST["TableCell"])],
            ],
            colWidths=[4 * cm, 13 * cm],
        )
        meta.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, LINE),
            ("BACKGROUND", (0, 0), (0, -1), MINT),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        rows = [[Paragraph("Field", ST["TableHeader"]), Paragraph("Type", ST["TableHeader"]),
                 Paragraph("Key / constraint", ST["TableHeader"]), Paragraph("Description", ST["TableHeader"])]]
        for field in table["fields"]:
            rows.append([
                Paragraph(ptext(field["name"]), ST["TableCellBold"]),
                Paragraph(ptext(field["type"]), ST["TableCell"]),
                Paragraph(ptext(field["constraints"]), ST["TableCell"]),
                Paragraph(ptext(field["description"]), ST["TableCell"]),
            ])
        story += [meta, Spacer(1, 8), styled_table(rows, [3.1 * cm, 2.1 * cm, 5.1 * cm, 6.7 * cm], font_size=7.2)]
        if index != len(schema):
            story.append(PageBreak())


def add_screenshot_page(story: list, path: Path, title_value: str, url: str, explanation: str, report: bool = False) -> None:
    story += [PageBreak(), Paragraph(title_value, ST["Heading3"]), Paragraph(f"<link href='{ptext(url)}'>{ptext(url)}</link>", ST["URL"])]
    max_h = 18.2 * cm if report else 16.2 * cm
    image = fit_image(path, 17.2 * cm, max_h)
    frame = Table([[image]], colWidths=[image.drawWidth + 8], hAlign="CENTER")
    frame.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.7, LINE),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story += [frame, Paragraph(explanation, ST["Caption"])]


def add_screenshots(story: list) -> None:
    story += [PageBreak(), Paragraph("7. All Screenshots with URL", ST["Heading1"]), Paragraph(
        "Screens were captured from the current application at 1440 × 900 using Playwright. The capture used a disposable database and a dedicated backend, so the documentation process did not alter development data.", ST["Body"])]
    story += [Paragraph("7.1 Admin Side", ST["Heading2"])]
    story += [Paragraph("All administrator screens require an authenticated account with role = admin; API authorisation is enforced independently of the user interface.", ST["Body"])]
    for filename, title_value, url, explanation in ADMIN_SHOTS:
        add_screenshot_page(story, SCREENS / filename, title_value, url, explanation)

    story += [PageBreak(), Paragraph("7.2 Client Side", ST["Heading2"]), Paragraph(
        "Citizen screens include anonymous eligibility, public discovery and signed-in application support. Language selection is available for English, Hindi and Gujarati.", ST["Body"])]
    for filename, title_value, url, explanation in CLIENT_SHOTS:
        add_screenshot_page(story, SCREENS / filename, title_value, url, explanation)

    story += [PageBreak(), Paragraph("7.3 Reports (Printable PDF)", ST["Heading2"]), Paragraph(
        "Reports are rendered server-side with ReportLab and returned as downloadable application/pdf responses. Every endpoint is administrator-only. The source PDFs are retained under docs/build/submission/reports/.", ST["Body"])]
    for filename, title_value, url, explanation in REPORT_SHOTS:
        add_screenshot_page(story, REPORT_PREVIEWS / filename, title_value, url, explanation, report=True)


def add_references(story: list) -> None:
    story += [PageBreak(), Paragraph("8. References", ST["Heading1"])]
    references = [
        ("Next.js Documentation", "https://nextjs.org/docs", "Application framework and routing/build reference."),
        ("React Documentation", "https://react.dev/", "Component and state-management reference."),
        ("FastAPI Documentation", "https://fastapi.tiangolo.com/", "REST API, dependency and OpenAPI reference."),
        ("Pydantic Documentation", "https://docs.pydantic.dev/", "Strict request/response validation reference."),
        ("SQLite Documentation", "https://www.sqlite.org/docs.html", "Relational schema, constraints, PRAGMA and transaction reference."),
        ("ReportLab User Guide", "https://docs.reportlab.com/reportlab/userguide/", "Server-side printable PDF generation."),
        ("Playwright for Python", "https://playwright.dev/python/", "Browser validation and screenshot automation."),
        ("Google Gemini API", "https://ai.google.dev/gemini-api/docs", "Optional structured fact extraction and grounded chat."),
        ("Web Speech API", "https://developer.mozilla.org/docs/Web/API/Web_Speech_API", "Browser voice-recognition integration."),
        ("Digital Personal Data Protection Act, 2023", "https://www.meity.gov.in/data-protection-framework", "Consent, purpose limitation, retention and erasure design context."),
        ("PM-KISAN", "https://pmkisan.gov.in/", "Official scheme source and application portal."),
        ("Ayushman Bharat PM-JAY", "https://pmjay.gov.in/", "Official health-scheme source."),
        ("Pradhan Mantri Awaas Yojana-Gramin", "https://pmayg.nic.in/", "Official housing-scheme source."),
        ("India Post — Sukanya Samriddhi Account", "https://www.indiapost.gov.in/", "Official small-savings scheme source."),
        ("YojanaMitra project source", "README.md and docs/PROJECT_GUIDE.md", "Code-aligned architecture, security, test and feature documentation."),
    ]
    for index, (title_value, url, note) in enumerate(references, start=1):
        story.append(Paragraph(
            f"[{index}] <b>{ptext(title_value)}</b>. <link href='{ptext(url)}'>{ptext(url)}</link>. {ptext(note)} Accessed {DATE_LONG}.",
            ST["Reference"],
        ))
    story += [Spacer(1, 12), HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=8), Paragraph(
        "Note: scheme thresholds and portal content may change. The database stores cited, versioned rule sets; administrators must validate policy updates against the responsible department before publication.", ST["BodySmall"])]


def main() -> None:
    required = [
        DIAGRAMS / "use_case.png",
        DIAGRAMS / "class_diagram.png",
        DIAGRAMS / "activity_swimlane.png",
        DIAGRAMS / "sequence_diagram.png",
        DIAGRAMS / "state_chart.png",
        *(SCREENS / item[0] for item in ADMIN_SHOTS + CLIENT_SHOTS),
        *(REPORT_PREVIEWS / item[0] for item in REPORT_SHOTS),
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("Missing documentation assets:\n" + "\n".join(missing))

    schema = build_schema()
    if len(schema) != 23:
        raise RuntimeError(f"Expected 23 application tables, found {len(schema)}")

    story: list = []
    add_cover(story)
    add_index(story)
    add_brief(story)
    add_uml(story)
    add_data_dictionary(story, schema)
    add_screenshots(story)
    add_references(story)

    doc = SubmissionDocTemplate(str(OUTPUT))
    doc.multiBuild(story)
    print(f"written {OUTPUT} ({OUTPUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
