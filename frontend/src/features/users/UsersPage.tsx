import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Eye, KeyRound, Pencil, Plus, Search, UserRound, Users } from 'lucide-react';
import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { useAuth } from '../auth/AuthProvider';
import { api, formatApiError } from '../../lib/api';
import type { Hospital, ManagedUser, RoleList, UserSummary } from '../../types/api';
import { Alert, ConfirmDialog, EmptyState, ErrorState, FormDialog, PageHeader, Panel, StatusBadge, TableState } from '../../components/Ui';

const createSchema = z.object({ name: z.string().trim().min(2).max(150), email: z.string().email(), password: z.string().min(12, 'Use at least 12 characters.'), role_name: z.string().min(2) });
const editSchema = z.object({ name: z.string().trim().min(2).max(150), email: z.string().email() });
type CreateValues = z.infer<typeof createSchema>;
type EditValues = z.infer<typeof editSchema>;
const PAGE_SIZE = 10;

function UserCreateForm({ roles, platform, hospitals, initialHospital, busy, onClose, onSave, error }: { roles: RoleList; platform: boolean; hospitals: Hospital[]; initialHospital: string; busy: boolean; onClose: () => void; onSave: (body: CreateValues & { hospital_id?: string }) => void; error?: string }) {
  const [hospitalId, setHospitalId] = useState(initialHospital);
  const availableRoles = roles.items.filter((role) => role.scope === 'hospital' && (platform || role.name !== 'HOSPITAL_ADMIN'));
  const { register, handleSubmit, formState: { errors } } = useForm<CreateValues>({ resolver: zodResolver(createSchema), defaultValues: { role_name: availableRoles[0]?.name } });
  return <form className="form-stack" onSubmit={handleSubmit((values) => onSave({ ...values, hospital_id: platform ? hospitalId : undefined }))}>
    <label>Full name<input {...register('name')} aria-invalid={Boolean(errors.name)} />{errors.name && <span className="field-error">{errors.name.message}</span>}</label>
    <label>Email address<input type="email" autoComplete="off" {...register('email')} aria-invalid={Boolean(errors.email)} />{errors.email && <span className="field-error">{errors.email.message}</span>}</label>
    <label>Temporary password<input type="password" autoComplete="new-password" {...register('password')} aria-invalid={Boolean(errors.password)} /><span className="muted tiny">At least 12 characters. It is sent to FastAPI once and never displayed again.</span>{errors.password && <span className="field-error">{errors.password.message}</span>}</label>
    {platform && <label>Hospital assignment<select value={hospitalId} onChange={(e) => setHospitalId(e.target.value)} required><option value="">Choose an active hospital</option>{hospitals.filter((hospital) => hospital.is_active).map((hospital) => <option key={hospital.id} value={hospital.id}>{hospital.name} ({hospital.code})</option>)}</select></label>}
    <label>Role assignment<select {...register('role_name')}><option value="">Choose an authorized hospital role</option>{availableRoles.map((role) => <option key={role.name} value={role.name}>{role.name}</option>)}</select>{errors.role_name && <span className="field-error">Choose a role returned by the API.</span>}</label>
    {error && <Alert tone="error">{error}</Alert>}<Alert tone="info">Role options come from GET /roles. Platform roles are excluded. Hospital administrators also cannot grant HOSPITAL_ADMIN under the current backend authorization rules. FastAPI validates assignments and records account creation.</Alert>
    <div className="dialog-actions"><button type="button" className="button secondary" onClick={onClose}>Cancel</button><button className="button primary" disabled={busy || (platform && !hospitalId)}>{busy ? 'Creating…' : 'Create user'}</button></div>
  </form>;
}

function UserEditForm({ user, busy, onClose, onSave, error }: { user: ManagedUser; busy: boolean; onClose: () => void; onSave: (data: EditValues) => void; error?: string }) {
  const { register, handleSubmit, formState: { errors } } = useForm<EditValues>({ resolver: zodResolver(editSchema), defaultValues: { name: user.name, email: user.email } });
  return <form className="form-stack" onSubmit={handleSubmit(onSave)}><label>Full name<input {...register('name')} />{errors.name && <span className="field-error">{errors.name.message}</span>}</label><label>Email address<input type="email" {...register('email')} />{errors.email && <span className="field-error">{errors.email.message}</span>}</label>{error && <Alert tone="error">{error}</Alert>}<p className="muted small">Role assignments and password reset are not supported by the current API.</p><div className="dialog-actions"><button type="button" className="button secondary" onClick={onClose}>Cancel</button><button className="button primary" disabled={busy}>{busy ? 'Saving…' : 'Save changes'}</button></div></form>;
}

