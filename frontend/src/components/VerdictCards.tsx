import React, { useState } from 'react';
import {
  CheckCircle2, AlertCircle, HelpCircle, XCircle,
  ExternalLink, ChevronDown, ChevronUp, Copy, Check, Info,
} from 'lucide-react';
import { DecideResponse, Verdict } from '../types';

interface VerdictCardsProps {
  decision: DecideResponse;
}

// Older stored decisions can contain the same rule repeated (from repeated
// seeding); identical rows would only add noise to the trace.
const dedupeOutcomes = (outcomes: DecideResponse['results'][number]['outcomes']) => {
  const seen = new Set<string>();
  return outcomes.filter((out) => {
    const key = `${out.fact_key}|${out.op_code}|${out.result}|${out.reason || ''}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
};

const VERDICT_STYLE: Record<Verdict, { label: string; badge: string; border: string; icon: React.ReactNode }> = {
  eligible: {
    label: 'Eligible',
    badge: 'bg-emerald-50 text-emerald-800 border-emerald-300',
    border: 'border-l-emerald-500',
    icon: <CheckCircle2 className="w-4 h-4 text-emerald-600" />,
  },
  likely_eligible: {
    label: 'Likely eligible',
    badge: 'bg-brand-50 text-brand-800 border-brand-300',
    border: 'border-l-brand-500',
    icon: <Info className="w-4 h-4 text-brand-600" />,
  },
  need_information: {
    label: 'More information needed',
    badge: 'bg-amber-50 text-amber-800 border-amber-300',
    border: 'border-l-amber-500',
    icon: <HelpCircle className="w-4 h-4 text-amber-600" />,
  },
  not_eligible: {
    label: 'Not eligible',
    badge: 'bg-rose-50 text-rose-800 border-rose-300',
    border: 'border-l-rose-400',
    icon: <XCircle className="w-4 h-4 text-rose-600" />,
  },
};

export const VerdictCards: React.FC<VerdictCardsProps> = ({ decision }) => {
  const [expandedScheme, setExpandedScheme] = useState<string | null>(null);
  const [copiedRef, setCopiedRef] = useState(false);

  const copyReference = async () => {
    try {
      await navigator.clipboard.writeText(decision.reference);
      setCopiedRef(true);
      setTimeout(() => setCopiedRef(false), 2000);
    } catch {
      /* clipboard unavailable — reference is still visible on screen */
    }
  };

  const verdictBadge = (verdict: Verdict) => {
    const s = VERDICT_STYLE[verdict] || VERDICT_STYLE.not_eligible;
    return (
      <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium border ${s.badge}`}>
        {s.icon}
        {s.label}
      </span>
    );
  };

  return (
    <section className="w-full max-w-4xl my-8 rise-in">
      {/* Reference strip */}
      <div className="bg-white border border-slate-200 shadow-card rounded-xl p-4 sm:p-5 mb-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="min-w-0">
            <p className="text-xs text-slate-500 mb-1">
              Reference number — keep this to look up this exact decision later
            </p>
            <div className="flex items-center gap-2">
              <code className="font-mono text-base text-slate-900 bg-slate-100 border border-slate-200 rounded-md px-2 py-0.5">
                {decision.reference}
              </code>
              <button
                onClick={copyReference}
                className="inline-flex items-center gap-1 px-2 py-1 rounded-md border border-slate-200 bg-white hover:bg-slate-50 text-xs text-slate-600 transition-colors"
              >
                {copiedRef ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                {copiedRef ? 'Copied' : 'Copy'}
              </button>
            </div>
          </div>
          <div className="sm:text-right">
            <p className="text-xs text-slate-500 mb-1">Overall result</p>
            {verdictBadge(decision.overall_verdict)}
          </div>
        </div>
      </div>

      {/* Per-scheme results */}
      <div className="space-y-4">
        {decision.results.map((scheme) => {
          const s = VERDICT_STYLE[scheme.verdict] || VERDICT_STYLE.not_eligible;
          const isExpanded = expandedScheme === scheme.scheme_code;

          return (
            <article
              key={scheme.scheme_code}
              className={`bg-white border border-slate-200 border-l-4 ${s.border} shadow-card rounded-xl overflow-hidden`}
            >
              <div className="p-5">
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-2 mb-1.5">
                  <h3 className="text-[15px] font-semibold text-slate-900 leading-snug">
                    <span className="font-mono text-xs text-slate-500 mr-2">{scheme.scheme_code}</span>
                    {scheme.name_en}
                  </h3>
                  {verdictBadge(scheme.verdict)}
                </div>

                <p className="text-sm text-slate-600 leading-relaxed mb-4">{scheme.benefit_summary}</p>

                {scheme.verdict === 'likely_eligible' && (
                  <div className="mb-4 p-3 rounded-lg bg-brand-50 border border-brand-200 text-sm text-brand-900 leading-relaxed">
                    You meet the stated criteria on paper. Final approval depends on department
                    verification (for example Aadhaar eKYC or land records) on the official portal.
                  </div>
                )}

                {scheme.verdict === 'need_information' && scheme.questions.length > 0 && (
                  <div className="mb-4 p-3 rounded-lg bg-amber-50 border border-amber-200 text-sm text-amber-900 leading-relaxed">
                    <p className="font-medium mb-1">To decide this, we would need to know:</p>
                    <ul className="list-disc pl-5 space-y-0.5">
                      {scheme.questions.map((q, idx) => (
                        <li key={idx}>{q}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-3 border-t border-slate-100">
                  <button
                    onClick={() => setExpandedScheme(isExpanded ? null : scheme.scheme_code)}
                    className="inline-flex items-center gap-1 text-sm font-medium text-slate-600 hover:text-slate-900 transition-colors self-start"
                    aria-expanded={isExpanded}
                  >
                    {isExpanded ? 'Hide the rule-by-rule check' : 'How was this decided?'}
                    {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                  </button>

                  <a
                    href={scheme.official_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg bg-brand-600 hover:bg-brand-700 text-white text-sm font-medium transition-colors"
                  >
                    Open official portal
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                </div>
              </div>

              {isExpanded && (
                <div className="px-5 py-4 bg-slate-50 border-t border-slate-200">
                  <p className="text-xs text-slate-500 mb-3">
                    Each rule below was checked mechanically by the rules engine — not by the AI.
                  </p>
                  <ul className="space-y-2">
                    {dedupeOutcomes(scheme.outcomes).map((out, idx) => {
                      // An exclusion rule that "fails" is good news: the
                      // disqualifying condition does not apply to the citizen.
                      const exclusionNotFired = out.group_kind === 'exclusion' && out.result === 'fail';
                      const effective = exclusionNotFired ? 'pass' : out.result;

                      return (
                        <li key={idx} className="bg-white border border-slate-200 rounded-lg p-3 flex items-start gap-2.5">
                          {effective === 'pass' ? (
                            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                          ) : effective === 'fail' ? (
                            <XCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
                          ) : (
                            <AlertCircle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />
                        )}
                          <div className="min-w-0">
                            <p className="text-sm text-slate-800">
                              {out.reason || `Rule for ${out.fact_key}`}
                              {exclusionNotFired && (
                                <span className="text-slate-500"> — this does not apply to you.</span>
                              )}
                            </p>
                            <p className="text-xs text-slate-400 font-mono mt-0.5">
                              {out.fact_key} · {out.op_code} · {out.result.toUpperCase()}
                            </p>
                          </div>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
};
