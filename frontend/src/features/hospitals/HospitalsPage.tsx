import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Building2, Check, Eye, Pencil, Plus, Search, ShieldCheck, X } from 'lucide-react';
import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { useAuth } from '../auth/AuthProvider';
import { api, formatApiError } from '../../lib/api';
import type { Hospital } from '../../types/api';
import { Alert, ConfirmDialog, EmptyState, FormDialog, PageHeader, Panel, StatusBadge, TableState } from '../../components/Ui';

const hospitalSchema = z.object({ name: z.string().trim().min(2).max(200), code: z.string().trim().min(2).max(50) });
type HospitalForm = z.infer<typeof hospitalSchema>;
const PAGE_SIZE = 8;

function HospitalFormContent({ initial, onSave, onClose, busy, error }: { initial?: Hospital; onSave: (data: HospitalForm) => void; onClose: () => void; busy: boolean; error?: string }) {
  const { register, handleSubmit, formState: { errors } } = useForm<HospitalForm>({ resolver: zodResolver(hospitalSchema), defaultValues: { name: initial?.name ?? '', code: initial?.code ?? '' } });
  return <form className="form-stack" onSubmit={handleSubmit(onSave)}>
    <label>Hospital name<input {...register('name')} aria-invalid={Boolean(errors.name)} />{errors.name && <span className="field-error">{errors.name.message}</span>}</label>
    <label>Hospital code<input {...register('code')} aria-invalid={Boolean(errors.code)} />{errors.code && <span className="field-error">{errors.code.message}</span>}</label>
    {error && <Alert tone="error">{error}</Alert>}<Alert tone="info">The backend accepts only a name and unique code. Address and federation information are not available in this API.</Alert>
    <div className="dialog-actions"><button type="button" className="button secondary" onClick={onClose}>Cancel</button><button className="button primary" disabled={busy}>{busy ? 'Saving…' : 'Save hospital'}</button></div>
  </form>;
}

