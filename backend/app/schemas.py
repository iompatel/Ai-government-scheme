from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Optional, Any, Literal

# Shared strictness rules: reject anything outside type/length/format.
LANG_PATTERN = r"^[a-z]{2,3}(-[A-Za-z]{2,8})?$"
ID_PATTERN = r"^[0-9a-fA-F-]{8,64}$"
CROCKFORD_ULID = r"^[0-9ABCDEFGHJKMNPQRSTVWXYZ]{26}$"

class StrictModel(BaseModel):
    """Request bodies reject unknown fields outright."""
    model_config = ConfigDict(extra="forbid")

class AnonSessionResponse(BaseModel):
    anon_session_id: str = Field(max_length=64)
    expires_at: str = Field(max_length=32)
    extract_budget: int = Field(ge=0, le=1000)
    check_budget: int = Field(ge=0, le=1000)

class ConsentNoticeResponse(BaseModel):
    notice_id: str = Field(max_length=64)
    lang: str = Field(pattern=LANG_PATTERN, max_length=15)
    body_text: str = Field(max_length=4000)
    effective_from: str = Field(max_length=32)

class ConsentRecordRequest(StrictModel):
    anon_session_id: Optional[str] = Field(default=None, pattern=ID_PATTERN)
    citizen_id: Optional[str] = Field(default=None, pattern=ID_PATTERN)
    notice_id: str = Field(default="notice-2026-08-v3", max_length=64)
    notice_lang: str = Field(default="en-IN", pattern=LANG_PATTERN, max_length=15)
    purpose: Literal["eligibility_screening", "service_improvement"] = "eligibility_screening"
    action: Literal["granted", "withdrawn"] = "granted"

    @model_validator(mode="after")
    def exactly_one_identity(self):
        if (self.anon_session_id is None) == (self.citizen_id is None):
            raise ValueError("exactly one identity is required")
        return self

class ExtractRequest(StrictModel):
    utterance: str = Field(min_length=1, max_length=2000)
    lang: str = Field(default="en-IN", pattern=LANG_PATTERN, max_length=15)
    anon_session_id: Optional[str] = Field(default=None, pattern=ID_PATTERN)

class ClarifyRequest(StrictModel):
    anon_session_id: Optional[str] = Field(default=None, pattern=ID_PATTERN)
    fact_key: str = Field(pattern=r"^[a-z_]{2,40}$")
    variant: Literal["pucca", "kachcha"]

class ConfirmedFactItem(BaseModel):
    value: Any
    unit_code: Optional[str] = Field(default=None, pattern=r"^[a-z_]{2,20}$")
    variant: Optional[str] = Field(default=None, pattern=r"^[a-z]{2,16}$")
    confirmed: bool = True
    source: str = Field(default="extraction", pattern=r"^[a-z_]{2,20}$")

class DecideRequest(StrictModel):
    anon_session_id: Optional[str] = Field(default=None, pattern=ID_PATTERN)
    citizen_id: Optional[str] = Field(default=None, pattern=ID_PATTERN)
    confirmed_facts: dict[str, ConfirmedFactItem] = Field(max_length=16)

    @model_validator(mode="after")
    def identities_are_mutually_exclusive(self):
        if self.anon_session_id is not None and self.citizen_id is not None:
            raise ValueError("citizen_id and anon_session_id are mutually exclusive")
        return self

class SchemeEvaluationResult(BaseModel):
    scheme_code: str = Field(max_length=32)
    name_en: str = Field(max_length=200)
    category: str = Field(max_length=32)
    benefit_summary: str = Field(max_length=1000)
    official_url: str = Field(max_length=300)
    verdict: str  # 'eligible', 'likely_eligible', 'need_information', 'not_eligible'
    outcomes: list[dict]
    questions: list[str]
    rule_set_hash: str = Field(max_length=64)
    reference: str = Field(default="", max_length=32)

class DecideResponse(BaseModel):
    reference: str = Field(max_length=32)
    overall_verdict: str
    results: list[SchemeEvaluationResult]
    version_stamps: dict
    retention_until: str

class ReplayRequest(StrictModel):
    reference: str = Field(pattern=CROCKFORD_ULID)
    mode: Literal["as_decided", "current_rules"] = "as_decided"

class ReplayResponse(BaseModel):
    reference: str = Field(max_length=32)
    mode: str = Field(max_length=20)
    original_verdict: str = Field(max_length=32)
    replayed_verdict: str = Field(max_length=32)
    matches_original: bool
    divergence_cause: Optional[str] = Field(default=None, max_length=40)
    diff: Optional[str] = Field(default=None, max_length=500)

class ErasureRequest(StrictModel):
    anon_session_id: Optional[str] = Field(default=None, pattern=ID_PATTERN)
    otp_code: str = Field(min_length=4, max_length=8, pattern=r"^[0-9]{4,8}$")

class ErasureResponse(BaseModel):
    status: str = Field(max_length=32)
    rows_purged: int = Field(ge=0)
    receipt_code: str = Field(max_length=64)
    message: str = Field(max_length=300)

class RegisterRequest(StrictModel):
    """Open registration creates citizen accounts only — officer accounts are
    provisioned by the department, so there is no role field here."""
    name: str = Field(min_length=1, max_length=80, pattern=r"^[\w\u0900-\u097F\u0A80-\u0AFF .'\-]+$")
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    state_code: Optional[str] = Field(default=None, pattern=r"^[A-Z]{2}$")
    mobile: Optional[str] = Field(default=None, pattern=r"^[0-9+\-\s]{10,15}$")
    gender: Optional[Literal["male", "female", "other"]] = None
    preferred_lang: str = Field(default="en-IN", pattern=LANG_PATTERN, max_length=15)

