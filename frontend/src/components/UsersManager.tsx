import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Activity, Clock3, Download, Eye, FileText, Loader2, LogIn, LogOut,
  Pencil, RefreshCw, Search, ShieldCheck, Trash2, UserCheck, UserPlus,
  Users, X,
} from 'lucide-react';
import {
  adminCreateUser, adminDeleteUser, adminGetUser, adminListUsers, adminUpdateUser,
  downloadAdminReport, downloadAdminUserReport, errorMessage, updateApplicationStatus,
} from '../services/api';
import {
  AdminUserCreatePayload, AdminUserDetail, AdminUserSummary, AdminUsersResponse,
  ApplicationStatus, ROLE_LABELS, Role, STATES, STATE_NAMES, STATUS_LABELS,
} from '../types';
import { useAuth } from './useAuth';

const STATUS_BADGE: Record<ApplicationStatus, string> = {
  started: 'bg-slate-100 text-slate-700 border-slate-300',
  documents_ready: 'bg-brand-50 text-brand-800 border-brand-300',
  submitted: 'bg-amber-50 text-amber-800 border-amber-300',
  approved: 'bg-emerald-50 text-emerald-800 border-emerald-300',
  rejected: 'bg-rose-50 text-rose-800 border-rose-300',
  closed: 'bg-slate-100 text-slate-700 border-slate-300',
};

const formatDateTime = (value?: string | null) => {
  if (!value) return 'Never';
  return new Date(value.replace(' ', 'T') + 'Z').toLocaleString('en-IN', {
    day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
  });
};

const initials = (name: string) => name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase();

const emptyCreate: AdminUserCreatePayload = {
  name: '', email: '', password: '', role: 'citizen', preferred_lang: 'en-IN',
};

