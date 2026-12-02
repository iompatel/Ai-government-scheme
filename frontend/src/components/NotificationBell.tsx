import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Bell } from 'lucide-react';
import { useAuthState } from './useAuth';
import { fetchNotifications, markNotificationRead, markAllNotificationsRead, AUTH_EVENT } from '../services/api';
import { NotificationItem } from '../types';
import { useLang, t } from '../i18n';

/**
 * Notification bell with an unread badge and a dropdown feed. Used by both
 * the citizen header and the admin panel top bar; fetches only when a user
 * is signed in and refreshes on open.
 */
export const NotificationBell: React.FC<{ dark?: boolean }> = ({ dark }) => {
  const { user, ready } = useAuthState();
  const [lang] = useLang();
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [unread, setUnread] = useState(0);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const ref = useRef<HTMLDivElement | null>(null);

  const load = useCallback(() => {
    if (!user) {
      setItems([]);
      setUnread(0);
      setLoading(false);
      return;
    }
    setLoading(true);
    fetchNotifications().then((d) => {
      setItems(d.notifications);
      setUnread(d.unread);
    }).catch(() => {
      setItems([]);
      setUnread(0);
    }).finally(() => setLoading(false));
  }, [user]);

  useEffect(() => {
    if (ready) load();
    const onAuth = () => load();
    window.addEventListener(AUTH_EVENT, onAuth);
    return () => window.removeEventListener(AUTH_EVENT, onAuth);
  }, [ready, load]);

  useEffect(() => {
    if (!open) return;
    load();
    const onDown = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', onDown);
    return () => document.removeEventListener('mousedown', onDown);
  }, [open, load]);

  const markOne = async (n: NotificationItem) => {
    if (!n.read_at) {
      await markNotificationRead(n.notification_id);
      load();
    }
  };

  const markAll = async () => {
    await markAllNotificationsRead();
    load();
  };

  return (
    <div className="relative" ref={ref}>
      <button
        onClick={() => setOpen((o) => !o)}
        aria-label={t(lang, 'notif.title') + (unread ? ` (${unread})` : '')}
        aria-expanded={open}
        className={`relative flex items-center justify-center w-9 h-9 rounded-lg border transition-colors ${
          dark
            ? 'border-slate-600 bg-slate-800 hover:bg-slate-700 text-slate-200'
            : 'border-slate-200 bg-white hover:bg-slate-50 text-slate-700'
        }`}
      >
        <Bell className="w-[18px] h-[18px]" />
        {unread > 0 && (
          <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-rose-600 text-white text-[10px] font-bold flex items-center justify-center">
            {unread > 9 ? '9+' : unread}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 top-full mt-2 w-80 bg-white rounded-xl border border-slate-200 shadow-pop overflow-hidden z-50">
          <div className="px-4 py-2.5 border-b border-slate-100 flex items-center justify-between bg-slate-50">
            <p className="text-sm font-semibold text-slate-900">{t(lang, 'notif.title')}</p>
            {unread > 0 && (
              <button onClick={markAll} className="text-xs text-brand-700 hover:underline">
                {t(lang, 'notif.markAll')}
              </button>
            )}
          </div>

          <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
            {loading && items.length === 0 && (
              <p className="px-4 py-4 text-sm text-slate-500">Loading…</p>
            )}
            {!loading && items.length === 0 && (
              <p className="px-4 py-6 text-sm text-slate-500 text-center">
                {t(lang, 'notif.empty')}
              </p>
            )}
            {items.map((n) => (
              <button
                key={n.notification_id}
                onClick={() => markOne(n)}
                className={`w-full text-left px-4 py-3 hover:bg-slate-50 transition-colors ${
                  n.read_at ? '' : 'bg-brand-50/60'
                }`}
              >
                <span className="flex items-start gap-2">
                  {!n.read_at && <span className="w-2 h-2 rounded-full bg-brand-600 mt-1.5 shrink-0" />}
                  <span className="min-w-0">
                    <span className="block text-sm font-medium text-slate-900 leading-snug">{n.title}</span>
                    <span className="block text-xs text-slate-600 mt-0.5 leading-relaxed">{n.body}</span>
                    <span className="block text-[11px] text-slate-400 mt-1">
                      {new Date(n.created_at + 'Z').toLocaleString('en-IN', {
                        day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
                      })}
                    </span>
                  </span>
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
