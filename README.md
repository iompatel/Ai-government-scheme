<div align="center">
  <img src="./assets/hero.svg" alt="YojanaMitra — Voice-First Indian Government Scheme Screening & Application Assistant" width="100%">
</div>

<p align="center">
  <img alt="Rules Engine" src="https://img.shields.io/badge/rules%20engine-v3.0.0-14b8a6?style=for-the-badge&logo=python&logoColor=white">
  <img alt="Backend Tests" src="https://img.shields.io/badge/backend%20tests-35%20passing-10b981?style=for-the-badge&logo=pytest&logoColor=white">
  <img alt="DPDP 2023" src="https://img.shields.io/badge/DPDP%20Act%202023-Privacy%20by%20Design-f59e0b?style=for-the-badge&logo=shield&logoColor=white">
  <img alt="Languages" src="https://img.shields.io/badge/languages-EN%20%7C%20%E0%A4%B9%E0%A4%BF%E0%A4%A8%E0%A5%8D%E0%A4%A6%E0%A5%80%20%7C%20%E0%AA%97%E0%AB%81%E0%AA%9C%E0%AA%B0%E0%AA%BE%E0%AA%A4%E0%AB%80-38bdf8?style=for-the-badge">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.141-009688?style=flat-square&logo=fastapi&logoColor=white">
  <img alt="Pydantic" src="https://img.shields.io/badge/Pydantic-v2-E92063?style=flat-square&logo=pydantic&logoColor=white">
  <img alt="Next.js" src="https://img.shields.io/badge/Next.js-16.4-000000?style=flat-square&logo=nextdotjs&logoColor=white">
  <img alt="React" src="https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black">
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript&logoColor=white">
  <img alt="Tailwind CSS" src="https://img.shields.io/badge/Tailwind%20CSS-3.4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-23%20tables-003B57?style=flat-square&logo=sqlite&logoColor=white">
  <img alt="Chrome Extension" src="https://img.shields.io/badge/Manifest%20V3-Portal%20Agent-8b5cf6?style=flat-square&logo=googlechrome&logoColor=white">
</p>

<p align="center">
  <b>Speak or type your situation. Confirm the extracted facts. Get an explainable, replayable eligibility verdict.</b><br>
  <sub>YojanaMitra translates natural-language speech or text in English, हिन्दी or ગુજરાતી into a closed set of 8 structured facts—while a deterministic, pure-Python <code>Decimal</code> rules engine makes every decision with a 26-character ULID stamp and SHA-256 rule hash.</sub>
</p>

<div align="center">
  <img src="./assets/pipeline.svg" alt="Pipeline: Voice/Text → Fact Extractor → Read-Back Gate → Rules Engine → Stamped Verdict" width="100%">
</div>

<br>

<div align="center">

| <sub>STATES & UTs</sub> | <sub>SEEDED SCHEMES</sub> | <sub>UI LANGUAGES</sub> | <sub>SQLITE TABLES</sub> | <sub>API ENDPOINTS</sub> | <sub>VERDICT STATES</sub> | <sub>BACKEND TESTS</sub> |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **23** | **12** | **3** | **23** | **44** | **4** | **35** |

</div>

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 📖 Table of contents

<table>
  <tr>
    <td valign="top" width="50%">

