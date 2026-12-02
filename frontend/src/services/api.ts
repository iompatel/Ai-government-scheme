import {
  ConfirmedFactItem, DecideResponse, Language, User, AuthResponse,
  Application, AdminApplication, ApplicationStatus, ApplicationFormState,
  AdminSchemeRow, AdminSchemeDetail, Criterion, NotificationItem, AdminNotification,
  AdminUserDetail, AdminUserCreatePayload, AdminUserUpdatePayload, AdminUsersResponse,
  PortalFillPlan,
} from '../types';

// In local development, Next.js proxies this same-origin path to FastAPI.
// This avoids browser CORS/localhost resolution failures. Deployments can
// still point directly to an API by defining NEXT_PUBLIC_API_URL.
const API_BASE = process.env.NEXT_PUBLIC_API_URL || '/backend-api';
const DEFAULT_TIMEOUT_MS = 20_000;

// ---------------------------------------------------------------------------
// Auth session storage: the token lives in localStorage; a custom event lets
// every mounted component (header, admin gate) react to sign-in/sign-out.
// ---------------------------------------------------------------------------

const TOKEN_KEY = 'ym_token';
const USER_KEY = 'ym_user';
const ANON_SESSION_KEY = 'ym_anon_session';
export const AUTH_EVENT = 'ym-auth-changed';

/** A typed API failure so the UI can show actionable, non-cryptic messages. */
export class ApiError extends Error {
  readonly status?: number;
  readonly retryAfter?: number;
  readonly kind: 'network' | 'timeout' | 'http';

  constructor(message: string, options: { status?: number; retryAfter?: number; kind?: 'network' | 'timeout' | 'http' } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = options.status;
    this.retryAfter = options.retryAfter;
    this.kind = options.kind || 'http';
  }
}

export function errorMessage(error: unknown, fallback: string): string {
  return error instanceof Error && error.message ? error.message : fallback;
}

function responseDetail(data: unknown): string | undefined {
  if (typeof data !== 'object' || data === null || !('detail' in data)) return undefined;
  const detail = (data as { detail?: unknown }).detail;
  if (typeof detail === 'string') return detail;
  // FastAPI validation errors arrive as a list of {loc, msg, type} objects.
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0];
    if (typeof first === 'object' && first !== null && 'msg' in first) {
      const msg = (first as { msg?: unknown }).msg;
      if (typeof msg === 'string') return msg;
    }
  }
  return undefined;
}

function retryAfterSeconds(res: Response): number | undefined {
  const raw = res.headers.get('Retry-After');
  if (!raw) return undefined;
  const seconds = Number(raw);
  if (Number.isFinite(seconds) && seconds > 0) return Math.ceil(seconds);
  const at = Date.parse(raw);
  if (Number.isFinite(at)) return Math.max(1, Math.ceil((at - Date.now()) / 1000));
  return undefined;
}

async function readJson(res: Response): Promise<unknown> {
  const text = await res.text();
  if (!text) return {};
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return {};
  }
}

/**
 * Single fetch path for JSON endpoints. It never lets an HTML proxy error page
 * surface as "Unexpected token '<'", never hangs indefinitely, and gives rate
 * limits a retry countdown the sign-in screen can display.
 */
export async function apiRequest<T>(
  path: string,
  options: RequestInit & { auth?: boolean; timeoutMs?: number } = {},
): Promise<T> {
  const { auth = false, timeoutMs = DEFAULT_TIMEOUT_MS, ...init } = options;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        ...(init.body ? { 'Content-Type': 'application/json' } : {}),
        ...(auth ? authHeaders() : {}),
        ...init.headers,
      },
      signal: init.signal || controller.signal,
    });
  } catch (error) {
    if ((error as Error)?.name === 'AbortError') {
      throw new ApiError('The server took too long to respond. Please try again.', { kind: 'timeout' });
    }
    throw new ApiError(
      'Cannot reach the YojanaMitra server. Please make sure the backend is running and try again.',
      { kind: 'network' },
    );
  } finally {
    clearTimeout(timeout);
  }

  const data = await readJson(res);
  if (!res.ok) {
    const detail = responseDetail(data);
    let message = detail;
    if (res.status === 401 && auth) {
      clearAuthSession();
      message = detail || 'Your session has expired. Please sign in again.';
    } else if (res.status === 429) {
      message = detail || 'Too many attempts. Please wait a moment and try again.';
    } else if (res.status >= 500) {
      message = 'The YojanaMitra server had a problem. Please try again in a moment.';
    } else if (!message) {
      message = `The request failed (HTTP ${res.status}). Please try again.`;
    }
    throw new ApiError(message, {
      status: res.status,
      retryAfter: retryAfterSeconds(res),
      kind: 'http',
    });
  }
  return data as T;
}