export const UsersManager: React.FC = () => {
  const currentUser = useAuth();
  const [data, setData] = useState<AdminUsersResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'deactivated'>('all');
  const [selected, setSelected] = useState<AdminUserDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [createForm, setCreateForm] = useState<AdminUserCreatePayload>(emptyCreate);
  const [saving, setSaving] = useState(false);
  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState({
    name: '', email: '', mobile: '', gender: '', state_code: '', preferred_lang: 'en-IN',
    role: 'citizen' as Role, password: '',
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await adminListUsers());
    } catch (err: unknown) {
      setError(errorMessage(err, 'Could not load users.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const filtered = useMemo(() => {
    const text = query.trim().toLowerCase();
    return (data?.users || []).filter((user) => {
      if (statusFilter === 'active' && !user.active) return false;
      if (statusFilter === 'deactivated' && user.active) return false;
      return !text || `${user.name} ${user.email} ${user.mobile || ''}`.toLowerCase().includes(text);
    });
  }, [data, query, statusFilter]);

  const openUser = async (user: AdminUserSummary) => {
    setDetailLoading(true);
    setError(null);
    try {
      const detail = await adminGetUser(user.user_id);
      setSelected(detail);
      setEditForm({
        name: detail.name, email: detail.email, mobile: detail.mobile || '',
        gender: detail.gender || '', state_code: detail.state_code || '',
        preferred_lang: detail.preferred_lang || 'en-IN', role: detail.role, password: '',
      });
      setEditing(false);
    } catch (err: unknown) {
      setError(errorMessage(err, 'Could not load the user.'));
    } finally {
      setDetailLoading(false);
    }
  };

  const refreshSelected = async () => {
    if (!selected) return;
    const detail = await adminGetUser(selected.user_id);
    setSelected(detail);
    await load();
  };

  const submitCreate = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const created = await adminCreateUser({
        ...createForm,
        name: createForm.name.trim(), email: createForm.email.trim(),
        mobile: createForm.mobile?.trim() || undefined,
        state_code: createForm.state_code || undefined,
        gender: createForm.gender || undefined,
      });
      setCreateOpen(false);
      setCreateForm(emptyCreate);
      setSelected(created);
      setEditForm({
        name: created.name, email: created.email, mobile: created.mobile || '',
        gender: created.gender || '', state_code: created.state_code || '',
        preferred_lang: created.preferred_lang, role: created.role, password: '',
      });
      await load();
    } catch (err: unknown) {
      setError(errorMessage(err, 'Could not create the user.'));
    } finally {
      setSaving(false);
    }
  };

  const saveEdit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!selected) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await adminUpdateUser(selected.user_id, {
        name: editForm.name.trim(), email: editForm.email.trim(),
        mobile: editForm.mobile.trim() || null,
        gender: (editForm.gender || null) as 'male' | 'female' | 'other' | null,
        state_code: editForm.state_code || null,
        preferred_lang: editForm.preferred_lang as 'en-IN' | 'hi-IN' | 'gu-IN',
        role: editForm.role,
        password: editForm.password || undefined,
      });
      setSelected(updated);
      setEditing(false);
      setEditForm((form) => ({ ...form, password: '' }));
      await load();
    } catch (err: unknown) {
      setError(errorMessage(err, 'Could not save the user.'));
    } finally {
      setSaving(false);
    }
  };

  const toggleAccount = async () => {
    if (!selected) return;
    const action = selected.active ? 'deactivate' : 'reactivate';
    if (!window.confirm(`Are you sure you want to ${action} ${selected.name}?`)) return;
    setSaving(true);
    setError(null);
    try {
      if (selected.active) await adminDeleteUser(selected.user_id);
      else await adminUpdateUser(selected.user_id, { active: true });
      await refreshSelected();
    } catch (err: unknown) {
      setError(errorMessage(err, `Could not ${action} the user.`));
    } finally {
      setSaving(false);
    }
  };

  const summaryCards = [
    { label: 'Total accounts', value: data?.summary.total ?? '—', icon: Users, tone: 'bg-slate-100 text-slate-700' },
    { label: 'Active users', value: data?.summary.active ?? '—', icon: UserCheck, tone: 'bg-emerald-50 text-emerald-700' },
    { label: 'Active sessions', value: data?.summary.online ?? '—', icon: Activity, tone: 'bg-brand-50 text-brand-700' },
    { label: 'Administrators', value: data?.summary.admins ?? '—', icon: ShieldCheck, tone: 'bg-amber-50 text-amber-700' },
  ];

  const inputClass = 'w-full min-h-11 rounded-xl bg-[#FBFCFA] border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500';

  return (
    <div className="space-y-6">
      <section className="rounded-2xl bg-slate-900 text-white p-6 sm:p-8 overflow-hidden relative">
        <div className="absolute -right-16 -top-20 w-64 h-64 rounded-full bg-brand-500/20 blur-3xl" aria-hidden />
        <div className="relative flex flex-col lg:flex-row lg:items-end justify-between gap-5">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-brand-200">Account administration</p>
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight mt-2">Users and activity</h1>
            <p className="text-sm text-slate-300 mt-2 max-w-2xl leading-relaxed">
              Create and manage accounts, review application progress, and audit login and logout sessions.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button onClick={() => downloadAdminReport('users')} className="min-h-11 inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-600 hover:bg-white/10 text-sm font-semibold transition-colors">
              <Download className="w-4 h-4" /> Download all users
            </button>
            <button onClick={() => setCreateOpen(true)} className="min-h-11 inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white text-slate-900 hover:bg-brand-50 text-sm font-bold transition-colors">
              <UserPlus className="w-4 h-4" /> Create user
            </button>
          </div>
        </div>
      </section>

      <dl className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {summaryCards.map(({ label, value, icon: Icon, tone }) => (
          <div key={label} className="rounded-2xl bg-white border border-slate-200 p-4 sm:p-5 shadow-card">
            <span className={`w-10 h-10 rounded-xl flex items-center justify-center ${tone}`}><Icon className="w-5 h-5" /></span>
            <dd className="text-2xl font-bold text-slate-950 mt-4">{value}</dd>
            <dt className="text-xs font-semibold text-slate-500 mt-1">{label}</dt>
          </div>
        ))}
      </dl>

      <section className="rounded-2xl bg-white border border-slate-200 shadow-card overflow-hidden">
        <div className="p-4 sm:p-5 border-b border-slate-100 flex flex-col md:flex-row gap-3 md:items-center">
          <div className="relative grow">
            <Search className="absolute left-3.5 top-3.5 w-4 h-4 text-slate-400" />
            <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search by name, email or mobile…" className={`${inputClass} pl-10`} />
          </div>
          <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value as typeof statusFilter)} className={`${inputClass} md:w-44`} aria-label="Filter account status">
            <option value="all">All accounts</option>
            <option value="active">Active</option>
            <option value="deactivated">Deactivated</option>
          </select>
          <button onClick={load} aria-label="Refresh users" className="min-w-11 min-h-11 rounded-xl border border-slate-300 flex items-center justify-center hover:bg-slate-50 text-slate-600">
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>

        {error && <p role="alert" className="m-4 text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-xl px-4 py-3">{error}</p>}

        {loading && !data ? (
          <div className="p-12 flex items-center justify-center gap-2 text-sm text-slate-500"><Loader2 className="w-4 h-4 animate-spin" /> Loading users…</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[850px] text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr><th className="px-5 py-3 text-left font-semibold">User</th><th className="px-4 py-3 text-left font-semibold">Role</th><th className="px-4 py-3 text-left font-semibold">Status</th><th className="px-4 py-3 text-left font-semibold">Activity</th><th className="px-4 py-3 text-center font-semibold">Applications</th><th className="px-5 py-3 text-right font-semibold">Action</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((user) => (
                  <tr key={user.user_id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="px-5 py-4"><div className="flex items-center gap-3"><span className="w-10 h-10 rounded-xl bg-slate-900 text-white text-xs font-bold flex items-center justify-center shrink-0">{initials(user.name)}</span><div><p className="font-bold text-slate-900">{user.name}</p><p className="text-xs text-slate-500 mt-0.5">{user.email}</p></div></div></td>
                    <td className="px-4 py-4"><span className="text-xs font-semibold rounded-full bg-slate-100 text-slate-700 px-2.5 py-1">{ROLE_LABELS[user.role]}</span></td>
                    <td className="px-4 py-4"><span className={`inline-flex items-center gap-1.5 text-xs font-semibold rounded-full px-2.5 py-1 ${user.active ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}><span className={`w-1.5 h-1.5 rounded-full ${user.active ? 'bg-emerald-500' : 'bg-rose-500'}`} />{user.active ? 'Active' : 'Deactivated'}</span>{user.active_session_count > 0 && <span className="block text-[11px] text-brand-700 font-semibold mt-1">{user.active_session_count} active session</span>}</td>
                    <td className="px-4 py-4 text-xs text-slate-600"><span className="block">Last login</span><span className="font-medium text-slate-800">{formatDateTime(user.last_login_at)}</span></td>
                    <td className="px-4 py-4 text-center font-bold text-slate-900">{user.application_count}</td>
                    <td className="px-5 py-4 text-right"><button onClick={() => openUser(user)} className="min-h-10 inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-300 hover:border-brand-400 hover:bg-brand-50 text-sm font-semibold text-slate-700"><Eye className="w-4 h-4" /> View</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
            {filtered.length === 0 && <p className="p-10 text-center text-sm text-slate-500">No users match these filters.</p>}
          </div>
        )}
      </section>

      {detailLoading && <div className="fixed inset-0 z-50 bg-slate-950/45 backdrop-blur-sm flex items-center justify-center"><Loader2 className="w-7 h-7 animate-spin text-white" /></div>}

      {createOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div role="dialog" aria-modal="true" aria-labelledby="create-user-title" className="w-full max-w-2xl max-h-[92vh] overflow-y-auto rounded-2xl bg-white shadow-pop">
            <div className="p-5 sm:p-6 border-b border-slate-100 flex items-start justify-between"><div><p className="text-xs font-bold uppercase tracking-wider text-brand-700">New account</p><h2 id="create-user-title" className="text-xl font-bold text-slate-950 mt-1">Create a user</h2><p className="text-sm text-slate-500 mt-1">Create a citizen or provision another administrator.</p></div><button onClick={() => setCreateOpen(false)} aria-label="Close create user" className="w-10 h-10 rounded-xl hover:bg-slate-100 flex items-center justify-center"><X className="w-5 h-5" /></button></div>
            <form onSubmit={submitCreate} className="p-5 sm:p-6 grid sm:grid-cols-2 gap-4">
              <label className="text-sm font-semibold text-slate-700">Full name<input required value={createForm.name} onChange={(e) => setCreateForm({ ...createForm, name: e.target.value })} className={`${inputClass} mt-1.5`} /></label>
              <label className="text-sm font-semibold text-slate-700">Email<input required type="email" value={createForm.email} onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })} className={`${inputClass} mt-1.5`} /></label>
              <label className="text-sm font-semibold text-slate-700">Temporary password<input required minLength={8} type="password" value={createForm.password} onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })} className={`${inputClass} mt-1.5`} /></label>
              <label className="text-sm font-semibold text-slate-700">Role<select value={createForm.role} onChange={(e) => setCreateForm({ ...createForm, role: e.target.value as Role })} className={`${inputClass} mt-1.5`}><option value="citizen">Citizen</option><option value="admin">Administrator</option></select></label>
              <label className="text-sm font-semibold text-slate-700">Mobile<input value={createForm.mobile || ''} onChange={(e) => setCreateForm({ ...createForm, mobile: e.target.value })} className={`${inputClass} mt-1.5`} placeholder="+91 98765 43210" /></label>
              <label className="text-sm font-semibold text-slate-700">State<select value={createForm.state_code || ''} onChange={(e) => setCreateForm({ ...createForm, state_code: e.target.value })} className={`${inputClass} mt-1.5`}><option value="">Not selected</option>{STATES.map((state) => <option key={state.code} value={state.code}>{state.name}</option>)}</select></label>
              {error && <p className="sm:col-span-2 text-sm text-rose-800 bg-rose-50 rounded-xl px-4 py-3">{error}</p>}
              <div className="sm:col-span-2 flex justify-end gap-2 pt-2"><button type="button" onClick={() => setCreateOpen(false)} className="min-h-11 px-4 rounded-xl border border-slate-300 font-semibold text-sm">Cancel</button><button disabled={saving} className="min-h-11 px-5 rounded-xl bg-slate-900 text-white font-bold text-sm disabled:opacity-50">{saving ? 'Creating…' : 'Create account'}</button></div>
            </form>
          </div>
        </div>
      )}

      {selected && (
        <div className="fixed inset-0 z-50 bg-slate-950/50 backdrop-blur-sm flex items-center justify-center p-3 sm:p-5">
          <div role="dialog" aria-modal="true" aria-labelledby="user-detail-title" className="w-full max-w-5xl max-h-[94vh] overflow-y-auto rounded-2xl bg-[#F7F8F5] shadow-pop">
            <header className="sticky top-0 z-10 p-5 sm:p-6 bg-white border-b border-slate-200 flex items-start justify-between gap-4 rounded-t-2xl"><div className="flex items-center gap-3"><span className="w-12 h-12 rounded-2xl bg-slate-900 text-white font-bold flex items-center justify-center">{initials(selected.name)}</span><div><div className="flex flex-wrap items-center gap-2"><h2 id="user-detail-title" className="text-xl font-bold text-slate-950">{selected.name}</h2><span className={`text-xs font-semibold rounded-full px-2.5 py-1 ${selected.active ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>{selected.active ? 'Active' : 'Deactivated'}</span></div><p className="text-sm text-slate-500 mt-0.5">{selected.email} · {ROLE_LABELS[selected.role]}</p></div></div><button onClick={() => setSelected(null)} aria-label="Close user details" className="w-10 h-10 rounded-xl hover:bg-slate-100 flex items-center justify-center shrink-0"><X className="w-5 h-5" /></button></header>

            <div className="p-4 sm:p-6 space-y-5">
              <div className="flex flex-wrap gap-2">
                <button onClick={() => downloadAdminUserReport(selected.user_id, selected.name)} className="min-h-10 inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-slate-300 text-sm font-semibold"><Download className="w-4 h-4" /> Download user PDF</button>
                <button onClick={() => setEditing((value) => !value)} className="min-h-10 inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-slate-300 text-sm font-semibold"><Pencil className="w-4 h-4" /> {editing ? 'Close editor' : 'Edit account'}</button>
                {selected.user_id !== currentUser?.user_id && <button disabled={saving} onClick={toggleAccount} className={`min-h-10 inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-sm font-semibold ${selected.active ? 'bg-rose-50 text-rose-700 border border-rose-200' : 'bg-emerald-50 text-emerald-700 border border-emerald-200'}`}>{selected.active ? <Trash2 className="w-4 h-4" /> : <RefreshCw className="w-4 h-4" />}{selected.active ? 'Deactivate user' : 'Reactivate user'}</button>}
              </div>

              {error && <p role="alert" className="text-sm text-rose-800 bg-rose-50 border border-rose-200 rounded-xl px-4 py-3">{error}</p>}

              {editing && (
                <form onSubmit={saveEdit} className="rounded-2xl bg-white border border-slate-200 p-5 grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
                  <label className="text-sm font-semibold text-slate-700">Name<input value={editForm.name} onChange={(e) => setEditForm({ ...editForm, name: e.target.value })} className={`${inputClass} mt-1.5`} /></label>
                  <label className="text-sm font-semibold text-slate-700">Email<input type="email" value={editForm.email} onChange={(e) => setEditForm({ ...editForm, email: e.target.value })} className={`${inputClass} mt-1.5`} /></label>
                  <label className="text-sm font-semibold text-slate-700">Mobile<input value={editForm.mobile} onChange={(e) => setEditForm({ ...editForm, mobile: e.target.value })} className={`${inputClass} mt-1.5`} /></label>
                  <label className="text-sm font-semibold text-slate-700">Role<select disabled={selected.user_id === currentUser?.user_id} value={editForm.role} onChange={(e) => setEditForm({ ...editForm, role: e.target.value as Role })} className={`${inputClass} mt-1.5`}><option value="citizen">Citizen</option><option value="admin">Administrator</option></select></label>
                  <label className="text-sm font-semibold text-slate-700">State<select value={editForm.state_code} onChange={(e) => setEditForm({ ...editForm, state_code: e.target.value })} className={`${inputClass} mt-1.5`}><option value="">Not selected</option>{STATES.map((state) => <option key={state.code} value={state.code}>{state.name}</option>)}</select></label>
                  <label className="text-sm font-semibold text-slate-700">New password<input type="password" minLength={8} value={editForm.password} onChange={(e) => setEditForm({ ...editForm, password: e.target.value })} className={`${inputClass} mt-1.5`} placeholder="Leave blank to keep" /></label>
                  <div className="sm:col-span-2 lg:col-span-3 flex justify-end"><button disabled={saving} className="min-h-11 px-5 rounded-xl bg-slate-900 text-white text-sm font-bold">{saving ? 'Saving…' : 'Save changes'}</button></div>
                </form>
              )}

              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {[['Applications', selected.application_count, FileText], ['Sessions', selected.session_count, LogIn], ['Active now', selected.active_session_count, Activity], ['Decisions', selected.decision_count, ShieldCheck]].map(([label, value, Icon]) => {
                  const IconComponent = Icon as typeof FileText;
                  return <div key={String(label)} className="rounded-2xl bg-white border border-slate-200 p-4"><IconComponent className="w-5 h-5 text-brand-700" /><p className="text-2xl font-bold text-slate-950 mt-3">{String(value)}</p><p className="text-xs font-semibold text-slate-500 mt-1">{String(label)}</p></div>;
                })}
              </div>

              <section className="rounded-2xl bg-white border border-slate-200 overflow-hidden"><div className="p-5 border-b border-slate-100"><h3 className="font-bold text-slate-950">Scheme applications</h3><p className="text-sm text-slate-500 mt-1">Schemes this user applied for. Administrators can update status here.</p></div><div className="overflow-x-auto"><table className="w-full min-w-[650px] text-sm"><thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500"><tr><th className="px-5 py-3 text-left">Scheme</th><th className="px-4 py-3 text-left">Applied</th><th className="px-4 py-3 text-left">Updated</th><th className="px-5 py-3 text-right">Status</th></tr></thead><tbody className="divide-y divide-slate-100">{selected.applications.map((app) => <tr key={app.application_id}><td className="px-5 py-4"><p className="font-bold text-slate-900">{app.name_en}</p><p className="text-xs font-mono text-slate-500 mt-0.5">{app.scheme_code}</p></td><td className="px-4 py-4 text-slate-600">{formatDateTime(app.created_at)}</td><td className="px-4 py-4 text-slate-600">{formatDateTime(app.updated_at)}</td><td className="px-5 py-4 text-right"><select value={app.status} disabled={saving} onChange={async (event) => { setSaving(true); setError(null); try { await updateApplicationStatus(app.application_id, event.target.value as ApplicationStatus); await refreshSelected(); } catch (err: unknown) { setError(errorMessage(err, 'Could not update application status.')); } finally { setSaving(false); } }} className={`rounded-lg border px-2.5 py-1.5 text-xs font-semibold ${STATUS_BADGE[app.status]}`}>{(Object.keys(STATUS_LABELS) as ApplicationStatus[]).map((status) => <option key={status} value={status}>{STATUS_LABELS[status]}</option>)}</select></td></tr>)}</tbody></table>{selected.applications.length === 0 && <p className="p-8 text-center text-sm text-slate-500">No applications yet.</p>}</div></section>

              <section className="rounded-2xl bg-white border border-slate-200 overflow-hidden"><div className="p-5 border-b border-slate-100"><h3 className="font-bold text-slate-950">Login and logout sessions</h3><p className="text-sm text-slate-500 mt-1">Persistent session history; bearer tokens are never displayed.</p></div><div className="divide-y divide-slate-100">{selected.sessions.map((session) => <div key={session.session_id} className="p-4 sm:p-5 grid sm:grid-cols-[auto_1fr_auto] gap-3 items-start"><span className={`w-10 h-10 rounded-xl flex items-center justify-center ${session.status === 'active' ? 'bg-emerald-50 text-emerald-700' : session.status === 'signed_out' ? 'bg-slate-100 text-slate-600' : 'bg-amber-50 text-amber-700'}`}>{session.status === 'signed_out' ? <LogOut className="w-5 h-5" /> : session.status === 'active' ? <Activity className="w-5 h-5" /> : <Clock3 className="w-5 h-5" />}</span><div><div className="flex flex-wrap items-center gap-2"><p className="font-mono text-xs font-bold text-slate-700">{session.session_id}</p><span className="text-xs font-semibold capitalize text-slate-500">{session.status.replace('_', ' ')}</span></div><p className="text-xs text-slate-500 mt-1">Login: {formatDateTime(session.login_at)} · Last seen: {formatDateTime(session.last_seen_at)}</p>{session.logout_at && <p className="text-xs text-slate-500 mt-1">Logout: {formatDateTime(session.logout_at)}{session.logout_reason ? ` · ${session.logout_reason.replaceAll('_', ' ')}` : ''}</p>}</div></div>)}{selected.sessions.length === 0 && <p className="p-8 text-center text-sm text-slate-500">No login sessions recorded.</p>}</div></section>

              <p className="text-xs text-slate-500">Member since {formatDateTime(selected.created_at)}{selected.state_code ? ` · ${STATE_NAMES[selected.state_code] || selected.state_code}` : ''}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
