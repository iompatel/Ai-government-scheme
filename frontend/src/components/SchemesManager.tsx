import React, { useState, useEffect, useCallback } from 'react';
import { Plus, Loader2, Pencil, Trash2, UploadCloud, Undo2 } from 'lucide-react';
import {
  adminListSchemes, adminGetScheme, adminCreateScheme, adminUpdateScheme,
  adminDeleteScheme, adminPublishScheme, adminUnpublishScheme, errorMessage,
} from '../services/api';
import { AdminSchemeRow, Criterion, STATES } from '../types';

const CATEGORIES = ['agriculture', 'education', 'healthcare', 'housing', 'women', 'finance'];
const JURISDICTIONS = [
  { value: '', label: 'Central government' },
  ...STATES.map((s) => ({ value: s.code, label: s.name })),
];

// The six facts the simple criteria builder understands, with the operator
// each one supports.
const CRITERIA_FACTS = [
  { key: 'state_code', label: 'State', ops: ['text_in_ci'], kind: 'text', placeholder: 'GJ, RJ, MH' },
  { key: 'occupation', label: 'Occupation', ops: ['text_in_ci'], kind: 'text', placeholder: 'farmer, student, labourer' },
  { key: 'social_category', label: 'Social category', ops: ['text_in_ci'], kind: 'text', placeholder: 'GEN, OBC, SC, ST, EWS' },
  { key: 'annual_income', label: 'Annual family income (₹)', ops: ['num_lte', 'num_gte'], kind: 'number', placeholder: '250000' },
  { key: 'land_holding', label: 'Land holding (hectares)', ops: ['num_lte', 'num_gte'], kind: 'number', placeholder: '2' },
  { key: 'is_income_tax_payer', label: 'Pays income tax', ops: ['bool_is'], kind: 'bool', placeholder: 'yes / no' },
];

const OP_LABELS: Record<string, string> = {
  num_lte: 'is at most',
  num_gte: 'is at least',
  text_in_ci: 'is one of',
  bool_is: 'is',
};

const LIFECYCLE_BADGE: Record<string, { label: string; cls: string }> = {
  published: { label: 'Published', cls: 'bg-emerald-50 text-emerald-800 border-emerald-300' },
  draft: { label: 'Draft', cls: 'bg-slate-100 text-slate-700 border-slate-300' },
  in_review: { label: 'In review', cls: 'bg-brand-50 text-brand-800 border-brand-300' },
  superseded: { label: 'Superseded', cls: 'bg-amber-50 text-amber-800 border-amber-300' },
};

interface SchemeForm {
  scheme_code: string;
  name_en: string;
  ministry: string;
  jurisdiction: string;
  category: string;
  benefit_summary: string;
  official_url: string;
  criteria: Criterion[];
}

const emptyForm: SchemeForm = {
  scheme_code: '', name_en: '', ministry: '', jurisdiction: '',
  category: 'agriculture', benefit_summary: '', official_url: 'https://', criteria: [],
};

