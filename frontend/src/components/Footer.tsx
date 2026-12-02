import React from 'react';

export const Footer: React.FC = () => (
  <footer className="w-full bg-white border-t border-slate-200 mt-16">
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
      <p className="text-xs text-slate-600 leading-relaxed max-w-2xl">
        YojanaMitra is a screening tool. It can tell you which schemes your declared details
        appear to match, but it does not decide your eligibility — final approval always rests
        with the concerned government department.
      </p>
      <p className="text-xs font-medium text-slate-400 whitespace-nowrap">
        Rules engine v3.0.0 · English · हिन्दी · ગુજરાતી
      </p>
    </div>
  </footer>
);
