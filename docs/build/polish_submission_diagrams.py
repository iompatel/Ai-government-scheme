#!/usr/bin/env python3
"""Create clean, presentation-ready SVG/PNG versions of the required UML diagrams."""

from __future__ import annotations

import html
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "build" / "submission" / "diagrams"
OUT.mkdir(parents=True, exist_ok=True)

INK = "#0F172A"
SLATE = "#475569"
LINE = "#64748B"
TEAL = "#155A58"
BLUE = "#0369A1"
PALE = "#F8FAFC"
MINT = "#ECFDF5"
SKY = "#EFF6FF"
AMBER = "#FFFBEB"
ROSE = "#FFF1F2"


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def base(width: int, height: int, title: str) -> list[str]:
    return [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<title>{esc(title)}</title>
<defs>
  <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="{SLATE}"/></marker>
  <marker id="arrow-blue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="{BLUE}"/></marker>
  <filter id="shadow" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#0F172A" flood-opacity="0.09"/></filter>
</defs>
<rect width="100%" height="100%" fill="white"/>
''']


def text(x: float, y: float, value: str, size: int = 22, weight: int = 400,
         anchor: str = "middle", color: str = INK, extra: str = "") -> str:
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" dominant-baseline="middle" font-family="Arial, Helvetica, sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}" {extra}>{esc(value)}</text>'


def multiline(x: float, y: float, lines: list[str], size: int = 20, weight: int = 500,
              anchor: str = "middle", color: str = INK, line_height: int = 26) -> str:
    start = y - (len(lines) - 1) * line_height / 2
    spans = "".join(
        f'<tspan x="{x}" y="{start + index * line_height}">{esc(line)}</tspan>'
        for index, line in enumerate(lines)
    )
    return f'<text text-anchor="{anchor}" font-family="Arial, Helvetica, sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}">{spans}</text>'


def rect(x: float, y: float, width: float, height: float, fill: str = "white",
         stroke: str = LINE, radius: int = 18, stroke_width: int = 2, extra: str = "") -> str:
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}" {extra}/>'


def arrow(x1: float, y1: float, x2: float, y2: float, dashed: bool = False,
          color: str = SLATE, width: int = 2, marker: str = "arrow") -> str:
    dash = ' stroke-dasharray="9 7"' if dashed else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"{dash} marker-end="url(#{marker})"/>'


def path_arrow(d: str, dashed: bool = False, color: str = SLATE, width: int = 2,
               marker: str = "arrow") -> str:
    dash = ' stroke-dasharray="9 7"' if dashed else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"{dash} marker-end="url(#{marker})"/>'


def use_case(x: float, y: float, width: float, height: float, lines: list[str], fill: str) -> str:
    return (
        f'<ellipse cx="{x}" cy="{y}" rx="{width/2}" ry="{height/2}" fill="{fill}" stroke="{SLATE}" stroke-width="2"/>'
        + multiline(x, y, lines, size=18, line_height=22)
    )


def actor(x: float, y: float, label: str) -> str:
    return (
        f'<circle cx="{x}" cy="{y-48}" r="18" fill="white" stroke="{INK}" stroke-width="3"/>'
        f'<line x1="{x}" y1="{y-30}" x2="{x}" y2="{y+28}" stroke="{INK}" stroke-width="3"/>'
        f'<line x1="{x-30}" y1="{y-4}" x2="{x+30}" y2="{y-4}" stroke="{INK}" stroke-width="3"/>'
        f'<line x1="{x}" y1="{y+28}" x2="{x-28}" y2="{y+62}" stroke="{INK}" stroke-width="3"/>'
        f'<line x1="{x}" y1="{y+28}" x2="{x+28}" y2="{y+62}" stroke="{INK}" stroke-width="3"/>'
        + text(x, y + 90, label, 20, 700)
    )


def write(name: str, width: int, height: int, parts: list[str]) -> None:
    svg_path = OUT / f"{name}.svg"
    png_path = OUT / f"{name}.png"
    svg_path.write_text("".join(parts) + "</svg>")
    subprocess.run(
        ["rsvg-convert", "-w", str(width), "-h", str(height), str(svg_path), "-o", str(png_path)],
        check=True,
    )
    print("polished", png_path)


def build_use_case() -> None:
    w, h = 2000, 1100
    p = base(w, h, "YojanaMitra Use Case Diagram")
    p += [rect(250, 55, 1500, 990, "#FCFDFC", "#94A3B8", 28, 3), text(1000, 93, "YojanaMitra System", 30, 700)]
    p += [actor(115, 220, "Guest"), actor(115, 500, "Citizen"), actor(115, 835, "Administrator")]
    p += [
        use_case(480, 190, 300, 90, ["Browse verified", "schemes"], MINT),
        use_case(820, 190, 300, 90, ["Screen eligibility", "by voice or text"], MINT),
        use_case(1180, 190, 300, 90, ["Confirm extracted", "facts"], PALE),
        use_case(480, 430, 300, 90, ["Apply on official", "portal"], MINT),
        use_case(820, 430, 300, 90, ["Track application", "status"], MINT),
        use_case(1180, 430, 300, 90, ["Manage profile", "and privacy"], PALE),
        use_case(480, 735, 320, 96, ["Create, edit, deactivate", "or reactivate users"], AMBER),
        use_case(820, 650, 300, 90, ["Inspect login / logout", "session history"], AMBER),
        use_case(820, 830, 310, 96, ["Inspect user applications", "and update status"], AMBER),
        use_case(1190, 650, 310, 90, ["Manage schemes", "and rule versions"], AMBER),
        use_case(1190, 830, 300, 90, ["Send notifications", "to citizens"], AMBER),
        use_case(1530, 650, 300, 90, ["Replay audited", "decisions"], AMBER),
        use_case(1530, 830, 300, 90, ["Download programme", "and user PDF reports"], AMBER),
    ]
    # Actor associations, kept within their own horizontal bands.
    for tx, ty in ((330, 190), (670, 190)):
        p.append(arrow(150, 220, tx, ty))
    for tx, ty in ((670, 190), (330, 430), (670, 430), (1030, 430)):
        p.append(arrow(150, 500, tx, ty))
    for tx, ty in ((320, 735), (1040, 650), (1040, 830), (1380, 650), (1380, 830)):
        p.append(arrow(150, 835, tx, ty))
    p += [
        arrow(970, 190, 1030, 190, True, BLUE, marker="arrow-blue"),
        text(1000, 165, "«include»", 16, 600, color=BLUE),
        arrow(640, 720, 700, 670, True, BLUE, marker="arrow-blue"),
        arrow(640, 750, 680, 810, True, BLUE, marker="arrow-blue"),
        text(688, 733, "«include»", 15, 600, color=BLUE),
    ]
    # External department portal.
    p += [actor(1880, 430, "Department portal"), path_arrow("M 630 430 C 720 560, 1660 560, 1810 430", True, "#7C3AED"), text(1500, 548, "official hand-off", 16, 600, color="#7C3AED")]
    write("use_case", w, h, p)


def class_box(x: int, y: int, width: int, title_value: str, attrs: list[str], methods: list[str], fill: str) -> str:
    line_h = 25
    height = 58 + (len(attrs) + len(methods)) * line_h + 24
    attr_end = y + 58 + len(attrs) * line_h + 10
    elements = [rect(x, y, width, height, fill, SLATE, 12, 2, 'filter="url(#shadow)"'),
                f'<line x1="{x}" y1="{y+52}" x2="{x+width}" y2="{y+52}" stroke="{LINE}" stroke-width="1.5"/>',
                f'<line x1="{x}" y1="{attr_end}" x2="{x+width}" y2="{attr_end}" stroke="{LINE}" stroke-width="1.5"/>',
                text(x + width/2, y + 27, title_value, 21, 700)]
    for index, value in enumerate(attrs):
        elements.append(text(x + 16, y + 75 + index * line_h, value, 16, 400, "start", SLATE))
    for index, value in enumerate(methods):
        elements.append(text(x + 16, attr_end + 18 + index * line_h, value, 16, 600, "start", TEAL))
    return "".join(elements)


def build_class() -> None:
    w, h = 1800, 1050
    p = base(w, h, "YojanaMitra Class Diagram")
    p += [text(900, 40, "Core domain and service classes", 28, 700)]
    p += [
        class_box(70, 80, 340, "AuthService", ["- PBKDF2-SHA256", "- sessionHours: 24"], ["+ login()", "+ logout()", "+ revokeSessions()"], AMBER),
        class_box(500, 80, 340, "AdminUserService", ["- roleGuard", "- auditWriter"], ["+ createUser()", "+ updateUser()", "+ deactivateUser()", "+ listActivity()"], AMBER),
        class_box(930, 80, 340, "EligibilityEngine", ["- operatorRegistry", "- unitResolver"], ["+ evaluate()", "+ explain()"], SKY),
        class_box(1360, 80, 340, "ReportService", ["- renderer: ReportLab"], ["+ allUsersReport()", "+ userActivityReport()", "+ applicationReport()"], AMBER),
        class_box(80, 475, 330, "Citizen", ["+ citizenId: UUID", "+ email: string", "+ role: citizen | admin", "+ active: boolean"], ["+ updateProfile()", "+ deactivate()"], MINT),
        class_box(80, 760, 330, "UserSession", ["+ token: opaque", "+ loginAt: datetime", "+ lastSeenAt: datetime", "+ logoutAt: datetime?", "+ status: SessionStatus"], ["+ touch()", "+ logout()"], PALE),
        class_box(570, 475, 340, "Application", ["+ applicationId: UUID", "+ status: ApplicationStatus", "+ formData: JSON"], ["+ changeStatus()", "+ addEvent()"], PALE),
        class_box(570, 760, 340, "Scheme", ["+ schemeCode: string", "+ name: string", "+ category: string", "+ officialUrl: URL"], ["+ publishedVersion()"], MINT),
        class_box(1100, 590, 350, "Decision", ["+ reference: ULID", "+ verdict: Verdict", "+ rulesHash: SHA256", "+ engineVersion: string"], ["+ replay()"], SKY),
    ]
    # Service dependencies.
    p += [
        path_arrow("M 240 330 V 435 H 245 V 475", True), text(260, 410, "authenticates", 15, 600, "start", SLATE),
        path_arrow("M 670 355 V 430 H 400 V 520 H 410", True), text(560, 417, "manages", 15, 600, color=SLATE),
        path_arrow("M 1100 280 V 530 H 1220 V 590", True), text(1150, 510, "produces", 15, 600, color=SLATE),
        path_arrow("M 1530 305 V 500 H 1420 V 590", True), text(1470, 478, "reads", 15, 600, color=SLATE),
    ]
    # Domain associations.
    p += [
        arrow(245, 695, 245, 760), text(278, 730, "1  owns  0..*", 15, 600, "start", SLATE),
        arrow(410, 590, 570, 590), text(490, 568, "1 to many", 15, 600, color=SLATE),
        arrow(740, 760, 740, 695), text(770, 730, "many to 1", 15, 600, "start", SLATE),
        arrow(910, 590, 1100, 690), text(1000, 610, "creates", 15, 600, color=SLATE),
        path_arrow("M 910 880 H 1010 V 760 H 1100"), text(975, 850, "versioned rules", 15, 600, color=SLATE),
    ]
    write("class_diagram", w, h, p)


def activity_node(x: int, y: int, width: int, lines: list[str], fill: str = "white") -> str:
    return rect(x - width/2, y - 34, width, 68, fill, SLATE, 18, 2, 'filter="url(#shadow)"') + multiline(x, y, lines, 17, 600, line_height=21)


def build_activity() -> None:
    w, h = 2300, 1050
    p = base(w, h, "YojanaMitra Activity Diagram with Swimlanes")
    lane_names = ["Citizen", "Next.js Client", "FastAPI Service", "AI + Rules Core", "SQLite", "Administrator"]
    lane_fills = [PALE, MINT, SKY, AMBER, "#F0FDF4", ROSE]
    lane_h = 155
    top = 75
    p.append(text(1150, 35, "Eligibility screening to application administration", 28, 700))
    for index, (name, fill) in enumerate(zip(lane_names, lane_fills)):
        y = top + index * lane_h
        p.append(f'<rect x="25" y="{y}" width="2250" height="{lane_h}" fill="{fill}" stroke="#CBD5E1" stroke-width="1.5"/>')
        p.append(f'<rect x="25" y="{y}" width="150" height="{lane_h}" fill="white" fill-opacity="0.75" stroke="#CBD5E1" stroke-width="1.5"/>')
        p.append(text(100, y + lane_h/2, name, 18, 700))
    nodes = {
        "describe": (310, top + 77, 170, ["Describe", "situation"]),
        "capture": (470, top + lane_h + 77, 170, ["Capture voice", "or text"]),
        "session": (680, top + 2*lane_h + 77, 190, ["Create session", "record consent"]),
        "extract": (900, top + 3*lane_h + 77, 190, ["Extract canonical", "facts only"]),
        "readback": (1110, top + lane_h + 77, 180, ["Display", "read-back gate"]),
        "confirm": (1310, top + 77, 180, ["Confirm or", "correct facts"]),
        "rules": (1515, top + 3*lane_h + 77, 190, ["Evaluate published", "rule version"]),
        "persist": (1705, top + 4*lane_h + 77, 175, ["Persist decision", "and reference"]),
        "result": (1885, top + lane_h + 77, 170, ["Show verdict", "and rule trace"]),
        "apply": (2060, top + 77, 170, ["Apply on", "official portal"]),
        "review": (2060, top + 5*lane_h + 55, 175, ["Review user", "application"]),
        "status": (2180, top + 5*lane_h + 118, 165, ["Update status", "and notify"]),
    }
    p += [f'<circle cx="195" cy="{top+77}" r="12" fill="{INK}"/>']
    for key, (x, y, width, lines) in nodes.items():
        fill = "#DCFCE7" if key == "persist" else ("#FEF3C7" if key == "rules" else "white")
        p.append(activity_node(x, y, width, lines, fill))
    order = ["describe", "capture", "session", "extract", "readback", "confirm", "rules", "persist", "result", "apply", "review", "status"]
    p.append(arrow(207, top+77, nodes["describe"][0]-85, nodes["describe"][1]))
    for left, right in zip(order, order[1:]):
        x1, y1, w1, _ = nodes[left]
        x2, y2, w2, _ = nodes[right]
        p.append(arrow(x1 + w1/2, y1, x2 - w2/2, y2))
    # Clarification loop.
    y_rules = nodes["rules"][1]
    p += [
        path_arrow(f"M 1515 {y_rules-34} C 1470 520, 1260 420, 1110 {nodes['readback'][1]+34}", True, "#B45309"),
        text(1360, 500, "need more information", 15, 600, color="#B45309"),
        f'<circle cx="2280" cy="{nodes["status"][1]}" r="15" fill="white" stroke="{INK}" stroke-width="3"/><circle cx="2280" cy="{nodes["status"][1]}" r="9" fill="{INK}"/>',
        arrow(nodes["status"][0]+82, nodes["status"][1], 2264, nodes["status"][1]),
    ]
    write("activity_swimlane", w, h, p)


def build_sequence() -> None:
    w, h = 1900, 1500
    p = base(w, h, "YojanaMitra Sequence Diagram")
    p.append(text(950, 35, "Eligibility decision and application-status sequence", 28, 700))
    participants = [
        (120, "Citizen"), (380, "Next.js Client"), (650, "FastAPI API"),
        (920, "Fact Extractor"), (1190, "Rules Engine"), (1460, "SQLite"), (1750, "Administrator"),
    ]
    for x, name in participants:
        p += [rect(x-90, 75, 180, 58, PALE, SLATE, 12, 2), text(x, 105, name, 18, 700),
              f'<line x1="{x}" y1="133" x2="{x}" y2="1440" stroke="#94A3B8" stroke-width="2" stroke-dasharray="8 8"/>']
    xmap = {name: x for x, name in participants}
    messages = [
        ("Citizen", "Next.js Client", "1. Speak or type situation", False),
        ("Next.js Client", "FastAPI API", "2. POST /chat/extract", False),
        ("FastAPI API", "SQLite", "3. Validate session budget and consent", False),
        ("FastAPI API", "Fact Extractor", "4. Extract closed-schema facts", False),
        ("Fact Extractor", "FastAPI API", "5. Canonical facts", True),
        ("FastAPI API", "Next.js Client", "6. Read-back facts", True),
        ("Citizen", "Next.js Client", "7. Confirm or correct", False),
        ("Next.js Client", "FastAPI API", "8. POST /screening/decide", False),
        ("FastAPI API", "Rules Engine", "9. Evaluate published rules", False),
        ("Rules Engine", "FastAPI API", "10. Verdict and outcomes", True),
        ("FastAPI API", "SQLite", "11. Store decision, facts and reference", False),
        ("FastAPI API", "Next.js Client", "12. Verdict cards and explanation", True),
        ("Citizen", "Next.js Client", "13. Apply on official portal", False),
        ("Next.js Client", "FastAPI API", "14. Record application", False),
        ("Administrator", "FastAPI API", "15. Update application status", False),
        ("FastAPI API", "SQLite", "16. Append event, audit and notification", False),
        ("FastAPI API", "Citizen", "17. Deliver notification", True),
    ]
    y = 185
    for source, target, label, dashed in messages:
        x1, x2 = xmap[source], xmap[target]
        p.append(arrow(x1, y, x2, y, dashed))
        p.append(text((x1+x2)/2, y-18, label, 15, 600, color=INK))
        y += 70
    p += [
        rect(635, 170, 30, 1100, "#DBEAFE", BLUE, 6, 1),
        rect(365, 170, 30, 900, "#ECFDF5", TEAL, 6, 1),
        text(950, 1415, "Dashed arrows indicate responses or asynchronous delivery.", 16, 500, color=SLATE),
    ]
    write("sequence_diagram", w, h, p)


def state_node(x: int, y: int, width: int, label: str, fill: str, stroke: str = SLATE) -> str:
    return rect(x-width/2, y-38, width, 76, fill, stroke, 24, 2, 'filter="url(#shadow)"') + text(x, y, label, 19, 700)


def build_state() -> None:
    w, h = 1850, 720
    p = base(w, h, "YojanaMitra Application State Chart")
    p.append(text(925, 40, "Scheme application lifecycle", 28, 700))
    p += [
        f'<circle cx="75" cy="300" r="14" fill="{INK}"/>',
        state_node(250, 300, 180, "STARTED", PALE),
        state_node(560, 300, 260, "DOCUMENTS_READY", SKY),
        state_node(900, 300, 200, "SUBMITTED", "#FEF3C7"),
        state_node(1230, 180, 190, "APPROVED", "#DCFCE7", TEAL),
        state_node(1230, 420, 190, "REJECTED", "#FFE4E6", "#BE123C"),
        state_node(1550, 300, 180, "CLOSED", "#E2E8F0"),
        f'<circle cx="1770" cy="300" r="18" fill="white" stroke="{INK}" stroke-width="3"/><circle cx="1770" cy="300" r="11" fill="{INK}"/>',
        arrow(89, 300, 160, 300), text(125, 278, "citizen applies", 15, 600),
        arrow(340, 300, 430, 300), text(385, 278, "form completed", 15, 600),
        arrow(690, 300, 800, 300), text(745, 278, "portal submission", 15, 600),
        arrow(1000, 280, 1135, 190), text(1070, 210, "admin approves", 15, 600, color=TEAL),
        arrow(1000, 320, 1135, 410), text(1070, 390, "admin rejects", 15, 600, color="#BE123C"),
        arrow(1325, 180, 1460, 270), text(1395, 205, "archive", 15, 600),
        arrow(1325, 420, 1460, 330), text(1395, 395, "archive", 15, 600),
        arrow(1640, 300, 1750, 300),
        path_arrow("M 250 338 V 580 H 1550 V 338"), text(900, 605, "administrator may close an in-progress application", 16, 600, color=SLATE),
        path_arrow("M 560 338 V 520 H 1510 V 338"),
        path_arrow("M 900 338 V 460 H 1470 V 338"),
    ]
    write("state_chart", w, h, p)


if __name__ == "__main__":
    build_use_case()
    build_class()
    build_activity()
    build_sequence()
    build_state()
    print("polished diagrams written to", OUT)
