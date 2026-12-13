import { useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { Activity } from 'lucide-react';
import { useAuth } from '../features/auth/AuthProvider';
import { useToast } from '../components/Ui';
import { AppSidebar } from '../components/AppSidebar';
import { AppHeader } from '../components/AppHeader';

export function AppLayout() {
  const { profile, logout } = useAuth();
  const { pushToast } = useToast();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();
  const title = ({ '/': 'Overview', '/hospitals': 'Hospitals', '/users': 'Users', '/roles': 'Roles & Permissions', '/audit-logs': 'Audit Logs', '/research': 'Research Workspace', '/datasets': 'Datasets', '/experiments': 'Experiments', '/federation': 'Federation', '/models': 'Model Registry', '/analytics': 'Analytics', '/settings': 'Settings & Profile' } as Record<string, string>)[location.pathname] ?? 'Overview';
  if (!profile) return null;
  const doLogout = () => { void logout().catch(() => pushToast('You are signed out locally, but the API did not confirm refresh-token revocation.', 'warning')); };

  return <div className="app-shell">
    <AppSidebar profile={profile} mobileOpen={mobileOpen} collapsed={collapsed} onClose={() => setMobileOpen(false)} onToggle={() => { if (window.matchMedia('(max-width: 850px)').matches) { setCollapsed(false); setMobileOpen((open) => !open); } else setCollapsed((value) => !value); }} onLogout={doLogout} />
    <div className="workspace">
      <AppHeader title={title} profile={profile} onLogout={doLogout} onOpenMenu={() => setMobileOpen(true)} />
      <main className="main-content"><Outlet /></main>
      <footer className="app-footer"><Activity size={15} /> Dashboard data is requested from the FastAPI service and limited by your assigned permissions.</footer>
    </div>
  </div>;
}