export const SchemesManager: React.FC<{ isAdmin: boolean }> = ({ isAdmin }) => {
  const [rows, setRows] = useState<AdminSchemeRow[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [formOpen, setFormOpen] = useState(false);
  const [editingCode, setEditingCode] = useState<string | null>(null);
  const [form, setForm] = useState<SchemeForm>(emptyForm);
  const [formError, setFormError] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    adminListSchemes()
      .then(setRows)
      .catch((err: unknown) => setLoadError(errorMessage(err, 'Could not load schemes.')))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const openCreate = () => {
    setEditingCode(null);
    setForm(emptyForm);
    setFormError(null);
    setFormOpen(true);
  };

  const openEdit = async (code: string) => {
    setFormError(null);
    setFormOpen(true);
    try {
      const d = await adminGetScheme(code);
      setEditingCode(code);
      setForm({
        scheme_code: d.scheme_code,
        name_en: d.name_en,
        ministry: d.ministry,
        jurisdiction: d.jurisdiction || '',
        category: d.category,
        benefit_summary: d.benefit_summary,
        official_url: d.official_url,
        criteria: d.criteria.map((c) => ({ ...c })),
      });
    } catch (err: unknown) {
      setFormError(errorMessage(err, 'Could not load the scheme.'));
      setEditingCode(null);
      setForm(emptyForm);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFormError(null);
    const payload = {
      scheme_code: editingCode ? undefined : form.scheme_code.trim().toUpperCase(),
      name_en: form.name_en,
      ministry: form.ministry,
      jurisdiction: form.jurisdiction || null,
      category: form.category,
      benefit_summary: form.benefit_summary,
      official_url: form.official_url,
      criteria: form.criteria,
    };
    try {
      if (editingCode) await adminUpdateScheme(editingCode, payload);
      else await adminCreateScheme(payload);
      setFormOpen(false);
      load();
    } catch (err: unknown) {
      setFormError(errorMessage(err, 'Could not save the scheme.'));
    } finally {
      setSaving(false);
    }
  };

  const act = async (fn: () => Promise<void>) => {
    setLoadError(null);
    try {
      await fn();
      load();
    } catch (err: unknown) {
      setLoadError(errorMessage(err, 'The action failed.'));
    }
  };

  const inputClass =
    'w-full rounded-lg bg-white border border-slate-300 p-2.5 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500';

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-card p-5 sm:p-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">All schemes</h2>
          <p className="text-sm text-slate-600 mt-0.5">
            Add, edit, publish and remove every scheme in the catalogue.
          </p>
        </div>
        {isAdmin && (
          <button
            onClick={openCreate}
            className="self-start inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-brand-600 hover:bg-brand-700 text-white text-sm font-medium transition-colors"
          >
            <Plus className="w-4 h-4" />
            Add scheme
          </button>
        )}
      </div>

      {loadError && (
        <p className="mb-4 text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-lg px-3.5 py-2.5">
          {loadError}
        </p>
      )}

      {loading ? (
        <div className="flex items-center gap-2 text-sm text-slate-500 py-6 justify-center">
          <Loader2 className="w-4 h-4 animate-spin" /> Loading schemes…
        </div>
      ) : (
        <div className="overflow-x-auto -mx-5 sm:-mx-6 px-5 sm:px-6">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500 border-b border-slate-200">
                <th className="py-2.5 pr-4 font-medium">Scheme</th>
                <th className="py-2.5 pr-4 font-medium">Category</th>
                <th className="py-2.5 pr-4 font-medium">Status</th>
                <th className="py-2.5 pr-4 font-medium">Applications</th>
                {isAdmin && <th className="py-2.5 font-medium">Actions</th>}
              </tr>
            </thead>
            <tbody>
              {rows.map((s) => {
                const badge = LIFECYCLE_BADGE[s.lifecycle_state] || LIFECYCLE_BADGE.draft;
                return (
                  <tr key={s.scheme_code} className="border-b border-slate-100 align-top">
                    <td className="py-3 pr-4">
                      <span className="font-medium text-slate-900">
                        <span className="font-mono text-xs text-slate-500 mr-1.5">{s.scheme_code}</span>
                        {s.name_en}
                      </span>
                      <span className="block text-xs text-slate-500 mt-0.5 max-w-[260px]">{s.ministry}</span>
                    </td>
                    <td className="py-3 pr-4 text-slate-600 capitalize">{s.category}</td>
                    <td className="py-3 pr-4">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${badge.cls}`}>
                        {badge.label}
                      </span>
                    </td>
                    <td className="py-3 pr-4 text-slate-600">{s.application_count}</td>
                    {isAdmin && (
                      <td className="py-3">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <button
                            onClick={() => openEdit(s.scheme_code)}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded-md border border-slate-200 text-xs text-slate-600 hover:bg-slate-50"
                            title="Edit scheme"
                          >
                            <Pencil className="w-3.5 h-3.5" /> Edit
                          </button>
                          {s.lifecycle_state === 'published' ? (
                            <button
                              onClick={() => act(() => adminUnpublishScheme(s.scheme_code))}
                              className="inline-flex items-center gap-1 px-2 py-1 rounded-md border border-slate-200 text-xs text-slate-600 hover:bg-slate-50"
                              title="Hide from the public catalogue"
                            >
                              <Undo2 className="w-3.5 h-3.5" /> Unpublish
                            </button>
                          ) : (
                            <button
                              onClick={() => act(() => adminPublishScheme(s.scheme_code))}
                              className="inline-flex items-center gap-1 px-2 py-1 rounded-md border border-emerald-200 text-xs text-emerald-700 hover:bg-emerald-50"
                              title="Show in the public catalogue"
                            >
                              <UploadCloud className="w-3.5 h-3.5" /> Publish
                            </button>
                          )}
                          <button
                            onClick={() => {
                              if (window.confirm(`Delete ${s.scheme_code}? This cannot be undone.`)) {
                                act(() => adminDeleteScheme(s.scheme_code));
                              }
                            }}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded-md border border-rose-200 text-xs text-rose-700 hover:bg-rose-50"
                            title="Delete scheme"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Add / edit modal */}
      {formOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <form
            onSubmit={handleSave}
            className="w-full max-w-2xl bg-white rounded-xl shadow-pop border border-slate-200 relative p-6 max-h-[92vh] overflow-y-auto rise-in"
          >
            <h3 className="text-lg font-semibold text-slate-900">
              {editingCode ? `Edit scheme · ${editingCode}` : 'Add a new scheme'}
            </h3>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-4">
              {!editingCode && (
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Scheme code *</label>
                  <input
                    value={form.scheme_code}
                    onChange={(e) => setForm({ ...form, scheme_code: e.target.value.toUpperCase() })}
                    required
                    placeholder="e.g. RJ-KISAAN"
                    className={inputClass}
                  />
                </div>
              )}
              <div className={editingCode ? 'sm:col-span-2' : ''}>
                <label className="block text-sm font-medium text-slate-700 mb-1">Name *</label>
                <input
                  value={form.name_en}
                  onChange={(e) => setForm({ ...form, name_en: e.target.value })}
                  required
                  className={inputClass}
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-sm font-medium text-slate-700 mb-1">Ministry / department *</label>
                <input
                  value={form.ministry}
                  onChange={(e) => setForm({ ...form, ministry: e.target.value })}
                  required
                  className={inputClass}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Jurisdiction</label>
                <select
                  value={form.jurisdiction}
                  onChange={(e) => setForm({ ...form, jurisdiction: e.target.value })}
                  className={inputClass}
                >
                  {JURISDICTIONS.map((j) => (
                    <option key={j.value} value={j.value}>{j.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Category *</label>
                <select
                  value={form.category}
                  onChange={(e) => setForm({ ...form, category: e.target.value })}
                  className={inputClass}
                >
                  {CATEGORIES.map((c) => (
                    <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1)}</option>
                  ))}
                </select>
              </div>
              <div className="sm:col-span-2">
                <label className="block text-sm font-medium text-slate-700 mb-1">Benefit summary *</label>
                <textarea
                  rows={2}
                  value={form.benefit_summary}
                  onChange={(e) => setForm({ ...form, benefit_summary: e.target.value })}
                  required
                  className={inputClass}
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-sm font-medium text-slate-700 mb-1">Official website (https) *</label>
                <input
                  value={form.official_url}
                  onChange={(e) => setForm({ ...form, official_url: e.target.value })}
                  required
                  placeholder="https://…"
                  className={inputClass}
                />
              </div>
            </div>

            {/* Eligibility criteria */}
            <div className="mt-5 pt-4 border-t border-slate-100">
              <div className="flex items-center justify-between mb-2">
                <div>
                  <p className="text-sm font-medium text-slate-900">Eligibility criteria</p>
                  <p className="text-xs text-slate-500">
                    The citizen must match every line. Publishing needs at least one.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setForm({
                    ...form,
                    criteria: [...form.criteria, { fact_key: 'state_code', op: 'text_in_ci', value: '' }],
                  })}
                  className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md border border-slate-300 text-xs text-slate-600 hover:bg-slate-50"
                >
                  <Plus className="w-3.5 h-3.5" /> Add criterion
                </button>
              </div>

              {form.criteria.length === 0 && (
                <p className="text-xs text-slate-500 bg-slate-50 border border-slate-200 rounded-lg px-3 py-2.5">
                  No criteria yet — the scheme can be saved as a draft, but it needs at least one
                  criterion before it can be published.
                </p>
              )}

              <div className="space-y-2 mt-2">
                {form.criteria.map((c, i) => {
                  const fact = CRITERIA_FACTS.find((f) => f.key === c.fact_key) || CRITERIA_FACTS[0];
                  return (
                    <div key={i} className="flex flex-wrap items-center gap-2">
                      <select
                        value={c.fact_key}
                        onChange={(e) => {
                          const nf = CRITERIA_FACTS.find((f) => f.key === e.target.value)!;
                          const criteria = [...form.criteria];
                          criteria[i] = { fact_key: nf.key, op: nf.ops[0], value: '' };
                          setForm({ ...form, criteria });
                        }}
                        aria-label="Criterion field"
                        className="rounded-lg border border-slate-300 p-2 text-sm"
                      >
                        {CRITERIA_FACTS.map((f) => (
                          <option key={f.key} value={f.key}>{f.label}</option>
                        ))}
                      </select>
                      <select
                        value={c.op}
                        onChange={(e) => {
                          const criteria = [...form.criteria];
                          criteria[i] = { ...c, op: e.target.value };
                          setForm({ ...form, criteria });
                        }}
                        aria-label="Criterion operator"
                        className="rounded-lg border border-slate-300 p-2 text-sm"
                      >
                        {fact.ops.map((o) => (
                          <option key={o} value={o}>{OP_LABELS[o]}</option>
                        ))}
                      </select>
                      {fact.kind === 'bool' ? (
                        <select
                          value={c.value}
                          onChange={(e) => {
                            const criteria = [...form.criteria];
                            criteria[i] = { ...c, value: e.target.value };
                            setForm({ ...form, criteria });
                          }}
                          aria-label="Criterion value"
                          className="rounded-lg border border-slate-300 p-2 text-sm grow min-w-[140px]"
                        >
                          <option value="">Choose…</option>
                          <option value="yes">Yes</option>
                          <option value="no">No</option>
                        </select>
                      ) : (
                        <input
                          value={c.value}
                          onChange={(e) => {
                            const criteria = [...form.criteria];
                            criteria[i] = { ...c, value: e.target.value };
                            setForm({ ...form, criteria });
                          }}
                          placeholder={fact.placeholder}
                          aria-label="Criterion value"
                          className="rounded-lg border border-slate-300 p-2 text-sm grow min-w-[160px]"
                        />
                      )}
                      <button
                        type="button"
                        onClick={() => setForm({ ...form, criteria: form.criteria.filter((_, j) => j !== i) })}
                        aria-label="Remove criterion"
                        className="p-2 rounded-md text-slate-400 hover:text-rose-600 hover:bg-rose-50"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>

            {formError && (
              <p className="mt-4 text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-lg px-3.5 py-2.5">
                {formError}
              </p>
            )}

            <div className="flex flex-col sm:flex-row gap-2 mt-5">
              <button
                type="submit"
                disabled={saving}
                className="grow inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-lg bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white text-sm font-medium transition-colors"
              >
                {saving && <Loader2 className="w-4 h-4 animate-spin" />}
                {editingCode ? 'Save changes' : 'Create scheme (as draft)'}
              </button>
              <button
                type="button"
                onClick={() => setFormOpen(false)}
                className="px-4 py-2.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-sm transition-colors"
              >
                Cancel
              </button>
            </div>
            <p className="text-xs text-slate-400 mt-3">
              New and edited schemes are saved as a draft. Publish moves them into the public
              catalogue — past decisions keep their original rules.
            </p>
          </form>
        </div>
      )}
    </div>
  );
};
