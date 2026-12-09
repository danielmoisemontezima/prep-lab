import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { get, post, setUnauthorizedHandler, tokenStore } from "./api";
import type { User } from "./types";

interface AuthState {
  user: User | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (data: { username: string; full_name: string; password: string }) => Promise<void>;
  logout: () => void;
  refresh: () => Promise<void>;
  setXp: (xp: number) => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const logout = useCallback(() => {
    tokenStore.clear();
    setUser(null);
  }, []);

  const refresh = useCallback(async () => {
    if (!tokenStore.get()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      setUser(await get<User>("/auth/me"));
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null));
    refresh();
  }, [refresh]);

  const login = useCallback(async (username: string, password: string) => {
    const r = await post<{ access_token: string; user: User }>("/auth/login", { username, password });
    tokenStore.set(r.access_token);
    setUser(r.user);
  }, []);

  const register = useCallback(async (data: { username: string; full_name: string; password: string }) => {
    const r = await post<{ access_token: string; user: User }>("/auth/register", data);
    tokenStore.set(r.access_token);
    setUser(r.user);
  }, []);

  const setXp = useCallback((xp: number) => {
    setUser((u) => (u ? { ...u, xp } : u));
    // level info is recomputed server-side; fetch it lazily
    get<User>("/auth/me").then(setUser).catch(() => undefined);
  }, []);

  const value = useMemo(() => ({ user, loading, login, register, logout, refresh, setXp }), [user, loading, login, register, logout, refresh, setXp]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth outside AuthProvider");
  return ctx;
}

export const isStaff = (u: User | null) => !!u && (u.role === "teacher" || u.role === "admin");
