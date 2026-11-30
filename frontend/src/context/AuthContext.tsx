import { useCallback, useEffect, useMemo, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";

import { loginWithGoogleToken, loginWithPassword, type LoginResponse } from "@/lib/api";
import {
  clearStoredAuth,
  getStoredAuth,
  hasRole,
  setStoredAuth,
  type AuthUser,
  type UserRole,
} from "@/lib/auth";
import { AuthContext, type AuthContextValue } from "./auth-context";

function toAuthUser(res: LoginResponse): AuthUser {
  return {
    email: res.email,
    name: res.name,
    role: res.role,
    token: res.access_token,
  };
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(() => getStoredAuth());
  const queryClient = useQueryClient();

  const logout = useCallback(() => {
    clearStoredAuth();
    setUser(null);
    queryClient.clear();
  }, [queryClient]);

  useEffect(() => {
    const onUnauthorized = () => {
      logout();
    };
    window.addEventListener("windconfig:unauthorized", onUnauthorized);
    return () => window.removeEventListener("windconfig:unauthorized", onUnauthorized);
  }, [logout]);

  const applyLogin = useCallback(
    (res: LoginResponse): AuthUser => {
      const authUser = toAuthUser(res);
      setStoredAuth(authUser);
      setUser(authUser);
      queryClient.clear();
      return authUser;
    },
    [queryClient],
  );

  const loginWithEmail = useCallback(
    async (email: string, password: string) => {
      const res = await loginWithPassword(email, password);
      return applyLogin(res);
    },
    [applyLogin],
  );

  const loginWithGoogle = useCallback(
    async (idToken: string) => {
      const res = await loginWithGoogleToken(idToken);
      return applyLogin(res);
    },
    [applyLogin],
  );

  const can = useCallback(
    (minRole: UserRole) => hasRole(user?.role, minRole),
    [user?.role],
  );

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isAuthenticated: user !== null,
      loginWithEmail,
      loginWithGoogle,
      logout,
      can,
    }),
    [user, loginWithEmail, loginWithGoogle, logout, can],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
