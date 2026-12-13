import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../features/auth/AuthProvider';
import { ForbiddenPage } from './ForbiddenPage';

export function PermissionGuard({ permission }: { permission: string | string[] }) {
  const { profile } = useAuth();
  if (!profile) return <Navigate to="/login" replace />;
  const required = Array.isArray(permission) ? permission : [permission];
  return required.some((item) => profile.permissions.includes(item)) ? <Outlet /> : <ForbiddenPage />;
}
