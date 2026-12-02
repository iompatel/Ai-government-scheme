import React, { useState } from 'react';
import { X, ExternalLink, Loader2 } from 'lucide-react';
import { applyToScheme, errorMessage } from '../services/api';

interface SchemeCardData {
  scheme_code: string;
  name_en: string;
  ministry: string;
  jurisdiction: string | null;
  benefit_summary: string;
  official_url: string;
}

interface ApplyModalProps {
  scheme: SchemeCardData;
  onClose: () => void;
  onApplied: () => void;
}

export const ApplyModal: React.FC<ApplyModalProps> = ({ scheme, onClose, onApplied }) => {
  const [phase, setPhase] = useState<'confirm' | 'submitting'>('confirm');
  const [error, setError] = useState<string | null>(null);

  const handleApply = async () => {
    setPhase('submitting');
    setError(null);
    try {
      await applyToScheme(scheme.scheme_code);
    } catch (err: unknown) {
      const message = errorMessage(err, '');
      // Already applied is fine — the citizen still needs the portal.
      if (!message.includes('already applied')) {
        setError(message || 'Could not record the application. Please try again.');
        setPhase('confirm');
        return;
      }
    }
    onApplied();
    // Straight to the department's own portal, as promised.
    window.location.href = scheme.official_url;
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="apply-title"
        className="w-full max-w-lg bg-white rounded-xl shadow-pop border border-slate-200 relative p-6 rise-in max-h-[90vh] overflow-y-auto"
      >
        <button
          onClick={onClose}
          aria-label="Close"
          className="absolute right-4 top-4 p-1.5 rounded-md hover:bg-slate-100 text-slate-400 hover:text-slate-600 transition-colors"
        >
          <X className="w-5 h-5" />
        </button>

        <p className="text-xs font-medium text-brand-700 mb-1">Applying for</p>
        <h3 id="apply-title" className="text-lg font-semibold text-slate-900 pr-8 leading-snug">
          <span className="font-mono text-xs text-slate-500 mr-2">{scheme.scheme_code}</span>
          {scheme.name_en}
        </h3>
        <p className="text-xs text-slate-500 mt-0.5">{scheme.ministry}</p>

        <div className="mt-4 p-3.5 rounded-lg bg-slate-50 border border-slate-200 text-sm text-slate-600 leading-relaxed">
          {scheme.benefit_summary}
        </div>

        {error && (
          <p className="mt-4 text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-lg px-3.5 py-2.5">
            {error}
          </p>
        )}

        <p className="text-xs text-slate-500 mt-4 leading-relaxed">
          Clicking apply records your application in YojanaMitra with the status “Started” and
          takes you straight to the government’s own portal, where the actual form is filled. The
          department confirms the final result — not us.
        </p>

        <button
          onClick={handleApply}
          disabled={phase === 'submitting'}
          className="w-full mt-5 inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-medium transition-colors"
        >
          {phase === 'submitting' ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Opening the official portal…
            </>
          ) : (
            <>
              Apply on the official portal
              <ExternalLink className="w-4 h-4" />
            </>
          )}
        </button>
      </div>
    </div>
  );
};
