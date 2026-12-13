import { useQuery } from '@tanstack/react-query';
import { Activity, Building2, Database, ShieldCheck, Users, Workflow } from 'lucide-react';
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import { Link } from 'react-router-dom';
import { useAuth } from '../auth/AuthProvider';
import { api } from '../../lib/api';
import type { AuditPage, HealthStatus, Hospital, UserSummary } from '../../types/api';
import { Alert, EmptyState, ErrorState, PageHeader, Panel, StatCard, StatusBadge } from '../../components/Ui';

const chartColors = ['#2877d6', '#1ba89b', '#8662d6', '#e6a137', '#d76686'];
function useOptionalQuery<T>(key: string, path: string, enabled: boolean) {
  return useQuery({ queryKey: [key], queryFn: () => api.get<T>(path), enabled });
}

export function OverviewPage() {
  const { profile } = useAuth();
  const permissions = profile?.permissions ?? [];
  const platform = permissions.includes('platform:manage');
  const health = useOptionalQuery<HealthStatus>('health', '/health', true);
  const database = useOptionalQuery<HealthStatus>('database-health', '/health/database', true);
  const users = useOptionalQuery<UserSummary>('user-summary', '/users/summary', permissions.includes('users:manage'));
  const hospitals = useOptionalQuery<Hospital[]>('hospitals', '/hospitals', platform);
  const ownHospital = useOptionalQuery<Hospital>('own-hospital', `/hospitals/${profile?.hospital_id}`, Boolean(profile?.hospital_id && !platform));
  const audit = useOptionalQuery<AuditPage>('recent-audit', '/audit-logs?page=1&page_size=5', permissions.includes('audit:read'));

  const hospitalCount = platform ? hospitals.data?.length : undefined;
  const activeHospitalCount = platform ? hospitals.data?.filter((h) => h.is_active).length : undefined;
  const hospitalToShow = platform ? hospitals.data?.[0] : ownHospital.data;
  const healthLabel = health.isError ? 'Unavailable' : health.data?.status ?? 'Checking';
  const dbLabel = database.isError ? 'Unavailable' : database.data?.status ?? 'Checking';

  return <div className="page-stack"><PageHeader title="Overview" subtitle="Platform administration and federated research" />
    <section className="welcome-banner"><div className="welcome-copy"><span className="welcome-kicker"><span className="live-dot" /> Authenticated workspace</span><h2>Welcome, {profile?.name}</h2><p>Manage the information and research capabilities available to your assigned role.</p><div className="welcome-meta"><span><ShieldCheck size={15} /> {profile?.roles.join(' · ') || 'Authenticated'}</span><span>{platform ? 'Platform scope' : 'Hospital scope'}</span></div></div><div className="network-illustration" aria-hidden="true"><div className="network-line" /><div className="hospital-node"><Building2 /></div><div className="shield-node"><ShieldCheck /></div><div className="hospital-node second"><Building2 /></div><div className="network-dot one" /><div className="network-dot two" /></div></section>
    <div className="stats-grid">
      <StatCard label="Hospitals" value={platform ? hospitals.isLoading ? '…' : hospitals.isError ? 'Unavailable' : hospitalCount ?? 0 : 'Scoped'} supporting={platform ? `${activeHospitalCount ?? '—'} active · ${hospitals.data ? hospitals.data.length - (activeHospitalCount ?? 0) : '—'} inactive` : 'Your organisation'} icon={Building2} />
      <StatCard label="Users" value={users.isLoading ? '…' : users.isError ? 'Unavailable' : users.data?.total_users ?? 'No access'} supporting={users.data ? `${users.data.active_users} active · ${users.data.inactive_users} inactive` : users.isError ? 'Summary unavailable' : 'Within your authorized scope'} icon={Users} tone="teal" />
      <StatCard label="Federation rounds" value="Not implemented" supporting="No production monitoring API" icon={Workflow} tone="violet" />
      <StatCard label="Model registry" value="Not implemented" supporting="No registry API available" icon={Database} tone="amber" />
    </div>
    <div className="overview-grid">
      <Panel title={platform ? 'Hospital overview' : 'Your organisation'} subtitle="Organization data returned by FastAPI" action={<Link to="/hospitals" className="text-link">View hospitals →</Link>}>
        {(platform ? hospitals.isLoading : ownHospital.isLoading) ? <div className="state-inline">Loading organization…</div> : (platform ? hospitals.isError : ownHospital.isError) ? <ErrorState error={platform ? hospitals.error : ownHospital.error} retry={() => void (platform ? hospitals.refetch() : ownHospital.refetch())} /> : hospitalToShow ? <div className="hospital-preview"><div className="hospital-art"><Building2 size={35} /><span>Network organization</span></div><div><h3>{hospitalToShow.name}</h3><p className="muted">{hospitalToShow.code}</p><StatusBadge active={hospitalToShow.is_active} /><p className="muted tiny top-gap">Registered {new Date(hospitalToShow.created_at).toLocaleDateString()}</p></div></div> : <EmptyState title="No hospital data" detail="No organization record was returned for this account." />}
        {platform && hospitals.data && hospitals.data.length > 1 && <p className="muted small top-gap">Showing 1 of {hospitals.data.length} hospitals.</p>}
      </Panel>
      <Panel title="User & role distribution" subtitle={users.data ? `Scope: ${users.data.scope}` : 'Verified role counts only'}>
        {users.isLoading ? <div className="state-inline">Loading user summary…</div> : users.isError ? <ErrorState error={users.error} retry={() => void users.refetch()} /> : users.data?.role_distribution.length ? <div className="role-chart-wrap"><div className="role-chart"><ResponsiveContainer width="100%" height={190}><PieChart><Pie data={users.data.role_distribution} dataKey="users" nameKey="role" innerRadius={56} outerRadius={82} paddingAngle={3}>{users.data.role_distribution.map((item, index) => <Cell key={item.role} fill={chartColors[index % chartColors.length]} />)}</Pie><Tooltip /></PieChart></ResponsiveContainer><div className="chart-center"><strong>{users.data.total_users}</strong><span>Total users</span></div></div><div className="role-legend">{users.data.role_distribution.map((item, index) => <div key={item.role}><i style={{ background: chartColors[index % chartColors.length] }} />{item.role.replace(/_/g, ' ')}<strong>{item.users}</strong></div>)}</div></div> : <EmptyState title={users.data ? 'No role assignments' : 'Role counts unavailable'} detail={users.data ? 'The API returned no users assigned to roles.' : 'This account cannot read user summaries.'} />}
      </Panel>
      <Panel title="Recent audit activity" subtitle="Read-only immutable event history" action={permissions.includes('audit:read') ? <Link to="/audit-logs" className="text-link">View all →</Link> : undefined}>
        {!permissions.includes('audit:read') ? <EmptyState title="No audit access" detail="Your role does not include audit:read." /> : audit.isLoading ? <div className="state-inline">Loading audit records…</div> : audit.isError ? <ErrorState error={audit.error} retry={() => void audit.refetch()} /> : audit.data?.items.length ? <div className="activity-list">{audit.data.items.map((event) => <div className="activity-row" key={event.id}><span className={`event-mark ${event.status.toLowerCase()}`}><Activity size={15} /></span><div><strong>{event.action.replace(/_/g, ' ')}</strong><span className="muted small">Actor {event.actor_user_id ?? 'Not recorded'} · {event.resource_type ?? 'Event'}</span></div><time>{new Date(event.created_at).toLocaleString()}</time></div>)}</div> : <EmptyState title="No audit records" detail="The API returned no recent events." />}
      </Panel>
    </div>
    <div className="bottom-grid"><Panel title="System health" subtitle="Live checks from the FastAPI service"><div className="health-row"><span>FastAPI</span><StatusBadge active={!health.isError && Boolean(health.data)} /><span className="muted small">{healthLabel}</span></div><div className="health-row"><span>PostgreSQL</span><StatusBadge active={!database.isError && database.data?.status?.toLowerCase() === 'connected'} /><span className="muted small">{dbLabel}</span></div><p className="muted tiny top-gap">Checks update when this page is refreshed.</p></Panel><Panel title="Research capabilities" subtitle="Current API availability"><Alert tone="info">Research metadata and experiment drafts are available through authorized APIs. Live training, federation rounds and model registry records are not implemented.</Alert><Link to="/" className="text-link top-gap">Research workspace remains in the legacy Streamlit application</Link></Panel></div>
  </div>;
}
