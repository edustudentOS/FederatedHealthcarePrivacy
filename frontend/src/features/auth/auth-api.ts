import { api } from '../../lib/api';
import type { TokenResponse, UserProfile } from '../../types/api';

export async function loginRequest(email: string, password: string) {
  return api.post<TokenResponse>('/auth/login', { email, password });
}

export function getCurrentUser() {
  return api.get<UserProfile>('/auth/me');
}

export function revokeSession(refreshToken: string) {
  return api.post<{ message: string }>('/auth/logout', { refresh_token: refreshToken });
}
