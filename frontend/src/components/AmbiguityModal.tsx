import React from 'react';

interface AmbiguityModalProps {
  question: string;
  onSelectVariant: (variant: string) => void;
}

const OPTIONS = [
  {
    value: 'pucca',
    title: 'Pucca bigha',
    titleLocal: 'પક્કા બીઘા',
    size: '2,529 sq m per bigha (about 0.25 hectare)',
  },
  {
    value: 'kachcha',
    title: 'Kachcha bigha',
    titleLocal: 'કાચ્ચા બીઘા',
    size: '1,619 sq m per bigha (about 0.16 hectare)',
  },
];

export const AmbiguityModal: React.FC<AmbiguityModalProps> = ({ question, onSelectVariant }) => {
  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="ambiguity-title"
        className="w-full max-w-md bg-white rounded-xl shadow-pop border border-slate-200 p-6 rise-in"
      >
        <h3 id="ambiguity-title" className="text-lg font-semibold text-slate-900">
          Which bigha is your land measured in?
        </h3>
        <p className="text-sm text-slate-600 mt-1.5 leading-relaxed">{question}</p>

        <div className="space-y-2.5 mt-5">
          {OPTIONS.map((opt) => (
            <button
              key={opt.value}
              onClick={() => onSelectVariant(opt.value)}
              className="w-full text-left p-3.5 rounded-lg border border-slate-300 hover:border-brand-500 hover:bg-brand-50 transition-colors flex items-center gap-3"
            >
              <span
                aria-hidden
                className="w-4 h-4 rounded-full border-2 border-slate-300 group-hover:border-brand-500 shrink-0"
              />
              <span>
                <span className="block text-sm font-medium text-slate-900">
                  {opt.title} <span className="text-slate-500 font-normal">({opt.titleLocal})</span>
                </span>
                <span className="block text-xs text-slate-500 mt-0.5">{opt.size}</span>
              </span>
            </button>
          ))}
        </div>

        <p className="text-xs text-slate-500 mt-5 leading-relaxed">
          We ask because the two measurements give different answers — and we would rather ask
          than guess wrong about your land.
        </p>
      </div>
    </div>
  );
};
