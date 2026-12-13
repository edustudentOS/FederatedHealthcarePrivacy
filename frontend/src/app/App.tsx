import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from '../features/auth/AuthProvider';
import { LoginPage } from '../features/auth/LoginPage';
import { OverviewPage } from '../features/overview/OverviewPage';
import { HospitalsPage } from '../features/hospitals/HospitalsPage';
import { UsersPage } from '../features/users/UsersPage';
import { RolesPage } from '../features/roles/RolesPage';
import { AuditPage } from '../features/audit/AuditPage';
import { ResearchPage } from '../features/research/ResearchPage';
import { DatasetsPage } from '../features/research/DatasetsPage';
import { ExperimentsPage } from '../features/research/ExperimentsPage';
import { FederationPage } from '../features/federation/FederationPage';
import { ModelRegistryPage } from '../features/models/ModelRegistryPage';
import { AnalyticsPage } from '../features/analytics/AnalyticsPage';
import { SettingsPage } from '../features/settings/SettingsPage';
import { AppLayout } from '../layouts/AppLayout';
import { ForbiddenPage } from '../routes/ForbiddenPage';
import { ProtectedRoute } from '../routes/ProtectedRoute';
import { PermissionGuard } from '../routes/PermissionGuard';
import { ToastProvider } from '../components/Ui';

const queryClient = new QueryClient({ defaultOptions: { queries: { staleTime: 30_000, retry: 1, refetchOnWindowFocus: false } } });

export function App() {
  return <QueryClientProvider client={queryClient}><AuthProvider><ToastProvider><BrowserRouter><Routes>
    <Route path="/login" element={<LoginPage />} />
    <Route element={<ProtectedRoute />}><Route element={<AppLayout />}>
      <Route index element={<OverviewPage />} />
      <Route path="settings" element={<SettingsPage />} />
      <Route path="hospitals" element={<HospitalsPage />} />
      <Route element={<PermissionGuard permission="users:manage" />}><Route path="users" element={<UsersPage />} /><Route path="roles" element={<RolesPage />} /></Route>
      <Route element={<PermissionGuard permission="audit:read" />}><Route path="audit-logs" element={<AuditPage />} /></Route>
      <Route element={<PermissionGuard permission={['federation:manage', 'federated_metrics:read']} />}><Route path="federation" element={<FederationPage />} /></Route>
      <Route element={<PermissionGuard permission="analytics:read" />}><Route path="research" element={<ResearchPage />} /></Route>
      <Route element={<PermissionGuard permission="analytics:read" />}><Route path="datasets" element={<DatasetsPage />} /></Route>
      <Route element={<PermissionGuard permission="analytics:read" />}><Route path="experiments" element={<ExperimentsPage />} /></Route>
      <Route element={<PermissionGuard permission="analytics:read" />}><Route path="models" element={<ModelRegistryPage />} /></Route>
      <Route element={<PermissionGuard permission="analytics:read" />}><Route path="analytics" element={<AnalyticsPage />} /></Route>
      <Route path="forbidden" element={<ForbiddenPage />} />
    </Route></Route>
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes></BrowserRouter></ToastProvider></AuthProvider></QueryClientProvider>;
}
