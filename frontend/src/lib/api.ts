import { getSession, setSession } from './auth-store';
import type { ApiErrorBody, TokenResponse } from '../types/api';

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/$/, '');

export class ApiError extends Error {
  constructor(public status: number, message: string, public body?: unknown) {
    super(message);
    this.name = 'ApiError';
  }
}

let refreshInFlight: Promise<boolean> | null = null;

function errorMessage(body: ApiErrorBody, status: number) {
  if (typeof body.detail === 'string') return body.detail;
  if (Array.isArray(body.detail)) return body.detail.map((e) => e.msg || 'Invalid value').join(', ');
  return `Request failed (${status})`;
}

async function parseResponse<T>(response: Response): Promise<T> {
  const text = await response.text();
  let body: ApiErrorBody | undefined;
  try { body = text ? JSON.parse(text) as ApiErrorBody : undefined; } catch { body = { detail: text.slice(0, 300) || response.statusText }; }
  if (!response.ok) throw new ApiError(response.status, errorMessage(body || {}, response.status), body);
  return body as T;
}

async function rotateRefreshToken(): Promise<boolean> {
  const current = getSession();
  if (!current?.refreshToken) return false;
  if (!refreshInFlight) {
    refreshInFlight = fetch(`${API_BASE}/auth/refresh`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: current.refreshToken }),
    }).then(async (response) => {
      if (!response.ok) return false;
      const next = await response.json() as TokenResponse;
      setSession({ ...current, accessToken: next.access_token, refreshToken: next.refresh_token });
      return true;
    }).catch(() => false).finally(() => { refreshInFlight = null; });
  }
  const refreshed = await refreshInFlight;
  if (!refreshed) setSession(null);
  return refreshed;
}

export async function apiRequest<T>(path: string, init: RequestInit = {}, allowRefresh = true): Promise<T> {
  const session = getSession();
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type', 'application/json');
  if (session?.accessToken) headers.set('Authorization', `Bearer ${session.accessToken}`);
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  const isAuthTransport = ['/auth/login', '/auth/refresh', '/auth/logout'].includes(path);
  if (response.status === 401 && allowRefresh && session?.refreshToken && !isAuthTransport) {
    if (await rotateRefreshToken()) return apiRequest<T>(path, init, false);
    throw new ApiError(401, 'Your session expired. Please sign in again.');
  }
  return parseResponse<T>(response);
}

export const api = {
  get: <T>(path: string) => apiRequest<T>(path),
  post: <T>(path: string, body?: unknown) => apiRequest<T>(path, { method: 'POST', body: JSON.stringify(body ?? {}) }),
  patch: <T>(path: string, body: unknown) => apiRequest<T>(path, { method: 'PATCH', body: JSON.stringify(body) }),
};

export function formatApiError(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof TypeError) return 'Cannot reach the API. Check that FastAPI is running.';
  return 'An unexpected error occurred.';
}
