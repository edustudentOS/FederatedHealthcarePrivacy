import { useQuery } from '@tanstack/react-query';
import { KeyRound, ShieldCheck, Users } from 'lucide-react';
import { useMemo, useState } from 'react';
import { useAuth } from '../auth/AuthProvider';
import { api } from '../../lib/api';
import type { RoleList, UserSummary } from '../../types/api';
import { EmptyState, ErrorState, PageHeader, Panel, TableState } from '../../components/Ui';

export function RolesPage() {
  const { profile } = useAuth();
  const [selected, setSelected] = useState('');
  const canRead = profile?.permissions.includes('users:manage') ?? false;
  const roles = useQuery({ queryKey: ['role-definitions'], queryFn: () => api.get<RoleList>('/roles'), enabled: canRead });
  const summary = useQuery({ queryKey: ['user-summary'], queryFn: () => api.get<UserSummary>('/users/summary'), enabled: canRead });
  const selectedRole = useMemo(() => roles.data?.items.find((role) => role.name === selected) ?? roles.data?.items[0], [roles.data, selected]);
  if (!canRead) return <div className="page-stack"><PageHeader title="Roles" subtitle="Inspect verified role and permission definitions." /><div className="state-card denied">Your role does not include users:manage.</div></div>;
  const assignmentCount = (role: string) => summary.data?.role_distribution.find((entry) => entry.role === role)?.users;

  return <div className="page-stack"><PageHeader title="Roles & permissions" subtitle="Read-only view of role scopes and permission mappings returned by FastAPI." />
    <div className="stats-grid compact-stats"><div className="mini-stat"><ShieldCheck /><span>Configured roles</span><strong>{roles.isLoading ? '…' : roles.isError ? 'Unavailable' : roles.data?.items.length ?? 0}</strong></div><div className="mini-stat"><KeyRound /><span>Distinct permission definitions</span><strong>{roles.isLoading ? '…' : roles.isError ? 'Unavailable' : new Set(roles.data?.items.flatMap((role) => role.permissions.map((permission) => permission.key)) ?? []).size}</strong></div><div className="mini-stat"><Users /><span>Users in current scope</span><strong>{summary.isLoading ? '…' : summary.isError ? 'Unavailable' : summary.data?.total_users ?? 'Unavailable'}</strong></div><div className="mini-stat"><ShieldCheck /><span>Scope</span><strong className="small-value">{summary.data?.scope ?? 'Current account'}</strong></div></div>
    {roles.isError && <ErrorState error={roles.error} retry={() => void roles.refetch()} />}
    <div className="roles-layout"><Panel title="Role catalog" subtitle="Only roles visible to this account are returned by the backend."><TableState loading={roles.isLoading} error={null} empty={!roles.data?.items.length} retry={() => void roles.refetch()}><div className="role-catalog">{roles.data?.items.map((role) => <button key={role.name} className={`role-card ${selectedRole?.name === role.name ? 'selected' : ''}`} onClick={() => setSelected(role.name)}><span className="role-card-icon"><ShieldCheck size={19} /></span><span className="role-card-copy"><strong>{role.name}</strong><small>{role.description || 'No description returned'}</small></span><span className="scope-pill">{role.scope}</span><strong className="role-user-count">{summary.isError ? '—' : assignmentCount(role.name) ?? '—'}</strong></button>)}</div></TableState></Panel>
      <Panel title={selectedRole?.name ?? 'Role details'} subtitle={selectedRole ? `${selectedRole.scope} scope · ${assignmentCount(selectedRole.name) ?? '—'} users (when summary is available)` : 'Select a role'}>
        {!selectedRole ? <EmptyState title="No roles returned" detail="The API returned no visible role definitions." /> : <><p className="role-description">{selectedRole.description || 'No description was returned for this role.'}</p><div className="permission-list">{selectedRole.permissions.length ? selectedRole.permissions.map((permission) => <div key={permission.key}><span className="permission-check"><KeyRound size={14} /></span><div><strong>{permission.key}</strong><span className="muted small">{permission.description || 'No permission description returned'}</span></div><span className="read-only-label">Assigned</span></div>) : <EmptyState title="No permission mappings" detail="No permissions were returned for the selected role." />}</div><div className="scope-note"><ShieldCheck size={17} /><span>Role and permission definitions are read-only. FastAPI enforces effective permissions for every protected request.</span></div></>}
      </Panel>
    </div>
    <Panel title="Role-to-permission matrix" subtitle="Exact mappings returned by GET /roles; not editable in this release.">
      <TableState loading={roles.isLoading} error={roles.error} empty={!roles.data?.items.length} retry={() => void roles.refetch()}><div className="table-wrap matrix-wrap"><table className="matrix-table"><thead><tr><th>Permission</th>{roles.data?.items.map((role) => <th key={role.name}>{role.name}</th>)}</tr></thead><tbody>{Array.from(new Map((roles.data?.items ?? []).flatMap((role) => role.permissions.map((p) => [p.key, p] as const))).values()).map((permission) => <tr key={permission.key}><td><strong>{permission.key}</strong><span className="muted small">{permission.description}</span></td>{roles.data?.items.map((role) => <td key={role.name}>{role.permissions.some((p) => p.key === permission.key) ? <span className="matrix-yes" aria-label={`${role.name} assigned`}>✓</span> : <span className="matrix-no" aria-label={`${role.name} not assigned`}>—</span>}</td>)}</tr>)}</tbody></table></div></TableState>
    </Panel>
    {summary.isError && <p className="muted small">Assigned-user counts are unavailable because GET /users/summary failed. Role definitions are still shown from their own API response.</p>}
  </div>;
}
