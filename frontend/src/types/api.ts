export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  hospital_id: string;
  is_active: boolean;
  roles: string[];
  permissions: string[];
}

export interface Hospital {
  id: string;
  name: string;
  code: string;
  is_active: boolean;
  created_at: string;
}

export interface ManagedUser {
  id: string;
  hospital_id: string;
  name: string;
  email: string;
  is_active: boolean;
  created_at: string;
  role_names: string[];
}

export interface UserSummary {
  total_users: number;
  active_users: number;
  inactive_users: number;
  unassigned_users: number;
  role_distribution: { role: string; users: number }[];
  scope: 'platform' | 'hospital' | string;
}

export interface RoleDefinition {
  name: string;
  scope: 'platform' | 'hospital' | string;
  description: string | null;
  permissions: { key: string; description: string | null }[];
}

export interface RoleList { items: RoleDefinition[] }

export interface AuditEvent {
  id: string;
  hospital_id: string | null;
  actor_user_id: string | null;
  action: string;
  resource_type: string | null;
  resource_id: string | null;
  status: string;
  ip_address: string | null;
  user_agent: string | null;
  details: Record<string, unknown> | null;
  created_at: string;
}

export interface AuditPage {
  total: number;
  page: number;
  page_size: number;
  items: AuditEvent[];
}

export interface HealthStatus {
  status: string;
  service?: string;
  database?: string;
}

export interface ResearchSummary {
  [key: string]: unknown;
}

export interface ApiErrorBody { detail?: string | { msg?: string; loc?: unknown[] }[] }
