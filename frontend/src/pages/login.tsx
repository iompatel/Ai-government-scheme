import React, { useEffect, useState } from 'react';
import { useRouter } from 'next/router';
import Link from 'next/link';
import { WifiOff, RefreshCw, Loader2 } from 'lucide-react';
import { Header } from '../components/Header';
import { Footer } from '../components/Footer';
import { useAuth } from '../components/useAuth';
import {
  ApiError, errorMessage, loginAccount, registerAccount, logoutAccount, checkServerHealth,
} from '../services/api';
import { Role, ROLE_LABELS, STATES } from '../types';
import { useLang, t } from '../i18n';

const DEMO_ACCOUNTS: Array<{ email: string; role: Role }> = [
  { email: 'citizen@yojanamitra.in', role: 'citizen' },
  { email: 'admin@yojanamitra.in', role: 'admin' },
];
const DEMO_PASSWORD = 'Yojana@123';

const isStaff = (role: Role) => role !== 'citizen';

export default function LoginPage() {
  const router = useRouter();
  const user = useAuth();
  const [lang] = useLang();

  const [mode, setMode] = useState<'signin' | 'register'>('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [mobile, setMobile] = useState('');
  const [gender, setGender] = useState('');
  const [stateCode, setStateCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [retryIn, setRetryIn] = useState(0);
  const [connectionProblem, setConnectionProblem] = useState(false);
  const [checking, setChecking] = useState(false);

  const pendingScheme = typeof router.query.apply === 'string' ? router.query.apply : null;

  useEffect(() => {
    if (retryIn <= 0) return;
    const timer = window.setTimeout(() => setRetryIn((remaining) => Math.max(0, remaining - 1)), 1000);
    return () => window.clearTimeout(timer);
  }, [retryIn]);

  const handleAuthError = (err: unknown, fallback: string) => {
    setError(errorMessage(err, fallback));
    if (err instanceof ApiError) {
      setRetryIn(err.retryAfter || 0);
      setConnectionProblem(err.kind === 'network' || err.kind === 'timeout');
    }
  };

  const retryConnection = async () => {
    setChecking(true);
    const healthy = await checkServerHealth();
    setConnectionProblem(!healthy);
    setError(healthy
      ? 'The server is reachable again. Please try signing in.'
      : 'The server is still unavailable. Start it with ./start.sh, then check again.');
    setChecking(false);
  };

  const afterAuth = (role: Role) => {
    // Coming from a scheme card: send the user back to apply for it.
    if (pendingScheme) {
      router.replace(`/schemes?apply=${encodeURIComponent(pendingScheme)}`);
      return;
    }
    // Staff land straight in the admin panel; citizens go to the assistant.
    router.replace(isStaff(role) ? '/admin' : '/');
  };

  const handleSignIn = async (e: React.FormEvent) => {
    e.preventDefault();
    if (retryIn > 0 || busy) return;
    setError(null);
    setConnectionProblem(false);
    setBusy(true);
    try {
      const auth = await loginAccount(email, password);
      afterAuth(auth.user.role);
    } catch (err: unknown) {
      handleAuthError(err, 'Sign in failed. Please try again.');
    } finally {
      setBusy(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (retryIn > 0 || busy) return;
    setError(null);
    setConnectionProblem(false);
    setBusy(true);
    try {
      const auth = await registerAccount(
        name, email, password,
        mobile.trim() || undefined,
        gender || undefined,
        stateCode || undefined,
      );
      afterAuth(auth.user.role);
    } catch (err: unknown) {
      handleAuthError(err, 'Could not create the account. Please try again.');
    } finally {
      setBusy(false);
    }
  };

  const inputClass =
    'w-full min-h-11 rounded-xl bg-[#FBFCFA] border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500';

  return (
    <div className="min-h-screen flex flex-col">
      <Header onOpenPrivacy={() => {}} hideLangSwitcher hideCitizenLinks />

      <main id="main-content" className="grow max-w-md w-full mx-auto px-4 sm:px-6 pt-10 sm:pt-14 pb-16">
        <p className="text-xs font-bold uppercase tracking-[0.14em] text-brand-700 mb-2">Welcome back</p>
        <h1 className="text-3xl font-bold tracking-[-0.03em] text-slate-950">{t(lang, 'login.title')}</h1>
        <p className="text-base text-slate-600 mt-2 leading-relaxed">
          {pendingScheme
            ? `Sign in (or create an account) to apply for ${pendingScheme} — you'll be taken right back to it.`
            : 'One account for citizens and administrators — the role decides what you can do.'}
        </p>

        {user ? (
          <div className="mt-7 bg-white rounded-2xl border border-slate-200 shadow-card p-5 sm:p-6">
            <p className="text-sm text-slate-600">
              You are signed in as <strong className="text-slate-900">{user.name}</strong>
              {' '}({ROLE_LABELS[user.role]}).
            </p>
            <div className="flex flex-wrap gap-2 mt-4">
              {isStaff(user.role) ? (
                <Link
                  href="/admin"
                  className="px-4 py-2 rounded-lg bg-brand-600 hover:bg-brand-700 text-white text-sm font-medium transition-colors"
                >
                  Go to the admin panel
                </Link>
              ) : (
                <Link
                  href="/"
                  className="px-4 py-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-sm transition-colors"
                >
                  Check eligibility
                </Link>
              )}
              <button
                onClick={async () => {
                  await logoutAccount();
                  setMode('signin');
                }}
                className="px-4 py-2 rounded-lg text-slate-500 hover:text-slate-800 text-sm transition-colors"
              >
                Sign out
              </button>
            </div>
          </div>
        ) : (
          <div className="mt-7 bg-white rounded-2xl border border-slate-200 shadow-card overflow-hidden">
            {/* Mode tabs */}
            <div className="flex border-b border-slate-200">
              {(
                [
                  ['signin', t(lang, 'login.signin')],
                  ['register', t(lang, 'login.create')],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  onClick={() => {
                    setMode(key);
                    setError(null);
                  }}
                    className={`grow min-h-12 px-4 py-3 text-sm -mb-px border-b-2 transition-colors ${
                    mode === key
                      ? 'border-brand-600 text-brand-700 font-medium'
                      : 'border-transparent text-slate-500 hover:text-slate-800'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            <form onSubmit={mode === 'signin' ? handleSignIn : handleRegister} className="p-5 sm:p-6 space-y-5">
              {mode === 'register' && (
                <div>
                  <label htmlFor="name" className="block text-sm font-medium text-slate-700 mb-1">
                    {t(lang, 'login.name')}
                  </label>
                  <input
                    id="name"
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    required
                    placeholder="e.g. Vikram Chaudhary"
                    className={inputClass}
                  />
                </div>
              )}

              <div>
                <label htmlFor="email" className="block text-sm font-medium text-slate-700 mb-1">
                  Email
                </label>
                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  placeholder="you@example.in"
                  className={inputClass}
                />
              </div>

              <div>
                <label htmlFor="password" className="block text-sm font-medium text-slate-700 mb-1">
                  Password
                </label>
                <input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  minLength={8}
                  placeholder={mode === 'register' ? 'At least 8 characters' : 'Your password'}
                  className={inputClass}
                />
              </div>

              {mode === 'register' && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label htmlFor="mobile" className="block text-sm font-medium text-slate-700 mb-1">
                      Mobile number
                    </label>
                    <input
                      id="mobile"
                      type="tel"
                      value={mobile}
                      onChange={(e) => setMobile(e.target.value)}
                      placeholder="e.g. 98765 43210"
                      className={inputClass}
                    />
                  </div>
                  <div>
                    <label htmlFor="gender" className="block text-sm font-medium text-slate-700 mb-1">
                      Gender
                    </label>
                    <select
                      id="gender"
                      value={gender}
                      onChange={(e) => setGender(e.target.value)}
                      className={inputClass}
                    >
                      <option value="">Prefer not to say</option>
                      <option value="female">Female</option>
                      <option value="male">Male</option>
                      <option value="other">Other</option>
                    </select>
                  </div>
                </div>
              )}

              {mode === 'register' && (
                <div>
                  <label htmlFor="state" className="block text-sm font-medium text-slate-700 mb-1">
                    {t(lang, 'login.state')}
                  </label>
                  <select
                    id="state"
                    value={stateCode}
                    onChange={(e) => setStateCode(e.target.value)}
                    className={inputClass}
                  >
                    <option value="">{t(lang, 'login.selectState')}</option>
                    {STATES.map((s) => (
                      <option key={s.code} value={s.code}>{s.name}</option>
                    ))}
                  </select>
                  <p className="text-xs text-slate-400 mt-2">{t(lang, 'login.citizenNote')}</p>
                </div>
              )}

              {error && (
                <div
                  role="alert"
                  aria-live="polite"
                  className="text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-xl px-3.5 py-3"
                >
                  <div className="flex items-start gap-2.5">
                    {connectionProblem && <WifiOff className="w-4 h-4 mt-0.5 shrink-0" />}
                    <div className="min-w-0">
                      <p className="leading-relaxed">{error}</p>
                      {retryIn > 0 && (
                        <p className="mt-1.5 text-xs font-semibold text-rose-700">
                          You can try again in {retryIn} second{retryIn === 1 ? '' : 's'}.
                        </p>
                      )}
                      {connectionProblem && (
                        <button
                          type="button"
                          onClick={retryConnection}
                          disabled={checking}
                          className="mt-2 inline-flex items-center gap-1.5 min-h-9 px-3 py-1.5 rounded-lg bg-white border border-rose-300 hover:bg-rose-100 disabled:opacity-50 text-xs font-bold text-rose-800 transition-colors"
                        >
                          {checking ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5" />}
                          {checking ? 'Checking server…' : 'Check server again'}
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              )}

              <button
                type="submit"
                disabled={busy || retryIn > 0}
                className="w-full min-h-12 py-3 rounded-xl bg-slate-900 hover:bg-slate-800 disabled:opacity-50 disabled:cursor-not-allowed text-white text-sm font-bold transition-colors"
              >
                {busy
                  ? t(lang, 'login.busy')
                  : retryIn > 0
                    ? `Try again in ${retryIn}s`
                    : mode === 'signin' ? t(lang, 'login.signin') : t(lang, 'login.create')}
              </button>

              {connectionProblem && (
                <p className="text-xs text-slate-500 leading-relaxed">
                  Local demo: run <code className="px-1 py-0.5 rounded bg-slate-100 border border-slate-200 font-mono">./start.sh</code>{' '}
                  in the project folder. API health: <code className="px-1 py-0.5 rounded bg-slate-100 border border-slate-200 font-mono">http://127.0.0.1:8000/health</code>
                </p>
              )}
            </form>
          </div>
        )}

        {/* Demo credentials */}
        {!user && (
          <div className="mt-5 bg-brand-50/70 rounded-2xl border border-brand-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900">{t(lang, 'login.demo')}</h2>
            <p className="text-xs text-slate-500 mt-1 mb-3">
              {t(lang, 'login.demoSub')}{' '}
              <code className="px-1 py-0.5 rounded bg-slate-100 border border-slate-200 font-mono text-[11px]">
                Yojana@123
              </code>
              . Click one to fill the form.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => {
                    setMode('signin');
                    setError(null);
                    setEmail(acc.email);
                    setPassword(DEMO_PASSWORD);
                  }}
                  className="text-left p-3.5 rounded-xl bg-white border border-brand-100 hover:border-brand-400 transition-colors"
                >
                  <span className="block text-sm font-medium text-slate-900">{ROLE_LABELS[acc.role]}</span>
                  <span className="block text-xs text-slate-500 mt-0.5 font-mono">{acc.email}</span>
                </button>
              ))}
            </div>
          </div>
        )}
      </main>

      <Footer />
    </div>
  );
}
