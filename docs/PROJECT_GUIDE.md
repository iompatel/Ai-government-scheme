# YojanaMitra — Government Scheme Eligibility Checker
## Project Guide

### 1. WHAT THIS PROJECT IS

YojanaMitra is a web application that helps citizens find out which Indian government welfare schemes their situation appears to match. A citizen describes their circumstances by speaking or typing — in English, Hindi or Gujarati — and the system answers with a plain-language result for each relevant scheme: whether they appear eligible, what could not be decided, or why they are excluded.

The application is deliberately built so that a language model never decides anything. The AI's only job is to turn free speech into a short list of structured facts ("farmer, 3 vigha, Gujarat, non-taxpayer"). A deterministic rules engine — pure Python, no network access, fixed-point decimal arithmetic — then checks those facts against the official rules of each scheme and produces the verdict. Every decision is stamped with a reference number and the versions of the engine, rules and unit tables that produced it, so any decision can be replayed later and shown to produce the identical answer.

The system is anonymous by design: no name, phone number, email or Aadhaar is required to run a check. Privacy compliance follows the Digital Personal Data Protection (DPDP) Act, 2023.

---

### 2. WHO USES THE SYSTEM

The system has named accounts with two roles. Registration always creates a citizen account (administrator accounts are provisioned by the department), and privileged actions are verified on the server on every request.

**Citizen.** Registers with a name, email, mobile number and gender, speaks or types a description of their situation in any language, confirms the facts the system heard, and receives scheme-by-scheme results with a reference number. From the catalogue they can apply to any scheme — clicking one while signed out leads to the login page, and after signing in they are returned straight to it. One button records the application and takes the citizen directly to the department's official portal, where the actual form is filled.

