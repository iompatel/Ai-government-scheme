export type Language = 'en-IN' | 'hi-IN' | 'gu-IN';

/** The states supported across the app — mirrors the state_ut seed table. */
export const STATES: Array<{ code: string; name: string }> = [
  { code: 'GJ', name: 'Gujarat' },
  { code: 'RJ', name: 'Rajasthan' },
  { code: 'MH', name: 'Maharashtra' },
  { code: 'MP', name: 'Madhya Pradesh' },
  { code: 'UP', name: 'Uttar Pradesh' },
  { code: 'DL', name: 'Delhi' },
  { code: 'KA', name: 'Karnataka' },
  { code: 'TN', name: 'Tamil Nadu' },
  { code: 'PB', name: 'Punjab' },
  { code: 'HR', name: 'Haryana' },
  { code: 'BR', name: 'Bihar' },
  { code: 'JH', name: 'Jharkhand' },
  { code: 'WB', name: 'West Bengal' },
  { code: 'OD', name: 'Odisha' },
  { code: 'CH', name: 'Chhattisgarh' },
  { code: 'UK', name: 'Uttarakhand' },
  { code: 'HP', name: 'Himachal Pradesh' },
  { code: 'AS', name: 'Assam' },
  { code: 'KL', name: 'Kerala' },
  { code: 'AP', name: 'Andhra Pradesh' },
  { code: 'TS', name: 'Telangana' },
  { code: 'GA', name: 'Goa' },
  { code: 'TR', name: 'Tripura' },
];

export const STATE_NAMES: Record<string, string> = Object.fromEntries(
  STATES.map((s) => [s.code, s.name])
);

export type Verdict = 'eligible' | 'likely_eligible' | 'need_information' | 'not_eligible';

export type Role = 'citizen' | 'admin';

export const ROLE_LABELS: Record<Role, string> = {
  citizen: 'Citizen',
  admin: 'Administrator',
};

export interface User {
  user_id: string;
  name: string;
  email: string;
  role: Role;
  mobile?: string | null;
  gender?: 'male' | 'female' | 'other' | null;
  preferred_lang?: string | null;
  created_at?: string | null;
  state_code?: string | null;
}

export type ApplicationStatus = 'started' | 'documents_ready' | 'submitted' | 'approved' | 'rejected' | 'closed';

export const STATUS_LABELS: Record<ApplicationStatus, string> = {
  started: 'Started',
  documents_ready: 'Documents ready',
  submitted: 'Marked submitted on portal',
  approved: 'Approved',
  rejected: 'Rejected',
  closed: 'Closed',
};

export interface NotificationItem {
  notification_id: string;
  kind: 'broadcast' | 'application_status';
  title: string;
  body: string;
  scheme_code: string | null;
  created_at: string;
  read_at: string | null;
}

export interface AdminNotification {
  title: string;
  body: string;
  kind: string;
  scheme_code: string | null;
  created_by: string | null;
  created_at: string;
  recipient_email: string;
  recipient_name: string;
  is_read: number;
}

export interface AdminUserSummary {
  user_id: string;
  name: string;
  email: string;
  mobile: string | null;
  gender: string | null;
  role: Role;
  preferred_lang: string;
  state_code: string | null;
  created_at: string;
  active: boolean;
  deactivated_at: string | null;
  application_count: number;
  session_count: number;
  active_session_count: number;
  last_login_at: string | null;
  last_seen_at: string | null;
}

export interface AdminUserSession {
  session_id: string;
  login_at: string;
  last_seen_at: string | null;
  expires_at: string;
  logout_at: string | null;
  logout_reason: string | null;
  status: 'active' | 'signed_out' | 'expired';
}

export interface AdminUserApplication {
  application_id: string;
  scheme_code: string;
  name_en: string;
  status: ApplicationStatus;
  created_at: string;
  updated_at: string;
}

export interface AdminUserDetail extends AdminUserSummary {
  sessions: AdminUserSession[];
  applications: AdminUserApplication[];
  decision_count: number;
}

export interface AdminUsersResponse {
  users: AdminUserSummary[];
  summary: { total: number; active: number; online: number; admins: number };
}

export interface AdminUserCreatePayload {
  name: string;
  email: string;
  password: string;
  role: Role;
  mobile?: string;
  gender?: 'male' | 'female' | 'other';
  preferred_lang?: Language;
  state_code?: string;
}

