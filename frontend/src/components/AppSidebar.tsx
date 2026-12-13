import { Building2, ClipboardList, Database, FlaskConical, LayoutDashboard, LogOut, PanelLeftClose, PanelLeftOpen, ShieldCheck, Users, X, Waypoints, Network, Boxes, ChartNoAxesCombined, Settings } from 'lucide-react';
import { NavLink } from 'react-router-dom';
import type { UserProfile } from '../types/api';

const links = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, permission: null },
  { to: '/hospitals', label: 'Hospitals', icon: Building2, permission: null },
  { to: '/users', label: 'Users', icon: Users, permission: 'users:manage' },
  { to: '/roles', label: 'Roles & Permissions', icon: ShieldCheck, permission: 'users:manage' },
  { to: '/audit-logs', label: 'Audit Logs', icon: ClipboardList, permission: 'audit:read' },
  { to: '/federation', label: 'Federation', icon: Network, permission: 'federation:manage' },
  { to: '/research', label: 'Research Workspace', icon: FlaskConical, permission: 'analytics:read' },
  { to: '/datasets', label: 'Datasets', icon: Database, permission: 'analytics:read' },
  { to: '/experiments', label: 'Experiments', icon: Waypoints, permission: 'analytics:read' },
  { to: '/models', label: 'Model Registry', icon: Boxes, permission: 'analytics:read' },
  { to: '/analytics', label: 'Analytics', icon: ChartNoAxesCombined, permission: 'analytics:read' },
  { to: '/settings', label: 'Settings & Profile', icon: Settings, permission: null },
];

export function AppSidebar({ profile, mobileOpen, collapsed, onClose, onToggle, onLogout }: { profile: UserProfile; mobileOpen: boolean; collapsed: boolean; onClose: () => void; onToggle: () => void; onLogout: () => void }) {
  const visibleLinks = links.filter((link) => link.to === '/hospitals' ? Boolean(profile.hospital_id || profile.permissions.includes('platform:manage')) : link.to === '/federation' ? profile.permissions.includes('federation:manage') || profile.permissions.includes('federated_metrics:read') : !link.permission || profile.permissions.includes(link.permission));
  return <>
    {mobileOpen && <button className="mobile-scrim" aria-label="Close navigation" onClick={onClose} />}
    <aside className={`sidebar ${mobileOpen ? 'open' : ''} ${collapsed ? 'collapsed' : ''}`}>
      <div className="brand"><div className="brand-mark"><ShieldCheck size={23} /></div><div className="brand-name"><strong>Federated</strong><span>HealthcarePrivacy</span></div><button className="icon-button mobile-close" aria-label="Close navigation" onClick={onClose}><X /></button></div>
      {!collapsed && <p className="brand-caption">Secure research operations</p>}
      <div className="sidebar-divider" />
      <nav aria-label="Main navigation" className="nav-list">{visibleLinks.map(({ to, label, icon: Icon }) => <NavLink key={to} to={to} end={to === '/'} onClick={onClose} title={collapsed ? label : undefined} aria-label={collapsed ? label : undefined} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}><Icon size={19} /><span>{label}</span></NavLink>)}</nav>
      <div className="sidebar-bottom"><button className="nav-link logout-link" onClick={onLogout} title={collapsed ? 'Log out' : undefined}><LogOut size={19} /><span>Log out</span></button><button className="nav-link collapse-control" onClick={onToggle} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>{collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}<span>{collapsed ? 'Expand' : 'Collapse'}</span></button></div>
    </aside>
  </>;
}
