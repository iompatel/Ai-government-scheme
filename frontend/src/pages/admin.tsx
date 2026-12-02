import React, { useState, useEffect, useCallback, useRef } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { Landmark, CheckCircle2, AlertTriangle, Loader2, Lock, Settings } from 'lucide-react';
import { DpdpModal } from '../components/DpdpModal';
import { SchemesManager } from '../components/SchemesManager';
import { ProfileCard } from '../components/ProfileCard';
import { SettingsMenu } from '../components/SettingsMenu';
import { NotificationBell } from '../components/NotificationBell';
import { UsersManager } from '../components/UsersManager';
import { adminSendNotification, adminListNotifications, errorMessage } from '../services/api';
import { useAuthState } from '../components/useAuth';
import { useLang, setStoredLang } from '../i18n';
import { downloadAdminReport } from '../services/api';
import { replayDecision, fetchAllApplications, updateApplicationStatus, logoutAccount } from '../services/api';
import {
  ReplayResponse, ROLE_LABELS, AdminApplication,
  ApplicationStatus, STATUS_LABELS, AdminNotification,
} from '../types';
import { Footer } from '../components/Footer';

const STATUS_BADGE: Record<ApplicationStatus, string> = {
  started: 'bg-slate-100 text-slate-700 border-slate-300',
  documents_ready: 'bg-brand-50 text-brand-800 border-brand-300',
  submitted: 'bg-amber-50 text-amber-800 border-amber-300',
  closed: 'bg-emerald-50 text-emerald-800 border-emerald-300',
  approved: 'bg-emerald-50 text-emerald-800 border-emerald-300',
  rejected: 'bg-rose-50 text-rose-800 border-rose-300',
};

type AdminTab = 'users' | 'schemes' | 'applications' | 'notifications' | 'audit' | 'profile';

const TABS: Array<{ key: AdminTab; label: string }> = [
  { key: 'users', label: 'Users' },
  { key: 'schemes', label: 'Schemes' },
  { key: 'applications', label: 'Applications' },
  { key: 'notifications', label: 'Notifications' },
  { key: 'audit', label: 'Audit' },
  { key: 'profile', label: 'Profile' },
];

