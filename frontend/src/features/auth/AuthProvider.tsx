import { createContext, useContext, useMemo, useSyncExternalStore } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { getSession, setSession, setProfile, subscribeSession } from '../../lib/auth-store';
import { getCurrentUser, loginRequest, revokeSession } from './auth-api';
import type { UserProfile } from '../../types/api';

interface AuthContextValue {
  profile: UserProfile | null;
  authenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}
const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const queryClient = useQueryClient();
  const session = useSyncExternalStore(subscribeSession, getSession, getSession);
  const value = useMemo<AuthContextValue>(() => ({
    profile: session?.profile ?? null,
    authenticated: Boolean(session?.accessToken && session.profile),
    async login(email, password) {
      queryClient.clear();
      const tokens = await loginRequest(email, password);
      setSession({ accessToken: tokens.access_token, refreshToken: tokens.refresh_token, profile: null });
      try {
        const profile = await getCurrentUser();
        setProfile(profile);
      } catch (error) {
        setSession(null);
        throw error;
      }
    },
    async logout() {
      const current = getSession();
      setSession(null);
      queryClient.clear();
      if (current?.refreshToken) await revokeSession(current.refreshToken);
    },
  }), [queryClient, session]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used inside AuthProvider');
  return value;
}