export async function checkServerHealth(): Promise<boolean> {
  try {
    const data = await apiRequest<{ status?: string }>('/health', { timeoutMs: 5_000 });
    return data.status === 'healthy';
  } catch {
    return false;
  }
}

export function getStoredUser(): User | null {
  if (typeof window === 'undefined') return null;
  try {
    const raw = window.localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as User) : null;
  } catch {
    return null;
  }
}

export function setAuthSession(auth: AuthResponse) {
  window.localStorage.setItem(TOKEN_KEY, auth.token);
  window.localStorage.setItem(USER_KEY, JSON.stringify(auth.user));
  window.dispatchEvent(new Event(AUTH_EVENT));
}

export function updateStoredUser(user: User) {
  window.localStorage.setItem(USER_KEY, JSON.stringify(user));
  window.dispatchEvent(new Event(AUTH_EVENT));
}

export function clearAuthSession() {
  window.localStorage.removeItem(TOKEN_KEY);
  window.localStorage.removeItem(USER_KEY);
  window.dispatchEvent(new Event(AUTH_EVENT));
}

function authHeaders(): Record<string, string> {
  const token = typeof window !== 'undefined' ? window.localStorage.getItem(TOKEN_KEY) : null;
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function registerAccount(
  name: string, email: string, password: string,
  mobile?: string, gender?: string, stateCode?: string
): Promise<AuthResponse> {
  const data = await apiRequest<AuthResponse>('/api/v1/auth/register', {
    method: 'POST',
    body: JSON.stringify({ name, email: email.trim().toLowerCase(), password, mobile, gender, state_code: stateCode }),
  });
  setAuthSession(data);
  return data;
}

export async function loginAccount(email: string, password: string): Promise<AuthResponse> {
  const data = await apiRequest<AuthResponse>('/api/v1/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email: email.trim().toLowerCase(), password }),
  });
  setAuthSession(data);
  return data;
}

export async function logoutAccount(): Promise<void> {
  try {
    await apiRequest<unknown>('/api/v1/auth/logout', { method: 'POST', auth: true });
  } catch {
    // Signing out is local even when the API is unavailable; the server-side
    // session expires on its own.
  } finally {
    clearAuthSession();
  }
}

export async function fetchCurrentUser(): Promise<User | null> {
  try {
    return await apiRequest<User>('/api/v1/auth/me', { auth: true });
  } catch {
    return null;
  }
}

export async function updateProfile(
  payload: { name?: string; mobile?: string; gender?: string; preferred_lang?: string }
): Promise<User> {
  const data = await apiRequest<User>('/api/v1/auth/profile', {
    method: 'PATCH',
    auth: true,
    body: JSON.stringify(payload),
  });
  updateStoredUser(data);
  return data;
}

// ---------------------------------------------------------------------------
// Citizen flow endpoints
// ---------------------------------------------------------------------------

export function getStoredAnonSessionId(): string | undefined {
  if (typeof window === 'undefined') return undefined;
  try {
    const stored = JSON.parse(window.localStorage.getItem(ANON_SESSION_KEY) || 'null');
    if (!stored?.id || !stored?.expiresAt) return undefined;
    const expiresAt = Date.parse(String(stored.expiresAt).replace(' ', 'T') + 'Z');
    if (!Number.isFinite(expiresAt) || expiresAt <= Date.now() + 60_000) {
      window.localStorage.removeItem(ANON_SESSION_KEY);
      return undefined;
    }
    return stored.id;
  } catch {
    window.localStorage.removeItem(ANON_SESSION_KEY);
    return undefined;
  }
}

