export type UserRole = "viewer" | "configurator" | "publisher" | "admin";

export type AuthUser = {
  email: string;
  name: string;
  role: UserRole;
  token: string;
};

const AUTH_STORAGE_KEY = "windconfig_auth_user";

const ROLE_RANK: Record<UserRole, number> = {
  viewer: 0,
  configurator: 1,
  publisher: 2,
  admin: 3,
};

export function hasRole(userRole: UserRole | undefined | null, minRole: UserRole): boolean {
  if (!userRole) return false;
  return ROLE_RANK[userRole] >= ROLE_RANK[minRole];
}

export function getStoredAuth(): AuthUser | null {
  try {
    const raw = localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<AuthUser>;
    if (!parsed.token || !parsed.email || !parsed.role || !parsed.name) return null;
    if (!(parsed.role in ROLE_RANK)) return null;
    return parsed as AuthUser;
  } catch {
    return null;
  }
}

export function setStoredAuth(user: AuthUser): void {
  localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(user));
}

export function clearStoredAuth(): void {
  localStorage.removeItem(AUTH_STORAGE_KEY);
}

export function getAuthToken(): string | null {
  return getStoredAuth()?.token ?? null;
}

export const ROLE_META: Record<
  UserRole,
  { label: string; badgeClass: string; summary: string }
> = {
  viewer: {
    label: "Viewer",
    badgeClass: "bg-slate-500/15 text-slate-700 dark:text-slate-300 border-slate-400/30",
    summary: "Browse contracts, inspect configs & ask AI",
  },
  configurator: {
    label: "Configurator",
    badgeClass: "bg-sky-500/15 text-sky-700 dark:text-sky-300 border-sky-400/30",
    summary: "Create configs, save drafts & run AI readiness",
  },
  publisher: {
    label: "Publisher",
    badgeClass: "bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-400/30",
    summary: "All configurator access + publish configurations",
  },
  admin: {
    label: "Admin",
    badgeClass: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-400/30",
    summary: "Full access including clone & delete",
  },
};
