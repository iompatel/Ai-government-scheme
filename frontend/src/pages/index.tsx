import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/router';
import { Header } from '../components/Header';
import { Footer } from '../components/Footer';
import { SiriMic } from '../components/SiriMic';
import { ReadBackGate } from '../components/ReadBackGate';
import { VerdictCards } from '../components/VerdictCards';
import { AmbiguityModal } from '../components/AmbiguityModal';
import { DpdpModal } from '../components/DpdpModal';
import { AssistantChat } from '../components/AssistantChat';
import { useLang, t } from '../i18n';
import { useAuthState } from '../components/useAuth';
import {
  createAnonSession, getConsentNotice, recordConsent,
  extractFacts, submitDecision, fetchSchemes, errorMessage,
} from '../services/api';
import { ExtractedFacts, ConfirmedFactItem, DecideResponse, STATES } from '../types';
import { ShieldCheck, Landmark, BellRing } from 'lucide-react';

const HOW_CARDS = [
  { key: 'how1', icon: BellRing },
  { key: 'how2', icon: ShieldCheck },
  { key: 'how3', icon: Landmark },
];

export default function Home() {
  const router = useRouter();
  const [lang] = useLang();
  const { user, ready } = useAuthState();
  const [anonId, setAnonId] = useState<string>('');
  const [noticeText, setNoticeText] = useState<string>('');
  const [isPrivacyOpen, setIsPrivacyOpen] = useState(false);
  const [schemeCount, setSchemeCount] = useState<number>(0);

  const [isProcessing, setIsProcessing] = useState(false);
  const [extractedFacts, setExtractedFacts] = useState<ExtractedFacts | null>(null);
  const [ambiguityQuestion, setAmbiguityQuestion] = useState<string | null>(null);
  const [errorText, setErrorText] = useState<string | null>(null);

  const [isEvaluating, setIsEvaluating] = useState(false);
  const [decision, setDecision] = useState<DecideResponse | null>(null);

  // Staff never see the citizen assistant — they land in the admin panel directly.
  useEffect(() => {
    if (ready && user && user.role !== 'citizen') {
      router.replace('/admin');
    }
  }, [ready, user, router]);

  useEffect(() => {
    async function init() {
      try {
        const s = await createAnonSession();
        if (s && s.anon_session_id) {
          setAnonId(s.anon_session_id);
        }
      } catch {
        // Backend downtime is recoverable. Show an inline message instead of
        // console.error, which Next.js turns into a development error overlay.
        setErrorText('Could not connect to the API. Start the project with ./start.sh, then refresh this page.');
      }
    }
    init();
  }, []);

  useEffect(() => {
    if (!anonId) return;
    getConsentNotice(lang).then(async (n) => {
      if (n?.body_text) {
        setNoticeText(n.body_text);
        await recordConsent(anonId, lang);
      }
    }).catch(() => {
      setErrorText('Could not connect to the API. Start the project with ./start.sh, then refresh this page.');
    });
  }, [anonId, lang]);

  useEffect(() => {
    fetchSchemes().then((d) => {
      if (d && d.schemes) setSchemeCount(d.schemes.length);
    }).catch(() => {});
  }, []);

  const handleTranscript = async (utterance: string) => {
    setIsProcessing(true);
    setErrorText(null);
    setDecision(null);
    try {
      const res = await extractFacts(utterance, lang, anonId);
      if (res && res.extracted_facts) {
        setExtractedFacts(res.extracted_facts);
        if (res.ambiguity_questions && res.ambiguity_questions.length > 0) {
          setAmbiguityQuestion(res.ambiguity_questions[0]);
        }
        setTimeout(() => {
          document.getElementById('confirm-facts')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 100);
      } else {
        setErrorText('We could not pick out any details from that. Try mentioning your state, occupation, land or income.');
      }
    } catch (err: unknown) {
      setErrorText(errorMessage(err, 'Could not reach the server. Please make sure the backend is running (./start.sh) and try again.'));
    } finally {
      setIsProcessing(false);
    }
  };

  const handleSelectVariant = (variant: string) => {
    if (extractedFacts) {
      setExtractedFacts({ ...extractedFacts, land_variant: variant });
    }
    setAmbiguityQuestion(null);
  };

  const handleConfirmFacts = async (confirmed: Record<string, ConfirmedFactItem>) => {
    setIsEvaluating(true);
    setErrorText(null);
    try {
      const dec = await submitDecision(confirmed, user ? undefined : anonId, user?.user_id);
      setDecision(dec);
      setTimeout(() => {
        document.getElementById('result')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 100);
    } catch (err: unknown) {
      setErrorText(errorMessage(err, 'The eligibility check failed. Please try again in a moment.'));
    } finally {
      setIsEvaluating(false);
    }
  };

  const stats = [
    { value: String(STATES.length), label: t(lang, 'home.stats.states') },
    { value: String(schemeCount || '—'), label: t(lang, 'home.stats.schemes') },
    { value: '3', label: t(lang, 'home.stats.langs') },
    { value: '4', label: t(lang, 'home.stats.verified') },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-[#F7F8F5]">
      <Header onOpenPrivacy={() => setIsPrivacyOpen(true)} />

      <main id="main-content" className="grow">
        {/* ── Hero ── */}
        <section className="relative overflow-hidden border-b border-slate-200/80 bg-gradient-to-br from-[#F7F8F5] via-white to-brand-50/70">
          <div aria-hidden className="absolute -top-40 -right-32 w-[34rem] h-[34rem] rounded-full bg-brand-100/50 blur-3xl" />
          <div className="relative max-w-6xl mx-auto px-4 sm:px-6 py-10 sm:py-14 lg:py-16">
            <div className="grid lg:grid-cols-[0.9fr_1.1fr] items-center gap-8 lg:gap-14">
              <div className="max-w-xl">
                <span className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-white border border-brand-200 text-xs font-semibold text-brand-800 shadow-card">
                  <ShieldCheck className="w-4 h-4 text-brand-600" />
                  {t(lang, 'home.badge')}
                </span>

                <h1 className="mt-5 text-4xl sm:text-5xl font-bold tracking-[-0.035em] text-slate-950 leading-[1.08] text-balance">
                  {t(lang, 'home.title')}
                </h1>
                <p className="mt-5 text-base sm:text-lg text-slate-600 leading-relaxed max-w-lg">
                  {t(lang, 'home.sub')}
                </p>

                <ol className="grid gap-3 mt-7 text-sm text-slate-700">
                  {['home.step1', 'home.step2', 'home.step3'].map((key, i) => (
                    <li key={key} className="flex items-center gap-3">
                      <span className="w-7 h-7 rounded-full bg-slate-900 text-white text-xs font-bold flex items-center justify-center shrink-0">{i + 1}</span>
                      <span className="font-medium">{t(lang, key)}</span>
                    </li>
                  ))}
                </ol>
              </div>

              <div className="bg-white rounded-3xl border border-slate-200 shadow-pop p-5 sm:p-7 lg:p-8">
                <SiriMic lang={lang} onTranscript={handleTranscript} isProcessing={isProcessing} />
              </div>
            </div>

            {errorText && (
              <p role="alert" className="max-w-2xl ml-auto mt-4 text-sm text-rose-900 bg-rose-50 border border-rose-200 rounded-xl px-4 py-3">
                {errorText}
              </p>
            )}

            <dl className="grid grid-cols-2 sm:grid-cols-4 mt-10 rounded-2xl border border-slate-200 bg-white/80 backdrop-blur-sm overflow-hidden shadow-card">
              {stats.map((s) => (
                <div key={s.label} className="p-4 sm:p-5 text-center border-b border-r border-slate-100 last:border-r-0 sm:border-b-0">
                  <dt className="text-2xl font-bold text-slate-950">{s.value}</dt>
                  <dd className="text-xs font-medium text-slate-500 mt-1">{s.label}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        {/* ── Results / confirmation (flow continues here) ── */}
        <div id="confirm-facts" className="w-full flex justify-center">
          {extractedFacts && (
            <ReadBackGate
              extracted={extractedFacts}
              onConfirm={handleConfirmFacts}
              isEvaluating={isEvaluating}
            />
          )}
        </div>
        <div id="result" className="w-full flex justify-center">
          {decision && <VerdictCards decision={decision} />}
        </div>

        {/* ── How it works ── */}
        <section className="max-w-6xl mx-auto px-4 sm:px-6 mt-16 sm:mt-20">
          <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-950">
            {t(lang, 'home.how.title')}
          </h2>
          <p className="mt-2 text-slate-600 max-w-2xl">A simple, transparent path from your words to a rules-based result.</p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-7">
            {HOW_CARDS.map(({ key, icon: Icon }, index) => (
              <div key={key} className="bg-white rounded-2xl border border-slate-200 shadow-card p-6">
                <div className="flex items-center justify-between">
                  <span className="w-11 h-11 rounded-xl bg-brand-50 text-brand-700 flex items-center justify-center">
                  <Icon className="w-5 h-5" />
                  </span>
                  <span className="text-3xl font-bold text-slate-100">0{index + 1}</span>
                </div>
                <h3 className="text-base font-bold text-slate-950 mt-5">{t(lang, `home.${key}.title`)}</h3>
                <p className="text-sm text-slate-600 mt-2 leading-relaxed">{t(lang, `home.${key}.body`)}</p>
              </div>
            ))}
          </div>

          {/* Privacy card */}
          <div className="mt-5 bg-slate-900 rounded-2xl p-6 sm:p-8 flex flex-col sm:flex-row sm:items-center gap-5">
            <span className="w-12 h-12 rounded-xl bg-white/10 text-brand-200 flex items-center justify-center shrink-0">
              <ShieldCheck className="w-6 h-6" />
            </span>
            <div>
              <h3 className="text-lg font-bold text-white">{t(lang, 'home.privacy.title')}</h3>
              <p className="text-sm text-slate-300 mt-1 leading-relaxed max-w-2xl">{t(lang, 'home.privacy.body')}</p>
            </div>
          </div>
        </section>
      </main>

      {ambiguityQuestion && (
        <AmbiguityModal question={ambiguityQuestion} onSelectVariant={handleSelectVariant} />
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
