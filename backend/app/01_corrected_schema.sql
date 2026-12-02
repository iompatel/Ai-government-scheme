-- =====================================================================
-- YojanaMitra -- CORRECTED SCHEMA  (PostgreSQL 15+)
-- Drop-in replacement for the DDL in the Backend Schema Document.
--
-- Every constraint below exists because a defect was DEMONSTRATED in
-- review_build/proof_engine.py. The proof reference is on each one, so a
-- future maintainer can see what breaks if it is removed.
--   E1  operator vocabulary drift        E5  land-unit ambiguity
--   E2  replay parity unprovable         E7  free-text state
--   E3  maker-checker bypass             E8  guessable reference
--   E4  erasure vs immutability          E14 unauthenticated writers
-- =====================================================================

BEGIN;

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE SCHEMA IF NOT EXISTS ym;
SET search_path = ym, public;


-- =====================================================================
-- 1. REFERENCE DATA -- the vocabularies the engine is allowed to use.
--    These are tables, not comments in a spec, because E1 and E7 both
--    happened by writing a vocabulary down in prose and then diverging
--    from it somewhere else.
-- =====================================================================

-- E7: `state VARCHAR(50)` free text meant six of seven realistic
-- spellings of "Gujarat" missed the land-conversion lookup.
CREATE TABLE state_ut (
    state_code       CHAR(2)      PRIMARY KEY,          -- ISO 3166-2:IN suffix
    lgd_code         SMALLINT     NOT NULL UNIQUE,      -- MoPR Local Govt Directory
    name_en          TEXT         NOT NULL UNIQUE,
    is_active        BOOLEAN      NOT NULL DEFAULT TRUE
);

-- Accepted spellings resolve to a code. The extraction layer writes a
-- raw string here and gets a code back, or gets nothing and must ask.
CREATE TABLE state_alias (
    alias_norm       TEXT         PRIMARY KEY,          -- lower(unaccent(trim(x)))
    state_code       CHAR(2)      NOT NULL REFERENCES state_ut(state_code),
    source           TEXT         NOT NULL              -- 'lgd' | 'curated' | 'observed'
);

-- E1: the operator domain is a table with exactly one row per operator
-- the engine implements. A rule cannot store an operator the engine
-- cannot dispatch, because the FK refuses it at INSERT time. This is the
-- fix for `less_than_or_equal` silently evaluating to FALSE.
CREATE TABLE rule_operator (
    op_code          TEXT         PRIMARY KEY,
    arity            SMALLINT     NOT NULL CHECK (arity IN (1, 2)),
    operand_kind     TEXT         NOT NULL
        CHECK (operand_kind IN ('numeric', 'text', 'boolean', 'date', 'set')),
    engine_symbol    TEXT         NOT NULL UNIQUE,      -- the dispatch key in engine.py
    introduced_in    TEXT         NOT NULL,             -- operator-registry version
    retired_in       TEXT
);

INSERT INTO rule_operator
    (op_code, arity, operand_kind, engine_symbol, introduced_in) VALUES
    ('num_lte',      2, 'numeric', 'num_lte',      '1.0.0'),
    ('num_gte',      2, 'numeric', 'num_gte',      '1.0.0'),
    ('num_lt',       2, 'numeric', 'num_lt',       '1.0.0'),
    ('num_gt',       2, 'numeric', 'num_gt',       '1.0.0'),
    ('num_between',  2, 'numeric', 'num_between',  '1.0.0'),
    ('text_eq_ci',   2, 'text',    'text_eq_ci',   '1.0.0'),
    ('text_in_ci',   2, 'set',     'text_in_ci',   '1.0.0'),
    ('bool_is',      2, 'boolean', 'bool_is',      '1.0.0'),
    ('date_before',  2, 'date',    'date_before',  '1.0.0'),
    ('date_after',   2, 'date',    'date_after',   '1.0.0');
-- Note the naming: every code carries its operand kind. '<=' was
-- ambiguous between numbers and dates and invited the drift in E1.