**Core design**
- [What YojanaMitra solves](#-what-yojanamitra-solves)
- [Trust boundary & engine invariants](#-trust-boundary--engine-invariants)
- [System architecture](#-system-architecture)
- [Four verdicts & unit honesty](#-four-verdicts--unit-honesty)

**Platform capabilities**
- [Roles & key workflows](#-roles--key-workflows)
- [Supervised official-portal agent](#-supervised-official-portal-agent)
- [Visual walkthrough](#-visual-walkthrough)
- [Privacy & security posture](#-privacy--security-posture)

    </td>
    <td valign="top" width="50%">

**Run & explore**
- [Quickstart](#-quickstart)
- [Demo accounts](#-demo-accounts)
- [Environment variables](#-environment-variables)
- [Testing & verification](#-testing--verification)

**Reference**
- [API surface](#-api-surface)
- [Project layout](#-project-structure)
- [Documentation & artefacts](#-documentation--artefacts)
- [Honest limitations](#-honest-limitations)

    </td>
  </tr>
</table>

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 🎯 What YojanaMitra solves

Indian welfare scheme eligibility rules live across dozens of central and state portals, written in dense administrative prose and mixed local measurement units (such as Gujarat *vigha* or Rajasthan *pucca* vs *kachcha bigha*). Citizens struggle to know which schemes apply to them, while departments need transparent, auditable screening.

YojanaMitra solves both sides with a strict separation of concerns:

- **AI extracts, never decides** — Gemini (or the offline deterministic multilingual regex/keyword fallback) turns free-form speech or text into at most **8 canonical facts** (`land_holding`, `land_unit`, `land_variant`, `annual_income`, `social_category`, `occupation`, `is_income_tax_payer`, `state_code`).
- **Human confirmation before judgment** — The **Read-Back Gate** displays every extracted fact so the citizen can inspect and edit values before any rule runs.
- **Bit-for-bit reproducible rules engine** — Pure Python with fixed-point `decimal.Decimal` arithmetic, zero network access, **10 registered operators**, and **4 explicit verdicts**.
- **Auditability & maker–checker governance** — Every decision is stamped with a **26-character Crockford Base32 ULID**, engine/operator/unit-table versions, and the SHA-256 hash of the exact rule set used, enabling `as_decided` and `current_rules` replay.

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 🛡️ Trust boundary & engine invariants

Seven invariants (`I1–I7`) are enforced in [`backend/app/engine.py`](./backend/app/engine.py) and tested in [`backend/tests/test_engine.py`](./backend/tests/test_engine.py):

| Invariant | Guarantee |
|:--|:--|
| **I1 — Closed operator vocabulary** | Any operator outside the 10 registered operators (`num_lte`, `num_gte`, `num_lt`, `num_gt`, `num_between`, `text_eq_ci`, `text_in_ci`, `bool_is`, `date_before`, `date_after`) raises `UnknownOperator`; never silently returns `False`. |
| **I2 — Explicit missingness** | A missing required fact yields `need_information`, never `not_eligible`. |
| **I3 — Ambiguous local units** | Unresolved regional units (e.g. Rajasthan `bigha` without `pucca` or `kachcha`) yield `need_information` and trigger clarification instead of guessing. |
| **I4 — Read-back confirmation gate** | Unconfirmed sensitive facts yield `need_information`, neutralising misheard speech or prompt-injected text. |
| **I5 — Exclusion dominance** | One satisfied exclusion condition yields `not_eligible` regardless of inclusion matches. |
| **I6 — Full verdict reachability** | All 4 verdicts (`eligible`, `likely_eligible`, `need_information`, `not_eligible`) are cleanly reachable. |
| **I7 — Decimal precision** | Monetary and land values use `decimal.Decimal` end to end; no `float` ever touches a rule threshold. |

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 🏗️ System architecture

```mermaid
flowchart LR
  U["Citizen / Admin Browser (Next.js 16 + Web Speech API)"] -->|"Same-origin proxy /backend-api/*"| API["FastAPI Backend (:8000)"]
  EXT["Chrome/Edge MV3 Extension (portal-extension)"] -->|"HTTPS *.gov.in / *.nic.in only"| GOV["Official Dept Portal"]
  API -->|"Fact extraction & chat (optional)"| AI["Gemini API / Offline Multilingual Fallback"]
  API -->|"Confirmed canonical facts"| ENG["Deterministic Rules Engine v3.0.0 (Pure Python + Decimal)"]
  API -->|"23 tables, triggers & constraints"| DB[("SQLite (PostgreSQL-ready DDL)")]
  API -->|"Admin PDF exports"| PDF["ReportLab Generator"]
```

### Seeded catalogue coverage

- **23 Indian States & UTs** with LGD codes and native-script aliases across English, हिन्दी, and ગુજરાતી (`state_ut` + `state_alias`).
- **12 seeded schemes** spanning central and state welfare programmes:
  - **Central:** `PM-KISAN`, `PM-JAY` (Ayushman Bharat), `PMAY-G`, `KCC` (Kisan Credit Card), `SSY` (Sukanya Samriddhi)
  - **State-level:** `GJ-SFS`, `MYSY-GJ` (Gujarat), `RJ-YUVA` (Rajasthan), `BR-CCC` (Bihar), `WB-KANYA` (West Bengal), `UP-KANYA` (Uttar Pradesh), `MH-LADKI` (Maharashtra)

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## ⚖️ Four verdicts & unit honesty

| Verdict | Meaning |
|:--|:--|
| `eligible` | All inclusion rule groups satisfied; no exclusion fired. |
| `likely_eligible` | Declared facts pass, but departmental verification (eKYC, land records, marksheets) is required. |
| `need_information` | Required facts are missing or a regional unit is ambiguous; follow-up items are listed. |
| `not_eligible` | An exclusion criterion fired (e.g., income-tax payer screened against `PM-KISAN`). |

> **Local land unit authority:** Conversion factors are stored with their legal reference in `land_unit` (e.g., Gujarat `vigha = 1,618.7425 sq m` and `guntha = 101.1714 sq m` per the Gujarat Revenue Manual; Rajasthan `bigha` separates `kachcha = 1,618.7425 sq m` and `pucca = 2,529.2852 sq m` per the Rajasthan Land Revenue Act s.4).

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## ✨ Roles & key workflows

<table>
  <tr>
    <td valign="top" width="50%">

### 👤 Citizen Experience (`/`, `/schemes`, `/profile`)
- **Voice & Text Screening** in English, हिन्दी, and ગુજરાતી via Web Speech API or typed input.
- **Ambiguity Clarifier & Read-Back Gate** to edit extracted facts before evaluation.
- **Ask YojanaMitra Chat** grounded strictly in published database schemes (works via Gemini or offline multilingual keyword matching).
- **AI Application Assistant** collects official scheme form fields one question at a time in any language (converting e.g. `"2.5 लाख"` → `250000`, `"અનુસૂચિત જાતિ"` → `SC`) and tracks timeline events.
- **Notification Bell & DPDP Privacy Modal** with 180-day notice and OTP-verified erasure.

    </td>
    <td valign="top" width="50%">

### 🛡️ Department Admin Console (`/admin`)
- **Users Workspace** — Create citizen/admin accounts, inspect per-user login/logout sessions (opaque tokens hidden), manage application statuses, and export per-user or all-user PDFs.
- **Scheme Governance & Maker–Checker** — Draft, edit, publish, unpublish, and delete schemes; DB constraint `CHECK (approved_by <> created_by)` blocks self-approval and enforces one published version per scheme.
- **Decision Replay** — Re-run any 26-char ULID reference in `as_decided` (drift verification) or `current_rules` (policy-impact simulation) modes.
- **Broadcasts & PDF Registers** — Send targeted/broadcast notifications and export ReportLab PDF reports (`schemes`, `applications`, `users`, per-user activity).

    </td>
  </tr>
</table>

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 🧩 Supervised official-portal agent

The optional Chrome/Edge Manifest V3 extension in [`portal-extension/`](./portal-extension) helps citizens transfer their completed YojanaMitra draft onto verified HTTPS `*.gov.in` and `*.nic.in` portals without handing over credentials:

- Stores the consented plan strictly in `chrome.storage.session`, scoped to a single portal tab, expiring after **30 minutes** or on tab close.
- Matches text, select, radio, and date fields using flexible label/name/placeholder heuristics while preserving pre-filled values and highlighting portal-only required fields.
- **Hard safety boundary:** Never enters Aadhaar, passwords, or OTPs; never solves CAPTCHAs, uploads documents, e-signs, or clicks final Submit.

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 📸 Visual walkthrough

<table>
  <tr>
    <td width="50%" align="center">
      <img src="./docs/build/submission/screenshots/client-01-home.png" alt="Citizen eligibility home page" width="100%">
      <br><sub><b>1. Multilingual Screening Home</b> — Voice/text input & examples</sub>
    </td>
    <td width="50%" align="center">
      <img src="./docs/build/submission/screenshots/client-02-readback.png" alt="Read-back confirmation gate" width="100%">
      <br><sub><b>2. Read-Back Gate</b> — Citizen confirms or edits facts before evaluation</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="./docs/build/submission/screenshots/client-03-results.png" alt="Deterministic eligibility verdict cards" width="100%">
      <br><sub><b>3. Stamped Verdict Cards</b> — 26-char ULID reference & rule-by-rule trace</sub>
    </td>
    <td width="50%" align="center">
      <img src="./docs/build/submission/screenshots/admin-08-audit.png" alt="Admin decision replay and maker-checker" width="100%">
      <br><sub><b>4. Admin Decision Replay & Maker–Checker</b> — Bit-for-bit audit console</sub>
    </td>
  </tr>
</table>

<details>
<summary><b>More screenshots: Scheme catalogue & Admin Users dashboard</b></summary>
<br>
<table>
  <tr>
    <td width="50%" align="center">
      <img src="./docs/build/submission/screenshots/client-05-schemes.png" alt="Public scheme catalogue" width="100%">
      <br><sub><b>Public Scheme Catalogue</b> — Category & state filters across 23 states</sub>
    </td>
    <td width="50%" align="center">
      <img src="./docs/build/submission/screenshots/admin-01-users.png" alt="Admin users and activity dashboard" width="100%">
      <br><sub><b>Admin Users & Activity</b> — Session history, application counts & PDF exports</sub>
    </td>
  </tr>
</table>
</details>

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 🔒 Privacy & security posture

- **DPDP Act, 2023 Alignment:** Anonymous visitor sessions (`anon_session`, 2-hour TTL, 50-extraction / 50-check budgets), versioned trilingual consent notices, 180-day declared-fact retention, and OTP-verified erasure (`POST /api/v1/dpdp/erasure`) that purges raw facts (`decision_facts.facts_raw`) while retaining anonymous statistical records.
- **Authentication & RBAC:** PBKDF2-HMAC-SHA256 salted password hashes, opaque 24-hour server-side bearer tokens (`user_session`), and strict server-side role verification (`401` anonymous / `403` citizen on staff routes).
- **Rate Limiting & Abuse Guards:** Sliding 60-second windows across auth (`10/min` + exponential backoff `5s → 900s`), extraction (`10/min`), public reads (`60/min`), and authenticated API routes (`120/min`).
- **Strict Validation & Headers:** Pydantic v2 schemas rejecting unknown fact keys and oversized inputs (`422`), key-free error handling (Gemini API key sent via `x-goog-api-key` header, never URL), origin-allowlisted CORS, and security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`).

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 🚀 Quickstart

### 1. Clone and install dependencies

```bash
git clone https://github.com/iompatel/YojanaMitra.git
cd YojanaMitra

# Backend virtual environment
python3 -m venv backend/venv
backend/venv/bin/pip install -r backend/requirements-dev.txt
backend/venv/bin/playwright install chromium

# Frontend packages
cd frontend && npm ci && cd ..
```

### 2. Optional environment configuration

```bash
cp .env.example .env
# Optionally set GEMINI_API_KEY in .env (offline deterministic fallbacks run if omitted)
```

### 3. Launch both services

```bash
./start.sh
```

| Service | URL | Purpose |
|:--|:--|:--|
| **Citizen Assistant** | `http://localhost:3000` | Voice/text eligibility check, Read-Back Gate, Ask YojanaMitra chat |
| **Scheme Catalogue** | `http://localhost:3000/schemes` | Searchable, state-filtered catalogue & AI application assistant |
| **Sign In / Register** | `http://localhost:3000/login` | Citizen registration and role-verified login |
| **Profile** | `http://localhost:3000/profile` | Citizen account profile & language preference |
| **Admin Console** | `http://localhost:3000/admin` | Users, schemes, applications, notifications, decision replay, PDFs |
| **OpenAPI Docs** | `http://localhost:8000/docs` | Interactive FastAPI Swagger documentation |

### Optional browser extension setup (local demo)

1. Open `chrome://extensions` (or `edge://extensions`) and enable **Developer mode**.
2. Click **Load unpacked** and select the `portal-extension/` folder.
3. Reload `http://localhost:3000`, complete an application in the AI assistant, accept the one-time consent, and click **Open and fill official form**.

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 🔑 Demo accounts

Registration always creates `citizen` accounts; administrator accounts are seeded or provisioned by staff. Both demo accounts share password `Yojana@123`:

| Role | Email | Capabilities |
|:--|:--|:--|
| **Citizen** | `citizen@yojanamitra.in` | Eligibility checks, AI application assistant, portal hand-off, notifications, DPDP erasure |
| **Administrator** | `admin@yojanamitra.in` | User & session management, scheme publishing, application status updates, decision replay, PDF reports |

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## ⚙️ Environment variables

All variables are optional and documented in [`.env.example`](./.env.example):

| Variable | Default | Description |
|:--|:--|:--|
| `GEMINI_API_KEY` | *(empty)* | Optional Gemini API key for extraction & chat; offline fallback activates automatically when unset or slow |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model identifier |
| `GEMINI_CONNECT_TIMEOUT_S` / `GEMINI_READ_TIMEOUT_S` | `2.0` / `6.0` | Bounded timeouts before falling back offline |
| `DATABASE_URL` | `sqlite:///./yojanamitra.db` | SQLite database path |
| `API_PROXY_TARGET` | `http://127.0.0.1:8000` | Next.js `/backend-api/*` proxy target |
| `BACKEND_PORT` / `FRONTEND_PORT` | `8000` / `3000` | Service ports used by `start.sh` |
| `ALLOWED_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated CORS allowlist |
| `DEMO_ERASURE_OTP` | `123456` | Demo-only OTP for DPDP erasure testing |
| `RATE_LIMIT_ENABLED` | `1` | Toggle sliding-window rate limiting (`1` or `0`) |
| `LOG_LEVEL` | `INFO` | Backend logger verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 🧪 Testing & verification

Run the backend test suite (35 unit & end-to-end API tests covering invariants `I1–I7`, Gemini client isolation, rate limiting, RBAC, DPDP erasure, replay, and PDF generation):

```bash
cd backend
./venv/bin/python3 -m unittest discover -s tests -v
```

Run frontend static checks & production build:

```bash
cd frontend
npm run lint
npm run typecheck
npm run build
```

Run isolated Playwright browser smoke & portal-extension contract tests:

```bash
./backend/venv/bin/python3 docs/build/smoke_test.py
./backend/venv/bin/python3 docs/build/test_portal_agent.py
./backend/venv/bin/python3 docs/build/test_portal_extension_e2e.py
```

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 📡 API surface

<details>
<summary><b>44 endpoints across screening, auth, applications, admin, audit, and DPDP privacy</b></summary>
<br>

| Group | Endpoints |
|:--|:--|
| **Health & Reference** | `GET /health` · `GET /api/v1/states` · `GET /api/v1/schemes` |
| **Anonymous Session & DPDP** | `POST /api/v1/session/anonymous` · `GET /api/v1/consent/notice` · `POST /api/v1/consent/record` · `POST /api/v1/dpdp/erasure` |
| **Authentication & Profile** | `POST /api/v1/auth/register` · `POST /api/v1/auth/login` · `GET /api/v1/auth/me` · `PATCH /api/v1/auth/profile` · `POST /api/v1/auth/logout` |
| **Screening & AI Assistant** | `POST /api/v1/chat/extract` · `POST /api/v1/screening/clarify` · `POST /api/v1/screening/decide` · `POST /api/v1/assistant/chat` |
| **Applications & Portal Plan** | `POST /api/v1/applications` · `GET /api/v1/applications/mine` · `GET /api/v1/applications/{id}/form` · `POST /api/v1/applications/{id}/answers` · `POST /api/v1/applications/{id}/portal-plan` · `POST /api/v1/applications/{id}/mark-submitted` |
| **Notifications** | `GET /api/v1/notifications` · `POST /api/v1/notifications/{id}/read` · `POST /api/v1/notifications/read-all` |
| **Admin — Users & Reports** | `GET/POST /api/v1/admin/users` · `GET/PATCH/DELETE /api/v1/admin/users/{id}` · `GET /api/v1/admin/users/{id}/report.pdf` · `GET /api/v1/admin/reports/pdf` |
| **Admin — Schemes, Apps & Audit** | `GET/POST /api/v1/admin/schemes` · `GET/PATCH/DELETE /api/v1/admin/schemes/{code}` · `POST .../publish` · `POST .../unpublish` · `GET /api/v1/admin/applications` · `PATCH /api/v1/admin/applications/{id}/status` · `GET/POST /api/v1/admin/notifications` · `POST /api/v1/admin/decisions/{reference}/replay` |

</details>

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 📁 Project structure

```
YojanaMitra/
├── assets/                     # Animated SVG hero, pipeline & section dividers
├── backend/
│   ├── app/
│   │   ├── main.py             # FastAPI application (44 routes, RBAC, headers, PDFs)
│   │   ├── engine.py           # Pure-Python deterministic Decimal rules engine (v3.0.0)
│   │   ├── extractor.py        # Constrained Gemini extractor + multilingual heuristics
│   │   ├── ai_client.py        # Bounded Gemini REST client (header-based key handling)
│   │   ├── db.py               # 23-table SQLite schema, triggers & maker-checker DDL
│   │   ├── seed_data.py        # 23 states, aliases, units, 10 operators, 12 schemes
│   │   ├── auth.py             # PBKDF2-SHA256 hashing & opaque 24h session tokens
│   │   ├── ratelimit.py        # Sliding-window rate limiters & auth backoff
│   │   ├── schemas.py          # Strict Pydantic v2 request/response contracts
│   │   └── config.py           # Version constants, ULID generator & env settings
│   ├── tests/                  # 35 tests (engine invariants, AI isolation, rate limits, API)
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   └── src/
│       ├── pages/              # index, schemes, login, profile, admin
│       ├── components/         # Header, SiriMic, ReadBackGate, VerdictCards, modals
│       ├── services/api.ts     # Typed REST client
│       ├── types/index.ts      # Shared TypeScript interfaces
│       └── i18n.ts             # English, हिन्दी & ગુજરાતી translations
├── portal-extension/           # Manifest V3 supervised *.gov.in / *.nic.in assistant
├── docs/
│   ├── PROJECT_GUIDE.md        # Comprehensive technical & feature guide
│   ├── YojanaMitra_Project_Documentation.pdf
│   ├── YojanaMitra_UML_and_Data_Dictionary.pdf
│   └── build/                  # Diagram generators, Playwright smoke tests & screenshots
├── design-system/              # Design tokens & UI specifications
├── .env.example
├── .gitignore
└── start.sh                    # One-click backend + frontend launcher
```

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## 📚 Documentation & artefacts

- [`docs/PROJECT_GUIDE.md`](./docs/PROJECT_GUIDE.md) — End-to-end architecture, schema walkthrough, and demo flow
- [`docs/YojanaMitra_Project_Documentation.pdf`](./docs/YojanaMitra_Project_Documentation.pdf) — Full system documentation
- [`docs/YojanaMitra_UML_and_Data_Dictionary.pdf`](./docs/YojanaMitra_UML_and_Data_Dictionary.pdf) — UML diagram set & field-level data dictionary
- [`portal-extension/README.md`](./portal-extension/README.md) — Browser extension safety model and setup

<div align="center">
  <img src="./assets/divider.svg" alt="" width="100%">
</div>

## ⚠️ Honest limitations

- **Informational screening only:** YojanaMitra does not grant benefits or decide legal eligibility; final verification and sanction rest solely with the concerned government department.
- **Demonstration catalogue:** The 12 seeded schemes and their rule thresholds illustrate the engine and governance model and require official gazette curation prior to live deployment.
- **Demo-mode conveniences:** DPDP erasure uses a fixed demo OTP (`DEMO_ERASURE_OTP=123456`), auth tokens are stored in browser `localStorage` rather than `httpOnly` cookies, and rate-limit counters are in-memory (single-worker) rather than Redis-backed.
- **Portal variability:** Government websites can change markup or use cross-origin iframes; the extension treats all filled fields as drafts and relies on the citizen for review, CAPTCHA, OTP, document uploads, e-sign, and submission.
