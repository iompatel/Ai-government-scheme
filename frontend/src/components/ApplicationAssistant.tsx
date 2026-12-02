import React, { useState, useEffect, useRef } from 'react';
import {
  X, ExternalLink, Loader2, Check, Circle, Send, Eye, ShieldCheck, Puzzle,
} from 'lucide-react';
import {
  errorMessage, getApplicationForm, submitFieldAnswer, markApplicationSubmitted,
  preparePortalFill,
} from '../services/api';
import { ApplicationFormState, Language, STATUS_LABELS, ApplicationStatus } from '../types';
import { t } from '../i18n';
import { useAuth } from './useAuth';

interface ApplicationAssistantProps {
  applicationId: string;
  lang: Language;
  onClose: () => void;
  onUpdated: () => void;
}

const STATUS_BADGE: Record<ApplicationStatus, string> = {
  started: 'bg-slate-100 text-slate-700 border-slate-300',
  documents_ready: 'bg-brand-50 text-brand-800 border-brand-300',
  submitted: 'bg-amber-50 text-amber-800 border-amber-300',
  closed: 'bg-emerald-50 text-emerald-800 border-emerald-300',
  approved: 'bg-emerald-50 text-emerald-800 border-emerald-300',
  rejected: 'bg-rose-50 text-rose-800 border-rose-300',
};

interface ChatTurn {
  role: 'ai' | 'user' | 'error';
  text: string;
}

const PORTAL_AGENT_PING = 'yojanamitra:portal-agent-ping';
const PORTAL_AGENT_READY = 'yojanamitra:portal-agent-ready';
const PORTAL_AGENT_START = 'yojanamitra:start-portal-fill';
const PORTAL_AGENT_STARTED = 'yojanamitra:portal-agent-started';
const PORTAL_AGENT_ERROR = 'yojanamitra:portal-agent-error';

