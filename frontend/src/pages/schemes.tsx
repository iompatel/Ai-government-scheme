import React, { useState, useEffect, useCallback } from 'react';
import { useRouter } from 'next/router';
import { Header } from '../components/Header';
import { Footer } from '../components/Footer';
import { DpdpModal } from '../components/DpdpModal';
import { ApplyModal } from '../components/ApplyModal';
import { ApplicationAssistant } from '../components/ApplicationAssistant';
import { useAuth } from '../components/useAuth';
import { AssistantChat } from '../components/AssistantChat';
import { useLang, t } from '../i18n';
import { fetchSchemes, fetchStates, getConsentNotice, fetchMyApplications } from '../services/api';
import { Application, STATUS_LABELS, ApplicationStatus, STATE_NAMES } from '../types';
import { Search, ArrowRight, MapPin } from 'lucide-react';

const CATEGORIES = [
  { id: 'all', label: 'All' },
  { id: 'agriculture', label: 'Agriculture' },
  { id: 'education', label: 'Education' },
  { id: 'healthcare', label: 'Healthcare' },
  { id: 'housing', label: 'Housing' },
  { id: 'women', label: 'Women & child' },
  { id: 'finance', label: 'Credit & loans' },
];

const STATUS_BADGE: Record<ApplicationStatus, string> = {
  started: 'bg-slate-100 text-slate-700 border-slate-300',
  documents_ready: 'bg-brand-50 text-brand-800 border-brand-300',
  submitted: 'bg-amber-50 text-amber-800 border-amber-300',
  closed: 'bg-emerald-50 text-emerald-800 border-emerald-300',
  approved: 'bg-emerald-50 text-emerald-800 border-emerald-300',
  rejected: 'bg-rose-50 text-rose-800 border-rose-300',
};

interface SchemeCard {
  scheme_code: string;
  name_en: string;
  ministry: string;
  jurisdiction: string | null;
  category: string;
  benefit_summary: string;
  official_url: string;
}