export function UsersPage() {
  const { profile } = useAuth();
  const queryClient = useQueryClient();
  const permissions = profile?.permissions ?? [];
  const platform = permissions.includes('platform:manage');
  const canManage = permissions.includes('users:manage');
  const canCreate = canManage && permissions.includes('roles:assign_hospital');
  const [hospitalId, setHospitalId] = useState(profile?.hospital_id ?? '');
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('all');
  const [activeFilter, setActiveFilter] = useState('all');
  const [page, setPage] = useState(1);
  const [createOpen, setCreateOpen] = useState(false);
  const [editUser, setEditUser] = useState<ManagedUser | null>(null);
  const [detailUserId, setDetailUserId] = useState<string | null>(null);
  const [statusUser, setStatusUser] = useState<ManagedUser | null>(null);
  const [errorMessage, setErrorMessage] = useState('');

  const hospitalsQuery = useQuery({ queryKey: ['hospitals-for-users'], queryFn: () => api.get<Hospital[]>('/hospitals'), enabled: platform });
  const summary = useQuery({ queryKey: ['user-summary'], queryFn: () => api.get<UserSummary>('/users/summary'), enabled: canManage });
  const roles = useQuery({ queryKey: ['role-definitions'], queryFn: () => api.get<RoleList>('/roles'), enabled: canManage });
  const users = useQuery({ queryKey: ['users-list', platform ? hospitalId : profile?.hospital_id], queryFn: () => api.get<ManagedUser[]>(`/users${platform && hospitalId ? `?hospital_id=${encodeURIComponent(hospitalId)}` : ''}`), enabled: canManage && Boolean(platform ? hospitalId : profile?.hospital_id) });
  const detail = useQuery({ queryKey: ['user-detail', detailUserId], queryFn: () => api.get<ManagedUser>(`/users/${detailUserId}`), enabled: canManage && Boolean(detailUserId) });

  const hospitalName = (id: string) => hospitalsQuery.data?.find((h) => h.id === id)?.name ?? (id === profile?.hospital_id ? 'Your hospital' : 'Hospital');
  const filtered = useMemo(() => (users.data ?? []).filter((u) => `${u.name} ${u.email} ${u.role_names.join(' ')}`.toLowerCase().includes(search.toLowerCase()) && (roleFilter === 'all' || u.role_names.includes(roleFilter)) && (activeFilter === 'all' || String(u.is_active) === activeFilter)), [users.data, search, roleFilter, activeFilter]);
  const visible = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const createMutation = useMutation({ mutationFn: (body: CreateValues & { hospital_id?: string }) => api.post<ManagedUser>('/users', body), onSuccess: async () => { setCreateOpen(false); setErrorMessage(''); await Promise.all([queryClient.invalidateQueries({ queryKey: ['users-list'] }), queryClient.invalidateQueries({ queryKey: ['user-summary'] })]); } });
  const editMutation = useMutation({ mutationFn: ({ id, body }: { id: string; body: EditValues }) => api.patch<ManagedUser>(`/users/${id}`, body), onSuccess: async () => { setEditUser(null); setErrorMessage(''); await Promise.all([queryClient.invalidateQueries({ queryKey: ['users-list'] }), queryClient.invalidateQueries({ queryKey: ['user-summary'] })]); } });
  const statusMutation = useMutation({ mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) => api.patch<ManagedUser>(`/users/${id}`, { is_active }), onSuccess: async () => { setStatusUser(null); await Promise.all([queryClient.invalidateQueries({ queryKey: ['users-list'] }), queryClient.invalidateQueries({ queryKey: ['user-summary'] })]); } });

  if (!canManage) return <div className="page-stack"><PageHeader title="Users" subtitle="Create and manage authorized platform accounts." /><div className="state-card denied">Your role does not include users:manage.</div></div>;
  if (platform && hospitalsQuery.isError) return <div className="page-stack"><PageHeader title="Users" subtitle="Manage accounts in an authorized hospital scope." /><ErrorState error={hospitalsQuery.error} retry={() => void hospitalsQuery.refetch()} /></div>;

  return <div className="page-stack"><PageHeader title="Users" subtitle="Manage accounts within the hospital scope allowed by your role." action={canCreate ? <button className="button primary" onClick={() => setCreateOpen(true)} disabled={roles.isError || (platform && !hospitalsQuery.data?.length)}><Plus size={17} /> Add user</button> : undefined} />
    {errorMessage && <Alert tone="error">{errorMessage}</Alert>}
    {platform && <Alert tone="info">User listing is hospital-scoped. Select one hospital; the current API has no platform-wide user-list endpoint.</Alert>}
    <div className="stats-grid compact-stats"><div className="mini-stat"><Users /><span>Total users</span><strong>{summary.isLoading ? '…' : summary.isError ? 'Unavailable' : summary.data?.total_users ?? '—'}</strong></div><div className="mini-stat"><UserRound /><span>Active</span><strong>{summary.isLoading ? '…' : summary.isError ? 'Unavailable' : summary.data?.active_users ?? '—'}</strong></div><div className="mini-stat"><UserRound /><span>Inactive</span><strong>{summary.isLoading ? '…' : summary.isError ? 'Unavailable' : summary.data?.inactive_users ?? '—'}</strong></div><div className="mini-stat"><KeyRound /><span>Roles represented</span><strong>{summary.isLoading ? '…' : summary.isError ? 'Unavailable' : summary.data?.role_distribution.length ?? '—'}</strong></div></div>
    <Panel title="User directory" subtitle={platform ? `Scope: ${hospitalName(hospitalId)}` : 'Users returned for your hospital account.'} action={<div className="filters">{platform && <select aria-label="Hospital filter" value={hospitalId} onChange={(e) => { setHospitalId(e.target.value); setPage(1); }}><option value="">Choose hospital</option>{hospitalsQuery.data?.map((h) => <option key={h.id} value={h.id}>{h.name}</option>)}</select>}<label className="search-box"><Search size={16} /><input placeholder="Search name, email, role" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} /></label><select aria-label="Role filter" value={roleFilter} onChange={(e) => { setRoleFilter(e.target.value); setPage(1); }}><option value="all">All roles</option>{roles.data?.items.map((role) => <option key={role.name} value={role.name}>{role.name}</option>)}</select><select aria-label="Account status filter" value={activeFilter} onChange={(e) => { setActiveFilter(e.target.value); setPage(1); }}><option value="all">All statuses</option><option value="true">Active</option><option value="false">Inactive</option></select></div>}>
      {summary.isError && <ErrorState error={summary.error} retry={() => void summary.refetch()} />}
      <TableState loading={users.isLoading || (platform && hospitalsQuery.isLoading)} error={users.error} empty={visible.length === 0} retry={() => void users.refetch()}>
        <div className="table-wrap"><table><thead><tr><th>User</th><th>Email</th><th>Role</th><th>Hospital</th><th>Status</th><th>Created</th>{canManage && <th>Actions</th>}</tr></thead><tbody>{visible.map((user) => <tr key={user.id}><td><div className="entity-cell"><span className="user-avatar">{user.name.split(/\s+/).map((part) => part[0]).slice(0, 2).join('').toUpperCase()}</span><strong>{user.name}</strong></div></td><td>{user.email}</td><td><div className="chip-list">{user.role_names.length ? user.role_names.map((role) => <span className="role-chip" key={role}>{role}</span>) : <span className="muted">Unassigned</span>}</div></td><td>{hospitalName(user.hospital_id)}</td><td><StatusBadge active={user.is_active} /></td><td>{new Date(user.created_at).toLocaleDateString()}</td>{canManage && <td><div className="row-actions"><button className="icon-button" title="View user" aria-label={`View ${user.name}`} onClick={() => setDetailUserId(user.id)}><Eye size={16} /></button><button className="icon-button" title="Edit user details" aria-label={`Edit ${user.name}`} onClick={() => setEditUser(user)}><Pencil size={16} /></button><button className={`button compact ${user.is_active ? 'secondary' : 'success-button'}`} onClick={() => setStatusUser(user)}>{user.is_active ? 'Deactivate' : 'Activate'}</button></div></td>}</tr>)}</tbody></table></div>
      </TableState>
      <div className="pagination"><span className="muted small">Showing {visible.length ? (page - 1) * PAGE_SIZE + 1 : 0}–{Math.min(page * PAGE_SIZE, filtered.length)} of {filtered.length}</span><div><button className="button secondary compact" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button><span className="page-count">Page {page} of {Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))}</span><button className="button secondary compact" disabled={page >= Math.ceil(filtered.length / PAGE_SIZE)} onClick={() => setPage(page + 1)}>Next</button></div></div>
    </Panel>
    <div className="two-column"><Panel title="Role distribution" subtitle="Counts returned by /users/summary">{summary.data?.role_distribution.length ? <div className="role-count-list">{summary.data.role_distribution.map((item) => <div key={item.role}><span>{item.role.replace(/_/g, ' ')}</span><strong>{item.users}</strong></div>)}</div> : <EmptyState title="Role counts unavailable" detail="The API returned no role assignment counts." />}</Panel><Panel title="Account security" subtitle="Supported account actions"><Alert tone="info">Passwords are write-only at account creation. Password reset, invitations, last login and activity APIs are not implemented. Account activation updates use PATCH /users/{'{user_id}'}.</Alert></Panel></div>
    {createOpen && roles.data && <FormDialog title="Create user account" onClose={() => setCreateOpen(false)}><UserCreateForm roles={roles.data} platform={platform} hospitals={hospitalsQuery.data ?? []} initialHospital={hospitalId} busy={createMutation.isPending} error={errorMessage} onClose={() => { setCreateOpen(false); setErrorMessage(''); }} onSave={(body) => { setErrorMessage(''); void createMutation.mutateAsync(body).catch((error) => setErrorMessage(formatApiError(error))); }} /></FormDialog>}
    {createOpen && roles.isLoading && <FormDialog title="Create user account" onClose={() => setCreateOpen(false)}><div className="state-inline">Loading available roles…</div></FormDialog>}
    {createOpen && roles.isError && <FormDialog title="Create user account" onClose={() => setCreateOpen(false)}><ErrorState error={roles.error} retry={() => void roles.refetch()} /></FormDialog>}
    {editUser && <FormDialog title={`Edit ${editUser.name}`} onClose={() => { setEditUser(null); setErrorMessage(''); }}><UserEditForm user={editUser} busy={editMutation.isPending} error={errorMessage} onClose={() => { setEditUser(null); setErrorMessage(''); }} onSave={(body) => { setErrorMessage(''); void editMutation.mutateAsync({ id: editUser.id, body }).catch((error) => setErrorMessage(formatApiError(error))); }} /></FormDialog>}
    {detailUserId && <FormDialog title="User account details" onClose={() => setDetailUserId(null)}>{detail.isLoading ? <div className="state-inline">Loading account details…</div> : detail.isError ? <ErrorState error={detail.error} retry={() => void detail.refetch()} /> : detail.data ? <><div className="detail-list"><div><span>Name</span><strong>{detail.data.name}</strong></div><div><span>Email</span><strong>{detail.data.email}</strong></div><div><span>Hospital</span><strong>{hospitalName(detail.data.hospital_id)}</strong></div><div><span>Roles</span><strong>{detail.data.role_names.join(', ') || 'None assigned'}</strong></div><div><span>Account status</span><StatusBadge active={detail.data.is_active} /></div><div><span>Created</span><strong>{new Date(detail.data.created_at).toLocaleString()}</strong></div><div><span>Last login</span><strong>Unavailable from current API</strong></div></div><Alert tone="info">Effective permission detail, account activity, and password reset are not available through the current user API.</Alert></> : <EmptyState title="User details unavailable" detail="The API returned no account detail." />}</FormDialog>}
    {statusUser && <ConfirmDialog title={`${statusUser.is_active ? 'Deactivate' : 'Activate'} ${statusUser.name}?`} detail="The user status will be updated by FastAPI and recorded in the backend audit history." error={statusMutation.error ? formatApiError(statusMutation.error) : undefined} busy={statusMutation.isPending} onCancel={() => setStatusUser(null)} onConfirm={() => statusMutation.mutate({ id: statusUser.id, is_active: !statusUser.is_active })} />}
  </div>;
}
