import React, { useState, useEffect } from 'react';
import { Loader2, Check, Pencil } from 'lucide-react';
import { useAuthState } from './useAuth';
import { useLang, t } from '../i18n';
import { errorMessage, updateProfile, fetchCurrentUser } from '../services/api';
import { User, ROLE_LABELS, STATE_NAMES } from '../types';

/**
 * The signed-in user's full profile — every field shown, editable ones
 * changeable. Used by the /profile page and the admin panel's Profile tab.
 */
export const ProfileCard: React.FC = () => {
  const { user, ready } = useAuthState();
  const [lang] = useLang();
  // The server is the source of truth — local storage may predate new fields.
  const [profile, setProfile] = useState<User | null>(null);
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState('');
  const [mobile, setMobile] = useState('');
  const [gender, setGender] = useState('');
  const [prefLang, setPrefLang] = useState('');
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    fetchCurrentUser().then((fresh) => {
      if (fresh) setProfile(fresh);
    });
  }, [user]);

  useEffect(() => {
    const source = profile || user;
    if (!source) return;
    setName(source.name);
    setMobile(source.mobile || '');
    setGender(source.gender || '');
    setPrefLang(source.preferred_lang || 'en-IN');
  }, [profile, user]);

  if (!ready || !user) {
    return (
      <div className="flex items-center gap-2 text-sm text-slate-500 py-6">
        <Loader2 className="w-4 h-4 animate-spin" /> Loading profile…
      </div>
    );
  }

  const shown = profile || user;

  const detailRows = [
    { label: t(lang, 'profile.name'), value: shown.name },
    { label: t(lang, 'profile.email'), value: shown.email, note: t(lang, 'profile.emailNote') },
    { label: t(lang, 'profile.mobile'), value: shown.mobile || t(lang, 'profile.notAdded') },
    {
      label: 'Gender',
      value:
        shown.gender === 'female' ? 'Female'
        : shown.gender === 'male' ? 'Male'
        : shown.gender === 'other' ? 'Other'
        : 'Not added yet',
    },
    { label: t(lang, 'profile.role'), value: ROLE_LABELS[shown.role] },
    { label: t(lang, 'profile.state'), value: shown.state_code ? STATE_NAMES[shown.state_code] || shown.state_code : t(lang, 'profile.notAdded') },
    { label: t(lang, 'profile.lang'), value: shown.preferred_lang || t(lang, 'profile.notSet') },
    {
      label: 'Member since',
      value: shown.created_at
        ? new Date(shown.created_at + 'Z').toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })
        : '—',
    },
  ];

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      const fresh = await updateProfile({
        name: name.trim(),
        // Empty string explicitly clears the optional mobile number.
        mobile: mobile.trim(),
        gender: gender || undefined,
        preferred_lang: prefLang,
      });
      setProfile(fresh);
      setEditing(false);
      setSaved(true);
    } catch (err: unknown) {
      setError(errorMessage(err, 'Could not save your profile.'));
    } finally {
      setBusy(false);
    }
  };

  const inputClass =
    'w-full min-h-11 rounded-xl bg-[#FBFCFA] border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500';

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-card overflow-hidden">
      <div className="p-5 sm:p-7 bg-gradient-to-r from-brand-50/80 to-white border-b border-slate-100 flex items-start justify-between gap-3">
        <div className="flex items-center gap-3.5 min-w-0">
          <span className="w-14 h-14 rounded-2xl bg-slate-900 text-white text-xl font-bold flex items-center justify-center shrink-0 shadow-card">
            {shown.name.slice(0, 1).toUpperCase()}
          </span>
          <div className="min-w-0">
            <p className="text-lg font-bold text-slate-950 truncate">{shown.name}</p>
            <p className="text-sm text-slate-500 mt-0.5">
              {shown.email} · <span className="text-brand-700">{ROLE_LABELS[shown.role]}</span>
            </p>
          </div>
        </div>
        {!editing && (
          <button
            onClick={() => {
              setEditing(true);
              setSaved(false);
              setError(null);
            }}
            className="min-h-10 inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-sm font-semibold transition-colors shrink-0"
          >
            <Pencil className="w-3.5 h-3.5" />
            Edit
          </button>
        )}
      </div>

      {!editing ? (
        <dl className="p-5 sm:p-7 grid sm:grid-cols-2 gap-x-10">
          {detailRows.map((row) => (
            <div key={row.label} className="py-3.5 border-b border-slate-100 last:border-b-0">
              <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">{row.label}</dt>
              <dd className="text-sm font-semibold text-slate-950 mt-1 break-words">
                {row.value}
                {row.note && (
                  <span className="block text-[11px] font-normal text-slate-400">{row.note}</span>
                )}
              </dd>
            </div>
          ))}
        </dl>
      ) : (
        <form onSubmit={handleSave} className="p-5 sm:p-7 space-y-5">
          <div>
            <label htmlFor="p-name" className="block text-sm font-medium text-slate-700 mb-1">
              Full name
            </label>
            <input
              id="p-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              className={inputClass}
            />
          </div>

          <div>
            <label htmlFor="p-mobile" className="block text-sm font-medium text-slate-700 mb-1">
              Mobile number
            </label>
            <input
              id="p-mobile"
              type="tel"
              value={mobile}
              onChange={(e) => setMobile(e.target.value)}
              placeholder="e.g. 98765 43210"
              className={inputClass}
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="p-gender" className="block text-sm font-medium text-slate-700 mb-1">
                Gender
              </label>
              <select id="p-gender" value={gender} onChange={(e) => setGender(e.target.value)} className={inputClass}>
                <option value="">Prefer not to say</option>
                <option value="female">Female</option>
                <option value="male">Male</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div>
              <label htmlFor="p-lang" className="block text-sm font-medium text-slate-700 mb-1">
                Preferred language
              </label>
              <select id="p-lang" value={prefLang} onChange={(e) => setPrefLang(e.target.value)} className={inputClass}>
                <option value="en-IN">English</option>
                <option value="hi-IN">हिन्दी</option>
                <option value="gu-IN">ગુજરાતી</option>
              </select>
            </div>
          </div>

          {error && (
            <p className="text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-lg px-3.5 py-2.5">
              {error}
            </p>
          )}

          <div className="flex gap-2">
            <button
              type="submit"
              disabled={busy}
              className="min-h-11 inline-flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 disabled:opacity-50 text-white text-sm font-semibold transition-colors"
            >
              {busy && <Loader2 className="w-4 h-4 animate-spin" />}
              Save changes
            </button>
            <button
              type="button"
              onClick={() => {
                setEditing(false);
                setError(null);
                setName(shown.name);
                setMobile(shown.mobile || '');
                setGender(shown.gender || '');
              }}
              className="min-h-11 px-4 py-2.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-sm font-semibold transition-colors"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      {saved && !editing && (
        <div className="px-5 sm:px-6 pb-5">
          <p className="inline-flex items-center gap-1.5 text-sm text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-lg px-3.5 py-2.5">
            <Check className="w-4 h-4" />
            Profile saved.
          </p>
        </div>
      )}

      <p className="px-5 sm:px-7 py-4 text-xs text-slate-500 leading-relaxed bg-slate-50 border-t border-slate-100">
        Your details are used to pre-fill scheme applications and are visible to department staff
        handling your applications. You can erase them at any time from Privacy &amp; your data in
        the settings menu.
      </p>
    </div>
  );
};
