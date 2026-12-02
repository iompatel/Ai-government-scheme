import React from 'react';
import Link from 'next/link';
import { Shield, LogOut, User as UserIcon, Check } from 'lucide-react';
import { Language, ROLE_LABELS } from '../types';

const LANGS: Array<{ value: Language; label: string }> = [
  { value: 'en-IN', label: 'English' },
  { value: 'gu-IN', label: 'ગુજરાતી' },
  { value: 'hi-IN', label: 'हिन्दी' },
];

interface SettingsMenuProps {
  user: import('../types').User | null;
  lang: Language;
  onLangChange: (lang: Language) => void;
  onOpenPrivacy: () => void;
  hideLangSwitcher?: boolean;
  /** Where "My profile" points; admins use their in-panel tab */
  profileHref?: string;
  /** In-panel alternative: open the profile tab instead of navigating */
  onOpenProfile?: () => void;
  onSignOut: () => void;
}

/**
 * The shared dropdown contents for the settings gear, used by both the
 * citizen header and the admin panel top bar.
 */
export const SettingsMenu: React.FC<SettingsMenuProps> = ({
  user, lang, onLangChange, onOpenPrivacy, hideLangSwitcher, profileHref = '/profile', onOpenProfile, onSignOut,
}) => (
  <div
    role="menu"
    className="absolute right-0 top-full mt-2 w-72 bg-white rounded-xl border border-slate-200 shadow-pop overflow-hidden"
  >
    {user && (
      <div className="px-4 py-3 border-b border-slate-100 bg-slate-50">
        <p className="text-sm font-medium text-slate-900 truncate">{user.name}</p>
        <p className="text-xs text-brand-700">{ROLE_LABELS[user.role]}</p>
      </div>
    )}

    {!hideLangSwitcher && (
      <div className="px-4 py-3 border-b border-slate-100">
        <p className="text-xs font-medium text-slate-500 mb-1.5">Language</p>
        <div className="grid grid-cols-3 gap-1.5" role="group" aria-label="Language">
          {LANGS.map((l) => (
            <button
              key={l.value}
              role="menuitem"
              onClick={() => onLangChange(l.value)}
              className={`flex items-center justify-center gap-1 px-2 py-1.5 rounded-md text-sm border transition-colors ${
                lang === l.value
                  ? 'bg-brand-50 border-brand-300 text-brand-700 font-medium'
                  : 'border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              {lang === l.value && <Check className="w-3.5 h-3.5" />}
              {l.label}
            </button>
          ))}
        </div>
      </div>
    )}

    <div className="py-1.5">
      {user && (
        onOpenProfile ? (
          <button
            role="menuitem"
            onClick={onOpenProfile}
            className="w-full text-left flex items-center gap-2.5 px-4 py-2 text-sm text-slate-700 hover:bg-slate-50"
          >
            <UserIcon className="w-4 h-4 text-slate-400" />
            My profile
          </button>
        ) : (
          <Link
            href={profileHref}
            role="menuitem"
            className="flex items-center gap-2.5 px-4 py-2 text-sm text-slate-700 hover:bg-slate-50"
          >
            <UserIcon className="w-4 h-4 text-slate-400" />
            My profile
          </Link>
        )
      )}
      <button
        role="menuitem"
        onClick={onOpenPrivacy}
        className="w-full text-left flex items-center gap-2.5 px-4 py-2 text-sm text-slate-700 hover:bg-slate-50"
      >
        <Shield className="w-4 h-4 text-emerald-600" />
        Privacy &amp; your data
      </button>
    </div>

    <div className="border-t border-slate-100 py-1.5">
      {user ? (
        <button
          role="menuitem"
          onClick={onSignOut}
          className="w-full text-left flex items-center gap-2.5 px-4 py-2 text-sm text-rose-700 hover:bg-rose-50"
        >
          <LogOut className="w-4 h-4" />
          Sign out
        </button>
      ) : (
        <Link
          href="/login"
          role="menuitem"
          className="flex items-center gap-2.5 px-4 py-2 text-sm font-medium text-brand-700 hover:bg-brand-50"
        >
          Sign in
        </Link>
      )}
    </div>
  </div>
);