export const ApplicationAssistant: React.FC<ApplicationAssistantProps> = ({
  applicationId, lang, onClose, onUpdated,
}) => {
  const user = useAuth();
  const [form, setForm] = useState<ApplicationFormState | null>(null);
  const [thread, setThread] = useState<ChatTurn[]>([]);
  const [reply, setReply] = useState('');
  const [busy, setBusy] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [portalConsent, setPortalConsent] = useState(false);
  const [extensionReady, setExtensionReady] = useState(false);
  const [portalLaunching, setPortalLaunching] = useState(false);
  const [portalMessage, setPortalMessage] = useState<string | null>(null);
  const threadEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let active = true;
    getApplicationForm(applicationId)
      .then((f) => {
        if (!active) return;
        setForm(f);
        // The assistant greets first (only while the form has no answers yet),
        // then asks for the first missing field.
        const turns: ChatTurn[] = [];
        if (f.required_filled === 0 && f.status === 'started') {
          const firstName = user?.name?.trim().split(/\s+/)[0];
          turns.push({
            role: 'ai',
            text: firstName ? t(lang, 'app.greetNamed', { name: firstName }) : t(lang, 'app.greet'),
          });
        }
        turns.push({ role: 'ai', text: f.ai_message });
        setThread(turns);
      })
      .catch((err: unknown) => setLoadError(errorMessage(err, 'Could not load the application.')));
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [applicationId]);

  useEffect(() => {
    threadEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, [thread]);

  useEffect(() => {
    const onReady = () => setExtensionReady(true);
    const onStarted = () => {
      setPortalLaunching(false);
      setPortalMessage(t(lang, 'app.portalOpened'));
      setThread((turns) => [...turns, { role: 'ai', text: t(lang, 'app.portalOpened') }]);
    };
    const onError = (event: Event) => {
      setPortalLaunching(false);
      const detail = (event as CustomEvent<string>).detail;
      let message = 'The Portal Assistant could not open the verified page.';
      if (detail) {
        try {
          const parsed = JSON.parse(detail) as { message?: string };
          if (parsed.message) message = parsed.message;
        } catch {
          message = detail;
        }
      }
      setPortalMessage(message);
    };
    window.addEventListener(PORTAL_AGENT_READY, onReady);
    window.addEventListener(PORTAL_AGENT_STARTED, onStarted);
    window.addEventListener(PORTAL_AGENT_ERROR, onError);
    window.dispatchEvent(new Event(PORTAL_AGENT_PING));
    return () => {
      window.removeEventListener(PORTAL_AGENT_READY, onReady);
      window.removeEventListener(PORTAL_AGENT_STARTED, onStarted);
      window.removeEventListener(PORTAL_AGENT_ERROR, onError);
    };
  }, [lang]);

  const sendReply = async () => {
    const text = reply.trim();
    if (!text || busy || !form) return;
    setThread((t) => [...t, { role: 'user', text }]);
    setReply('');
    setBusy(true);
    try {
      const next = await submitFieldAnswer(form.application_id, nextMissingKey(form), text, lang);
      setForm(next);
      setThread((t) => [...t, { role: 'ai', text: next.ai_message }]);
      onUpdated();
    } catch (err: unknown) {
      setThread((t) => [...t, { role: 'error', text: errorMessage(err, 'Could not understand that.') }]);
    } finally {
      setBusy(false);
    }
  };

  const markSubmitted = async () => {
    if (!form || busy) return;
    setBusy(true);
    try {
      const next = await markApplicationSubmitted(form.application_id);
      setForm(next);
      setThread((t) => [...t, { role: 'ai', text: next.ai_message }]);
      onUpdated();
    } catch (err: unknown) {
      setThread((t) => [...t, { role: 'error', text: errorMessage(err, 'Could not mark as submitted.') }]);
    } finally {
      setBusy(false);
    }
  };

  const startPortalFill = async () => {
    if (!form || !portalConsent || !extensionReady || portalLaunching) return;
    setPortalLaunching(true);
    setPortalMessage(t(lang, 'app.portalOpening'));
    try {
      const plan = await preparePortalFill(form.application_id);
      window.dispatchEvent(new CustomEvent(PORTAL_AGENT_START, {
        detail: JSON.stringify(plan),
      }));
    } catch (err: unknown) {
      setPortalLaunching(false);
      const message = errorMessage(err, 'Could not prepare the official portal.');
      setPortalMessage(message);
      setThread((turns) => [...turns, { role: 'error', text: message }]);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="assistant-title"
        className="w-full max-w-2xl bg-white rounded-xl shadow-pop border border-slate-200 relative flex flex-col max-h-[92vh] rise-in"
      >
        {/* Header */}
        <div className="p-5 border-b border-slate-100 shrink-0">
          <button
            onClick={onClose}
            aria-label="Close"
            className="absolute right-4 top-4 p-1.5 rounded-md hover:bg-slate-100 text-slate-400 hover:text-slate-600 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>

          {form ? (
            <>
              <p className="text-xs font-medium text-brand-700 mb-0.5">Application assistant</p>
              <h3 id="assistant-title" className="text-lg font-semibold text-slate-900 leading-snug pr-8">
                <span className="font-mono text-xs text-slate-500 mr-2">{form.scheme_code}</span>
                {form.scheme_name}
              </h3>
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1 mt-2">
                <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${STATUS_BADGE[form.status]}`}>
                  {STATUS_LABELS[form.status]}
                </span>
                <span className="text-xs text-slate-500">
                  {form.required_filled} of {form.required_total} details complete
                </span>
                <span className="inline-flex items-center gap-1 text-xs text-emerald-700">
                  <Eye className="w-3.5 h-3.5" />
                  {form.watch_note}
                </span>
              </div>
            </>
          ) : (
            <div className="flex items-center gap-2 text-sm text-slate-500 py-4">
              <Loader2 className="w-4 h-4 animate-spin" />
              {loadError || 'Loading your application…'}
            </div>
          )}
        </div>

        {/* Body */}
        {form && (
          <div className="grow overflow-y-auto p-5 space-y-5">
            {/* Field summary */}
            <ul className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {form.fields.map((f) => (
                <li
                  key={f.field_key}
                  className={`p-2.5 rounded-lg border text-sm flex items-start gap-2 ${
                    f.state === 'missing'
                      ? 'bg-amber-50/60 border-amber-200'
                      : 'bg-slate-50 border-slate-200'
                  }`}
                >
                  {f.state === 'missing' ? (
                    <Circle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />
                  ) : (
                    <Check className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                  )}
                  <span className="min-w-0">
                    <span className="block text-xs text-slate-500">{f.label_en}</span>
                    <span className="block font-medium text-slate-900 break-words">
                      {f.display || 'Waiting for your reply'}
                      {f.state === 'from_account' && (
                        <span className="ml-1.5 text-[11px] font-normal text-slate-400">from your account</span>
                      )}
                    </span>
                  </span>
                </li>
              ))}
            </ul>

            {/* Chat thread */}
            <div className="space-y-2.5">
              {thread.map((turn, i) =>
                turn.role === 'user' ? (
                  <div key={i} className="flex justify-end">
                    <p className="max-w-[80%] bg-brand-600 text-white text-sm rounded-xl rounded-br-sm px-3.5 py-2">
                      {turn.text}
                    </p>
                  </div>
                ) : turn.role === 'error' ? (
                  <div key={i} className="flex justify-start">
                    <p className="max-w-[80%] bg-rose-50 border border-rose-200 text-rose-800 text-sm rounded-xl px-3.5 py-2">
                      {turn.text}
                    </p>
                  </div>
                ) : (
                  <div key={i} className="flex justify-start">
                    <p className="max-w-[85%] bg-brand-50 border border-brand-100 text-slate-800 text-sm rounded-xl rounded-bl-sm px-3.5 py-2 leading-relaxed">
                      {turn.text}
                    </p>
                  </div>
                )
              )}
              <div ref={threadEndRef} />
            </div>

            {/* Timeline */}
            {form.events.length > 0 && (
              <div className="pt-4 border-t border-slate-100">
                <p className="text-xs font-medium text-slate-500 mb-2">Everything that has happened so far</p>
                <ol className="space-y-1.5">
                  {form.events.map((e, i) => (
                    <li key={i} className="flex items-start gap-2 text-xs text-slate-500">
                      <span className="w-1.5 h-1.5 rounded-full bg-slate-300 mt-1.5 shrink-0" />
                      <span>
                        {e.message_en}
                        <span className="text-slate-400 ml-1.5">
                          {new Date(e.created_at + 'Z').toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </span>
                    </li>
                  ))}
                </ol>
              </div>
            )}
          </div>
        )}

        {/* Input / actions */}
        {form && (
          <div className="p-4 border-t border-slate-100 shrink-0 space-y-2.5">
            {!form.completed && (form.status === 'started' || form.status === 'documents_ready') && (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  sendReply();
                }}
                className="flex gap-2"
              >
                <input
                  type="text"
                  value={reply}
                  onChange={(e) => setReply(e.target.value)}
                  disabled={busy}
                  placeholder="Reply in any language — English, हिन्दी, ગુજરાતી…"
                  aria-label="Your answer"
                  className="grow rounded-lg bg-white border border-slate-300 p-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
                />
                <button
                  type="submit"
                  disabled={!reply.trim() || busy}
                  aria-label="Send answer"
                  className="px-3.5 rounded-lg bg-brand-600 hover:bg-brand-700 disabled:opacity-40 text-white transition-colors inline-flex items-center justify-center"
                >
                  {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                </button>
              </form>
            )}

            {form.completed && (form.status === 'started' || form.status === 'documents_ready') && (
              <div className="space-y-3">
                <div className="rounded-xl border border-brand-200 bg-brand-50/70 p-3.5">
                  <div className="flex items-start gap-2.5">
                    <span className="w-9 h-9 rounded-lg bg-white border border-brand-200 text-brand-700 flex items-center justify-center shrink-0">
                      <ShieldCheck className="w-5 h-5" />
                    </span>
                    <div className="min-w-0 grow">
                      <p className="text-sm font-bold text-slate-900">{t(lang, 'app.portalTitle')}</p>
                      <p className="text-xs text-slate-600 leading-relaxed mt-1">{t(lang, 'app.portalBody')}</p>
                      <p className="text-xs font-semibold text-amber-800 mt-2">{t(lang, 'app.portalManual')}</p>
                    </div>
                  </div>

                  <div className={`mt-3 rounded-lg border px-3 py-2 text-xs ${
                    extensionReady
                      ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                      : 'bg-white border-slate-200 text-slate-600'
                  }`}>
                    <span className="flex items-start gap-2">
                      <Puzzle className="w-4 h-4 shrink-0 mt-0.5" />
                      <span className="grow">
                        {extensionReady ? t(lang, 'app.portalReady') : t(lang, 'app.portalMissing')}
                      </span>
                      {!extensionReady && (
                        <button
                          type="button"
                          onClick={() => window.dispatchEvent(new Event(PORTAL_AGENT_PING))}
                          className="font-bold text-brand-700 hover:underline whitespace-nowrap"
                        >
                          {t(lang, 'app.portalCheck')}
                        </button>
                      )}
                    </span>
                  </div>

                  {extensionReady && (
                    <label className="mt-3 flex items-start gap-2.5 cursor-pointer text-xs text-slate-700 leading-relaxed">
                      <input
                        type="checkbox"
                        checked={portalConsent}
                        onChange={(event) => setPortalConsent(event.target.checked)}
                        className="mt-0.5 w-4 h-4 accent-brand-600 shrink-0"
                      />
                      <span>{t(lang, 'app.portalConsent')}</span>
                    </label>
                  )}

                  {portalMessage && (
                    <p aria-live="polite" className="mt-2.5 text-xs text-slate-700 bg-white/80 rounded-lg px-3 py-2 border border-brand-100">
                      {portalMessage}
                    </p>
                  )}
                </div>

                <div className="grid sm:grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={startPortalFill}
                    disabled={!extensionReady || !portalConsent || portalLaunching}
                    className="min-h-11 inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-lg bg-brand-600 hover:bg-brand-700 disabled:opacity-40 text-white text-sm font-bold transition-colors"
                  >
                    {portalLaunching ? <Loader2 className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />}
                    {portalLaunching ? t(lang, 'app.portalOpening') : t(lang, 'app.portalFill')}
                  </button>
                  <a
                    href={form.official_url}
                    target="_blank"
                    rel="noreferrer"
                    className="min-h-11 inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-sm font-semibold transition-colors"
                  >
                    {t(lang, 'app.portalOpenManual')}
                    <ExternalLink className="w-4 h-4" />
                  </a>
                </div>

                <button
                  onClick={markSubmitted}
                  disabled={busy}
                  className="w-full min-h-11 px-4 py-2.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 disabled:opacity-50 text-slate-700 text-sm font-semibold transition-colors"
                >
                  I have reviewed and submitted it on the official portal
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

function nextMissingKey(form: ApplicationFormState): string {
  const missing = form.fields.find((f) => f.state === 'missing');
  return missing ? missing.field_key : '';
}