export interface AdminUserUpdatePayload {
  name?: string;
  email?: string;
  password?: string;
  role?: Role;
  mobile?: string | null;
  gender?: 'male' | 'female' | 'other' | null;
  preferred_lang?: Language;
  state_code?: string | null;
  active?: boolean;
}

export interface Application {
  application_id: string;
  scheme_code: string;
  name_en: string;
  status: ApplicationStatus;
  created_at: string;
  updated_at: string;
  official_url?: string;
}

export interface AdminApplication extends Application {
  applicant_name: string;
  applicant_email: string;
  applicant_mobile: string | null;
  applicant_gender: string | null;
  applicant_role: string;
}

export type SchemeLifecycle = 'draft' | 'in_review' | 'published' | 'superseded';

export interface Criterion {
  fact_key: string;
  op: string;
  value: string;
}

export interface AdminSchemeRow {
  scheme_code: string;
  name_en: string;
  ministry: string;
  jurisdiction: string | null;
  category: string;
  benefit_summary: string;
  official_url: string;
  created_at?: string;
  lifecycle_state: SchemeLifecycle;
  version_number: number;
  application_count: number;
}

export interface AdminSchemeDetail extends AdminSchemeRow {
  has_published: boolean;
  pending_draft: boolean;
  criteria: Criterion[];
}

export interface FormFieldState {
  field_key: string;
  label_en: string;
  value_kind: string;
  required: boolean;
  state: 'from_account' | 'answered' | 'missing';
  display?: string | null;
  options?: string[] | null;
}

export interface ApplicationEvent {
  kind: string;
  message_en: string;
  actor?: string | null;
  created_at: string;
}

export interface ApplicationFormState {
  application_id: string;
  scheme_code: string;
  scheme_name: string;
  official_url: string;
  status: ApplicationStatus;
  fields: FormFieldState[];
  required_total: number;
  required_filled: number;
  missing_labels: string[];
  completed: boolean;
  ai_message: string;
  watch_note: string;
  events: ApplicationEvent[];
}

export interface PortalFillField {
  field_key: string;
  label: string;
  value_kind: string;
  required: boolean;
  value: string | number | boolean | Record<string, string | number | boolean>;
  display: string;
  options?: string[] | null;
  source: 'account' | 'assistant';
  sensitive: boolean;
}

export interface PortalFillPlan {
  version: 1;
  application_id: string;
  scheme_code: string;
  scheme_name: string;
  official_url: string;
  allowed_host: string;
  created_at: string;
  expires_at: string;
  fields: PortalFillField[];
  safety: {
    review_required: true;
    final_submission_manual: true;
    otp_manual: true;
    captcha_manual: true;
    esign_manual: true;
    document_upload_manual: true;
  };
}

export interface AuthResponse {
  token: string;
  expires_at: string;
  user: User;
}

export interface ExtractedFacts {
  land_holding?: number | null;
  land_unit?: string | null;
  land_variant?: string | null;
  annual_income?: number | null;
  social_category?: string | null;
  occupation?: string | null;
  is_income_tax_payer?: boolean | null;
  state_code?: string | null;
}

export interface ConfirmedFactItem {
  value: string | number | boolean | null;
  unit_code?: string | null;
  variant?: string | null;
  confirmed: boolean;
  source: string;
}

export interface SchemeResult {
  scheme_code: string;
  name_en: string;
  category: string;
  benefit_summary: string;
  official_url: string;
  verdict: Verdict;
  outcomes: Array<{
    fact_key: string;
    op_code: string;
    group_kind: string;
    result: string;
    reason?: string;
  }>;
  questions: string[];
  rule_set_hash: string;
  reference: string;
}

export interface DecideResponse {
  reference: string;
  overall_verdict: Verdict;
  results: SchemeResult[];
  version_stamps: {
    engine_version: string;
    operator_registry_version: string;
    unit_table_version: string;
    contract_version: string;
  };
  retention_until: string;
}

export interface ReplayResponse {
  reference: string;
  mode: string;
  original_verdict: string;
  replayed_verdict: string;
  matches_original: boolean;
  divergence_cause?: string | null;
  diff?: string | null;
}
