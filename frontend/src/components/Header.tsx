import React, { useState, useRef, useEffect } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/router';
import { Landmark, Settings } from 'lucide-react';
import { NotificationBell } from './NotificationBell';
import { useAuth } from './useAuth';
import { useLang, t } from '../i18n';
import { logoutAccount } from '../services/api';
import { SettingsMenu } from './SettingsMenu';

interface HeaderProps {
  onOpenPrivacy: () => void;
  hideLangSwitcher?: boolean;
  /** Hide "Check eligibility" / "Browse schemes" — used on the login page. */
  hideCitizenLinks?: boolean;
}

const CITIZEN_NAV_ITEMS = [
  { href: '/', label: 'nav.check' },
  { href: '/schemes', label: 'nav.schemes' },
];

export const Header: React.FC<HeaderProps> = ({ onOpenPrivacy, hideLangSwitcher, hideCitizenLinks }) => {
  const router = useRouter();
  const user = useAuth();
  const [lang, onLangChange] = useLang();
  const [settingsOpen, setSettingsOpen] = useState(false);
  const settingsRef = useRef<HTMLDivElement | null>(null);

  // Signed-in staff never need the citizen links — only the admin panel.
  const staffSignedIn = !!user && user.role !== 'citizen';
  const navItems = staffSignedIn
    ? [{ href: '/admin', label: 'nav.admin' }]
    : hideCitizenLinks ? [] : CITIZEN_NAV_ITEMS;

  // Close the settings menu when clicking anywhere outside it
  useEffect(() => {
    if (!settingsOpen) return;
    const onDown = (e: MouseEvent) => {
      if (settingsRef.current && !settingsRef.current.contains(e.target as Node)) {
        setSettingsOpen(false);
      }
    };
    document.addEventListener('mousedown', onDown);
    return () => document.removeEventListener('mousedown', onDown);
  }, [settingsOpen]);

  const isActive = (href: string) =>
    href === '/' ? router.pathname === '/' : router.pathname.startsWith(href);

  return (
    <header className="sticky top-0 z-40 bg-white/95 backdrop-blur-md border-b border-slate-200/80">
      <a href="#main-content" className="skip-link">Skip to main content</a>
      {/* Tricolour strip, kept as crisp thirds */}
      <div
        className="h-[3px] w-full"
        style={{
          background:
            'linear-gradient(to right, #FF9933 0%, #FF9933 33.3%, #FFFFFF 33.3%, #FFFFFF 66.6%, #138808 66.6%, #138808 100%)',
        }}
      />

      <div className="max-w-6xl mx-auto px-4 sm:px-6">
        <div className="h-16 flex items-center gap-4 lg:gap-8">
          {/* Brand */}
          <Link href="/" className="flex items-center gap-2.5 min-w-0">
            <span className="w-10 h-10 rounded-xl bg-slate-900 text-white flex items-center justify-center shrink-0 shadow-card">
              <Landmark className="w-5 h-5" />
            </span>
            <span className="min-w-0">
              <span className="block font-bold text-slate-900 leading-tight tracking-tight">YojanaMitra</span>
              <span className="block text-xs text-slate-500 leading-tight truncate">
                Government scheme eligibility checker
              </span>
            </span>
          </Link>

          {/* Desktop nav */}
          {navItems.length > 0 && (
            <nav className="hidden md:flex items-center gap-1">
              {navItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                 className={`px-3.5 py-2 rounded-lg text-sm whitespace-nowrap transition-colors ${
                  isActive(item.href)
                     ? 'bg-brand-50 text-brand-800 font-semibold'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                {t(lang, item.label)}
              </Link>
            ))}
            </nav>
          )}

          {/* Notifications + Sign in + Settings */}
          <div className="ml-auto flex items-center gap-2">
            {!user && (
              <Link
                href="/login"
                className="px-4 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold transition-colors whitespace-nowrap"
              >
                Sign in
              </Link>
            )}
            {user && <NotificationBell />}
            <div className="relative" ref={settingsRef}>
            <button
              onClick={() => setSettingsOpen((o) => !o)}
              aria-haspopup="menu"
              aria-expanded={settingsOpen}
              aria-label="Settings"
              className={`min-w-10 min-h-10 flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-xl border text-sm transition-colors ${
                settingsOpen
                  ? 'bg-brand-50 border-brand-300 text-brand-700'
                  : 'bg-white border-slate-200 hover:bg-slate-50 text-slate-700'
              }`}
            >
              <Settings className={`w-[18px] h-[18px] ${settingsOpen ? 'rotate-90' : ''} transition-transform`} />
              <span className="hidden lg:inline">Settings</span>
            </button>

            {settingsOpen && (
              <SettingsMenu
                user={user}
                lang={lang}
                onLangChange={onLangChange}
                onOpenPrivacy={() => {
                  setSettingsOpen(false);
                  onOpenPrivacy();
                }}
                hideLangSwitcher={hideLangSwitcher}
                onSignOut={async () => {
                  setSettingsOpen(false);
                  await logoutAccount();
                  router.push('/');
                }}
              />
            )}
            </div>
          </div>
        </div>

        {/* Mobile nav (language now lives in the settings menu) */}
        {navItems.length > 0 && (
          <div className="md:hidden pb-2">
            <nav className="flex items-center gap-1 overflow-x-auto">
              {navItems.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                   className={`px-3 py-1.5 rounded-lg text-xs whitespace-nowrap ${
                    isActive(item.href)
                      ? 'bg-brand-50 text-brand-700 font-medium'
                      : 'text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  {t(lang, item.label)}
                </Link>
              ))}
            </nav>
          </div>
        )}
      </div>
    </header>
  );
};