**The AI application assistant.** Every scheme carries its official form structure (the fields the department's own application asks for). Fields sourced from the account profile (name, email, mobile, gender) fill themselves. For everything else the AI asks, one field at a time, and the citizen answers in any language — "मेरी सालाना आय 2.5 लाख है" becomes ₹250,000; "અનુસૂચિત જાતિ" becomes SC; "नहीं" becomes No. Answers are parsed by Gemini when a key is configured, with deterministic multilingual heuristics as the offline fallback. Once complete, the citizen can explicitly consent to a 30-minute portal plan. The optional Manifest V3 browser extension opens only a verified HTTPS `*.gov.in` or `*.nic.in` page, fills matching text/select/radio/date fields, preserves existing values, and highlights unknown required fields for the citizen to answer. Aadhaar, passwords, OTP, CAPTCHA, document upload, e-sign and final submission are never automated. From submission onward the timeline records departmental status changes. The application record is citizen-maintained and never implies an official government decision on its own.

**Administrator / auditor.** Reviews applications and approves or rejects them — the applicant is notified automatically. Replays historical decisions (both to verify a disputed result and to measure how a rule change would affect old cases), inspects every scheme application with the applicant's details — name, email, mobile, gender, scheme, and status — changes application statuses (each change is written to the admin action log), processes erasure requests, and reviews the admin action log. Scheme rule changes made through the admin console are saved with author and approver identities; a database CHECK constraint (`approved_by <> created_by`) makes self-approval impossible, and a partial unique index guarantees only one published version per scheme at a time.

Only administrators (staff role) can replay decisions — the API rejects anonymous callers and citizen accounts with 401/403 respectively, and each replay is written to the admin action log. Passwords are stored as PBKDF2-SHA256 hashes; sessions are opaque server-side tokens with a 24-hour expiry.

Two demo accounts are seeded for presentations, both with the password `Yojana@123`:

| Role | Email |
|---|---|
| Administrator | admin@yojanamitra.in |
| Citizen | citizen@yojanamitra.in |

Registration always creates a citizen account; a production system would provision administrator accounts through the department rather than open registration.

---

### 3. PRIVACY, CONSENT AND DATA RETENTION (DPDP ACT, 2023)

1. Every visitor gets an anonymous session — a random UUID with a two-hour expiry and call budgets (50 extractions, 50 checks).
2. Before the first check, the app shows a consent notice in the citizen's language (English, Hindi or Gujarati) and records the consent with the notice version shown.
3. The anonymous screening flow collects no Aadhaar number, name or contact details. Named accounts collect only the profile details needed for applications and keep them separate from anonymous screening sessions.
4. Raw declared facts are retained for 180 days, solely for screening and audit replay.
5. A citizen can exercise the right to erasure from the Privacy button in the header. Erasure destroys the raw fact payload; the anonymous statistical decision record remains, with nothing linking it to a person or device.
6. Erasure requests require an OTP. (The demonstration build accepts the fixed demo OTP `123456`; a production build would send real SMS.)
7. Official-portal filling requires separate one-time consent. Its payload is scoped to one extension tab, expires after 30 minutes and lives only in browser session storage.

---

### 4. THE SCHEME CATALOGUE AND ITS RULES

Each scheme in the database carries:

- Name, ministry, jurisdiction (central or a specific state), category and a one-paragraph benefit summary.
- An official portal URL and a source citation, so every result can be traced back to the government's own material.
- Eligibility rules organised into three group kinds:
  - **Inclusion groups** — conditions the citizen must satisfy (e.g. domicile, income ceiling, land ceiling).
  - **Exclusion groups** — any condition that disqualifies outright (e.g. being an income-tax payer excludes a farmer from PM-KISAN).
  - **Verification groups** — conditions that are met on paper but require departmental confirmation (e.g. Aadhaar eKYC, land records), which is what produces the "likely eligible" verdict.
- Rules are expressed with a registered operator vocabulary of ten operators: `num_lte`, `num_gte`, `num_lt`, `num_gt`, `num_between`, `text_eq_ci`, `text_in_ci`, `bool_is`, `date_before`, `date_after`. The engine refuses to run a rule whose operator is not in the registry.

Local units are handled honestly. The unit table stores square metres per unit with its authority (e.g. Gujarat vigha = 1,618.74 sq m per the Gujarat Revenue Manual). Rajasthan's bigha is flagged as ambiguous because it has two legal sizes — pucca (2,529.29 sq m) and kachcha (1,618.74 sq m) — so the system asks the citizen which one applies instead of guessing.

The demonstration database spans **23 states** (with LGD codes and multilingual aliases — Gujarati, Hindi, English spellings — for extraction) and 12 seeded schemes: seven central/Gujarat originals plus five state-wise ones — Rajasthan Yuva Sambal (RJ-YUVA), Bihar Student Credit Card (BR-CCC), West Bengal Kanyashree (WB-KANYA), UP Kanya Sumangala (UP-KANYA) and Maharashtra Lek Ladki (MH-LADKI). The public catalogue has a state filter that always shows central schemes alongside the chosen state's own.

---

### 5. HOW A CHECK WORKS, END TO END

**Step 1 — Capture.** The citizen taps the microphone and speaks (browser speech recognition in the chosen language) or types their situation.

**Step 2 — Fact extraction.** The backend passes the transcript through a strictly constrained extraction prompt (Gemini Flash when an API key is configured) that may only return the eight allowed fact keys and must return null for anything it cannot hear. If no API key is present, or the call fails, a regex-based heuristic extractor takes over — so the application works fully offline for typed input.

**Step 3 — Ambiguity check.** If the transcript mentions Rajasthan bigha without specifying pucca or kachcha, the system asks a clarifying question before anything is decided.

**Step 4 — Read-back gate.** The extracted facts are shown back to the citizen in a summary card ("Is this what you told us?") where each item can be corrected by hand. The decision runs only on the confirmed facts. This gate is the trust boundary: it prevents misheard speech, accent errors and injected instructions in the transcript from silently deciding the outcome.

**Step 5 — Deterministic evaluation.** The rules engine evaluates every rule group of every candidate scheme. Because the engine is pure and versioned, the same confirmed facts and the same rule version always produce the same verdict.

**Step 6 — Result.** The citizen sees the overall verdict, a result card per scheme (with the rule-by-rule breakdown expandable), any follow-up questions for undecided schemes, and the official portal link. A 26-character reference number identifies the whole decision.

---

### 6. THE FOUR VERDICTS

| Verdict | Meaning |
|---|---|
| ELIGIBLE | All inclusion groups satisfied; no exclusion fired. |
| LIKELY_ELIGIBLE | Criteria met on declared facts, but a verification group (eKYC, land records) is outstanding — the department must confirm before approval. |
| NEED_INFORMATION | A required fact is missing or ambiguous. The system lists exactly what it would need to know. |
| NOT_ELIGIBLE | An exclusion condition fired (e.g. income-tax payer applying to PM-KISAN). |

The system never claims that a benefit has been sanctioned, never invents a criterion, and never silently resolves a missing value. "We don't know" is a first-class answer.

---

### 7. DECISION INTEGRITY AND REPLAY

Every decision is stamped with four versions — `engine_version`, `operator_registry_version`, `unit_table_version` and the SHA-256 hash of the exact rule set used — and identified by a 26-character Crockford Base32 ULID. The confirmed facts are stored alongside the verdict.

The admin replay endpoint accepts a reference number and a mode:

- **as_decided** — re-runs the stored facts through the stored rule set. The result must match the original verdict bit for bit; a mismatch is a defect, not an opinion.
- **current_rules** — re-runs the stored facts through today's published rules, which shows the real-world impact of a policy change on people who were assessed under the old ones.

This is what makes the system auditable: a citizen can dispute a result months later, and the administrator can reproduce the original decision exactly.

---

### 8. THE WEB APPLICATION

Three pages, served by Next.js:

1. `/` — the assistant. Microphone and text input, read-back confirmation, results.
2. `/schemes` — the public catalogue. Search and category filters over every scheme with its ministry, jurisdiction, citation and official link. Clicking a scheme requires signing in: signed-out visitors go to the login page and are returned to the scheme afterwards; signed-in users get the apply dialog, and their applications with statuses are listed on the same page.
3. `/login` — sign in or create an account (name, email, mobile, gender, role), with one-click fill for the seeded demo accounts.
4. `/profile` — the signed-in user's details (name, email, mobile, gender, role, preferred language, member since). Name, mobile, gender and language are editable; email and role are fixed at registration.
5. `/admin` — the admin panel, a fully separate console with its own dark-accented top bar and navigation (Users · Schemes · Applications · Notifications · Audit · Profile). **Users** lets administrators create citizen or administrator accounts, edit profiles and roles, deactivate/reactivate accounts, inspect per-user login/logout sessions and scheme applications, update application statuses, and download individual or all-user PDF reports. Deactivation revokes active sessions but preserves audit history. **Schemes** manages the versioned catalogue and criteria. **Applications** shows every applicant and status. **Notifications** sends targeted or broadcast updates. **Audit** holds deterministic decision replay and the maker–checker explainer. **Profile** shows the signed-in administrator's details.

The entire citizen-facing interface — navigation, home, catalogue, profile, login, assistant chat, notifications, footer — is trilingual (English, हिन्दी, ગુજરાતી) with the choice persisted across pages; the voice microphone records in the same language. The admin console itself is a separate English-language shell.

The header keeps navigation minimal: everything personal lives behind one **Settings** gear menu — the language switcher (moved out of the nav bar), My profile, Privacy & your data, and sign-in/sign-out, with the signed-in user's name and role at the top.

A header control switches the interface language between English, ગુજરાતી and हिन्दी (the hero copy, prompts and examples follow the choice). The Privacy button opens the DPDP notice and erasure form on every page. When signed in, the header shows the user's name and role with a sign-out button.

---

### 9. THE API

FastAPI, under `/api/v1`:

| Endpoint | Purpose |
|---|---|
| `POST /session/anonymous` | Create an anonymous session with expiry and call budgets. |
| `GET /consent/notice?lang=` | Fetch the DPDP notice in the requested language. |
| `POST /consent/record` | Record that consent was granted, with the notice version. |
| `POST /auth/register` | Create an account (name, email, password, role); returns a session token. |
| `POST /auth/login` | Verify email and password; returns a session token. |
| `PATCH /auth/profile` | Update the signed-in user's name, mobile, gender and preferred language (email and role are fixed at registration). |
| `GET /auth/me` | Return the signed-in user for a Bearer token. |
| `POST /auth/logout` | Invalidate the session token. |
| `POST /chat/extract` | Transcript in, candidate facts and ambiguity questions out. |
| `POST /screening/clarify` | Answer a follow-up question (e.g. bigha variant). |
| `GET /schemes` | List schemes, optionally filtered by category. |
| `GET /states` | Public list of supported states. |
| `POST /assistant/chat` | AI assistant: citizen asks in any language; matching published schemes + a reply in their language (Gemini when configured, deterministic multilingual matcher otherwise). |
| `GET /admin/schemes` | Administrator: list every scheme with lifecycle state and application counts. |
| `GET /admin/users` | Administrator: list users with account, application and active-session status. |
| `POST /admin/users` | Administrator: create a citizen or administrator account. |
| `GET /admin/users/{id}` | Administrator: user profile, applications, decisions and login/logout sessions. |
| `PATCH /admin/users/{id}` | Administrator: edit profile/role/password or reactivate/deactivate an account. |
| `DELETE /admin/users/{id}` | Administrator: safely deactivate an account and revoke active sessions while preserving audit history. |
| `GET /admin/users/{id}/report.pdf` | Administrator: download a user-wise profile, application and session PDF. |
| `POST /admin/schemes` | Administrator: create a scheme (saved as a draft, with optional simple criteria). |
| `PATCH /admin/schemes/{code}` | Administrator: edit scheme content and criteria; published schemes get a new draft version. |
| `POST /admin/schemes/{code}/publish` | Administrator: publish the draft (needs at least one criterion); supersedes the previous rule set. |
| `POST /admin/schemes/{code}/unpublish` | Administrator: hide a published scheme from the public catalogue. |
| `DELETE /admin/schemes/{code}` | Administrator: delete a scheme (blocked while applications or decisions reference it). |
| `POST /applications` | Apply to a scheme (signed-in users; one application per scheme). |
| `GET /applications/{id}/form` | Form state: prefilled fields, missing fields, AI question, watch note and event timeline. Owner or staff. |
| `POST /applications/{id}/answers` | Answer a field in any language; the AI parses it into a canonical value and asks for the next missing field. Owner only. |
| `POST /applications/{id}/portal-plan` | Owner-only, explicit-consent, short-lived payload for supervised filling on a verified `.gov.in`/`.nic.in` portal; never includes credentials or submission authority. |
| `POST /applications/{id}/mark-submitted` | Citizen marks the application as submitted on the official portal. |
| `GET /applications/mine` | The signed-in user's own applications and statuses. |
| `GET /notifications` | The signed-in user's notification feed with an unread count. |
| `POST /notifications/{id}/read` · `POST /notifications/read-all` | Mark one or all notifications as read. |
| `POST /admin/notifications` | Administrator: send a broadcast to all citizens or a targeted notification to one user (optionally tied to a scheme). |
| `GET /admin/notifications` | Administrator: list the broadcasts sent so far with read receipts. |
| `GET /admin/reports/pdf?type=` | Administrator: PDF report — `schemes` (catalogue) or `applications` (applicant details). |
| `GET /admin/applications` | Staff only: every application with applicant name, email, mobile and gender. |
| `PATCH /admin/applications/{id}/status` | Administrator only: change an application's status; logged to the admin action log. |
| `POST /screening/decide` | Run the confirmed facts through the rules engine; returns verdicts, outcomes and the reference number. |
| `POST /admin/decisions/{reference}/replay` | Replay a decision in `as_decided` or `current_rules` mode. Staff accounts only — anonymous callers get 401, citizens get 403. |
| `POST /dpdp/erasure` | Verify OTP and erase the session's raw facts. |

`GET /health` reports the engine, operator registry, unit table and contract versions.

---

### 10. THE DATABASE

Twenty-three tables in a schema designed for PostgreSQL but demonstrated on SQLite:

1. `state_ut` — states with LGD codes.
2. `state_alias` — spellings and native-script aliases mapped to states (e.g. "ગુજરાત" → GJ).
3. `rule_operator` — the registered operator vocabulary with arity and operand kind.
4. `land_unit` — units with square-metre factors, optional state scope, variants and ambiguity flags, each with its legal authority.
5. `citizen` — optional citizen record; unused in the anonymous flow.
6. `anon_session` — anonymous sessions with expiry and call budgets.
7. `consent_notice` — versioned multilingual privacy notices.
8. `consent_record` — which notice version a session accepted, and when.
9. `scheme` — the public identity of a scheme.
10. `scheme_version` — versioned, hashed rule sets with lifecycle state and maker/checker identities.
11. `rule_group` — inclusion / exclusion / verification groups with combinators.
12. `rule` — individual rules: fact key, operator, operands, unit, required flag, plain-language explanation.
13. `fact_schema` — the closed list of fact keys, their kinds, sensitivity and retention.
14. `decision` — one row per screening: verdict, reference ULID, version stamps, retention deadline.
15. `decision_facts` — the confirmed facts behind a decision (erased on erasure).
16. `erasure_request` — DPDP section-12 requests and their outcomes.
17. `replay_result` — outcomes of replay runs.
18. `admin_action_log` — administrative actions with timestamps.
19. `application` — citizen-maintained scheme applications: applicant, scheme, status (`started / documents_ready / submitted / approved / rejected / closed`), the AI-collected form answers (`form_data`) and timestamps. One application per citizen per scheme.
20. `scheme_form_field` — the official application form structure per scheme: which fields exist, what kind they are, and whether they come from the account profile or a declared fact.
21. `application_event` — the watch log: application created, each answer given, form completed, status changed — everything that happens until the application is decided.
22. `user_session` — opaque server-side sessions with login time, last activity, expiry, logout time and logout reason; bearer tokens are never exposed in admin views.
23. `notification` — citizen notification deliveries, read receipts, broadcasts and application status updates.

---

### 11. TECHNOLOGY STACK

**Frontend:** Next.js (Pages Router), React, TypeScript, Tailwind CSS, Lucide icons, Web Speech API for voice input, plus an optional Chrome/Edge Manifest V3 extension for supervised government-portal filling.

**Backend:** Python, FastAPI, Pydantic schemas, `decimal.Decimal` arithmetic in the engine. Extraction uses the Gemini Flash API when `GEMINI_API_KEY` is set, with a regex fallback that needs no network.

**Database:** SQLite for the demonstration (one file, `yojanamitra.db`); the schema is written for PostgreSQL migration later.

**Testing:** Python `unittest` — engine invariant and API tests — plus isolated Playwright full-stack smoke tests and two portal-agent contracts: DOM matching/user-question behaviour and the complete Manifest V3 bridge → service worker → official-tab chain against a synthetic `.gov.in` page.

**Running it:** `./start.sh` launches the backend on port 8000 and the frontend on port 3000. Tests: `cd backend && ./venv/bin/python3 -m unittest discover -s tests`.

---

### 12. DEVELOPMENT ROADMAP

Phase 1 — Done: schema, engine, seeded catalogue, anonymous sessions, consent flow.
Phase 2 — Done: extraction with fallback, read-back gate, ambiguity handling, four-verdict screening.
Phase 3 — Done: version-stamped decisions, bit-for-bit replay, maker–checker constraints, DPDP erasure.
Phase 4 — Done (first slice): named accounts with citizen and administrator roles, server-side role checks on staff actions, seeded demo accounts, and bounded login rate limiting. Next: email verification and password reset, real SMS OTP, more states and schemes with curated gazette citations.
Phase 5 — In progress: supervised portal filling is complete; next are officer dashboards for pending approvals, per-scheme document checklists, deadline reminders and a formal accessibility audit.

---

### 13. DEMONSTRATION SCRIPT (COLLEGE PRESENTATION)

1. Sign in as the demo citizen (citizen@yojanamitra.in), switch the language to ગુજરાતી, and tap the example chip: a Gujarat farmer with 3 vigha who does not pay income tax.
2. Show the read-back card and point out that nothing runs until the citizen confirms it.
3. Run the check: PM-KISAN and the Gujarat subsidy come back with verdicts; expand "How was this decided?" to show the mechanical rule trace.
4. Run the Rajasthan bigha example and show the clarifying question — the engine asks rather than guesses.
5. Run the income-tax-payer example to show a genuine NOT_ELIGIBLE with the exclusion rule named.
6. From Browse schemes, click PM-KISAN: the apply dialog opens (the citizen is signed in) and the application appears under "Your applications" with the status "Started".
7. Complete the AI application questions, accept the portal consent and choose "Open and fill official form". Show matched fields filled on the government page and a portal-only field highlighted for user input; point out that OTP/CAPTCHA/final Submit remain manual.
8. Sign out, sign in as the administrator, open Admin → Scheme applications: the application is listed with the applicant's details. Change the status to "Documents ready".
9. Sign back in as the citizen and show the updated status on the catalogue page.
10. Paste the earlier reference number in Decision replay and replay as_decided: identical verdict, proving no drift.
11. Close with the maker–checker tab: the database itself prevents self-approval.

---

### 14. HONEST LIMITATIONS

- Screening is informational. Nothing here is a government decision, and the UI says so.
- The catalogue is a demonstration set (12 schemes); rule text must be curated against official gazettes before any real deployment.
- Speech recognition quality depends on the browser and microphone; the typed path and read-back gate exist precisely because speech fails.
- The erasure OTP is fixed for the demo; production needs real delivery.
- Registration always creates a citizen account; a production system would provision administrator accounts through the department, and the registration form says so.
- Government portals are independently maintained and may change markup, embed cross-origin iframes or require unsupported widgets. The extension fills only high-confidence matches, highlights the rest, and cannot guarantee compatibility with every portal version.
- The extension never bypasses CAPTCHA/OTP, handles Aadhaar or credentials, uploads documents, e-signs, or performs final submission; these are deliberately citizen-controlled actions.
- Password reset and email verification are not built yet — those are the next slice of account work. Rate-limit counters are in-memory and need Redis before running multiple API workers.

---

### 15. SUCCESS CRITERIA

1. The same confirmed facts and the same rule version always produce the same verdict.
2. A replay in `as_decided` mode matches the original for every stored decision.
3. The AI never decides an outcome; the engine's rule trace is visible for every result.
4. Missing or ambiguous information yields NEED_INFORMATION, never a guessed answer.
5. Anonymous screening collects no identity; erasure genuinely destroys raw facts. Optional named-account profile data is handled separately.
6. No officer can author and approve the same rule change.
7. Every published scheme version has a source citation and a rules hash.
8. The demo runs from voice input to replayed decision on one laptop with no internet (typed input, no AI key) or with internet (Gemini extraction).