class LoginRequest(StrictModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)

class UserResponse(BaseModel):
    user_id: str = Field(max_length=64)
    name: str = Field(max_length=80)
    email: str = Field(max_length=254)
    role: str = Field(max_length=16)
    mobile: Optional[str] = Field(default=None, max_length=20)
    gender: Optional[str] = Field(default=None, max_length=10)
    preferred_lang: Optional[str] = Field(default=None, max_length=15)
    created_at: Optional[str] = Field(default=None, max_length=32)
    state_code: Optional[str] = Field(default=None, max_length=2)

class AuthResponse(BaseModel):
    token: str = Field(min_length=16, max_length=128)
    expires_at: str = Field(max_length=32)
    user: UserResponse

class UpdateProfileRequest(StrictModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=80, pattern=r"^[\w\u0900-\u097F\u0A80-\u0AFF .'\-]+$")
    # An empty string explicitly clears the optional mobile number.
    mobile: Optional[str] = Field(default=None, pattern=r"^(|[0-9+\-\s]{10,15})$")
    gender: Optional[Literal["male", "female", "other"]] = None
    preferred_lang: Optional[str] = Field(default=None, pattern=LANG_PATTERN, max_length=15)
    state_code: Optional[str] = Field(default=None, pattern=r"^[A-Z]{2}$")


class AdminUserCreateRequest(StrictModel):
    name: str = Field(min_length=1, max_length=80, pattern=r"^[\w\u0900-\u097F\u0A80-\u0AFF .'\-]+$")
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["citizen", "admin"] = "citizen"
    mobile: Optional[str] = Field(default=None, pattern=r"^[0-9+\-\s]{10,15}$")
    gender: Optional[Literal["male", "female", "other"]] = None
    preferred_lang: Literal["en-IN", "hi-IN", "gu-IN"] = "en-IN"
    state_code: Optional[str] = Field(default=None, pattern=r"^[A-Z]{2}$")


class AdminUserUpdateRequest(StrictModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=80, pattern=r"^[\w\u0900-\u097F\u0A80-\u0AFF .'\-]+$")
    email: Optional[str] = Field(default=None, min_length=5, max_length=254)
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    role: Optional[Literal["citizen", "admin"]] = None
    # An empty string explicitly clears the optional mobile number.
    mobile: Optional[str] = Field(default=None, pattern=r"^(|[0-9+\-\s]{10,15})$")
    gender: Optional[Literal["male", "female", "other"]] = None
    preferred_lang: Optional[Literal["en-IN", "hi-IN", "gu-IN"]] = None
    state_code: Optional[str] = Field(default=None, pattern=r"^[A-Z]{2}$")
    active: Optional[bool] = None

class ApplyRequest(StrictModel):
    scheme_code: str = Field(pattern=r"^[A-Z0-9][A-Z0-9\-]{1,31}$")

class AdminCriterion(StrictModel):
    fact_key: Literal["state_code", "occupation", "social_category", "annual_income", "land_holding", "is_income_tax_payer"]
    op: Literal["num_lte", "num_gte", "text_in_ci", "bool_is"]
    value: str = Field(min_length=1, max_length=200)

class AdminSchemePayload(StrictModel):
    scheme_code: Optional[str] = Field(default=None, pattern=r"^[A-Z0-9][A-Z0-9\-]{1,31}$")
    name_en: str = Field(min_length=2, max_length=200)
    ministry: str = Field(min_length=2, max_length=200)
    jurisdiction: Optional[str] = Field(default=None, pattern=r"^[A-Z]{2}$")
    category: Literal["agriculture", "education", "healthcare", "housing", "women", "finance"]
    benefit_summary: str = Field(min_length=10, max_length=1000)
    official_url: str = Field(pattern=r"^https://[^\s]{4,250}$")
    criteria: Optional[list[AdminCriterion]] = Field(default=None, max_length=12)

class ApplicationStatusUpdate(StrictModel):
    status: Literal["started", "documents_ready", "submitted", "approved", "rejected", "closed"]

class AnswerRequest(StrictModel):
    field_key: str = Field(pattern=r"^[a-z_]{2,40}$")
    raw_answer: str = Field(min_length=1, max_length=500)
    lang: str = Field(default="en-IN", pattern=LANG_PATTERN, max_length=15)


class PortalPlanRequest(StrictModel):
    """Explicit, one-time consent for transferring collected form values to
    the citizen's browser extension. Final review/submission remains manual."""
    consent: Literal[True]

class AssistantChatTurn(StrictModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=500)


class AssistantChatRequest(StrictModel):
    message: str = Field(min_length=1, max_length=500)
    lang: str = Field(default="en-IN", pattern=LANG_PATTERN, max_length=15)
    history: list[AssistantChatTurn] = Field(default_factory=list, max_length=8)

class SendNotificationRequest(StrictModel):
    title: str = Field(min_length=3, max_length=120)
    body: str = Field(min_length=3, max_length=1000)
    recipient_email: Optional[str] = Field(default=None, max_length=254)
    scheme_code: Optional[str] = Field(default=None, pattern=r"^[A-Z0-9][A-Z0-9\-]{1,31}$")
