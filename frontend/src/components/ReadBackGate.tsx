import React, { useState } from 'react';
import { Pencil, Check, Loader2 } from 'lucide-react';
import { ExtractedFacts, ConfirmedFactItem, STATES } from '../types';

interface ReadBackGateProps {
  extracted: ExtractedFacts;
  onConfirm: (confirmed: Record<string, ConfirmedFactItem>) => void;
  isEvaluating: boolean;
}

const STATE_NAMES: Record<string, string> = Object.fromEntries(STATES.map((s) => [s.code, s.name]));

const OCCUPATION_NAMES: Record<string, string> = {
  farmer: 'Farmer / cultivator',
  student: 'Student',
  labourer: 'Labourer / artisan',
};

const CATEGORY_NAMES: Record<string, string> = {
  GEN: 'General',
  OBC: 'OBC',
  SC: 'Scheduled Caste',
  ST: 'Scheduled Tribe',
  EWS: 'EWS',
};

export const ReadBackGate: React.FC<ReadBackGateProps> = ({ extracted, onConfirm, isEvaluating }) => {
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState<ExtractedFacts>({ ...extracted });

  const handleFieldChange = <K extends keyof ExtractedFacts>(key: K, val: ExtractedFacts[K]) => {
    setFormData((prev) => ({ ...prev, [key]: val }));
  };

  const handleConfirm = () => {
    const payload: Record<string, ConfirmedFactItem> = {};

    if (formData.occupation) {
      payload.occupation = { value: formData.occupation, confirmed: true, source: 'extraction' };
    }
    if (formData.state_code) {
      payload.state_code = { value: formData.state_code, confirmed: true, source: 'extraction' };
    }
    if (formData.land_holding !== null && formData.land_holding !== undefined) {
      payload.land_holding = {
        value: Number(formData.land_holding),
        unit_code: formData.land_unit || 'hectare',
        variant: formData.land_variant || 'default',
        confirmed: true,
        source: 'extraction',
      };
    }
    if (formData.annual_income !== null && formData.annual_income !== undefined) {
      payload.annual_income = {
        value: Number(formData.annual_income),
        confirmed: true,
        source: 'extraction',
      };
    }
    if (formData.social_category) {
      payload.social_category = { value: formData.social_category, confirmed: true, source: 'extraction' };
    }
    if (formData.is_income_tax_payer !== null && formData.is_income_tax_payer !== undefined) {
      payload.is_income_tax_payer = {
        value: Boolean(formData.is_income_tax_payer),
        confirmed: true,
        source: 'extraction',
      };
    }

    onConfirm(payload);
  };

  const inputClass =
    'w-full text-sm rounded-lg bg-white border border-slate-300 p-2.5 text-slate-800 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500';

  return (
    <section className="w-full max-w-3xl my-8 bg-white rounded-xl border border-slate-200 shadow-card rise-in">
      <div className="p-5 sm:p-6 pb-4 border-b border-slate-100">
        <p className="text-xs font-medium text-brand-700 mb-1">Step 2 · Confirm your details</p>
        <h2 className="text-lg font-semibold text-slate-900">Is this what you told us?</h2>
        <p className="text-sm text-slate-600 mt-1 leading-relaxed">
          Here is what we understood from your description. Please read each item and correct
          anything that is wrong — the eligibility check runs on exactly what you confirm here.
        </p>
      </div>

      <div className="p-5 sm:p-6">
        {!isEditing ? (
          <dl className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
            {[
              {
                label: 'State',
                value: formData.state_code
                  ? STATE_NAMES[formData.state_code] || formData.state_code
                  : 'Not mentioned',
              },
              {
                label: 'Occupation',
                value: formData.occupation
                  ? OCCUPATION_NAMES[formData.occupation] || formData.occupation
                  : 'Not mentioned',
              },
              {
                label: 'Land holding',
                value:
                  formData.land_holding !== null && formData.land_holding !== undefined
                    ? `${formData.land_holding} ${formData.land_unit || ''}${
                        formData.land_variant && formData.land_variant !== 'default'
                          ? ` (${formData.land_variant})`
                          : ''
                      }`
                    : 'None or not mentioned',
              },
              {
                label: 'Annual family income',
                value:
                  formData.annual_income !== null && formData.annual_income !== undefined
                    ? `₹${Number(formData.annual_income).toLocaleString('en-IN')}`
                    : 'Not mentioned',
              },
              {
                label: 'Social category',
                value: formData.social_category
                  ? CATEGORY_NAMES[formData.social_category] || formData.social_category
                  : 'Not mentioned',
              },
              {
                label: 'Pays income tax?',
                value:
                  formData.is_income_tax_payer === null || formData.is_income_tax_payer === undefined
                    ? 'Not mentioned'
                    : formData.is_income_tax_payer
                    ? 'Yes'
                    : 'No',
              },
            ].map((item) => (
              <div key={item.label} className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                <dt className="text-xs text-slate-500">{item.label}</dt>
                <dd className="text-sm font-medium text-slate-900 mt-0.5 break-words">{item.value}</dd>
              </div>
            ))}
          </dl>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">State</label>
              <select
                value={formData.state_code || ''}
                onChange={(e) => handleFieldChange('state_code', e.target.value)}
                className={inputClass}
              >
                <option value="">Select state</option>
                {STATES.map((s) => (
                  <option key={s.code} value={s.code}>{s.name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Occupation</label>
              <select
                value={formData.occupation || ''}
                onChange={(e) => handleFieldChange('occupation', e.target.value)}
                className={inputClass}
              >
                <option value="">Select occupation</option>
                <option value="farmer">Farmer / cultivator</option>
                <option value="student">Student</option>
                <option value="labourer">Labourer / artisan</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Land holding</label>
              <div className="flex gap-2">
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  value={formData.land_holding ?? ''}
                  onChange={(e) => handleFieldChange('land_holding', e.target.value === '' ? null : Number(e.target.value))}
                  placeholder="Size"
                  aria-label="Land size"
                  className={inputClass}
                />
                <select
                  value={formData.land_unit || 'vigha'}
                  onChange={(e) => handleFieldChange('land_unit', e.target.value)}
                  aria-label="Land unit"
                  className={inputClass}
                >
                  <option value="vigha">Vigha</option>
                  <option value="bigha">Bigha</option>
                  <option value="acre">Acre</option>
                  <option value="hectare">Hectare</option>
                </select>
              </div>
            </div>

            {formData.land_unit === 'bigha' && formData.state_code === 'RJ' && (
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Bigha type (Rajasthan)
                </label>
                <select
                  value={formData.land_variant || 'pucca'}
                  onChange={(e) => handleFieldChange('land_variant', e.target.value)}
                  className={inputClass}
                >
                  <option value="pucca">Pucca bigha — 2,529 sq m</option>
                  <option value="kachcha">Kachcha bigha — 1,619 sq m</option>
                </select>
              </div>
            )}

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Annual family income (₹)
              </label>
              <input
                type="number"
                min="0"
                value={formData.annual_income ?? ''}
                onChange={(e) => handleFieldChange('annual_income', e.target.value === '' ? null : Number(e.target.value))}
                placeholder="e.g. 200000"
                className={inputClass}
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Social category</label>
              <select
                value={formData.social_category || 'GEN'}
                onChange={(e) => handleFieldChange('social_category', e.target.value)}
                className={inputClass}
              >
                <option value="GEN">General</option>
                <option value="OBC">OBC</option>
                <option value="SC">Scheduled Caste</option>
                <option value="ST">Scheduled Tribe</option>
                <option value="EWS">EWS</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Pays income tax?</label>
              <select
                value={formData.is_income_tax_payer ? 'yes' : 'no'}
                onChange={(e) => handleFieldChange('is_income_tax_payer', e.target.value === 'yes')}
                className={inputClass}
              >
                <option value="no">No</option>
                <option value="yes">Yes</option>
              </select>
              <p className="text-xs text-slate-500 mt-1">
                Some farm support schemes exclude income-tax payers.
              </p>
            </div>
          </div>
        )}
      </div>

      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 px-5 sm:px-6 py-4 border-t border-slate-100 bg-slate-50/60 rounded-b-xl">
        <button
          onClick={() => setIsEditing(!isEditing)}
          className="inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-sm transition-colors"
        >
          <Pencil className="w-3.5 h-3.5" />
          {isEditing ? 'Back to summary' : 'Edit details'}
        </button>

        <button
          onClick={handleConfirm}
          disabled={isEvaluating}
          className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-lg bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white text-sm font-medium transition-colors"
        >
          {isEvaluating ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Checking schemes…
            </>
          ) : (
            <>
              <Check className="w-4 h-4" />
              Yes, this is correct — check my eligibility
            </>
          )}
        </button>
      </div>
    </section>
  );
};
