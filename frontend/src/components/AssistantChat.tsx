import React, { useState, useRef, useEffect } from 'react';
import { MessageCircle, X, Send, Loader2, ExternalLink, Bot } from 'lucide-react';
import { useLang, t } from '../i18n';
import { useAuth } from './useAuth';

interface ChatTurn {
  role: 'ai' | 'user';
  text: string;
  schemes?: Array<{ scheme_code: string; name_en: string; benefit_summary: string; official_url: string }>;
}

export const AssistantChat: React.FC = () => {
  const [lang] = useLang();
  const user = useAuth();
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const [thread, setThread] = useState<ChatTurn[]>([]);
  const endRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);
  const requestRef = useRef<AbortController | null>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, [thread, open]);

  useEffect(() => {
    if (open && !busy) inputRef.current?.focus();
  }, [open, busy]);

  useEffect(() => () => requestRef.current?.abort(), []);

  // The assistant greets first (with the citizen's name when known),
  // then works on whatever the citizen asks.
  const greeting = () => {
    const firstName = user?.name?.trim().split(/\s+/)[0];
    return firstName
      ? t(lang, 'chat.greetNamed', { name: firstName })
      : t(lang, 'chat.greet');
  };

  const send = async () => {
    const text = message.trim();
    if (!text || busy) return;
    const previousThread = thread;
    setThread((th) => [...th, { role: 'user', text }]);
    setMessage('');
    setBusy(true);
    const controller = new AbortController();
    requestRef.current = controller;
    const timeout = window.setTimeout(() => controller.abort(), 10000);
    try {
      const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL || '/backend-api'}/api/v1/assistant/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: controller.signal,
        body: JSON.stringify({
          message: text,
          lang,
          history: previousThread.slice(1).slice(-8).map((turn) => ({
            role: turn.role === 'ai' ? 'assistant' : 'user',
            content: turn.text,
          })),
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || typeof data.reply !== 'string') throw new Error('failed');
      setThread((th) => [...th, { role: 'ai', text: data.reply, schemes: data.schemes || [] }]);
    } catch {
      const errorKey = controller.signal.aborted ? 'chat.timeout' : 'chat.error';
      setThread((th) => [...th, { role: 'ai', text: t(lang, errorKey) }]);
    } finally {
      window.clearTimeout(timeout);
      if (requestRef.current === controller) {
        requestRef.current = null;
        setBusy(false);
      }
    }
  };

  return (
    <>
      {/* Floating button */}
      {!open && (
        <button
          onClick={() => {
            setOpen(true);
            if (thread.length === 0) setThread([{ role: 'ai', text: greeting() }]);
          }}
          aria-label={t(lang, 'chat.title')}
          className="fixed bottom-3 right-3 sm:bottom-5 sm:right-5 z-40 w-12 h-12 sm:w-14 sm:h-14 rounded-full bg-brand-600 hover:bg-brand-700 text-white shadow-pop flex items-center justify-center transition-colors"
        >
          <MessageCircle className="w-6 h-6" />
        </button>
      )}

      {/* Chat panel */}
      {open && (
        <div className="fixed inset-x-3 bottom-3 z-50 sm:inset-x-auto sm:bottom-5 sm:right-5 sm:w-96 bg-white rounded-2xl border border-slate-200 shadow-pop overflow-hidden flex flex-col h-[min(32rem,calc(100dvh-1.5rem))] rise-in">
          <div className="px-4 py-3 bg-slate-900 text-white flex items-center justify-between shrink-0">
            <div className="flex items-center gap-2">
              <Bot className="w-5 h-5 text-brand-300" />
              <div>
                <p className="text-sm font-semibold leading-tight">{t(lang, 'chat.title')}</p>
                <p className="text-[11px] text-slate-300 leading-tight">{t(lang, 'chat.sub')}</p>
              </div>
            </div>
            <button onClick={() => setOpen(false)} aria-label={t(lang, 'chat.close')} className="p-1 rounded-md hover:bg-slate-700">
              <X className="w-4 h-4" />
            </button>
          </div>

          <div className="grow overflow-y-auto p-3.5 space-y-2.5 bg-slate-50" aria-live="polite" aria-busy={busy}>
            {thread.map((turn, i) => (
              <div key={i} className={turn.role === 'user' ? 'flex justify-end' : 'flex justify-start'}>
                <div className={`max-w-[88%] rounded-xl px-3 py-2 text-sm leading-relaxed ${
                  turn.role === 'user' ? 'bg-brand-600 text-white rounded-br-sm' : 'bg-white border border-slate-200 text-slate-800 rounded-bl-sm'
                }`}>
                  {turn.text}
                  {turn.schemes && turn.schemes.length > 0 && (
                    <ul className="mt-2 space-y-1.5">
                      {turn.schemes.map((s) => (
                        <li key={s.scheme_code}>
                          <a
                            href={s.official_url}
                            target="_blank"
                            rel="noreferrer"
                            className="block bg-white border border-slate-200 hover:border-brand-400 rounded-lg px-2.5 py-1.5 transition-colors"
                          >
                            <span className="block text-xs font-semibold text-slate-900">
                              <span className="font-mono text-[10px] text-slate-500 mr-1">{s.scheme_code}</span>
                              {s.name_en}
                            </span>
                            <span className="block text-[11px] text-slate-500 mt-0.5 line-clamp-2">{s.benefit_summary}</span>
                            <span className="inline-flex items-center gap-1 text-[11px] text-brand-700 mt-0.5">
                              {t(lang, 'schemes.official')} <ExternalLink className="w-3 h-3" />
                            </span>
                          </a>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            ))}
            {busy && (
              <div className="flex justify-start">
                <div className="bg-white border border-slate-200 rounded-xl px-3 py-2 flex items-center gap-2 text-xs text-slate-500">
                  <Loader2 className="w-4 h-4 animate-spin text-slate-400" />
                  {t(lang, 'chat.thinking')}
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              send();
            }}
            className="p-3 border-t border-slate-100 flex gap-2 shrink-0"
          >
            <textarea
              ref={inputRef}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  send();
                }
              }}
              placeholder={t(lang, 'chat.placeholder')}
              aria-label={t(lang, 'chat.placeholder')}
              rows={2}
              maxLength={500}
              className="grow min-w-0 resize-none rounded-lg bg-white border border-slate-300 p-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
            />
            <button
              type="submit"
              disabled={!message.trim() || busy}
              aria-label={t(lang, 'chat.send')}
              className="px-3 rounded-lg bg-brand-600 hover:bg-brand-700 disabled:opacity-40 text-white inline-flex items-center justify-center transition-colors"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      )}
    </>
  );
};