-- E5: 10 bigha in Rajasthan is BOTH 1.62 ha and 2.53 ha depending on
-- whether the local usage is kachcha or pucca, and both are lawful in
-- the same state. A unit is therefore keyed by (code, state, variant),
-- and `is_ambiguous` forces the engine to ask instead of guess.
CREATE TABLE land_unit (
    unit_id          BIGSERIAL    PRIMARY KEY,
    unit_code        TEXT         NOT NULL,             -- 'bigha','vigha','guntha','acre',...
    state_code       CHAR(2)      REFERENCES state_ut(state_code),  -- NULL = national
    variant          TEXT         NOT NULL DEFAULT 'default',       -- 'pucca','kachcha',...
    sq_m_per_unit    NUMERIC(18,6) NOT NULL CHECK (sq_m_per_unit > 0),
    is_ambiguous     BOOLEAN      NOT NULL DEFAULT FALSE,
    authority        TEXT         NOT NULL,             -- the citation, not "common usage"
    UNIQUE (unit_code, state_code, variant),
    -- a state-specific unit must never be silently treated as national
    CHECK (state_code IS NOT NULL OR variant = 'default')
);

INSERT INTO state_ut (state_code, lgd_code, name_en) VALUES
    ('GJ', 24, 'Gujarat'), ('RJ', 8, 'Rajasthan'), ('MH', 27, 'Maharashtra');

INSERT INTO land_unit
    (unit_code, state_code, variant, sq_m_per_unit, is_ambiguous, authority) VALUES
    ('hectare',  NULL, 'default',  10000.000000, FALSE, 'SI / BIS'),
    ('acre',     NULL, 'default',   4046.856422, FALSE, 'SI / BIS'),
    ('sq_m',     NULL, 'default',      1.000000, FALSE, 'SI'),
    ('vigha',    'GJ', 'default',   1618.742500, FALSE, 'GJ revenue manual'),
    ('guntha',   'GJ', 'default',    101.171411, FALSE, 'GJ revenue manual'),
    ('bigha',    'RJ', 'kachcha',   1618.742500, TRUE,  'RJ revenue: 1 bigha = 17424 sq ft'),
    ('bigha',    'RJ', 'pucca',     2529.285156, TRUE,  'RJ revenue: 1 bigha = 27225 sq ft');


-- =====================================================================
-- 2. CITIZEN IDENTITY
--    No Aadhaar number, no Aadhaar hash, no last-four. A hash of a
--    12-digit number is brute-forceable in seconds, so "we only store
--    the hash" is not a control.
-- =====================================================================

CREATE TABLE citizen (
    citizen_id       UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    email_norm       TEXT         UNIQUE,               -- lower(trim(email))
    mobile_e164      TEXT         UNIQUE CHECK (mobile_e164 ~ '^\+91[6-9][0-9]{9}$'),
    password_hash    TEXT         NOT NULL,             -- bcrypt cost >= 12
    display_name     TEXT,
    preferred_lang   CHAR(5)      NOT NULL DEFAULT 'en-IN'
        CHECK (preferred_lang IN ('en-IN', 'hi-IN', 'gu-IN')),
    state_code       CHAR(2)      REFERENCES state_ut(state_code),
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    erased_at        TIMESTAMPTZ,                       -- see erasure_request
    CHECK (email_norm IS NOT NULL OR mobile_e164 IS NOT NULL)
);

-- E14: /chat/extract and /eligibility/check are public and both spend a
-- shared resource. An anonymous caller still needs an identity to budget
-- against and to attach an audit row to.
CREATE TABLE anon_session (
    anon_session_id  UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    issued_at        TIMESTAMPTZ  NOT NULL DEFAULT now(),
    expires_at       TIMESTAMPTZ  NOT NULL,
    ip_prefix        INET,                              -- /24 or /48 only, never the full IP
    extract_calls    INTEGER      NOT NULL DEFAULT 0 CHECK (extract_calls >= 0),
    check_calls      INTEGER      NOT NULL DEFAULT 0 CHECK (check_calls  >= 0),
    CHECK (expires_at > issued_at),
    CHECK (expires_at <= issued_at + INTERVAL '2 hours')
);

