import { createContext, useContext } from "react";

import type { AuthUser, UserRole } from "@/lib/auth";

export type AuthContextValue = {
  user: AuthUser | null;
  isAuthenticated: boolean;
  loginWithEmail: (email: string, password: string) => Promise<AuthUser>;
  loginWithGoogle: (idToken: string) => Promise<AuthUser>;
  logout: () => void;
  can: (minRole: UserRole) => boolean;
};

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
