#!/usr/bin/env python3
"""Generate the five UML diagrams required by the submission index."""

from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "build" / "submission" / "diagrams"
OUT.mkdir(parents=True, exist_ok=True)

NAVY = "#0F172A"
TEAL = "#155A58"
BLUE = "#0369A1"
MINT = "#EFF8F7"
PALE = "#F8FAFC"
AMBER = "#B45309"
ROSE = "#BE123C"
SLATE = "#475569"


def render(name: str, body: str, rankdir: str = "LR") -> None:
    dot = f'''digraph G {{
      graph [rankdir={rankdir}, splines=ortho, bgcolor="white", pad=0.35,
             nodesep=0.42, ranksep=0.72, fontname="Helvetica"];
      node [fontname="Helvetica", fontsize=11, color="{SLATE}", fontcolor="{NAVY}"];
      edge [fontname="Helvetica", fontsize=9, color="{SLATE}", fontcolor="{SLATE}", arrowsize=0.75];
      {body}
    }}'''
    src = OUT / f"{name}.dot"
    png = OUT / f"{name}.png"
    src.write_text(dot)
    subprocess.run(["dot", "-Tpng", "-Gdpi=180", str(src), "-o", str(png)], check=True)
    print("rendered", png)


# 1. Use Case Diagram
render("use_case", f'''
  subgraph cluster_system {{
    label="YojanaMitra System"; style="rounded"; color="#94A3B8"; fontsize=14;
    uc_browse [label="Browse verified schemes", shape=ellipse, style=filled, fillcolor="{MINT}"];
    uc_screen [label="Screen eligibility\n(voice or text)", shape=ellipse, style=filled, fillcolor="{MINT}"];
    uc_confirm [label="Confirm extracted facts", shape=ellipse, style=filled, fillcolor="{PALE}"];
    uc_apply [label="Apply on official portal", shape=ellipse, style=filled, fillcolor="{MINT}"];
    uc_track [label="Track application status", shape=ellipse, style=filled, fillcolor="{MINT}"];
    uc_profile [label="Manage profile and privacy", shape=ellipse, style=filled, fillcolor="{PALE}"];
    uc_users [label="Create, edit, deactivate\nand reactivate users", shape=ellipse, style=filled, fillcolor="#FEF3C7"];
    uc_sessions [label="Inspect login / logout\nsession history", shape=ellipse, style=filled, fillcolor="#FEF3C7"];
    uc_userapps [label="Inspect user-wise applications\nand update status", shape=ellipse, style=filled, fillcolor="#FEF3C7"];
    uc_schemes [label="Manage scheme catalogue\nand rule versions", shape=ellipse, style=filled, fillcolor="#FEF3C7"];
    uc_notify [label="Send notifications", shape=ellipse, style=filled, fillcolor="#FEF3C7"];
    uc_replay [label="Replay audited decisions", shape=ellipse, style=filled, fillcolor="#FEF3C7"];
    uc_report [label="Download programme and\nuser-wise PDF reports", shape=ellipse, style=filled, fillcolor="#FEF3C7"];
  }}
  guest [label="Guest", shape=box, style="rounded,filled", fillcolor="white"];
  citizen [label="Citizen", shape=box, style="rounded,filled", fillcolor="white"];
  admin [label="Administrator", shape=box, style="rounded,filled", fillcolor="white"];
  dept [label="Government\nDepartment Portal", shape=box, style="rounded,dashed,filled", fillcolor="#F3E8FF"];
  guest -> uc_browse; guest -> uc_screen;
  citizen -> uc_browse; citizen -> uc_screen; citizen -> uc_apply; citizen -> uc_track; citizen -> uc_profile;
  admin -> uc_users; admin -> uc_sessions; admin -> uc_userapps; admin -> uc_schemes;
  admin -> uc_notify; admin -> uc_replay; admin -> uc_report;
  uc_screen -> uc_confirm [label="<<include>>", style=dashed, color="{BLUE}"];
  uc_apply -> dept [label="official hand-off", style=dashed, color="#7C3AED"];
  uc_users -> uc_sessions [label="<<include>>", style=dashed, color="{BLUE}"];
  uc_users -> uc_userapps [label="<<include>>", style=dashed, color="{BLUE}"];
''')