export async function createAnonSession() {
  const existing = getStoredAnonSessionId();
  if (existing) return { anon_session_id: existing };
  const data = await apiRequest<{ anon_session_id: string; expires_at: string }>(
    '/api/v1/session/anonymous',
    { method: 'POST' },
  );
  if (typeof window !== 'undefined' && data.anon_session_id && data.expires_at) {
    window.localStorage.setItem(ANON_SESSION_KEY, JSON.stringify({
      id: data.anon_session_id,
      expiresAt: data.expires_at,
    }));
  }
  return data;
}

export async function getConsentNotice(lang: Language) {
  return apiRequest<{ notice_id: string; lang: string; body_text: string; effective_from: string }>(
    `/api/v1/consent/notice?lang=${encodeURIComponent(lang)}`,
  );
}

export async function recordConsent(anonSessionId: string, lang: Language) {
  return apiRequest<{ status?: string; message?: string }>('/api/v1/consent/record', {
    method: 'POST',
    body: JSON.stringify({
      anon_session_id: anonSessionId,
      notice_id: 'notice-2026-08-v3',
      notice_lang: lang,
      purpose: 'eligibility_screening',
      action: 'granted'
    }),
  });
}

export async function extractFacts(utterance: string, lang: Language, anonSessionId?: string) {
  return apiRequest<{
    extracted_facts?: {
      land_holding?: number | null;
      land_unit?: string | null;
      land_variant?: string | null;
      annual_income?: number | null;
      social_category?: string | null;
      occupation?: string | null;
      is_income_tax_payer?: boolean | null;
      state_code?: string | null;
    };
    ambiguity_questions?: string[];
  }>('/api/v1/chat/extract', {
    method: 'POST',
    body: JSON.stringify({ utterance, lang, anon_session_id: anonSessionId }),
  });
}

export async function submitDecision(
  confirmedFacts: Record<string, ConfirmedFactItem>,
  anonSessionId?: string,
  citizenId?: string
): Promise<DecideResponse> {
  // The database links a decision to exactly one of the two identities.
  const body = citizenId
    ? { citizen_id: citizenId, confirmed_facts: confirmedFacts }
    : { anon_session_id: anonSessionId, confirmed_facts: confirmedFacts };
  return apiRequest<DecideResponse>('/api/v1/screening/decide', {
    method: 'POST',
    // Signed-in citizens must prove the session that owns citizen_id. The
    // header is simply absent for anonymous screening.
    auth: Boolean(citizenId),
    body: JSON.stringify(body),
  });
}

export async function fetchSchemes(category?: string, state?: string) {
  const params = new URLSearchParams();
  if (category && category !== 'all') params.set('category', category);
  if (state) params.set('state', state);
  const qs = params.toString();
  return apiRequest<{
    schemes?: Array<{
      scheme_code: string;
      name_en: string;
      ministry: string;
      jurisdiction: string | null;
      category: string;
      benefit_summary: string;
      official_url: string;
    }>;
  }>(`/api/v1/schemes${qs ? `?${qs}` : ''}`);
}

export async function fetchStates(): Promise<Array<{ state_code: string; name_en: string }>> {
  try {
    const data = await apiRequest<{ states?: Array<{ state_code: string; name_en: string }> }>('/api/v1/states');
    return data.states || [];
  } catch {
    return [];
  }
}

export async function replayDecision(reference: string, mode: 'as_decided' | 'current_rules' = 'as_decided') {
  try {
    return await fetch(`${API_BASE}/api/v1/admin/decisions/${encodeURIComponent(reference)}/replay`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({ reference, mode })
    });
  } catch {
    throw new ApiError('Cannot reach the YojanaMitra server. Please make sure the backend is running and try again.', {
      kind: 'network',
    });
  }
}

export async function requestErasure(otpCode: string) {
  const anonSessionId = getStoredAnonSessionId();
  const data = await apiRequest<{ status?: string; rows_purged?: number; receipt_code?: string; message?: string }>(
    '/api/v1/dpdp/erasure',
    {
      method: 'POST',
      auth: Boolean(window.localStorage.getItem(TOKEN_KEY)),
      body: JSON.stringify({ otp_code: otpCode, anon_session_id: anonSessionId }),
    },
  );
  if (anonSessionId && typeof window !== 'undefined') {
    window.localStorage.removeItem(ANON_SESSION_KEY);
  }
  return data;
}