export function HospitalsPage() {
  const { profile } = useAuth();
  const queryClient = useQueryClient();
  const platform = profile?.permissions.includes('platform:manage') ?? false;
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('all');
  const [page, setPage] = useState(1);
  const [dialog, setDialog] = useState<'create' | 'edit' | null>(null);
  const [selected, setSelected] = useState<Hospital | null>(null);
  const [confirm, setConfirm] = useState<Hospital | null>(null);
  const [mutationError, setMutationError] = useState('');
  const query = useQuery<Hospital[]>({
    queryKey: ['hospitals-page', profile?.hospital_id, platform],
    enabled: Boolean(platform || profile?.hospital_id),
    queryFn: async () => platform
      ? api.get<Hospital[]>('/hospitals')
      : [await api.get<Hospital>(`/hospitals/${profile!.hospital_id}`)],
  });
  const records = query.data ?? [];
  const filtered = useMemo(() => records.filter((h) => `${h.name} ${h.code}`.toLowerCase().includes(search.toLowerCase()) && (status === 'all' || String(h.is_active) === status)), [records, search, status]);
  const visible = platform ? filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE) : filtered;

  const createMutation = useMutation({ mutationFn: (body: HospitalForm) => api.post<Hospital>('/hospitals', body), onSuccess: async () => { setDialog(null); setSelected(null); setMutationError(''); await queryClient.invalidateQueries({ queryKey: ['hospitals-page'] }); } });
  const updateMutation = useMutation({ mutationFn: ({ id, body }: { id: string; body: HospitalForm }) => api.patch<Hospital>(`/hospitals/${id}`, body), onSuccess: async () => { setDialog(null); setSelected(null); setMutationError(''); await queryClient.invalidateQueries({ queryKey: ['hospitals-page'] }); } });
  const statusMutation = useMutation({ mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) => api.patch<Hospital>(`/hospitals/${id}/status`, { is_active }), onSuccess: async () => { setConfirm(null); await queryClient.invalidateQueries({ queryKey: ['hospitals-page'] }); } });

  const save = (body: HospitalForm) => {
    setMutationError('');
    const request = dialog === 'edit' && selected ? updateMutation.mutateAsync({ id: selected.id, body }) : createMutation.mutateAsync(body);
    void request.catch((error) => setMutationError(formatApiError(error)));
  };

  if (!platform && !profile?.hospital_id) return <div className="page-stack"><PageHeader title="Hospitals" subtitle="Participating organizations" /><div className="state-card denied">This account has no hospital scope assigned.</div></div>;

  return <div className="page-stack"><PageHeader title="Hospitals" subtitle={platform ? 'Manage participating organizations across the platform.' : 'View your authorized hospital organization.'} action={platform ? <button className="button primary" onClick={() => { setSelected(null); setDialog('create'); }}><Plus size={17} /> Add hospital</button> : undefined} />
    {mutationError && <Alert tone="error">{mutationError}</Alert>}
    {statusMutation.error && <Alert tone="error">{formatApiError(statusMutation.error)}</Alert>}
    <div className="stats-grid compact-stats"><div className="mini-stat"><Building2 /><span>Total hospitals</span><strong>{query.isLoading ? '…' : query.isError ? 'Unavailable' : platform ? records.length : '1 scoped'}</strong></div><div className="mini-stat"><Check /><span>Active</span><strong>{query.isLoading ? '…' : query.isError ? 'Unavailable' : records.filter((h) => h.is_active).length}</strong></div><div className="mini-stat"><X /><span>Inactive</span><strong>{query.isLoading ? '…' : query.isError ? 'Unavailable' : records.filter((h) => !h.is_active).length}</strong></div><div className="mini-stat"><ShieldCheck /><span>Federation</span><strong className="small-value">Not connected</strong></div></div>
    <Panel title={platform ? 'Hospital directory' : 'Hospital details'} subtitle={platform ? 'Values are returned by the hospital API; filtering and paging are applied locally.' : 'Your organization is resolved from your authenticated account.'} action={<div className="filters"><label className="search-box"><Search size={16} /><input placeholder="Search name or code" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} /></label>{platform && <select aria-label="Hospital status" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}><option value="all">All statuses</option><option value="true">Active</option><option value="false">Inactive</option></select>}</div>}>
      <TableState loading={query.isLoading} error={query.error} empty={visible.length === 0} retry={() => void query.refetch()}>
        <div className="table-wrap"><table><thead><tr><th>Hospital</th><th>Code</th><th>Status</th><th>Registered</th><th>Federation</th>{platform && <th>Actions</th>}</tr></thead><tbody>{visible.map((hospital) => <tr key={hospital.id}><td><div className="entity-cell"><span className="table-avatar"><Building2 size={17} /></span><strong>{hospital.name}</strong></div></td><td><span className="code-pill">{hospital.code}</span></td><td><StatusBadge active={hospital.is_active} /></td><td>{new Date(hospital.created_at).toLocaleDateString()}</td><td><span className="muted">Not connected</span></td>{platform && <td><div className="row-actions"><button className="icon-button" title="View details" onClick={() => setSelected(hospital)}><Eye size={17} /></button><button className="icon-button" title="Edit hospital" onClick={() => { setSelected(hospital); setDialog('edit'); }}><Pencil size={17} /></button><button className={`icon-button ${hospital.is_active ? 'danger-text' : 'success-text'}`} title={hospital.is_active ? 'Deactivate' : 'Activate'} onClick={() => setConfirm(hospital)}>{hospital.is_active ? <X size={17} /> : <Check size={17} />}</button></div></td>}</tr>)}</tbody></table></div>
      </TableState>
      {platform && <div className="pagination"><span className="muted small">Showing {visible.length ? (page - 1) * PAGE_SIZE + 1 : 0}–{Math.min(page * PAGE_SIZE, filtered.length)} of {filtered.length}</span><div><button className="button secondary compact" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button><span className="page-count">Page {page} of {Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))}</span><button className="button secondary compact" disabled={page >= Math.ceil(filtered.length / PAGE_SIZE)} onClick={() => setPage(page + 1)}>Next</button></div></div>}
    </Panel>
    <div className="two-column"><Panel title="Connection monitoring" subtitle="Federation is not implemented by the production API"><EmptyState title="Not connected" detail="No federation client status, heartbeat, or connection-event endpoint is available." /></Panel><Panel title="Data scope"><Alert tone="info">{platform ? 'Platform permissions allow organization listing and management.' : 'This page requested only the hospital ID returned by /auth/me. FastAPI enforces the hospital boundary.'}</Alert></Panel></div>
    {dialog && <FormDialog title={dialog === 'create' ? 'Register hospital' : 'Update hospital'} onClose={() => setDialog(null)}><HospitalFormContent initial={selected ?? undefined} onSave={save} onClose={() => { setDialog(null); setMutationError(''); }} busy={createMutation.isPending || updateMutation.isPending} error={mutationError} /></FormDialog>}
    {selected && !dialog && <FormDialog title="Hospital details" onClose={() => setSelected(null)}><div className="detail-list"><div><span>Name</span><strong>{selected.name}</strong></div><div><span>Hospital code</span><strong>{selected.code}</strong></div><div><span>Status</span><StatusBadge active={selected.is_active} /></div><div><span>Created</span><strong>{new Date(selected.created_at).toLocaleString()}</strong></div><div><span>Federation</span><strong>Not connected</strong></div></div><div className="dialog-actions"><button className="button secondary" onClick={() => setSelected(null)}>Close</button></div></FormDialog>}
    {confirm && <ConfirmDialog title={`${confirm.is_active ? 'Deactivate' : 'Activate'} ${confirm.name}?`} detail="This updates the organization's active status and records the change through the backend audit workflow." error={statusMutation.error ? formatApiError(statusMutation.error) : undefined} busy={statusMutation.isPending} onCancel={() => setConfirm(null)} onConfirm={() => statusMutation.mutate({ id: confirm.id, is_active: !confirm.is_active })} />}
  </div>;
}
