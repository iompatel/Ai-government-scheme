import sqlite3
import os
import json
import uuid
import datetime
from decimal import Decimal
from .config import DATABASE_URL, generate_crockford_ulid

DB_FILE = os.path.abspath(DATABASE_URL.replace("sqlite:///", ""))

def get_connection():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_connection()
    c = conn.cursor()

    # 1. state_ut
    c.execute("""
    CREATE TABLE IF NOT EXISTS state_ut (
        state_code TEXT PRIMARY KEY,
        lgd_code INTEGER NOT NULL UNIQUE,
        name_en TEXT NOT NULL UNIQUE,
        is_active BOOLEAN NOT NULL DEFAULT 1
    );
    """)

    # 2. state_alias
    c.execute("""
    CREATE TABLE IF NOT EXISTS state_alias (
        alias_norm TEXT PRIMARY KEY,
        state_code TEXT NOT NULL REFERENCES state_ut(state_code),
        source TEXT NOT NULL
    );
    """)

    # 3. rule_operator
    c.execute("""
    CREATE TABLE IF NOT EXISTS rule_operator (
        op_code TEXT PRIMARY KEY,
        arity INTEGER NOT NULL CHECK (arity IN (1, 2)),
        operand_kind TEXT NOT NULL CHECK (operand_kind IN ('numeric', 'text', 'boolean', 'date', 'set')),
        engine_symbol TEXT NOT NULL UNIQUE,
        introduced_in TEXT NOT NULL,
        retired_in TEXT
    );
    """)

    # 4. land_unit
    c.execute("""
    CREATE TABLE IF NOT EXISTS land_unit (
        unit_id INTEGER PRIMARY KEY AUTOINCREMENT,
        unit_code TEXT NOT NULL,
        state_code TEXT REFERENCES state_ut(state_code),
        variant TEXT NOT NULL DEFAULT 'default',
        sq_m_per_unit NUMERIC NOT NULL CHECK (sq_m_per_unit > 0),
        is_ambiguous BOOLEAN NOT NULL DEFAULT 0,
        authority TEXT NOT NULL,
        UNIQUE (unit_code, state_code, variant)
    );
    """)

    # 5. citizen (accounts: citizen, admin)
    c.execute("""
    CREATE TABLE IF NOT EXISTS citizen (
        citizen_id TEXT PRIMARY KEY,
        email_norm TEXT UNIQUE,
        mobile_e164 TEXT UNIQUE,
        password_hash TEXT NOT NULL,
        display_name TEXT,
        role TEXT NOT NULL DEFAULT 'citizen' CHECK (role IN ('citizen', 'admin')),
        gender TEXT CHECK (gender IN ('male', 'female', 'other')),
        preferred_lang TEXT NOT NULL DEFAULT 'en-IN',
        state_code TEXT REFERENCES state_ut(state_code),
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        erased_at TEXT
    );
    """)

    # 5b. user_session (login sessions for named accounts)
    c.execute("""
    CREATE TABLE IF NOT EXISTS user_session (
        token TEXT PRIMARY KEY,
        citizen_id TEXT NOT NULL REFERENCES citizen(citizen_id) ON DELETE CASCADE,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        last_seen_at TEXT NOT NULL DEFAULT (datetime('now')),
        expires_at TEXT NOT NULL,
        logged_out_at TEXT,
        logout_reason TEXT
    );
    """)

    # 5c. application (citizen-maintained scheme applications, shown to staff)
    c.execute("""
    CREATE TABLE IF NOT EXISTS application (
        application_id TEXT PRIMARY KEY,
        citizen_id TEXT NOT NULL REFERENCES citizen(citizen_id) ON DELETE CASCADE,
        scheme_id INTEGER NOT NULL REFERENCES scheme(scheme_id),
        status TEXT NOT NULL DEFAULT 'started'
            CHECK (status IN ('started', 'documents_ready', 'submitted', 'approved', 'rejected', 'closed')),
        notes TEXT,
        form_data TEXT, -- JSON: answers the AI collected for the official form
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE (citizen_id, scheme_id)
    );
    """)

    # 5d. scheme_form_field (the official application form structure per scheme)
    c.execute("""
    CREATE TABLE IF NOT EXISTS scheme_form_field (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        scheme_id INTEGER NOT NULL REFERENCES scheme(scheme_id) ON DELETE CASCADE,
        field_key TEXT NOT NULL,
        label_en TEXT NOT NULL,
        value_kind TEXT NOT NULL CHECK (value_kind IN ('text', 'number', 'date', 'select', 'bool', 'land')),
        source_type TEXT NOT NULL CHECK (source_type IN ('profile', 'fact')),
        source_key TEXT NOT NULL,
        options_json TEXT,
        required INTEGER NOT NULL DEFAULT 1,
        display_order INTEGER NOT NULL DEFAULT 0,
        UNIQUE (scheme_id, field_key)
    );
    """)

    # 5e. application_event (watch log: everything that happens until approval)
    c.execute("""
    CREATE TABLE IF NOT EXISTS application_event (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        application_id TEXT NOT NULL REFERENCES application(application_id) ON DELETE CASCADE,
        kind TEXT NOT NULL CHECK (kind IN (
            'application_created', 'answer_added', 'form_completed',
            'status_changed', 'note'
        )),
        message_en TEXT NOT NULL,
        actor TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """)

    # 6. anon_session
    c.execute("""
    CREATE TABLE IF NOT EXISTS anon_session (
        anon_session_id TEXT PRIMARY KEY,
        issued_at TEXT NOT NULL DEFAULT (datetime('now')),
        expires_at TEXT NOT NULL,
        ip_prefix TEXT,
        extract_calls INTEGER NOT NULL DEFAULT 0 CHECK (extract_calls >= 0),
        check_calls INTEGER NOT NULL DEFAULT 0 CHECK (check_calls >= 0)
    );
    """)

    # 7. consent_notice
    c.execute("""
    CREATE TABLE IF NOT EXISTS consent_notice (
        notice_id TEXT NOT NULL,
        lang TEXT NOT NULL,
        body_text TEXT NOT NULL,
        effective_from TEXT NOT NULL,
        PRIMARY KEY (notice_id, lang)
    );
    """)

    # 8. consent_record
    c.execute("""
    CREATE TABLE IF NOT EXISTS consent_record (
        consent_id INTEGER PRIMARY KEY AUTOINCREMENT,
        citizen_id TEXT REFERENCES citizen(citizen_id) ON DELETE RESTRICT,
        anon_session_id TEXT REFERENCES anon_session(anon_session_id),
        notice_id TEXT NOT NULL,
        notice_lang TEXT NOT NULL,
        purpose TEXT NOT NULL CHECK (purpose IN ('eligibility_screening', 'service_improvement')),
        granted_at TEXT NOT NULL DEFAULT (datetime('now')),
        withdrawn_at TEXT,
        FOREIGN KEY (notice_id, notice_lang) REFERENCES consent_notice(notice_id, lang) ON DELETE RESTRICT,
        CHECK ((citizen_id IS NULL) <> (anon_session_id IS NULL))
    );
    """)

    # 9. scheme
    c.execute("""
    CREATE TABLE IF NOT EXISTS scheme (
        scheme_id INTEGER PRIMARY KEY AUTOINCREMENT,
        scheme_code TEXT UNIQUE NOT NULL,
        name_en TEXT NOT NULL,
        ministry TEXT NOT NULL,
        jurisdiction TEXT REFERENCES state_ut(state_code),
        category TEXT NOT NULL,
        benefit_summary TEXT NOT NULL,
        official_url TEXT NOT NULL CHECK (official_url LIKE 'https://%'),
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """)

    # 10. scheme_version
    c.execute("""
    CREATE TABLE IF NOT EXISTS scheme_version (
        scheme_version_id INTEGER PRIMARY KEY AUTOINCREMENT,
        scheme_id INTEGER NOT NULL REFERENCES scheme(scheme_id),
        version_number INTEGER NOT NULL CHECK (version_number > 0),
        lifecycle_state TEXT NOT NULL CHECK (lifecycle_state IN ('draft', 'in_review', 'published', 'superseded')),
        rules_hash TEXT NOT NULL,
        operator_registry_version TEXT NOT NULL,
        source_citation TEXT NOT NULL,
        effective_from TEXT NOT NULL,
        effective_to TEXT,
        created_by TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        approved_by TEXT,
        approved_at TEXT,
        UNIQUE (scheme_id, version_number),
        CHECK (approved_by IS NULL OR approved_by <> created_by)
    );
    """)

    # 11. rule_group
    c.execute("""
    CREATE TABLE IF NOT EXISTS rule_group (
        rule_group_id INTEGER PRIMARY KEY AUTOINCREMENT,
        scheme_version_id INTEGER NOT NULL REFERENCES scheme_version(scheme_version_id) ON DELETE CASCADE,
        group_kind TEXT NOT NULL CHECK (group_kind IN ('inclusion', 'exclusion', 'verification')),
        combinator TEXT NOT NULL DEFAULT 'any_of' CHECK (combinator IN ('any_of', 'all_of')),
        display_order INTEGER NOT NULL DEFAULT 0,
        explain_en TEXT NOT NULL,
        UNIQUE (scheme_version_id, group_kind, display_order)
    );
    """)

    # 12. fact_schema
    c.execute("""
    CREATE TABLE IF NOT EXISTS fact_schema (
        fact_key TEXT PRIMARY KEY,
        operand_kind TEXT NOT NULL CHECK (operand_kind IN ('numeric', 'text', 'boolean', 'date', 'set')),
        unit_dimension TEXT,
        is_sensitive BOOLEAN NOT NULL DEFAULT 0,
        retention_days INTEGER NOT NULL DEFAULT 180 CHECK (retention_days > 0)
    );
    """)

    # 13. rule
    c.execute("""
    CREATE TABLE IF NOT EXISTS rule (
        rule_id INTEGER PRIMARY KEY AUTOINCREMENT,
        rule_group_id INTEGER NOT NULL REFERENCES rule_group(rule_group_id) ON DELETE CASCADE,
        fact_key TEXT NOT NULL REFERENCES fact_schema(fact_key),
        op_code TEXT NOT NULL REFERENCES rule_operator(op_code),
        value_num_low NUMERIC,
        value_num_high NUMERIC,
        value_text_set TEXT, -- JSON string array
        value_bool BOOLEAN,
        value_date TEXT,
        unit_code TEXT,
        is_required BOOLEAN NOT NULL DEFAULT 1,
        explain_en TEXT NOT NULL
    );
    """)

    # 14. decision
    c.execute("""
    CREATE TABLE IF NOT EXISTS decision (
        decision_id TEXT PRIMARY KEY,
        reference TEXT UNIQUE NOT NULL, -- 26-char Crockford Base32
        citizen_id TEXT REFERENCES citizen(citizen_id) ON DELETE SET NULL,
        anon_session_id TEXT REFERENCES anon_session(anon_session_id),
        scheme_version_id INTEGER NOT NULL REFERENCES scheme_version(scheme_version_id),
        verdict TEXT NOT NULL CHECK (verdict IN ('eligible', 'likely_eligible', 'need_information', 'not_eligible')),
        engine_version TEXT NOT NULL,
        rule_set_hash TEXT NOT NULL,
        operator_registry_version TEXT NOT NULL,
        unit_table_version TEXT NOT NULL,
        facts_hash TEXT NOT NULL,
        rule_outcomes TEXT NOT NULL, -- JSON array
        decided_at TEXT NOT NULL DEFAULT (datetime('now')),
        retention_until TEXT NOT NULL,
        CHECK ((citizen_id IS NULL) <> (anon_session_id IS NULL))
    );
    """)

    # 15. decision_facts (Separated for DPDP s12 erasure!)
    c.execute("""
    CREATE TABLE IF NOT EXISTS decision_facts (
        decision_id TEXT PRIMARY KEY REFERENCES decision(decision_id) ON DELETE CASCADE,
        facts_raw TEXT, -- JSON dictionary of verbatim facts
        facts_generalised TEXT NOT NULL, -- generalized bands
        purged_at TEXT
    );
    """)

    # 16. erasure_request
    c.execute("""
    CREATE TABLE IF NOT EXISTS erasure_request (
        erasure_id INTEGER PRIMARY KEY AUTOINCREMENT,
        citizen_id TEXT NOT NULL REFERENCES citizen(citizen_id),
        requested_at TEXT NOT NULL DEFAULT (datetime('now')),
        completed_at TEXT,
        rows_purged INTEGER,
        outcome TEXT CHECK (outcome IN ('completed', 'partial_by_law')),
        legal_basis_kept TEXT
    );
    """)

    # 17. replay_result
    c.execute("""
    CREATE TABLE IF NOT EXISTS replay_result (
        replay_id INTEGER PRIMARY KEY AUTOINCREMENT,
        decision_id TEXT NOT NULL REFERENCES decision(decision_id),
        replayed_at TEXT NOT NULL DEFAULT (datetime('now')),
        replay_mode TEXT NOT NULL CHECK (replay_mode IN ('as_decided', 'current_rules')),
        replayed_verdict TEXT NOT NULL,
        matches_original BOOLEAN NOT NULL,
        divergence_cause TEXT CHECK (divergence_cause IN ('engine_change', 'rule_amendment', 'unit_table_change', 'unknown'))
    );
    """)

    # 18. admin_action_log
    c.execute("""
    CREATE TABLE IF NOT EXISTS admin_action_log (
        action_id INTEGER PRIMARY KEY AUTOINCREMENT,
        actor TEXT NOT NULL,
        action TEXT NOT NULL,
        target_table TEXT NOT NULL,
        target_pk TEXT NOT NULL,
        before_state TEXT, -- JSON
        after_state TEXT, -- JSON
        occurred_at TEXT NOT NULL DEFAULT (datetime('now')),
        request_id TEXT NOT NULL
    );
    """)

    # 5f. notification (bell feed: broadcasts from the admin and automatic
    # application-status updates sent to the applicant)
    c.execute("""
    CREATE TABLE IF NOT EXISTS notification (
        notification_id TEXT PRIMARY KEY,
        recipient_citizen_id TEXT NOT NULL REFERENCES citizen(citizen_id) ON DELETE CASCADE,
        kind TEXT NOT NULL CHECK (kind IN ('broadcast', 'application_status')),
        title TEXT NOT NULL,
        body TEXT NOT NULL,
        scheme_code TEXT,
        application_id TEXT REFERENCES application(application_id) ON DELETE CASCADE,
        created_by TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        read_at TEXT
    );
    """)

    # Migration: databases created before roles existed get the column added.
    citizen_cols = {r["name"] for r in c.execute("PRAGMA table_info(citizen);").fetchall()}
    if "role" not in citizen_cols:
        c.execute("ALTER TABLE citizen ADD COLUMN role TEXT NOT NULL DEFAULT 'citizen';")
    if "gender" not in citizen_cols:
        c.execute("ALTER TABLE citizen ADD COLUMN gender TEXT;")

    # Session history fields: retained after logout so administrators can audit
    # sign-in/sign-out activity without ever exposing bearer tokens.
    session_cols = {r["name"] for r in c.execute("PRAGMA table_info(user_session);").fetchall()}
    if "last_seen_at" not in session_cols:
        c.execute("ALTER TABLE user_session ADD COLUMN last_seen_at TEXT;")
        c.execute("UPDATE user_session SET last_seen_at = created_at WHERE last_seen_at IS NULL;")
    if "logged_out_at" not in session_cols:
        c.execute("ALTER TABLE user_session ADD COLUMN logged_out_at TEXT;")
    if "logout_reason" not in session_cols:
        c.execute("ALTER TABLE user_session ADD COLUMN logout_reason TEXT;")

    # Migration: application.form_data for builds before AI form filling existed.
    app_cols = {r["name"] for r in c.execute("PRAGMA table_info(application);").fetchall()}
    if app_cols and "form_data" not in app_cols:
        c.execute("ALTER TABLE application ADD COLUMN form_data TEXT;")

    # Migration: approved/rejected statuses were added later; SQLite CHECK
    # constraints cannot be altered, so the table is rebuilt in place. The
    # event log is preserved by doing the swap with foreign keys disabled.
    status_check = c.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'application';"
    ).fetchone()
    if status_check and "'approved'" not in (status_check["sql"] or ""):
        # PRAGMA foreign_keys is a no-op inside a transaction, so commit first.
        conn.commit()
        c.execute("PRAGMA foreign_keys = OFF;")
        c.execute("""
        CREATE TABLE application_migrated (
            application_id TEXT PRIMARY KEY,
            citizen_id TEXT NOT NULL REFERENCES citizen(citizen_id) ON DELETE CASCADE,
            scheme_id INTEGER NOT NULL REFERENCES scheme(scheme_id),
            status TEXT NOT NULL DEFAULT 'started'
                CHECK (status IN ('started', 'documents_ready', 'submitted', 'approved', 'rejected', 'closed')),
            notes TEXT,
            form_data TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            UNIQUE (citizen_id, scheme_id)
        );
        """)
        c.execute("""
        INSERT INTO application_migrated
            (application_id, citizen_id, scheme_id, status, notes, form_data, created_at, updated_at)
        SELECT application_id, citizen_id, scheme_id, status, notes, form_data, created_at, updated_at
        FROM application;
        """)
        c.execute("DROP TABLE application;")
        c.execute("ALTER TABLE application_migrated RENAME TO application;")
        conn.commit()
        c.execute("PRAGMA foreign_keys = ON;")

    # Migration: the Scheme Officer (curator) and Approving Officer (approver)
    # roles were removed; rebuild the citizen table's CHECK without them and
    # drop their accounts. Tables that predate the CHECK constraint (role
    # added via ALTER) are rebuilt too.
    citizen_sql = c.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'citizen';"
    ).fetchone()
    if citizen_sql and (
        "'curator'" in (citizen_sql["sql"] or "")
        or "'approver'" in (citizen_sql["sql"] or "")
        or "CHECK (role" not in (citizen_sql["sql"] or "")
    ):
        # Clear child rows of accounts that are going away first
        for cid in [r[0] for r in c.execute(
            "SELECT citizen_id FROM citizen WHERE role IN ('curator', 'approver');"
        ).fetchall()]:
            c.execute("DELETE FROM notification WHERE recipient_citizen_id = ?;", (cid,))
            c.execute("DELETE FROM user_session WHERE citizen_id = ?;", (cid,))
            c.execute("DELETE FROM application WHERE citizen_id = ?;", (cid,))
            c.execute("DELETE FROM consent_record WHERE citizen_id = ?;", (cid,))
            c.execute("DELETE FROM erasure_request WHERE citizen_id = ?;", (cid,))
        # PRAGMA foreign_keys is a no-op inside a transaction, so commit first.
        conn.commit()
        c.execute("PRAGMA foreign_keys = OFF;")
        c.execute("DROP TABLE IF EXISTS citizen_migrated;")
        c.execute("""
        CREATE TABLE citizen_migrated (
            citizen_id TEXT PRIMARY KEY,
            email_norm TEXT UNIQUE,
            mobile_e164 TEXT UNIQUE,
            password_hash TEXT NOT NULL,
            display_name TEXT,
            role TEXT NOT NULL DEFAULT 'citizen' CHECK (role IN ('citizen', 'admin')),
            gender TEXT CHECK (gender IN ('male', 'female', 'other')),
            preferred_lang TEXT NOT NULL DEFAULT 'en-IN',
            state_code TEXT REFERENCES state_ut(state_code),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            erased_at TEXT
        );
        """)
        c.execute("""
        INSERT INTO citizen_migrated
            (citizen_id, email_norm, mobile_e164, password_hash, display_name, role, gender,
             preferred_lang, state_code, created_at, erased_at)
        SELECT citizen_id, email_norm, mobile_e164, password_hash, display_name, role, gender,
               preferred_lang, state_code, created_at, erased_at
        FROM citizen
        WHERE role IN ('citizen', 'admin');
        """)
        c.execute("DROP TABLE citizen;")
        c.execute("ALTER TABLE citizen_migrated RENAME TO citizen;")
        conn.commit()
        c.execute("PRAGMA foreign_keys = ON;")
        # With FKs restored, removing removed-role accounts cascades their
        # sessions, applications and notifications; decisions keep their audit value.
        c.execute("DELETE FROM citizen WHERE role NOT IN ('citizen', 'admin');")
        # Seeded scheme versions credited the retired Approving Officer account
        # as the checker; re-credit them to the administrator account.
        c.execute(
            "UPDATE scheme_version SET approved_by = 'admin@yojanamitra.in' "
            "WHERE approved_by = 'approver@gov.in';"
        )

    # Older role-table rebuilds ran with foreign keys temporarily disabled.
    # Remove any unusable session rows they may have left behind.
    c.execute("""
        DELETE FROM user_session
        WHERE NOT EXISTS (
            SELECT 1 FROM citizen WHERE citizen.citizen_id = user_session.citizen_id
        );
    """)
    c.execute("CREATE INDEX IF NOT EXISTS idx_user_session_citizen ON user_session(citizen_id, created_at DESC);")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database schema successfully created at", DB_FILE)