// ---------------------------------------------------------------------------
// Scheme applications (login required)
// ---------------------------------------------------------------------------

export async function applyToScheme(schemeCode: string): Promise<Application> {
  return apiRequest<Application>('/api/v1/applications', {
    method: 'POST',
    auth: true,
    body: JSON.stringify({ scheme_code: schemeCode }),
  });
}

export async function fetchMyApplications(): Promise<Application[]> {
  try {
    const data = await apiRequest<{ applications?: Application[] }>('/api/v1/applications/mine', { auth: true });
    return data.applications || [];
  } catch {
    return [];
  }
}

export async function fetchAllApplications(): Promise<AdminApplication[]> {
  const data = await apiRequest<{ applications?: AdminApplication[] }>('/api/v1/admin/applications', { auth: true });
  return data.applications || [];
}

export async function updateApplicationStatus(applicationId: string, status: ApplicationStatus): Promise<void> {
  await apiRequest<unknown>(`/api/v1/admin/applications/${encodeURIComponent(applicationId)}/status`, {
    method: 'PATCH',
    auth: true,
    body: JSON.stringify({ status }),
  });
}

// Admin scheme management
export interface SchemePayload {
  scheme_code?: string;
  name_en: string;
  ministry: string;
  jurisdiction?: string | null;
  category: string;
  benefit_summary: string;
  official_url: string;
  criteria?: Criterion[];
}

async function adminFetch<T>(url: string, options: RequestInit = {}): Promise<T> {
  const path = url.startsWith(API_BASE) ? url.slice(API_BASE.length) : url;
  return apiRequest<T>(path, { ...options, auth: true });
}

export async function adminListSchemes(): Promise<AdminSchemeRow[]> {
  const data = await adminFetch<{ schemes: AdminSchemeRow[] }>(`${API_BASE}/api/v1/admin/schemes`);
  return data.schemes;
}

export async function adminGetScheme(code: string): Promise<AdminSchemeDetail> {
  return adminFetch<AdminSchemeDetail>(`${API_BASE}/api/v1/admin/schemes/${encodeURIComponent(code)}`);
}

export async function adminCreateScheme(payload: SchemePayload): Promise<void> {
  await adminFetch<unknown>(`${API_BASE}/api/v1/admin/schemes`, { method: 'POST', body: JSON.stringify(payload) });
}

export async function adminUpdateScheme(code: string, payload: SchemePayload): Promise<void> {
  await adminFetch<unknown>(`${API_BASE}/api/v1/admin/schemes/${encodeURIComponent(code)}`, { method: 'PATCH', body: JSON.stringify(payload) });
}

export async function adminDeleteScheme(code: string): Promise<void> {
  await adminFetch<unknown>(`${API_BASE}/api/v1/admin/schemes/${encodeURIComponent(code)}`, { method: 'DELETE' });
}

export async function adminPublishScheme(code: string): Promise<void> {
  await adminFetch<unknown>(`${API_BASE}/api/v1/admin/schemes/${encodeURIComponent(code)}/publish`, { method: 'POST' });
}

export async function adminUnpublishScheme(code: string): Promise<void> {
  await adminFetch<unknown>(`${API_BASE}/api/v1/admin/schemes/${encodeURIComponent(code)}/unpublish`, { method: 'POST' });
}

// Admin user management: profile, account status, sessions and applications.
export async function adminListUsers(): Promise<AdminUsersResponse> {
  return adminFetch<AdminUsersResponse>(`${API_BASE}/api/v1/admin/users`);
}

export async function adminGetUser(userId: string): Promise<AdminUserDetail> {
  return adminFetch<AdminUserDetail>(`${API_BASE}/api/v1/admin/users/${encodeURIComponent(userId)}`);
}

export async function adminCreateUser(payload: AdminUserCreatePayload): Promise<AdminUserDetail> {
  return adminFetch<AdminUserDetail>(`${API_BASE}/api/v1/admin/users`, {
    method: 'POST', body: JSON.stringify(payload),
  });
}

export async function adminUpdateUser(
  userId: string, payload: AdminUserUpdatePayload,
): Promise<AdminUserDetail> {
  return adminFetch<AdminUserDetail>(`${API_BASE}/api/v1/admin/users/${encodeURIComponent(userId)}`, {
    method: 'PATCH', body: JSON.stringify(payload),
  });
}

