import { useQuery } from '@tanstack/react-query';
import { CalendarDays, Eye, Filter, Search } from 'lucide-react';
import { useMemo, useState } from 'react';
import { useAuth } from '../auth/AuthProvider';
import { api } from '../../lib/api';
import type { AuditPage as AuditResult } from '../../types/api';
import { FormDialog, PageHeader, Pagination, Panel, TableState } from '../../components/Ui';

const PAGE_SIZE = 20;
function dateToIso(value: string, end = false) {
  if (!value) return '';
  const date = new Date(`${value}T${end ? '23:59:59.999' : '00:00:00.000'}`);
  return date.toISOString();
}

export function AuditPage() {
  const { profile } = useAuth();
  const allowed = profile?.permissions.includes('audit:read') ?? false;
  const platform = profile?.permissions.includes('platform:manage') ?? false;
  const [page, setPage] = useState(1);
  const [action, setAction] = useState('');
  const [status, setStatus] = useState('all');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [search, setSearch] = useState('');
  const [actorId, setActorId] = useState('');
  const [hospitalId, setHospitalId] = useState('');
  const [selected, setSelected] = useState<AuditResult['items'][number] | null>(null);
  const params = new URLSearchParams({ page: String(page), page_size: String(PAGE_SIZE) });
  if (action.trim()) params.set('action', action.trim());
  if (status !== 'all') params.set('status', status);
  if (startDate) params.set('start_date', dateToIso(startDate));
  if (endDate) params.set('end_date', dateToIso(endDate, true));
  if (actorId.trim()) params.set('actor_user_id', actorId.trim());
  if (platform && hospitalId.trim()) params.set('hospital_id', hospitalId.trim());
  const query = useQuery({ queryKey: ['audit-logs', params.toString()], queryFn: () => api.get<AuditResult>(`/audit-logs?${params.toString()}`), enabled: allowed && !(startDate && endDate && startDate > endDate) });
  const visible = useMemo(() => (query.data?.items ?? []).filter((event) => `${event.action} ${event.actor_user_id ?? ''} ${event.hospital_id ?? ''} ${event.resource_type ?? ''} ${event.resource_id ?? ''}`.toLowerCase().includes(search.toLowerCase())), [query.data, search]);

  if (!allowed) return <div className="page-stack"><PageHeader title="Audit logs" subtitle="Read-only security and administration history." /><div className="state-card denied">Your role does not include audit:read.</div></div>;
  return <div className="page-stack"><PageHeader title="Audit logs" subtitle="Review immutable events visible within your permission and hospital scope." />
    <Panel title="Event history" subtitle="Actor and hospital are displayed as API identifiers where names are not returned." action={<span className="read-only-label">Read only</span>}>
      <div className="audit-filters"><label className="search-box"><Search size={16} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search this page's returned events" /></label><label className="search-box"><Filter size={16} /><input value={action} onChange={(e) => { setAction(e.target.value); setPage(1); }} placeholder="Exact action filter" /></label><input aria-label="Actor user ID" placeholder="Actor user ID" value={actorId} onChange={(e) => { setActorId(e.target.value); setPage(1); }} /><select aria-label="Result status" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}><option value="all">All results</option><option value="SUCCESS">Success</option><option value="FAILURE">Failure</option></select>{platform && <input aria-label="Hospital ID" placeholder="Hospital ID" value={hospitalId} onChange={(e) => { setHospitalId(e.target.value); setPage(1); }} />}<label className="date-filter"><CalendarDays size={16} /><input aria-label="Start date" type="date" value={startDate} onChange={(e) => { setStartDate(e.target.value); setPage(1); }} /></label><label className="date-filter"><CalendarDays size={16} /><input aria-label="End date" type="date" value={endDate} onChange={(e) => { setEndDate(e.target.value); setPage(1); }} /></label></div>
      {startDate && endDate && startDate > endDate && <div className="field-error">Start date must not be after end date.</div>}
      <TableState loading={query.isLoading} error={query.error} empty={visible.length === 0} retry={() => void query.refetch()}>
        <div className="table-wrap"><table><thead><tr><th>Timestamp</th><th>Action</th><th>Actor ID</th><th>Hospital ID</th><th>Resource</th><th>Result</th><th>Details</th></tr></thead><tbody>{visible.map((event) => <tr key={event.id}><td><time>{new Date(event.created_at).toLocaleString()}</time></td><td><strong>{event.action.replace(/_/g, ' ')}</strong></td><td className="mono">{event.actor_user_id ?? '—'}</td><td className="mono">{event.hospital_id ?? '—'}</td><td>{event.resource_type ? `${event.resource_type}${event.resource_id ? ` · ${event.resource_id}` : ''}` : '—'}</td><td><span className={`status-badge ${event.status.toUpperCase() === 'SUCCESS' ? 'success' : 'danger'}`}><i />{event.status}</span></td><td><button className="icon-button" aria-label={`Inspect ${event.action} event`} onClick={() => setSelected(event)}><Eye size={17} /></button></td></tr>)}</tbody></table></div>
      </TableState>
      {query.data && <Pagination page={query.data.page} pageSize={query.data.page_size} total={query.data.total} onChange={setPage} />}
    </Panel>
    <p className="muted small">Filtering by action, status and date is applied by FastAPI. Text search filters only the current page because the API does not provide a general search parameter.</p>
    {selected && <FormDialog title="Audit event details" onClose={() => setSelected(null)}><dl className="audit-details"><dt>Event ID</dt><dd className="mono">{selected.id}</dd><dt>Action</dt><dd>{selected.action}</dd><dt>Actor user ID</dt><dd className="mono">{selected.actor_user_id ?? 'Not recorded'}</dd><dt>Hospital ID</dt><dd className="mono">{selected.hospital_id ?? 'Not recorded'}</dd><dt>Timestamp</dt><dd>{new Date(selected.created_at).toLocaleString()}</dd><dt>Result</dt><dd>{selected.status}</dd><dt>Event metadata</dt><dd><pre>{JSON.stringify(Object.fromEntries(Object.entries(selected.details ?? {}).filter(([key]) => !/(password|token|secret|credential|patient|medical_record)/i.test(key))), null, 2)}</pre></dd></dl><p className="muted tiny">Sensitive-looking fields are omitted from this view. This event is immutable and cannot be edited or deleted here.</p></FormDialog>}
  </div>;
}