# 2. Class Diagram
render("class_diagram", rf'''
  node [shape=record, style=filled, fillcolor="white"];
  citizen [label="{{Citizen|citizen_id: UUID\lemail: str\lrole: citizen/admin\lactive: bool\l|updateProfile()\ldeactivate()\l}}", fillcolor="{MINT}"];
  session [label="{{UserSession|token: opaque\llogin_at: datetime\llast_seen_at: datetime\llogout_at: datetime?\lstatus: active/expired/signed_out\l|touch()\llogout()\l}}"];
  scheme [label="{{Scheme|scheme_code: str\lname: str\lcategory: str\lofficial_url: URL\l|publishedVersion()\l}}", fillcolor="{MINT}"];
  application [label="{{Application|application_id: UUID\lstatus: ApplicationStatus\lform_data: JSON\l|changeStatus()\laddEvent()\l}}"];
  decision [label="{{Decision|reference: ULID\lverdict: Verdict\lrules_hash: SHA256\lengine_version: str\l|replay()\l}}"];
  auth [label="{{AuthService|PBKDF2-SHA256\l24-hour sessions\l|login()\llogout()\lrevokeSessions()\l}}", fillcolor="#FEF3C7"];
  engine [label="{{EligibilityEngine|operator registry\lunit resolver\l|evaluate()\lexplain()\l}}", fillcolor="#DBEAFE"];
  useradmin [label="{{AdminUserService|role guard\laudit writer\l|createUser()\lupdateUser()\ldeactivateUser()\llistActivity()\l}}", fillcolor="#FEF3C7"];
  reports [label="{{ReportService|ReportLab PDF\l|allUsersReport()\luserActivityReport()\lapplicationReport()\l}}", fillcolor="#FEF3C7"];
  citizen -> session [label="1 to many", arrowhead=diamond];
  citizen -> application [label="1 to many"];
  scheme -> application [label="1 to many"];
  scheme -> decision [label="versioned rules"];
  citizen -> decision [label="0 to many"];
  auth -> session [label="creates / closes", style=dashed];
  engine -> decision [label="produces", style=dashed];
  useradmin -> citizen [label="manages", style=dashed];
  useradmin -> application [label="updates", style=dashed];
  reports -> citizen [label="reads", style=dashed];
  reports -> session [label="reads", style=dashed];
  reports -> application [label="reads", style=dashed];
''')


# 3. Activity Diagram with swimlane-style clusters
render("activity_swimlane", f'''
  graph [rankdir=TB, splines=polyline];
  start [shape=circle, label="", width=0.18, style=filled, fillcolor="{NAVY}"];
  finish [shape=doublecircle, label="", width=0.20, style=filled, fillcolor="{NAVY}"];
  subgraph cluster_citizen {{ label="Citizen"; style="rounded,filled"; color="#CBD5E1"; fillcolor="#F8FAFC";
    describe [label="Describe situation", shape=box, style="rounded,filled", fillcolor="white"];
    confirm [label="Confirm or correct facts", shape=box, style="rounded,filled", fillcolor="white"];
    apply [label="Apply on official portal", shape=box, style="rounded,filled", fillcolor="white"];
  }}
  subgraph cluster_ui {{ label="Next.js Client"; style="rounded,filled"; color="#CBD5E1"; fillcolor="#F0FDFA";
    capture [label="Capture voice / text", shape=box, style="rounded,filled", fillcolor="white"];
    readback [label="Display read-back gate", shape=box, style="rounded,filled", fillcolor="white"];
    result [label="Show verdict and rule trace", shape=box, style="rounded,filled", fillcolor="white"];
  }}
  subgraph cluster_api {{ label="FastAPI Service"; style="rounded,filled"; color="#CBD5E1"; fillcolor="#EFF6FF";
    consent [label="Create session and record consent", shape=box, style="rounded,filled", fillcolor="white"];
    extract [label="Extract canonical facts", shape=box, style="rounded,filled", fillcolor="white"];
    decide [label="Validate confirmed facts", shape=box, style="rounded,filled", fillcolor="white"];
    persist [label="Persist decision and reference", shape=cylinder, style=filled, fillcolor="#DCFCE7"];
  }}
  subgraph cluster_core {{ label="AI + Deterministic Core"; style="rounded,filled"; color="#CBD5E1"; fillcolor="#FFFBEB";
    ai [label="Gemini or offline extractor\n(facts only)", shape=box, style="rounded,filled", fillcolor="white"];
    engine [label="Rules engine evaluates\npublished rule version", shape=box, style="rounded,filled", fillcolor="white"];
    verdict [label="Verdict?", shape=diamond, style=filled, fillcolor="#FEF3C7"];
  }}
  subgraph cluster_admin {{ label="Administrator"; style="rounded,filled"; color="#CBD5E1"; fillcolor="#FFF1F2";
    review [label="Review user application", shape=box, style="rounded,filled", fillcolor="white"];
    status [label="Update status and notify", shape=box, style="rounded,filled", fillcolor="white"];
  }}
  start -> describe -> capture -> consent -> extract -> ai -> readback -> confirm -> decide -> engine -> verdict;
  verdict -> readback [label="Need information", color="{AMBER}"];
  verdict -> persist [label="Eligible / likely / not eligible", color="{TEAL}"];
  persist -> result -> apply -> review -> status -> finish;
''', rankdir="TB")