export async function adminDeleteUser(userId: string): Promise<void> {
  await adminFetch<unknown>(`${API_BASE}/api/v1/admin/users/${encodeURIComponent(userId)}`, {
    method: 'DELETE',
  });
}

// AI application assistant: form state + answering in any language
export async function getApplicationForm(applicationId: string): Promise<ApplicationFormState> {
  return apiRequest<ApplicationFormState>(
    `/api/v1/applications/${encodeURIComponent(applicationId)}/form`,
    { auth: true },
  );
}

export async function submitFieldAnswer(
  applicationId: string, fieldKey: string, rawAnswer: string, lang: Language
): Promise<ApplicationFormState> {
  return apiRequest<ApplicationFormState>(
    `/api/v1/applications/${encodeURIComponent(applicationId)}/answers`,
    {
      method: 'POST',
      auth: true,
      body: JSON.stringify({ field_key: fieldKey, raw_answer: rawAnswer, lang }),
    },
  );
}

export async function markApplicationSubmitted(applicationId: string): Promise<ApplicationFormState> {
  return apiRequest<ApplicationFormState>(
    `/api/v1/applications/${encodeURIComponent(applicationId)}/mark-submitted`,
    { method: 'POST', auth: true },
  );
}

export async function preparePortalFill(applicationId: string): Promise<PortalFillPlan> {
  return apiRequest<PortalFillPlan>(
    `/api/v1/applications/${encodeURIComponent(applicationId)}/portal-plan`,
    { method: 'POST', auth: true, body: JSON.stringify({ consent: true }) },
  );
}

// Notifications (bell feed)
export async function fetchNotifications(): Promise<{ unread: number; notifications: NotificationItem[] }> {
  try {
    return await apiRequest<{ unread: number; notifications: NotificationItem[] }>(
      '/api/v1/notifications',
      { auth: true },
    );
  } catch {
    return { unread: 0, notifications: [] };
  }
}

export async function markNotificationRead(id: string): Promise<void> {
  await apiRequest<unknown>(`/api/v1/notifications/${encodeURIComponent(id)}/read`, {
    method: 'POST',
    auth: true,
  });
}

export async function markAllNotificationsRead(): Promise<void> {
  await apiRequest<unknown>('/api/v1/notifications/read-all', { method: 'POST', auth: true });
}

export async function adminSendNotification(
  title: string, body: string, recipientEmail?: string, schemeCode?: string
): Promise<number> {
  const data = await adminFetch<{ delivered_to?: number }>(`${API_BASE}/api/v1/admin/notifications`, {
    method: 'POST',
    body: JSON.stringify({ title, body, recipient_email: recipientEmail || undefined, scheme_code: schemeCode || undefined }),
  });
  return data.delivered_to ?? 0;
}

export async function adminListNotifications(): Promise<AdminNotification[]> {
  try {
    const data = await adminFetch<{ notifications?: AdminNotification[] }>(`${API_BASE}/api/v1/admin/notifications`);
    return data.notifications || [];
  } catch {
    return [];
  }
}

async function downloadResponse(res: Response, filename: string): Promise<void> {
  if (!res.ok) {
    const data = await readJson(res);
    throw new ApiError(responseDetail(data) || 'Could not generate the report.', {
      status: res.status,
      retryAfter: retryAfterSeconds(res),
    });
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

async function reportFetch(path: string): Promise<Response> {
  try {
    return await fetch(`${API_BASE}${path}`, { headers: authHeaders() });
  } catch {
    throw new ApiError('Cannot reach the YojanaMitra server. Please make sure the backend is running and try again.', {
      kind: 'network',
    });
  }
}

export async function downloadAdminReport(type: 'schemes' | 'applications' | 'users'): Promise<void> {
  const res = await reportFetch(`/api/v1/admin/reports/pdf?type=${type}`);
  await downloadResponse(res, `yojanamitra-${type}-report.pdf`);
}

export async function downloadAdminUserReport(userId: string, name: string): Promise<void> {
  const res = await reportFetch(`/api/v1/admin/users/${encodeURIComponent(userId)}/report.pdf`);
  const safeName = name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'user';
  await downloadResponse(res, `yojanamitra-user-${safeName}.pdf`);
}
