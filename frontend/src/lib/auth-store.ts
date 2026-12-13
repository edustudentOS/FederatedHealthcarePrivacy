import type { UserProfile } from '../types/api';

export interface SessionState {
  accessToken: string;
  refreshToken: string;
  profile: UserProfile | null;
}

let state: SessionState | null = null;
const listeners = new Set<() => void>();

export function getSession() { return state; }
export function subscribeSession(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
export function setSession(next: SessionState | null) {
  state = next;
  listeners.forEach((listener) => listener());
}

export function setProfile(profile: UserProfile) {
  if (state) setSession({ ...state, profile });
}