-- DPDP s6: consent must be recorded, granular, and withdrawable, and the
-- notice text the citizen actually saw must be reproducible later.
--
-- Two defects found while deriving the ER diagram from this file, both fixed here.
-- (a) PRIMARY KEY (notice_id) alone permits exactly one row per notice, so the
--     same notice could not exist in Gujarati, Hindi and English -- which is the
--     whole point of a Gujarat-facing service. The key is (notice_id, lang), and
--     the UNIQUE (notice_id, lang) it replaces was that key written in the wrong
--     place.
-- (b) consent_record.notice_id was free text with no foreign key, so the notice
--     a citizen consented to could be deleted, edited, or never have existed,
--     and the reproducibility this comment claims was unenforced. The reference
--     is composite because the notice a citizen saw is a body of text in one
--     specific language, not a notice id in the abstract.
CREATE TABLE consent_notice (
    notice_id        TEXT         NOT NULL,             -- e.g. 'notice-2026-08-v3'
    lang             CHAR(5)      NOT NULL,
    body_text        TEXT         NOT NULL,
    effective_from   DATE         NOT NULL,
    PRIMARY KEY (notice_id, lang)
);

CREATE TABLE consent_record (
    consent_id       BIGSERIAL    PRIMARY KEY,
    citizen_id       UUID         REFERENCES citizen(citizen_id) ON DELETE RESTRICT,
    anon_session_id  UUID         REFERENCES anon_session(anon_session_id),
    notice_id        TEXT         NOT NULL,
    notice_lang      CHAR(5)      NOT NULL,
    purpose          TEXT         NOT NULL
        CHECK (purpose IN ('eligibility_screening', 'service_improvement')),
    granted_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    withdrawn_at     TIMESTAMPTZ,
    -- RESTRICT, not CASCADE: a notice with consents recorded against it must not
    -- be deletable, or withdrawing the notice would erase the evidence of consent.
    FOREIGN KEY (notice_id, notice_lang)
        REFERENCES consent_notice(notice_id, lang) ON DELETE RESTRICT,
    CHECK (withdrawn_at IS NULL OR withdrawn_at >= granted_at),
    -- exactly one subject, never both and never neither
    CHECK ((citizen_id IS NULL) <> (anon_session_id IS NULL))
);


-- =====================================================================
-- 3. SCHEME CATALOGUE AND VERSIONED RULE SETS
-- =====================================================================

