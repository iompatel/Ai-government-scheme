import React, { useState } from 'react';
import { X, CheckCircle2 } from 'lucide-react';
import { requestErasure } from '../services/api';

interface DpdpModalProps {
  isOpen: boolean;
  onClose: () => void;
  noticeText: string;
}

export const DpdpModal: React.FC<DpdpModalProps> = ({ isOpen, onClose, noticeText }) => {
  const [otp, setOtp] = useState('');
  const [erasureResult, setErasureResult] = useState<string | null>(null);
  const [erasureError, setErasureError] = useState<string | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  if (!isOpen) return null;

  const handleErasure = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsDeleting(true);
    setErasureError(null);
    try {
      const res = await requestErasure(otp);
      setErasureResult(res.message || 'Your data has been erased.');
    } catch (err) {
      setErasureError(err instanceof Error && err.message
        ? err.message
        : 'Erasure failed. Please verify the OTP and try again.');
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="dpdp-title"
        className="w-full max-w-lg bg-white rounded-xl shadow-pop border border-slate-200 relative p-6 rise-in max-h-[90vh] overflow-y-auto"
      >
        <button
          onClick={onClose}
          aria-label="Close"
          className="absolute right-4 top-4 p-1.5 rounded-md hover:bg-slate-100 text-slate-400 hover:text-slate-600 transition-colors"
        >
          <X className="w-5 h-5" />
        </button>

        <h3 id="dpdp-title" className="text-lg font-semibold text-slate-900 pr-8">
          Privacy &amp; your data
        </h3>
        <p className="text-xs text-slate-500 mt-0.5">
          Under the Digital Personal Data Protection Act, 2023
        </p>

        <div className="mt-4 p-3.5 rounded-lg bg-slate-50 border border-slate-200 text-sm text-slate-600 leading-relaxed">
          <p className="font-medium text-slate-800 mb-1">What we do with your details</p>
          {noticeText ||
            'YojanaMitra screens welfare scheme eligibility. Your declared facts are retained for 180 days solely for screening and audit replay under DPDP Act 2023. You may request immediate erasure at any time.'}
        </div>

        <div className="mt-5 pt-4 border-t border-slate-100">
          <h4 className="text-sm font-semibold text-slate-900">Delete my data</h4>
          <p className="text-xs text-slate-500 mt-1 mb-3 leading-relaxed">
            This permanently destroys everything you told us in this session. Only an anonymous
            statistical record of the decision remains, with nothing that links back to you.
          </p>

          {erasureResult ? (
            <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-sm text-emerald-800 flex items-start gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
              <span>{erasureResult}</span>
            </div>
          ) : (
            <form onSubmit={handleErasure} className="flex flex-col sm:flex-row gap-2">
              <input
                type="text"
                inputMode="numeric"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                placeholder="6-digit OTP (demo: 123456)"
                aria-label="OTP"
                className="grow text-sm rounded-lg bg-white border border-slate-300 p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
              />
              <button
                type="submit"
                disabled={isDeleting}
                className="px-4 py-2.5 rounded-lg bg-rose-600 hover:bg-rose-700 disabled:opacity-50 text-white text-sm font-medium transition-colors whitespace-nowrap"
              >
                {isDeleting ? 'Deleting…' : 'Delete my data'}
              </button>
            </form>
          )}
          {erasureError && (
            <p className="mt-2 text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-lg px-3.5 py-2.5">
              {erasureError}
            </p>
          )}
        </div>
      </div>
    </div>
  );
};