export default function SchemesPage() {
  const router = useRouter();
  const user = useAuth();
  const [lang] = useLang();
  const [noticeText, setNoticeText] = useState('');
  const [isPrivacyOpen, setIsPrivacyOpen] = useState(false);
  const [schemes, setSchemes] = useState<SchemeCard[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCat, setSelectedCat] = useState('all');
  const [selectedState, setSelectedState] = useState('');
  const [statesList, setStatesList] = useState<Array<{ state_code: string; name_en: string }>>([]);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [myApps, setMyApps] = useState<Application[]>([]);
  const [activeScheme, setActiveScheme] = useState<SchemeCard | null>(null);
  const [assistantAppId, setAssistantAppId] = useState<string | null>(null);

  const loadApplications = useCallback(() => {
    if (user) {
      fetchMyApplications().then(setMyApps).catch(() => setMyApps([]));
    } else {
      setMyApps([]);
    }
  }, [user]);

  useEffect(() => {
    async function load() {
      try {
        const data = await fetchSchemes(selectedCat === 'all' ? undefined : selectedCat, selectedState || undefined);
        if (data && data.schemes) setSchemes(data.schemes);
        setLoadError(null);
      } catch {
        setLoadError(t(lang, 'schemes.loadError'));
      }
      try {
        const n = await getConsentNotice(lang);
        if (n && n.body_text) setNoticeText(n.body_text);
      } catch {
        /* notice is optional here */
      }
    }
    load();
  }, [selectedCat, selectedState, lang]);

  useEffect(() => {
    fetchStates().then(setStatesList).catch(() => setStatesList([]));
  }, []);

  useEffect(() => {
    loadApplications();
  }, [loadApplications]);

  // Returning from the login page with ?apply=CODE: open that scheme's apply modal.
  useEffect(() => {
    if (!user || typeof router.query.apply !== 'string' || schemes.length === 0) return;
    const target = schemes.find((s) => s.scheme_code === router.query.apply);
    if (target) {
      setActiveScheme(target);
      // Clean the query param so refreshes don't reopen the modal.
      router.replace('/schemes', undefined, { shallow: true });
    }
  }, [user, router.query.apply, schemes, router]);

  const filtered = schemes.filter((s) => {
    const q = searchQuery.toLowerCase();
    return (
      s.name_en.toLowerCase().includes(q) ||
      s.scheme_code.toLowerCase().includes(q) ||
      s.benefit_summary.toLowerCase().includes(q)
    );
  });

  const appliedCodes = new Set(myApps.map((a) => a.scheme_code));

  const openScheme = (s: SchemeCard) => {
    if (!user) {
      // Not signed in: straight to the login page, then back here to apply.
      router.push(`/login?apply=${encodeURIComponent(s.scheme_code)}`);
      return;
    }
    setActiveScheme(s);
  };

  return (
    <div className="min-h-screen flex flex-col">
      <Header onOpenPrivacy={() => setIsPrivacyOpen(true)} />

      <main id="main-content" className="grow max-w-6xl mx-auto w-full px-4 sm:px-6 pt-9 sm:pt-12 pb-16">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
          <div className="max-w-2xl">
          <p className="text-xs font-bold uppercase tracking-[0.14em] text-brand-700 mb-2">Official catalogue</p>
          <h1 className="text-3xl sm:text-4xl font-bold tracking-[-0.03em] text-slate-950">
            {t(lang, 'schemes.title')}
          </h1>
          <p className="text-base text-slate-600 mt-2 leading-relaxed">
            {t(lang, 'schemes.sub')}
          </p>
          </div>
          <p className="text-sm font-semibold text-slate-500">{filtered.length} scheme{filtered.length === 1 ? '' : 's'}</p>
        </div>

        {/* Your applications */}
        {user && myApps.length > 0 && (
          <section className="mb-8 bg-brand-50/70 rounded-2xl border border-brand-200 p-4 sm:p-5">
            <h2 className="text-base font-bold text-slate-950 mb-3">{t(lang, 'schemes.yourApps')}</h2>
            <ul className="space-y-2">
              {myApps.map((a) => (
                <li
                  key={a.application_id}
                    className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3.5 rounded-xl bg-white border border-brand-100"
                >
                  <button
                    onClick={() => setAssistantAppId(a.application_id)}
                    className="text-left min-w-0 grow"
                    title="Open the application assistant"
                  >
                    <span className="block text-sm font-medium text-slate-900 truncate hover:text-brand-700">
                      <span className="font-mono text-xs text-slate-500 mr-2">{a.scheme_code}</span>
                      {a.name_en}
                    </span>
                    <span className="block text-xs text-slate-500 mt-0.5">
                      {t(lang, 'schemes.appliedOn', { date: new Date(a.created_at + 'Z').toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) })}
                      {' · '}{t(lang, 'schemes.continueAI')}
                    </span>
                  </button>
                  <span className={`shrink-0 inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${STATUS_BADGE[a.status]}`}>
                    {STATUS_LABELS[a.status]}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        )}

        {/* Search and filters */}
        <div className="space-y-4 mb-8 bg-white rounded-2xl border border-slate-200 p-4 sm:p-5 shadow-card">
          <div className="relative">
            <Search className="w-5 h-5 text-slate-400 absolute left-4 top-3.5" />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={t(lang, 'schemes.search')}
              className="w-full pl-12 pr-4 py-3 rounded-xl bg-[#FBFCFA] border border-slate-300 text-base text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {CATEGORIES.map((cat) => (
              <button
                key={cat.id}
                onClick={() => setSelectedCat(cat.id)}
                aria-pressed={selectedCat === cat.id}
                className={`min-h-10 px-3.5 py-2 rounded-full text-sm transition-colors ${
                  selectedCat === cat.id
                    ? 'bg-brand-600 text-white font-medium'
                    : 'bg-slate-50 text-slate-700 hover:bg-brand-50 border border-slate-200'
                }`}
              >
                {cat.label}
              </button>
            ))}

            <select
              value={selectedState}
              onChange={(e) => setSelectedState(e.target.value)}
              aria-label="Filter by state"
              className="w-full sm:w-auto sm:ml-auto min-h-10 rounded-xl bg-white border border-slate-300 px-3.5 py-2 text-sm font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
            >
              <option value="">{t(lang, 'schemes.allStates')}</option>
              {statesList.map((s) => (
                <option key={s.state_code} value={s.state_code}>{s.name_en}</option>
              ))}
            </select>
          </div>
          {selectedState && (
            <p className="text-xs text-slate-500">
              {t(lang, 'schemes.stateNote', { state: STATE_NAMES[selectedState] || selectedState })}{' '}
              <button onClick={() => setSelectedState('')} className="text-brand-700 hover:underline">
                {t(lang, 'schemes.clear')}
              </button>
            </p>
          )}
        </div>

        {loadError && (
          <p className="mb-6 text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-lg px-3.5 py-2.5">
            {loadError}
          </p>
        )}

        {!loadError && filtered.length === 0 && (
          <p className="text-sm text-slate-500 bg-white border border-slate-200 rounded-lg px-4 py-6 text-center">
            {t(lang, 'schemes.none')}
          </p>
        )}

        {/* Scheme list */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {filtered.map((s) => (
            <article
              key={s.scheme_code}
              className="p-5 sm:p-6 rounded-2xl bg-white border border-slate-200 shadow-card flex flex-col text-left hover:border-brand-300 hover:-translate-y-0.5 hover:shadow-pop transition-all"
            >
              <div className="flex items-center justify-between gap-2 mb-4">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono font-semibold text-slate-600 bg-slate-100 rounded-md px-2 py-1">{s.scheme_code}</span>
                  <span className="text-xs font-medium capitalize text-brand-800 bg-brand-50 rounded-full px-2 py-1">{s.category}</span>
                </div>
                {appliedCodes.has(s.scheme_code) ? (
                  <span className="text-xs font-medium text-emerald-700 bg-emerald-50 border border-emerald-300 rounded-full px-2 py-0.5">
                    {t(lang, 'schemes.applied')}
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-xs text-slate-500">
                    <MapPin className="w-3.5 h-3.5" />
                    {s.jurisdiction ? STATE_NAMES[s.jurisdiction] || s.jurisdiction : 'India'}
                  </span>
                )}
              </div>

              <h3 className="text-lg font-bold text-slate-950 leading-snug">{s.name_en}</h3>
              <p className="text-sm text-slate-500 mt-1">{s.ministry}</p>
              <p className="text-sm text-slate-600 leading-relaxed mt-4 grow">
                {s.benefit_summary}
              </p>

              <div className="pt-4 mt-5 border-t border-slate-100">
                <button
                  onClick={() => openScheme(s)}
                  className="w-full min-h-11 inline-flex items-center justify-center gap-2 rounded-xl bg-brand-50 hover:bg-brand-100 text-sm font-bold text-brand-800 transition-colors"
                >
                  {appliedCodes.has(s.scheme_code) ? t(lang, 'schemes.viewStatus') : t(lang, 'schemes.applyOfficial')}
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            </article>
          ))}
        </div>
      </main>

      {activeScheme && (
        <ApplyModal
          scheme={activeScheme}
          onClose={() => setActiveScheme(null)}
          onApplied={() => loadApplications()}
        />
      )}

      {assistantAppId && (
        <ApplicationAssistant
          applicationId={assistantAppId}
          lang={lang}
          onClose={() => setAssistantAppId(null)}
          onUpdated={loadApplications}
        />
      )}

      <DpdpModal
        isOpen={isPrivacyOpen}
        onClose={() => setIsPrivacyOpen(false)}
        noticeText={noticeText}
      />

      <AssistantChat />

      <Footer />
    </div>
  );
}