CREATE TABLE scheme (
    scheme_id        BIGSERIAL    PRIMARY KEY,
    scheme_code      TEXT         NOT NULL UNIQUE,      -- 'PM-KISAN', 'MYSY-GJ'
    ministry         TEXT         NOT NULL,
    jurisdiction     CHAR(2)      REFERENCES state_ut(state_code),  -- NULL = central
    official_url     TEXT         NOT NULL CHECK (official_url ~ '^https://'),
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- E2: a decision must name the exact rule text that produced it. The
-- unit of publication is therefore an immutable, hash-identified version.
CREATE TABLE scheme_version (
    scheme_version_id BIGSERIAL   PRIMARY KEY,
    scheme_id        BIGINT       NOT NULL REFERENCES scheme(scheme_id),
    version_number   INTEGER      NOT NULL CHECK (version_number > 0),
    lifecycle_state  TEXT         NOT NULL
        CHECK (lifecycle_state IN ('draft', 'in_review', 'published', 'superseded')),
    rules_hash       CHAR(64)     NOT NULL,             -- sha256 of the canonical rule JSON
    operator_registry_version TEXT NOT NULL,            -- pins the E1 vocabulary
    source_citation  TEXT         NOT NULL,             -- gazette / circular reference
    effective_from   DATE         NOT NULL,
    effective_to     DATE,
    created_by       TEXT         NOT NULL,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    approved_by      TEXT,
    approved_at      TIMESTAMPTZ,
    UNIQUE (scheme_id, version_number),

    -- E3, part 1: the original constraint. Keeps out self-approval.
    CHECK (approved_by IS NULL OR approved_by <> created_by),

    -- E3, part 2: THE MISSING ONE. The original DDL accepted a row in
    -- state 'published' with approved_by NULL, which made four-eyes
    -- optional. Proven by execution in proof_engine.py::e3_maker_checker.
    CHECK (lifecycle_state <> 'published' OR approved_by IS NOT NULL),
    CHECK ((approved_by IS NULL) = (approved_at IS NULL)),
    CHECK (effective_to IS NULL OR effective_to > effective_from)
);

-- At most one published version per scheme at a time. A plain UNIQUE
-- cannot say this; a partial unique index can.
CREATE UNIQUE INDEX scheme_version_one_published
    ON scheme_version (scheme_id)
    WHERE lifecycle_state = 'published';

CREATE TABLE rule_group (
    rule_group_id    BIGSERIAL    PRIMARY KEY,
    scheme_version_id BIGINT      NOT NULL
        REFERENCES scheme_version(scheme_version_id) ON DELETE CASCADE,
    group_kind       TEXT         NOT NULL
        CHECK (group_kind IN ('inclusion', 'exclusion', 'verification')),
    -- rules WITHIN a group are OR'd; groups are AND'd. The original
    -- schema had a rule_group column but the engine only ever did a flat
    -- AND, so no scheme with an "either/or" criterion could be expressed.
    combinator       TEXT         NOT NULL DEFAULT 'any_of'
        CHECK (combinator IN ('any_of', 'all_of')),
    display_order    SMALLINT     NOT NULL DEFAULT 0,
    explain_en       TEXT         NOT NULL,
    UNIQUE (scheme_version_id, group_kind, display_order)
);

CREATE TABLE rule (
    rule_id          BIGSERIAL    PRIMARY KEY,
    rule_group_id    BIGINT       NOT NULL
        REFERENCES rule_group(rule_group_id) ON DELETE CASCADE,
    fact_key         TEXT         NOT NULL,             -- FK to fact_schema below
    op_code          TEXT         NOT NULL REFERENCES rule_operator(op_code),
    -- Values are stored per operand kind so a numeric rule can never be
    -- compared against a string. `text_in_ci` uses value_text_set.
    value_num_low    NUMERIC(18,4),
    value_num_high   NUMERIC(18,4),
    value_text_set   TEXT[],
    value_bool       BOOLEAN,
    value_date       DATE,
    unit_code        TEXT,                              -- required iff the fact has a unit
    is_required      BOOLEAN      NOT NULL DEFAULT TRUE,
    explain_en       TEXT         NOT NULL,
    CHECK (value_num_high IS NULL OR value_num_low IS NULL
           OR value_num_high >= value_num_low),
    -- exactly one operand family populated
    CHECK ((value_num_low IS NOT NULL)::int + (value_text_set IS NOT NULL)::int
         + (value_bool    IS NOT NULL)::int + (value_date     IS NOT NULL)::int = 1)
);

-- The fact vocabulary is also a table, for the same reason the operator
-- vocabulary is: so a rule cannot reference a fact the extractor never
-- produces, which is how `required` came to be silently ignored.
CREATE TABLE fact_schema (
    fact_key         TEXT         PRIMARY KEY,
    operand_kind     TEXT         NOT NULL
        CHECK (operand_kind IN ('numeric', 'text', 'boolean', 'date', 'set')),
    unit_dimension   TEXT,                              -- 'area','currency', NULL
    is_sensitive     BOOLEAN      NOT NULL DEFAULT FALSE,  -- DPDP: caste, disability, income
    retention_days   SMALLINT     NOT NULL DEFAULT 180 CHECK (retention_days > 0)
);

INSERT INTO fact_schema (fact_key, operand_kind, unit_dimension, is_sensitive) VALUES
    ('land_holding',        'numeric', 'area',     FALSE),
    ('annual_income',       'numeric', 'currency', TRUE),
    ('social_category',     'text',    NULL,       TRUE),
    ('disability_percent',  'numeric', NULL,       TRUE),
    ('occupation',          'text',    NULL,       FALSE),
    ('is_income_tax_payer', 'boolean', NULL,       FALSE),
    ('state_code',          'text',    NULL,       FALSE),
    ('date_of_birth',       'date',    NULL,       TRUE);

ALTER TABLE rule
    ADD CONSTRAINT rule_fact_fk FOREIGN KEY (fact_key)
        REFERENCES fact_schema(fact_key);


-- =====================================================================
-- 4. DECISIONS AND THE AUDIT TRAIL
-- =====================================================================

-- E8: 'D-7QK4' is 1.68 million values. A single 40-citizen-a-day kiosk
-- reaches a 1% collision probability in under five days, and the value is
-- short enough to enumerate, so it must never be an access token either.
CREATE TABLE decision (
    decision_id      UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    -- 26-char Crockford base32 (ULID). Shown to the citizen, but NEVER
    -- sufficient on its own to read the decision back.
    reference        CHAR(26)     NOT NULL UNIQUE
        CHECK (reference ~ '^[0-9ABCDEFGHJKMNPQRSTVWXYZ]{26}$'),
    citizen_id       UUID         REFERENCES citizen(citizen_id) ON DELETE SET NULL,
    anon_session_id  UUID         REFERENCES anon_session(anon_session_id),
    scheme_version_id BIGINT      NOT NULL
        REFERENCES scheme_version(scheme_version_id),
    verdict          TEXT         NOT NULL
        CHECK (verdict IN ('eligible', 'likely_eligible',
                           'need_information', 'not_eligible')),

    -- E2: the four stamps that make replay meaningful. The original row
    -- carried engine_version alone, so a lawful rule amendment was
    -- indistinguishable from engine drift and the "100% replay parity"
    -- KPI could never be honestly reported.
    engine_version            TEXT NOT NULL,
    rule_set_hash             CHAR(64) NOT NULL,   -- must equal the version's rules_hash
    operator_registry_version TEXT NOT NULL,
    unit_table_version        TEXT NOT NULL,       -- land_unit is an input, so pin it

    facts_hash       CHAR(64)     NOT NULL,        -- sha256 of canonical facts JSON
    rule_outcomes    JSONB        NOT NULL,        -- per-rule pass/fail + explain key
    decided_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    retention_until  DATE         NOT NULL,
    CHECK ((citizen_id IS NULL) <> (anon_session_id IS NULL)),
    CHECK (retention_until > decided_at::date)
);

-- E4, part 1: the facts snapshot is separated from the audit row.
-- Nulling user_id on the audit row left income, caste, disability and
-- land holding in place, so "erasure" was pseudonymisation. Now the
-- identifying payload lives in its own table with its own lifetime and
-- can be dropped without touching the decision record.
CREATE TABLE decision_facts (
    decision_id      UUID         PRIMARY KEY
        REFERENCES decision(decision_id) ON DELETE CASCADE,
    facts_raw        JSONB,                        -- purgeable
    facts_generalised JSONB       NOT NULL,        -- income band, not income
    purged_at        TIMESTAMPTZ,
    CHECK (purged_at IS NULL OR facts_raw IS NULL)  -- purged means actually gone
);

CREATE TABLE erasure_request (
    erasure_id       BIGSERIAL    PRIMARY KEY,
    citizen_id       UUID         NOT NULL REFERENCES citizen(citizen_id),
    requested_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    -- DPDP gives the citizen a right to erasure; retention law gives the
    -- department a duty to keep the decision. Both are satisfiable only
    -- if the two are stored separately, which is why decision_facts exists.
    completed_at     TIMESTAMPTZ,
    rows_purged      INTEGER,
    outcome          TEXT         CHECK (outcome IN ('completed', 'partial_by_law')),
    legal_basis_kept TEXT,                        -- cite the retention rule, if partial
    CHECK (completed_at IS NULL OR outcome IS NOT NULL),
    CHECK (outcome <> 'partial_by_law' OR legal_basis_kept IS NOT NULL)
);

-- E4, part 2: `DO INSTEAD NOTHING` discards the write and raises nothing,
-- so the application reported a successful erasure that never happened.
-- An immutability control must FAIL LOUDLY, and it must cover DELETE --
-- the original rule covered UPDATE only, leaving the "immutable" log
-- freely deletable.
CREATE OR REPLACE FUNCTION decision_is_append_only()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION
        'decision rows are append-only (attempted % on reference %)',
        TG_OP, COALESCE(OLD.reference, NEW.reference)
        USING ERRCODE = 'restrict_violation',
              HINT = 'Correct a decision by superseding it; purge facts via erasure_request.';
END;
$$;

CREATE TRIGGER decision_no_update
    BEFORE UPDATE ON decision
    FOR EACH ROW EXECUTE FUNCTION decision_is_append_only();

CREATE TRIGGER decision_no_delete
    BEFORE DELETE ON decision
    FOR EACH ROW EXECUTE FUNCTION decision_is_append_only();

-- Published rule sets are immutable for the same reason. The documents
-- promised this ("database triggers forbid in-place mutation") and also
-- offered an 'Edit Rules' action on a published scheme; only one of those
-- can be true. This makes the promise the true one.
CREATE OR REPLACE FUNCTION scheme_version_published_is_frozen()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.lifecycle_state = 'published'
       AND NEW.lifecycle_state NOT IN ('published', 'superseded') THEN
        RAISE EXCEPTION 'a published scheme version cannot return to %',
            NEW.lifecycle_state USING ERRCODE = 'restrict_violation';
    END IF;
    IF OLD.lifecycle_state = 'published'
       AND (NEW.rules_hash <> OLD.rules_hash
            OR NEW.operator_registry_version <> OLD.operator_registry_version) THEN
        RAISE EXCEPTION 'published rules are frozen; create a new version instead'
            USING ERRCODE = 'restrict_violation';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER scheme_version_freeze
    BEFORE UPDATE ON scheme_version
    FOR EACH ROW EXECUTE FUNCTION scheme_version_published_is_frozen();

-- The replay comparison the admin console runs. Storing it makes the
-- parity KPI measurable instead of asserted, and separates the two
-- causes of a mismatch that the original design conflated.
CREATE TABLE replay_result (
    replay_id        BIGSERIAL    PRIMARY KEY,
    decision_id      UUID         NOT NULL REFERENCES decision(decision_id),
    replayed_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    replay_mode      TEXT         NOT NULL
        CHECK (replay_mode IN ('as_decided', 'current_rules')),
    replayed_verdict TEXT         NOT NULL,
    matches_original BOOLEAN      NOT NULL,
    divergence_cause TEXT
        CHECK (divergence_cause IN ('engine_change', 'rule_amendment',
                                    'unit_table_change', 'unknown')),
    -- 'as_decided' reconstructs the pinned rule set and MUST match;
    -- 'current_rules' answers a different question ("would this citizen
    -- still qualify today?") and is allowed to differ.
    CHECK (replay_mode <> 'as_decided' OR matches_original),
    CHECK (matches_original OR divergence_cause IS NOT NULL)
);

CREATE TABLE admin_action_log (
    action_id        BIGSERIAL    PRIMARY KEY,
    actor            TEXT         NOT NULL,
    action           TEXT         NOT NULL,
    target_table     TEXT         NOT NULL,
    target_pk        TEXT         NOT NULL,
    before_state     JSONB,
    after_state      JSONB,
    occurred_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    request_id       UUID         NOT NULL
);

CREATE TRIGGER admin_log_no_update
    BEFORE UPDATE OR DELETE ON admin_action_log
    FOR EACH ROW EXECUTE FUNCTION decision_is_append_only();


-- =====================================================================
-- 5. INDEXES that serve an actual query
-- =====================================================================
CREATE INDEX decision_citizen_recent
    ON decision (citizen_id, decided_at DESC) WHERE citizen_id IS NOT NULL;
CREATE INDEX decision_retention_sweep
    ON decision (retention_until);
CREATE INDEX decision_facts_unpurged
    ON decision_facts (decision_id) WHERE purged_at IS NULL;
CREATE INDEX rule_by_group ON rule (rule_group_id);
CREATE INDEX rule_group_by_version ON rule_group (scheme_version_id);
CREATE INDEX scheme_version_effective
    ON scheme_version (scheme_id, effective_from DESC);
CREATE INDEX land_unit_lookup ON land_unit (unit_code, state_code);

COMMIT;

-- =====================================================================
-- WHAT THIS FILE STILL DOES NOT DO, stated plainly rather than implied:
--   * Row-level security is not enabled. If any application role can see
--     all rows, these constraints protect integrity but not confidentiality.
--   * Encryption at rest is a deployment property, not a DDL property.
--     decision_facts.facts_raw is the column that needs it.
--   * The retention sweep is a scheduled job; the index above only makes
--     it cheap. A retention_until column with no job that reads it is a
--     comment, and the original documents specified exactly that.
-- =====================================================================