# 4. Sequence Diagram (Graphviz representation)
render("sequence_diagram", f'''
  node [shape=box, style="rounded,filled", fillcolor="{PALE}"];
  citizen [label="Citizen"];
  web [label="Next.js Client"];
  api [label="FastAPI API"];
  extract [label="Fact Extractor"];
  engine [label="Rules Engine"];
  db [label="SQLite", shape=cylinder, fillcolor="#DCFCE7"];
  admin [label="Administrator"];
  citizen -> web [label="1. Speak or type situation"];
  web -> api [label="2. POST /chat/extract"];
  api -> db [label="3. Validate session budget + consent"];
  api -> extract [label="4. Extract closed fact schema"];
  extract -> api [label="5. Canonical facts only", style=dashed];
  api -> web [label="6. Read-back facts", style=dashed];
  citizen -> web [label="7. Confirm / correct"];
  web -> api [label="8. POST /screening/decide"];
  api -> engine [label="9. Evaluate published rules"];
  engine -> api [label="10. Verdict + outcomes", style=dashed];
  api -> db [label="11. Store decision + facts + reference"];
  api -> web [label="12. Verdict cards + explanation", style=dashed];
  citizen -> web [label="13. Apply on official portal"];
  web -> api [label="14. Record application"];
  admin -> api [label="15. Update application status"];
  api -> db [label="16. Append event, audit and notification"];
  api -> citizen [label="17. Notification", style=dashed];
  {{rank=same; citizen; web; api; extract; engine; db; admin;}}
''', rankdir="TB")


# 5. State Chart Diagram
render("state_chart", f'''
  node [shape=box, style="rounded,filled", fillcolor="white"];
  start [shape=circle, label="", width=0.18, style=filled, fillcolor="{NAVY}"];
  started [label="STARTED", fillcolor="{PALE}"];
  docs [label="DOCUMENTS_READY", fillcolor="#DBEAFE"];
  submitted [label="SUBMITTED", fillcolor="#FEF3C7"];
  approved [label="APPROVED", fillcolor="#DCFCE7", color="{TEAL}"];
  rejected [label="REJECTED", fillcolor="#FFE4E6", color="{ROSE}"];
  closed [label="CLOSED", fillcolor="#E2E8F0"];
  end [shape=doublecircle, label="", width=0.20, style=filled, fillcolor="{NAVY}"];
  start -> started [label="citizen applies"];
  started -> docs [label="form details completed"];
  docs -> submitted [label="citizen marks portal submission"];
  submitted -> approved [label="admin approves", color="{TEAL}"];
  submitted -> rejected [label="admin rejects", color="{ROSE}"];
  approved -> closed [label="case archived"];
  rejected -> closed [label="case archived"];
  started -> closed [label="cancel / close"];
  docs -> closed [label="cancel / close"];
  closed -> end;
''', rankdir="LR")

print("submission diagrams written to", OUT)
