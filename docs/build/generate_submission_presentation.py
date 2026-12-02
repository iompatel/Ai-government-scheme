#!/usr/bin/env python3
"""Generate the HTML slide deck and companion presentation PDF."""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "docs" / "build" / "submission"
HTML_PATH = OUT_DIR / "YojanaMitra_Presentation.html"
PDF_PATH = OUT_DIR / "YojanaMitra_Presentation.pdf"


HTML = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>YojanaMitra — Project Presentation</title>
<style>
  :root {
    --ink:#0f172a; --slate:#475569; --muted:#64748b; --line:#cbd5e1;
    --teal:#155a58; --blue:#0369a1; --mint:#eff8f7; --paper:#f8fafc;
    --amber:#b45309; --rose:#be123c; --white:#fff;
  }
  * { box-sizing:border-box; }
  html, body { margin:0; background:#dbe2e8; color:var(--ink); font-family:Arial,Helvetica,sans-serif; }
  body { overflow-x:hidden; }
  .deck { width:1280px; margin:0 auto; }
  .slide {
    position:relative; width:1280px; height:720px; padding:44px 54px 40px;
    background:#fff; overflow:hidden; page-break-after:always;
    display:flex; flex-direction:column;
  }
  .slide::before { content:""; position:absolute; left:0; right:0; top:0; height:5px; background:var(--ink); }
  .slide::after { content:""; position:absolute; left:0; top:5px; width:33.333%; height:3px; background:#f59e0b; box-shadow:853px 0 #16a34a; }
  .slide.dark { background:linear-gradient(135deg,#0f172a 0%,#102335 62%,#155a58 150%); color:#fff; }
  .slide.dark::before, .slide.dark::after { display:none; }
  h1 { font-size:58px; line-height:1.02; letter-spacing:-2.1px; margin:0; }
  h2 { font-size:34px; line-height:1.08; letter-spacing:-1px; margin:0 0 7px; }
  h3 { font-size:20px; margin:0; }
  p { margin:0; }
  .eyebrow { font-size:13px; text-transform:uppercase; letter-spacing:2.4px; color:#4fc4bd; font-weight:800; margin-bottom:13px; }
  .subtitle { font-size:19px; line-height:1.45; color:var(--muted); max-width:930px; }
  .dark .subtitle { color:#cbd5e1; }
  .rule { width:68px; height:4px; background:var(--teal); border-radius:5px; margin:16px 0 20px; }
  .footer { position:absolute; left:54px; right:54px; bottom:16px; display:flex; justify-content:space-between; font-size:11px; color:#94a3b8; }
  .dark .footer { color:#94a3b8; }
  .content { flex:1; min-height:0; margin-top:20px; }
  .grid { display:grid; gap:16px; }
  .grid-2 { grid-template-columns:repeat(2,1fr); }
  .grid-3 { grid-template-columns:repeat(3,1fr); }
  .grid-4 { grid-template-columns:repeat(4,1fr); }
  .card { background:#fff; border:1px solid var(--line); border-radius:16px; padding:18px; box-shadow:0 6px 20px rgba(15,23,42,.06); }
  .card.soft { background:var(--paper); box-shadow:none; }
  .card.mint { background:var(--mint); border-color:#b8dbd7; box-shadow:none; }
  .card.amber { background:#fffbeb; border-color:#fde68a; box-shadow:none; }
  .card h3 { margin-bottom:8px; }
  .card p, .card li { font-size:16px; line-height:1.42; color:var(--slate); }
  .metrics { display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin-top:25px; }
  .metric { border:1px solid rgba(255,255,255,.18); border-radius:15px; padding:17px; background:rgba(255,255,255,.06); }
  .metric strong { display:block; font-size:32px; color:#fff; }
  .metric span { display:block; font-size:13px; color:#a9c7cf; margin-top:3px; }
  .pill { display:inline-flex; padding:6px 10px; border-radius:999px; background:var(--mint); color:var(--teal); font-weight:700; font-size:13px; }
  .architecture { display:grid; grid-template-columns:170px 1fr; gap:9px 13px; align-items:stretch; }
  .architecture .label { display:flex; align-items:center; font-weight:800; color:var(--teal); font-size:16px; }
  .architecture .layer { border-radius:12px; border:1px solid var(--line); padding:12px 16px; background:var(--paper); display:flex; justify-content:space-between; align-items:center; gap:14px; }
  .architecture .layer b { font-size:16px; }
  .architecture .layer span { color:var(--slate); font-size:14px; text-align:right; }
  .diagram { flex:1; min-height:0; display:flex; align-items:center; justify-content:center; margin-top:8px; }
  .diagram img { display:block; max-width:100%; max-height:560px; object-fit:contain; }
  .diagram-note { font-size:13px; color:var(--muted); text-align:center; margin-top:4px; }
  .table { width:100%; border-collapse:collapse; font-size:14px; }
  .table th { background:var(--ink); color:#fff; text-align:left; padding:10px 11px; }
  .table td { border:1px solid var(--line); padding:9px 11px; color:var(--slate); vertical-align:top; }
  .table tr:nth-child(even) td { background:var(--paper); }
  .domain-map { display:grid; grid-template-columns:repeat(4,1fr); gap:13px; }
  .domain-map .card { padding:15px; min-height:116px; }
  .domain-map h3 { color:var(--teal); font-size:17px; }
  .domain-map p { font-size:13px; }
  .screen-grid { display:grid; gap:13px; min-height:0; }
  .screen-grid.two { grid-template-columns:repeat(2,1fr); }
  .screen-grid.three { grid-template-columns:repeat(3,1fr); }
  .screen-grid.four { grid-template-columns:repeat(2,1fr); grid-template-rows:repeat(2,1fr); }
  .shot { min-width:0; min-height:0; border:1px solid var(--line); border-radius:13px; background:#fff; overflow:hidden; box-shadow:0 5px 16px rgba(15,23,42,.06); display:flex; flex-direction:column; }
  .shot img { width:100%; height:100%; min-height:0; object-fit:contain; background:#f8fafc; }
  .shot .meta { padding:8px 10px 9px; border-top:1px solid #e2e8f0; }
  .shot .meta b { display:block; font-size:13px; }
  .shot .url { display:block; color:var(--blue); font-size:10px; margin-top:3px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .screen-grid.three .shot img { height:360px; }
  .screen-grid.two .shot img { height:410px; }
  .screen-grid.four .shot img { height:210px; }
  .hero-shot { display:grid; grid-template-columns:1.32fr .68fr; gap:14px; min-height:0; }
  .hero-shot .primary img { height:455px; }
  .hero-shot .side { display:grid; grid-template-rows:repeat(3,1fr); gap:12px; min-height:0; }
  .hero-shot .side img { height:125px; }
  .reports { display:grid; grid-template-columns:repeat(4,1fr); gap:14px; height:500px; }
  .report { border:1px solid var(--line); border-radius:13px; overflow:hidden; display:flex; flex-direction:column; }
  .report img { width:100%; flex:1; min-height:0; object-fit:contain; background:#f8fafc; }
  .report .meta { padding:9px 10px; border-top:1px solid var(--line); }
  .report b { font-size:13px; }
  .report .url { color:var(--blue); font-size:9px; display:block; margin-top:3px; }
  .refs { columns:2; column-gap:34px; margin-top:14px; }
  .ref { break-inside:avoid; border-left:3px solid #b8dbd7; padding:0 0 0 12px; margin:0 0 12px; }
  .ref b { font-size:14px; }
  .ref span { display:block; color:var(--blue); font-size:11px; margin-top:3px; }
  .note { border-radius:12px; padding:12px 15px; background:var(--paper); border:1px solid var(--line); color:var(--slate); font-size:14px; line-height:1.45; }
  .cover-mark { width:78px; height:78px; border-radius:20px; background:#fff; color:var(--ink); display:grid; place-items:center; font-size:36px; margin-bottom:30px; }
  .cover-id { margin-top:28px; display:inline-flex; gap:20px; align-items:center; padding:12px 16px; border:1px solid rgba(255,255,255,.2); border-radius:13px; background:rgba(255,255,255,.05); font-size:14px; color:#cbd5e1; }
  .cover-id strong { color:#fff; }
  @media print {
    @page { size:13.333333in 7.5in; margin:0; }
    html,body { background:#fff; }
    .deck { margin:0; }
    .slide { break-after:page; page-break-after:always; }
  }
</style>
</head>
<body>
<main class="deck">

<section class="slide dark">
  <div style="margin:auto 0;max-width:1000px">
    <div class="cover-mark" aria-label="Government building"><svg width="46" height="46" viewBox="0 0 46 46" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M6 17 23 7l17 10H6Z"/><path d="M9 38h28M7 42h32M12 17v21M20 17v21M28 17v21M36 17v21"/></svg></div>
    <div class="eyebrow">Project presentation</div>
    <h1>YojanaMitra</h1>
    <p class="subtitle" style="font-size:25px;margin-top:18px;max-width:970px">AI-assisted government scheme eligibility, application tracking and accountable administration.</p>
    <div class="cover-id"><span>Release</span><strong>v3.0.0</strong><span>30 October 2026</span></div>
  </div>
</section>

<section class="slide">
  <div class="eyebrow">2 · Brief of system</div><h2>From a citizen's situation to an explainable next step</h2><div class="rule"></div>
  <div class="content grid grid-2">
    <div class="card mint">
      <h3>Citizen service</h3>
      <p>Voice or text in English, Hindi or Gujarati becomes a small, closed fact set. The citizen confirms every fact before deterministic screening begins.</p>
    </div>
    <div class="card amber">
      <h3>Department console</h3>
      <p>Administrators manage accounts, sessions, schemes, applications, notifications, decision replay and downloadable PDF reports.</p>
    </div>
    <div class="card soft">
      <h3>Trust boundary</h3>
      <p>AI extracts facts and writes grounded guidance; it never decides eligibility. A versioned pure-Python rules engine owns every verdict.</p>
    </div>
    <div class="card soft">
      <h3>Official hand-off</h3>
      <p>YojanaMitra screens and assists. Final legal submission, verification and approval remain with the responsible government department.</p>
    </div>
  </div>
  <div class="metrics" style="margin-top:16px">
    <div class="metric" style="background:#0f172a"><strong>23</strong><span>Supported states</span></div>
    <div class="metric" style="background:#0f172a"><strong>12</strong><span>Seeded schemes</span></div>
    <div class="metric" style="background:#0f172a"><strong>3</strong><span>Interface languages</span></div>
    <div class="metric" style="background:#0f172a"><strong>23</strong><span>Database tables</span></div>
  </div>
</section>

<section class="slide">
  <div class="eyebrow">2 · Brief of system</div><h2>Architecture designed for traceability</h2><p class="subtitle">Every layer has a narrow responsibility and a visible audit boundary.</p>
  <div class="content architecture">
    <div class="label">Experience</div><div class="layer"><b>Next.js 16 · React · TypeScript</b><span>Citizen UI, admin UI, multilingual interaction, accessibility</span></div>
    <div class="label">API & policy</div><div class="layer"><b>FastAPI · Pydantic v2</b><span>Strict validation, role guards, rate limits, orchestration</span></div>
    <div class="label">AI assistance</div><div class="layer"><b>Gemini + offline fallback</b><span>Canonical fact extraction and catalogue-grounded chat only</span></div>
    <div class="label">Decision core</div><div class="layer"><b>Pure Python · Decimal</b><span>Closed operators, unit conversion, versioned deterministic verdicts</span></div>
    <div class="label">Data & audit</div><div class="layer"><b>SQLite · 23 tables</b><span>Consent, rules, decisions, applications, sessions, notifications</span></div>
    <div class="label">Output & proof</div><div class="layer"><b>ReportLab · Playwright</b><span>Printable PDFs, browser verification and current screenshots</span></div>
  </div>
  <div class="note" style="margin-top:14px"><b>Security:</b> PBKDF2 passwords · opaque 24-hour sessions · admin-only endpoints · soft account deactivation · immutable logout history · replayable decision references.</div>
</section>

<section class="slide">
  <div class="eyebrow">3.1 · UML</div><h2>Use Case Diagram</h2>
  <div class="diagram"><img src="diagrams/use_case.png" alt="Use case diagram" /></div>
  <div class="diagram-note">Guest, citizen, administrator and external department-portal responsibilities.</div>
</section>

<section class="slide">
  <div class="eyebrow">3.2 · UML</div><h2>Class Diagram</h2>
  <div class="diagram"><img src="diagrams/class_diagram.png" alt="Class diagram" /></div>
  <div class="diagram-note">Domain models and coordinating services for authentication, administration, eligibility and reporting.</div>
</section>

<section class="slide">
  <div class="eyebrow">3.3 · UML</div><h2>Activity Diagram (Swimlane)</h2>
  <div class="diagram"><img src="diagrams/activity_swimlane.png" alt="Activity diagram" /></div>
  <div class="diagram-note">Responsibility transfer from citizen input to an administered application status.</div>
</section>

<section class="slide">
  <div class="eyebrow">3.4 · UML</div><h2>Sequence Diagram</h2>
  <div class="diagram"><img src="diagrams/sequence_diagram.png" alt="Sequence diagram" /></div>
  <div class="diagram-note">Chronology across citizen, client, API, extractor, rules engine, database and administrator.</div>
</section>

<section class="slide">
  <div class="eyebrow">3.5 · UML</div><h2>State Chart Diagram</h2>
  <div class="diagram"><img src="diagrams/state_chart.png" alt="State chart" /></div>
  <div class="diagram-note">Tracked application states from creation through approval/rejection and closure.</div>
</section>

<section class="slide">
  <div class="eyebrow">4 · Data dictionary</div><h2>23-table relational model</h2><p class="subtitle">SQLite foreign keys, constraints and versioning keep operational data separate from audit-bearing data.</p>
  <div class="content domain-map">
    <div class="card mint"><h3>Identity & access</h3><p>citizen<br>user_session<br>anon_session</p></div>
    <div class="card mint"><h3>Consent & privacy</h3><p>consent_notice<br>consent_record<br>erasure_request</p></div>
    <div class="card"><h3>Scheme governance</h3><p>scheme<br>scheme_version<br>scheme_form_field</p></div>
    <div class="card"><h3>Rules model</h3><p>rule_group<br>rule<br>rule_operator<br>fact_schema</p></div>
    <div class="card"><h3>Geography & units</h3><p>state_ut<br>state_alias<br>land_unit</p></div>
    <div class="card"><h3>Decision audit</h3><p>decision<br>decision_facts<br>replay_result</p></div>
    <div class="card amber"><h3>Applications</h3><p>application<br>application_event</p></div>
    <div class="card amber"><h3>Administration</h3><p>admin_action_log<br>notification</p></div>
  </div>
  <div class="note" style="margin-top:14px">The complete field-level dictionary—types, keys, constraints and descriptions—is included in <b>docs/YojanaMitra_Project_Documentation.pdf</b>.</div>
</section>

<section class="slide">
  <div class="eyebrow">4 · Data dictionary</div><h2>Audit-friendly data separation</h2>
  <div class="content">
    <table class="table">
      <thead><tr><th>Relationship</th><th>Design purpose</th><th>Integrity behaviour</th></tr></thead>
      <tbody>
        <tr><td>citizen → user_session</td><td>Named login, last-seen and logout history</td><td>Tokens stay secret; admin sees only hashed fingerprint and timestamps</td></tr>
        <tr><td>citizen → application → scheme</td><td>User-wise application and status reporting</td><td>One application per citizen/scheme; events are append-only</td></tr>
        <tr><td>scheme → scheme_version → rules</td><td>Policy changes without rewriting history</td><td>Published/draft/superseded lifecycle and rule SHA-256</td></tr>
        <tr><td>decision → decision_facts</td><td>Replay envelope separated from purgeable raw facts</td><td>Erasure removes sensitive facts without falsifying audit metadata</td></tr>
        <tr><td>citizen/anon_session → consent_record</td><td>Purpose-bound proof for named or anonymous use</td><td>Exactly one identity source is required</td></tr>
        <tr><td>admin_action_log</td><td>Privileged change trace</td><td>Actor, target, before/after state and request ID are retained</td></tr>
      </tbody>
    </table>
  </div>
  <div class="grid grid-3" style="margin-top:15px">
    <div class="card soft"><h3>Soft delete</h3><p>Account deactivation revokes sessions while preserving applications and audit history.</p></div>
    <div class="card soft"><h3>Replay proof</h3><p>Engine, operator, unit-table and rule versions are pinned to every decision.</p></div>
    <div class="card soft"><h3>DPDP erasure</h3><p>Raw facts can be purged independently of lawful statistical and audit metadata.</p></div>
  </div>
</section>

<section class="slide">
  <div class="eyebrow">5.1 · Admin screenshots</div><h2>User administration and activity</h2>
  <div class="content hero-shot">
    <div class="shot primary"><img src="screenshots/admin-01-users.png" alt="Users dashboard"/><div class="meta"><b>Users and activity</b><span class="url">http://localhost:3000/admin · Users</span></div></div>
    <div class="side">
      <div class="shot"><img src="screenshots/admin-02-create-user.png" alt="Create user"/><div class="meta"><b>Create user</b><span class="url">/admin · Users → Create user</span></div></div>
      <div class="shot"><img src="screenshots/admin-03-user-detail-applications.png" alt="User applications"/><div class="meta"><b>User applications</b><span class="url">/admin · Users → View</span></div></div>
      <div class="shot"><img src="screenshots/admin-04-user-detail-sessions.png" alt="Session history"/><div class="meta"><b>Login/logout sessions</b><span class="url">/admin · Users → View → Sessions</span></div></div>
    </div>
  </div>
</section>

<section class="slide">
  <div class="eyebrow">5.1 · Admin screenshots</div><h2>Operational administration</h2>
  <div class="content screen-grid three">
    <div class="shot"><img src="screenshots/admin-05-schemes.png"/><div class="meta"><b>Scheme management</b><span class="url">http://localhost:3000/admin · Schemes</span></div></div>
    <div class="shot"><img src="screenshots/admin-06-applications.png"/><div class="meta"><b>All applications</b><span class="url">http://localhost:3000/admin · Applications</span></div></div>
    <div class="shot"><img src="screenshots/admin-07-notifications.png"/><div class="meta"><b>Notification centre</b><span class="url">http://localhost:3000/admin · Notifications</span></div></div>
  </div>
</section>

<section class="slide">
  <div class="eyebrow">5.1 · Admin screenshots</div><h2>Audit and administrator profile</h2>
  <div class="content screen-grid two">
    <div class="shot"><img src="screenshots/admin-08-audit.png"/><div class="meta"><b>Decision replay</b><span class="url">http://localhost:3000/admin · Audit</span></div></div>
    <div class="shot"><img src="screenshots/admin-09-profile.png"/><div class="meta"><b>Administrator profile</b><span class="url">http://localhost:3000/admin · Profile</span></div></div>
  </div>
</section>

<section class="slide">
  <div class="eyebrow">5.2 · Client screenshots</div><h2>Eligibility journey</h2>
  <div class="content screen-grid four">
    <div class="shot"><img src="screenshots/client-01-home.png"/><div class="meta"><b>Home</b><span class="url">http://localhost:3000/</span></div></div>
    <div class="shot"><img src="screenshots/client-02-readback.png"/><div class="meta"><b>Confirm facts</b><span class="url">/ · confirmation state</span></div></div>
    <div class="shot"><img src="screenshots/client-03-results.png"/><div class="meta"><b>Results</b><span class="url">/ · result state</span></div></div>
    <div class="shot"><img src="screenshots/client-04-ai-assistant.png"/><div class="meta"><b>Grounded assistant</b><span class="url">/ · Ask YojanaMitra</span></div></div>
  </div>
</section>

<section class="slide">
  <div class="eyebrow">5.2 · Client screenshots</div><h2>Discovery and account access</h2>
  <div class="content screen-grid three">
    <div class="shot"><img src="screenshots/client-05-schemes.png"/><div class="meta"><b>Scheme catalogue</b><span class="url">http://localhost:3000/schemes</span></div></div>
    <div class="shot"><img src="screenshots/client-06-login.png"/><div class="meta"><b>Sign in</b><span class="url">http://localhost:3000/login</span></div></div>
    <div class="shot"><img src="screenshots/client-07-register.png"/><div class="meta"><b>Citizen registration</b><span class="url">/login · Create account</span></div></div>
  </div>
</section>

<section class="slide">
  <div class="eyebrow">5.2 · Client screenshots</div><h2>Application journey</h2>
  <div class="content screen-grid three">
    <div class="shot"><img src="screenshots/client-08-my-applications.png"/><div class="meta"><b>My applications</b><span class="url">http://localhost:3000/schemes · signed in</span></div></div>
    <div class="shot"><img src="screenshots/client-09-application-assistant.png"/><div class="meta"><b>Application assistant</b><span class="url">/schemes · application assistant</span></div></div>
    <div class="shot"><img src="screenshots/client-10-apply-modal.png"/><div class="meta"><b>Official portal hand-off</b><span class="url">/schemes · Apply</span></div></div>
  </div>
</section>

<section class="slide">
  <div class="eyebrow">5.2 · Client screenshots</div><h2>Profile, privacy and notifications</h2>
  <div class="content screen-grid three">
    <div class="shot"><img src="screenshots/client-11-profile.png"/><div class="meta"><b>Citizen profile</b><span class="url">http://localhost:3000/profile</span></div></div>
    <div class="shot"><img src="screenshots/client-12-privacy.png"/><div class="meta"><b>Privacy and erasure</b><span class="url">/profile · Settings → Privacy</span></div></div>
    <div class="shot"><img src="screenshots/client-13-notifications.png"/><div class="meta"><b>Notification feed</b><span class="url">/schemes · Notifications</span></div></div>
  </div>
</section>

<section class="slide">
  <div class="eyebrow">6 · Reports</div><h2>Printable administrator-only PDF exports</h2>
  <div class="content reports">
    <div class="report"><img src="report-previews/yojanamitra-schemes-report.png"/><div class="meta"><b>Scheme catalogue</b><span class="url">/api/v1/admin/reports/pdf?type=schemes</span></div></div>
    <div class="report"><img src="report-previews/yojanamitra-applications-report.png"/><div class="meta"><b>Applications</b><span class="url">/api/v1/admin/reports/pdf?type=applications</span></div></div>
    <div class="report"><img src="report-previews/yojanamitra-users-report.png"/><div class="meta"><b>User accounts</b><span class="url">/api/v1/admin/reports/pdf?type=users</span></div></div>
    <div class="report"><img src="report-previews/yojanamitra-user-vikram-chaudhary.png"/><div class="meta"><b>User-wise activity</b><span class="url">/api/v1/admin/users/{user_id}/report.pdf</span></div></div>
  </div>
  <div class="note" style="margin-top:12px">Individual reports include profile, scheme application status and login/logout session history without exposing bearer tokens.</div>
</section>

<section class="slide dark">
  <div class="eyebrow">7 · References</div><h2 style="font-size:42px">Standards and authoritative sources</h2>
  <div class="refs" style="margin-top:28px">
    <div class="ref"><b>Next.js / React / TypeScript</b><span>nextjs.org/docs · react.dev · typescriptlang.org/docs</span></div>
    <div class="ref"><b>FastAPI and Pydantic</b><span>fastapi.tiangolo.com · docs.pydantic.dev</span></div>
    <div class="ref"><b>SQLite</b><span>sqlite.org/docs.html</span></div>
    <div class="ref"><b>ReportLab and Playwright</b><span>docs.reportlab.com · playwright.dev/python</span></div>
    <div class="ref"><b>Google Gemini API</b><span>ai.google.dev/gemini-api/docs</span></div>
    <div class="ref"><b>Digital Personal Data Protection Act, 2023</b><span>meity.gov.in/data-protection-framework</span></div>
    <div class="ref"><b>Official scheme portals</b><span>pmkisan.gov.in · pmjay.gov.in · pmayg.nic.in · indiapost.gov.in</span></div>
    <div class="ref"><b>Project references</b><span>README.md · docs/PROJECT_GUIDE.md · source code and automated tests</span></div>
  </div>
  <div style="margin-top:auto;padding-top:22px;border-top:1px solid rgba(255,255,255,.18)">
    <p style="font-size:24px;font-weight:700">YojanaMitra makes screening explainable—without replacing the department.</p>
    <p style="font-size:14px;color:#94a3b8;margin-top:8px">Complete documentation: docs/YojanaMitra_Project_Documentation.pdf</p>
  </div>
</section>

</main>
<script>
  const slides=[...document.querySelectorAll('.slide')];
  slides.forEach((slide,index)=>{
    const footer=document.createElement('div'); footer.className='footer';
    footer.innerHTML=`<span>YOJANAMITRA · RULES ENGINE v3.0.0</span><span>${index+1} / ${slides.length}</span>`;
    slide.appendChild(footer);
  });
  let current=0;
  function go(delta){ current=Math.max(0,Math.min(slides.length-1,current+delta)); slides[current].scrollIntoView({behavior:'smooth'}); }
  document.addEventListener('keydown',event=>{ if(['ArrowRight','PageDown',' '].includes(event.key)) go(1); if(['ArrowLeft','PageUp'].includes(event.key)) go(-1); });
</script>
</body>
</html>
'''


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    HTML_PATH.write_text(HTML, encoding="utf-8")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto(HTML_PATH.as_uri(), wait_until="networkidle")
        page.emulate_media(media="print")
        page.pdf(
            path=str(PDF_PATH),
            width="13.333333in",
            height="7.5in",
            print_background=True,
            prefer_css_page_size=True,
            margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
        )
        browser.close()
    print(f"written {HTML_PATH}")
    print(f"written {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