export default function AdminPage() {
  const router = useRouter();
  const { user, ready } = useAuthState();
  const [lang] = useLang();
  const [isPrivacyOpen, setIsPrivacyOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<AdminTab>('users');
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement | null>(null);

  const [apps, setApps] = useState<AdminApplication[]>([]);
  const [appsError, setAppsError] = useState<string | null>(null);
  const [savingStatus, setSavingStatus] = useState<string | null>(null);

  const isStaff = user && user.role !== 'citizen';

  const loadApps = useCallback(() => {
    if (!user || user.role === 'citizen') return;
    fetchAllApplications()
      .then(setApps)
      .catch((err) => setAppsError(err.message || 'Could not load applications.'));
  }, [user]);

  useEffect(() => {
    if (activeTab === 'applications' && ready) loadApps();
  }, [activeTab, ready, loadApps]);

  // Close the settings menu on outside clicks
  useEffect(() => {
    if (!menuOpen) return;
    const onDown = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenuOpen(false);
    };
    document.addEventListener('mousedown', onDown);
    return () => document.removeEventListener('mousedown', onDown);
  }, [menuOpen]);

  return (
    <div className="min-h-screen flex flex-col bg-[#F7F8F5]">
      {/* ── Separate admin shell: its own top bar, its own navigation ── */}
      <header className="sticky top-0 z-40 bg-white/95 backdrop-blur-md border-b border-slate-200">
        <a href="#main-content" className="skip-link">Skip to main content</a>
        <div className="h-[3px] w-full bg-slate-800" />
        <div className="max-w-6xl mx-auto px-4 sm:px-6">
          <div className="h-16 flex items-center justify-between gap-4">
            <div className="flex items-center gap-2.5 min-w-0">
              <span className="w-10 h-10 rounded-xl bg-slate-900 text-white flex items-center justify-center shrink-0 shadow-card">
                <Landmark className="w-5 h-5" />
              </span>
              <span className="min-w-0">
                <span className="block font-semibold text-slate-900 leading-tight">
                  YojanaMitra <span className="text-slate-400">·</span> Admin panel
                </span>
                <span className="block text-xs text-slate-500 leading-tight">
                  Department console
                </span>
              </span>
            </div>

            <div className="flex items-center gap-2">
              {!user && (
              <Link
                href="/login"
                className="px-3.5 py-2 rounded-lg bg-brand-600 hover:bg-brand-700 text-white text-sm font-medium transition-colors whitespace-nowrap"
              >
                Sign in
              </Link>
            )}
            <NotificationBell dark />
            <div className="relative" ref={menuRef}>
                <button
                  onClick={() => setMenuOpen((o) => !o)}
                  aria-haspopup="menu"
                  aria-expanded={menuOpen}
                  aria-label="Settings"
                  className={`flex items-center gap-1.5 px-2.5 py-2 rounded-lg border text-sm transition-colors ${
                    menuOpen ? 'bg-brand-50 border-brand-300 text-brand-700' : 'bg-white border-slate-200 hover:bg-slate-50 text-slate-700'
                  }`}
                >
                  <Settings className={`w-[18px] h-[18px] ${menuOpen ? 'rotate-90' : ''} transition-transform`} />
                  <span className="hidden lg:inline">Settings</span>
                </button>

                {menuOpen && (
                  <SettingsMenu
                    user={user}
                    lang={lang}
                    onLangChange={setStoredLang}
                    onOpenPrivacy={() => {
                      setMenuOpen(false);
                      setIsPrivacyOpen(true);
                    }}
                    onOpenProfile={() => {
                      setMenuOpen(false);
                      setActiveTab('profile');
                    }}
                    onSignOut={async () => {
                      setMenuOpen(false);
                      await logoutAccount();
                      router.push('/');
                    }}
                  />
                )}
              </div>
            </div>
          </div>

          {/* Admin navigation: no citizen links in this shell */}
          {isStaff && (
            <nav className="flex gap-1 overflow-x-auto">
              {TABS.map((t) => (
                <button
                  key={t.key}
                  onClick={() => setActiveTab(t.key)}
                    className={`min-h-11 px-4 py-2.5 text-sm -mb-px border-b-2 whitespace-nowrap transition-colors ${
                    activeTab === t.key
                      ? 'border-slate-800 text-slate-900 font-medium'
                      : 'border-transparent text-slate-500 hover:text-slate-900'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </nav>
          )}
        </div>
      </header>

      <main id="main-content" className="grow max-w-6xl mx-auto w-full px-4 sm:px-6 pt-8 pb-16">
        {!ready ? (
          <div className="flex items-center gap-2 text-sm text-slate-500 py-8">
            <Loader2 className="w-4 h-4 animate-spin" /> Loading…
          </div>
        ) : !isStaff ? (
          /* Access gate: staff roles only, verified on the server too */
          <div className="max-w-xl bg-white rounded-xl border border-slate-200 shadow-card p-6">
            <div className="w-10 h-10 rounded-lg bg-brand-50 text-brand-700 flex items-center justify-center mb-4">
              <Lock className="w-5 h-5" />
            </div>
            <h2 className="text-lg font-semibold text-slate-900">Staff sign-in required</h2>
            {!user ? (
              <p className="text-sm text-slate-600 mt-1.5 leading-relaxed">
                This console is for department staff. Sign in with an administrator
                account to continue.
              </p>
            ) : (
              <p className="text-sm text-slate-600 mt-1.5 leading-relaxed">
                You are signed in as a citizen, so the admin panel is not available to you. Your
                eligibility checks still work normally.
              </p>
            )}
            <ul className="mt-4 text-sm text-slate-600 space-y-1.5 list-disc pl-5">
              {(['admin'] as const).map((r) => (
                <li key={r}>{ROLE_LABELS[r]}</li>
              ))}
            </ul>
            <div className="flex flex-wrap gap-2 mt-5">
              <Link
                href="/login"
                className="px-4 py-2 rounded-lg bg-brand-600 hover:bg-brand-700 text-white text-sm font-medium transition-colors"
              >
                Sign in
              </Link>
              <Link
                href="/"
                className="px-4 py-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-sm transition-colors"
              >
                Back to the assistant
              </Link>
            </div>
          </div>
        ) : (
          <>
            {activeTab === 'users' && <UsersManager />}

            {activeTab === 'schemes' && (
              <div className="space-y-3">
                <div className="flex justify-end">
                  <button
                    onClick={() => downloadAdminReport('schemes')}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-xs text-slate-600 transition-colors"
                  >
                    Download PDF report
                  </button>
                </div>
                <SchemesManager isAdmin />
              </div>
            )}

            {activeTab === 'applications' && (
              <>
                <div className="flex justify-end mb-3">
                  <button
                    onClick={() => downloadAdminReport('applications')}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-xs text-slate-600 transition-colors"
                  >
                    Download PDF report
                  </button>
                </div>
                <ApplicationsTab
                  canEditStatus
                  apps={apps}
                  appsError={appsError}
                  savingStatus={savingStatus}
                  onReload={loadApps}
                  onStatusSaved={() => setApps((prev) => [...prev])}
                  setApps={setApps}
                  setAppsError={setAppsError}
                  setSavingStatus={setSavingStatus}
                />
              </>
            )}

            {activeTab === 'notifications' && <NotificationsTab />}

            {activeTab === 'audit' && <AuditTab />}

            {activeTab === 'profile' && (
              <div className="max-w-2xl">
                <ProfileCard />
              </div>
            )}
          </>
        )}
      </main>

      <DpdpModal
        isOpen={isPrivacyOpen}
        onClose={() => setIsPrivacyOpen(false)}
        noticeText={''}
      />

      <Footer />
    </div>
  );
}

/* ── Applications tab ─────────────────────────────────────────────────── */

interface ApplicationsTabProps {
  canEditStatus: boolean;
  apps: AdminApplication[];
  appsError: string | null;
  savingStatus: string | null;
  onReload: () => void;
  onStatusSaved: () => void;
  setApps: React.Dispatch<React.SetStateAction<AdminApplication[]>>;
  setAppsError: (v: string | null) => void;
  setSavingStatus: (v: string | null) => void;
}

const ApplicationsTab: React.FC<ApplicationsTabProps> = ({
  canEditStatus, apps, appsError, savingStatus, onReload, setApps, setAppsError, setSavingStatus,
}) => (
  <div className="bg-white rounded-xl border border-slate-200 shadow-card p-5 sm:p-6">
    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
      <div>
        <h2 className="text-lg font-semibold text-slate-900">Scheme applications</h2>
        <p className="text-sm text-slate-600 mt-0.5">
          Every application started through YojanaMitra, with the applicant&apos;s details.
        </p>
      </div>
      <button
        onClick={onReload}
        className="self-start px-3 py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-xs text-slate-600 transition-colors"
      >
        Refresh
      </button>
    </div>

    {appsError && (
      <p className="mb-4 text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-lg px-3.5 py-2.5">
        {appsError}
      </p>
    )}

    {apps.length === 0 && !appsError ? (
      <p className="text-sm text-slate-500 bg-slate-50 border border-slate-200 rounded-lg px-4 py-6 text-center">
        No applications yet. They appear here as soon as a signed-in user applies to a scheme.
      </p>
    ) : (
      <div className="overflow-x-auto -mx-5 sm:-mx-6 px-5 sm:px-6">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-slate-500 border-b border-slate-200">
              <th className="py-2.5 pr-4 font-medium">Applicant</th>
              <th className="py-2.5 pr-4 font-medium">Email</th>
              <th className="py-2.5 pr-4 font-medium">Mobile</th>
              <th className="py-2.5 pr-4 font-medium">Gender</th>
              <th className="py-2.5 pr-4 font-medium">Scheme</th>
              <th className="py-2.5 pr-4 font-medium">Applied on</th>
              <th className="py-2.5 font-medium">Status</th>
            </tr>
          </thead>
          <tbody>
            {apps.map((a) => (
              <tr key={a.application_id} className="border-b border-slate-100 align-top">
                <td className="py-3 pr-4 font-medium text-slate-900 whitespace-nowrap">
                  {a.applicant_name}
                  <span className="block text-xs font-normal text-slate-400">{ROLE_LABELS[a.applicant_role as keyof typeof ROLE_LABELS] || a.applicant_role}</span>
                </td>
                <td className="py-3 pr-4 text-slate-600 break-all">{a.applicant_email}</td>
                <td className="py-3 pr-4 text-slate-600 whitespace-nowrap">{a.applicant_mobile || '—'}</td>
                <td className="py-3 pr-4 text-slate-600 capitalize">{a.applicant_gender || '—'}</td>
                <td className="py-3 pr-4">
                  <span className="text-slate-900 whitespace-nowrap">
                    <span className="font-mono text-xs text-slate-500 mr-1.5">{a.scheme_code}</span>
                  </span>
                  <span className="block text-xs text-slate-500 max-w-[220px]">{a.name_en}</span>
                </td>
                <td className="py-3 pr-4 text-slate-600 whitespace-nowrap">
                  {new Date(a.created_at + 'Z').toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}
                </td>
                <td className="py-3">
                  {canEditStatus ? (
                    <div>
                      <select
                        value={a.status}
                        disabled={savingStatus === a.application_id}
                        onChange={async (e) => {
                          const next = e.target.value as ApplicationStatus;
                          setSavingStatus(a.application_id);
                          try {
                            await updateApplicationStatus(a.application_id, next);
                            setApps((prev) =>
                              prev.map((x) =>
                                x.application_id === a.application_id ? { ...x, status: next } : x
                              )
                            );
                          } catch (err: unknown) {
                            setAppsError(errorMessage(err, 'Could not update the status.'));
                          } finally {
                            setSavingStatus(null);
                          }
                        }}
                        className={`rounded-md border px-2 py-1 text-xs font-medium bg-white cursor-pointer focus:outline-none focus:ring-2 focus:ring-brand-500 ${STATUS_BADGE[a.status]}`}
                      >
                        {(Object.keys(STATUS_LABELS) as ApplicationStatus[]).map((s) => (
                          <option key={s} value={s}>{STATUS_LABELS[s]}</option>
                        ))}
                      </select>
                      {savingStatus === a.application_id && (
                        <Loader2 className="w-3.5 h-3.5 animate-spin text-slate-400 mt-1" />
                      )}
                    </div>
                  ) : (
                    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${STATUS_BADGE[a.status]}`}>
                      {STATUS_LABELS[a.status]}
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    )}
  </div>
);

/* ── Audit tab ────────────────────────────────────────────────────────── */

const AuditTab: React.FC = () => {
  const [reference, setReference] = useState('');
  const [replayMode, setReplayMode] = useState<'as_decided' | 'current_rules'>('as_decided');
  const [isReplaying, setIsReplaying] = useState(false);
  const [replayResult, setReplayResult] = useState<ReplayResponse | null>(null);
  const [replayError, setReplayError] = useState<string | null>(null);

  const handleReplay = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reference.trim()) return;
    setIsReplaying(true);
    setReplayResult(null);
    setReplayError(null);
    try {
      const res = await replayDecision(reference.trim(), replayMode);
      const data = await res.json();
      if (!res.ok) {
        setReplayError(
          typeof data.detail === 'string'
            ? data.detail
            : 'No decision found for that reference. Check the 26-character code and try again.'
        );
      } else {
        setReplayResult(data);
      }
    } catch {
      setReplayError('Could not reach the server. Please make sure the backend is running.');
    } finally {
      setIsReplaying(false);
    }
  };

  const modeOption = (value: 'as_decided' | 'current_rules', title: string, description: string) => (
    <label
      className={`p-3.5 rounded-lg border cursor-pointer transition-colors ${
        replayMode === value
          ? 'border-brand-500 bg-brand-50 ring-1 ring-brand-500'
          : 'border-slate-300 bg-white hover:bg-slate-50'
      }`}
    >
      <input
        type="radio"
        name="mode"
        value={value}
        checked={replayMode === value}
        onChange={() => setReplayMode(value)}
        className="sr-only"
      />
      <span className="flex items-center gap-2">
        <span
          aria-hidden
          className={`w-3.5 h-3.5 rounded-full border-2 ${
            replayMode === value ? 'border-brand-600 bg-brand-600' : 'border-slate-300'
          }`}
        />
        <span className="text-sm font-medium text-slate-900">{title}</span>
      </span>
      <span className="block text-xs text-slate-500 mt-1 ml-[22px]">{description}</span>
    </label>
  );

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-5 sm:p-6">
        <h2 className="text-lg font-semibold text-slate-900">Decision replay</h2>
        <p className="text-sm text-slate-600 mt-1 leading-relaxed mb-5 max-w-2xl">
          A citizen&apos;s reference number (shown on every result) reconstructs the exact facts and
          pinned rule set that were used at decision time. “As decided” must match bit for bit;
          “Under today&apos;s rules” shows what a rule change would do to that old case.
        </p>

        <form onSubmit={handleReplay} className="space-y-4 max-w-2xl">
          <div>
            <label htmlFor="ref" className="block text-sm font-medium text-slate-700 mb-1">
              Reference number
            </label>
            <input
              id="ref"
              type="text"
              value={reference}
              onChange={(e) => setReference(e.target.value)}
              placeholder="26-character code, e.g. 01J…"
              className="w-full rounded-lg bg-white border border-slate-300 font-mono text-sm p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
            />
          </div>

          <fieldset>
            <legend className="block text-sm font-medium text-slate-700 mb-2">Replay mode</legend>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {modeOption(
                'as_decided',
                'As decided',
                'Must reproduce the original verdict exactly. Used to prove the decision has not drifted.'
              )}
              {modeOption(
                'current_rules',
                'Under today’s rules',
                'Re-judges the old facts with the currently published rule set of the same scheme.'
              )}
            </div>
          </fieldset>

          <button
            type="submit"
            disabled={!reference.trim() || isReplaying}
            className="w-full py-2.5 rounded-lg bg-brand-600 hover:bg-brand-700 disabled:opacity-40 text-white text-sm font-medium transition-colors inline-flex items-center justify-center gap-2"
          >
            {isReplaying && <Loader2 className="w-4 h-4 animate-spin" />}
            {isReplaying ? 'Replaying…' : 'Run replay'}
          </button>
        </form>

        {replayError && (
          <p className="mt-4 text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-lg px-3.5 py-2.5">
            {replayError}
          </p>
        )}

        {replayResult && (
          <div
            className={`mt-5 p-4 rounded-lg border text-sm leading-relaxed ${
              replayResult.matches_original
                ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
                : 'bg-amber-50 border-amber-200 text-amber-900'
            }`}
          >
            <div className="flex items-start gap-2.5">
              {replayResult.matches_original ? (
                <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
              ) : (
                <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
              )}
              <div>
                <p className="font-medium">
                  {replayResult.mode === 'as_decided'
                    ? replayResult.matches_original
                      ? 'Replay matches the original decision exactly.'
                      : 'Divergence: the pinned decision no longer replays exactly — this is a defect.'
                    : replayResult.matches_original
                    ? 'Under today’s rules the verdict is unchanged.'
                    : 'Under today’s rules this decision would come out differently.'}
                </p>
                <p className="mt-1">
                  Original verdict: <strong className="uppercase">{replayResult.original_verdict}</strong>
                  {' · '}
                  Replayed verdict: <strong className="uppercase">{replayResult.replayed_verdict}</strong>
                </p>
                {replayResult.diff && (
                  <pre className="mt-2 font-mono text-xs bg-white/80 border border-slate-200 rounded-md p-2.5 overflow-x-auto whitespace-pre-wrap">
                    {replayResult.diff}
                  </pre>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-5 sm:p-6 space-y-4">
        <h2 className="text-lg font-semibold text-slate-900">
          Scheme approvals — no officer can approve their own rule change
        </h2>
        <p className="text-sm text-slate-600 leading-relaxed max-w-2xl">
          Scheme rules are written by one officer and approved by a different one. The database
          itself rejects self-approval, so no single person can quietly change what citizens are
          judged against. (The admin console records itself as both hats when an administrator
          publishes a scheme.)
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
            <h3 className="text-sm font-semibold text-slate-900">The maker</h3>
            <p className="text-sm text-slate-600 mt-1 leading-relaxed">
              Authors draft scheme versions, rule groups and thresholds. Their work stays in
              <code className="mx-1 px-1 py-0.5 rounded bg-slate-200 text-xs font-mono">draft</code>
              or
              <code className="mx-1 px-1 py-0.5 rounded bg-slate-200 text-xs font-mono">in_review</code>
              and cannot be published by them.
            </p>
          </div>
          <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
            <h3 className="text-sm font-semibold text-slate-900">The checker</h3>
            <p className="text-sm text-slate-600 mt-1 leading-relaxed">
              Reviews the change against the previously published version before approving it. If
              the approver and the author are the same person, the database blocks the write.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};


/* ── Notifications tab (admin compose + sent broadcasts) ─────────────── */

const NotificationsTab: React.FC = () => {
  const [title, setTitle] = useState('');
  const [body, setBody] = useState('');
  const [target, setTarget] = useState<'all' | 'email'>('all');
  const [email, setEmail] = useState('');
  const [schemeCode, setSchemeCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sentList, setSentList] = useState<AdminNotification[]>([]);

  const load = useCallback(() => {
    adminListNotifications().then(setSentList);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setSent(null);
    try {
      const n = await adminSendNotification(title, body, target === 'email' ? email : undefined, schemeCode);
      setSent(`Delivered to ${n} user${n === 1 ? '' : 's'}.`);
      setTitle('');
      setBody('');
      setEmail('');
      setSchemeCode('');
      load();
    } catch (err: unknown) {
      setError(errorMessage(err, 'Could not send the notification.'));
    } finally {
      setBusy(false);
    }
  };

  const inputClass =
    'w-full rounded-lg bg-white border border-slate-300 p-2.5 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500';

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-5 sm:p-6">
        <h2 className="text-lg font-semibold text-slate-900">Send a notification</h2>
        <p className="text-sm text-slate-600 mt-0.5 mb-4">
          Announce a new scheme, a deadline or any update. Broadcasts reach every citizen
          account; application approvals and rejections are sent to the applicant automatically.
        </p>

        <form onSubmit={handleSend} className="space-y-4 max-w-2xl">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Title *</label>
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              minLength={3}
              maxLength={120}
              placeholder="e.g. New scheme open: Rajasthan Student Support Scheme"
              className={inputClass}
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Message *</label>
            <textarea
              value={body}
              onChange={(e) => setBody(e.target.value)}
              required
              minLength={3}
              maxLength={1000}
              rows={3}
              placeholder="What should citizens know?"
              className={inputClass}
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Send to</label>
              <select value={target} onChange={(e) => setTarget(e.target.value as 'all' | 'email')} className={inputClass}>
                <option value="all">All citizens (broadcast)</option>
                <option value="email">One user (by email)</option>
              </select>
            </div>
            {target === 'email' && (
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">User email *</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  placeholder="citizen@example.in"
                  className={inputClass}
                />
              </div>
            )}
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Related scheme (optional)</label>
              <input
                value={schemeCode}
                onChange={(e) => setSchemeCode(e.target.value.toUpperCase())}
                placeholder="e.g. RJ-SSS"
                className={inputClass}
              />
            </div>
          </div>

          {error && (
            <p className="text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-lg px-3.5 py-2.5">{error}</p>
          )}
          {sent && (
            <p className="text-sm text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-lg px-3.5 py-2.5">{sent}</p>
          )}

          <button
            type="submit"
            disabled={busy}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-lg bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-medium transition-colors"
          >
            {busy && <Loader2 className="w-4 h-4 animate-spin" />}
            Send notification
          </button>
        </form>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-card p-5 sm:p-6">
        <h3 className="text-sm font-semibold text-slate-900 mb-3">Broadcasts sent so far</h3>
        {sentList.length === 0 ? (
          <p className="text-sm text-slate-500 bg-slate-50 border border-slate-200 rounded-lg px-4 py-6 text-center">
            No broadcasts sent yet.
          </p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {sentList.map((n, i) => (
              <li key={i} className="py-3">
                <p className="text-sm font-medium text-slate-900">{n.title}</p>
                <p className="text-xs text-slate-600 mt-0.5">{n.body}</p>
                <p className="text-[11px] text-slate-400 mt-1">
                  To {n.recipient_name} ({n.recipient_email}) ·{' '}
                  {new Date(n.created_at + 'Z').toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}
                  {' · '}
                  {n.is_read ? 'read' : 'unread'}
                  {n.scheme_code ? ` · ${n.scheme_code}` : ''}
                </p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
};
