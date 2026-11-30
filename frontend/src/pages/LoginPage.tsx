import { useEffect, useRef, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { Eye, Lock, Mail, ShieldCheck, Sliders, UploadCloud, Wind } from "lucide-react";
import { toast } from "sonner";

import { ThemeToggle } from "@/components/ThemeToggle";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/context/auth-context";
import loginBg from "@/images/homepage.png";
import { ROLE_META, type UserRole } from "@/lib/auth";

const DEMO_ACCOUNTS: Array<{
  role: UserRole;
  email: string;
  password: string;
  icon: typeof Eye;
}> = [
  { role: "viewer", email: "viewer@windconfig.demo", password: "view123", icon: Eye },
  { role: "configurator", email: "configurator@windconfig.demo", password: "conf123", icon: Sliders },
  { role: "publisher", email: "publisher@windconfig.demo", password: "pub123", icon: UploadCloud },
  { role: "admin", email: "admin@windconfig.demo", password: "admin123", icon: ShieldCheck },
];

const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined;

declare global {
  interface Window {
    google?: {
      accounts: {
        id: {
          initialize: (config: {
            client_id: string;
            callback: (response: { credential: string }) => void;
          }) => void;
          renderButton: (element: HTMLElement, options: Record<string, unknown>) => void;
        };
      };
    };
  }
}

export function LoginPage() {
  const { isAuthenticated, loginWithEmail, loginWithGoogle } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? "/";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [activeDemoRole, setActiveDemoRole] = useState<UserRole | null>(null);
  const googleButtonRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!googleClientId || !googleButtonRef.current) return;

    const initGoogle = () => {
      if (!window.google || !googleButtonRef.current) return;
      window.google.accounts.id.initialize({
        client_id: googleClientId,
        callback: async ({ credential }) => {
          try {
            setSubmitting(true);
            const user = await loginWithGoogle(credential);
            toast.success(`Signed in as ${user.name} (${user.role})`);
            navigate(from, { replace: true });
          } catch (err) {
            toast.error(err instanceof Error ? err.message : "Google sign-in failed");
          } finally {
            setSubmitting(false);
          }
        },
      });
      window.google.accounts.id.renderButton(googleButtonRef.current, {
        theme: "outline",
        size: "large",
        width: 360,
        text: "continue_with",
      });
    };

    if (window.google) {
      initGoogle();
      return;
    }

    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.defer = true;
    script.onload = initGoogle;
    document.head.appendChild(script);
  }, [from, loginWithGoogle, navigate]);

  if (isAuthenticated) {
    return <Navigate to={from} replace />;
  }

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!email.trim() || !password) {
      toast.error("Enter email and password");
      return;
    }
    try {
      setSubmitting(true);
      const user = await loginWithEmail(email.trim(), password);
      toast.success(`Signed in as ${user.name} (${user.role})`);
      navigate(from, { replace: true });
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Sign-in failed");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemoLogin = async (account: (typeof DEMO_ACCOUNTS)[number]) => {
    try {
      setActiveDemoRole(account.role);
      setSubmitting(true);
      const user = await loginWithEmail(account.email, account.password);
      toast.success(`Signed in as ${user.name} (${ROLE_META[user.role].label})`);
      navigate(from, { replace: true });
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Demo login failed");
    } finally {
      setSubmitting(false);
      setActiveDemoRole(null);
    }
  };

  return (
    <main
      className="relative flex min-h-screen flex-col justify-between bg-slate-950 bg-cover bg-center bg-fixed px-4 py-6 text-foreground sm:px-8"
      style={{ backgroundImage: `url(${loginBg})` }}
    >
      <div
        className="pointer-events-none fixed inset-0 bg-gradient-to-b from-slate-950/55 via-slate-950/35 to-slate-950/70"
        aria-hidden="true"
      />

      <header className="relative z-10 mx-auto flex w-full max-w-6xl items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-lg border border-white/20 bg-white/15 text-white backdrop-blur-md">
            <Wind className="h-5 w-5" aria-hidden="true" />
          </span>
          <div className="text-white">
            <span className="block text-base font-semibold tracking-tight">WindConfig AI Copilot</span>
            <span className="block text-xs text-white/75">
              IEC 61400-26 Availability & Contract Governance
            </span>
          </div>
        </div>
        <ThemeToggle />
      </header>

      <section className="relative z-10 mx-auto my-8 grid w-full max-w-5xl gap-8 lg:grid-cols-[1.05fr_1fr] lg:items-center">
        <div className="space-y-5 text-white">
          <span className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-white/10 px-3 py-1 text-xs font-medium backdrop-blur-md">
            Role-Based Access Control • JWT + OAuth2
          </span>
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Configure wind farm availability with deterministic guardrails.
          </h1>
          <p className="max-w-lg text-sm leading-relaxed text-white/85">
            Sign in with a role below to see how permissions shape the workflow — from read-only
            contract inspection to draft authoring, publishing, and fleet-wide administration.
          </p>
          <div className="grid grid-cols-2 gap-3 pt-2 text-xs text-white/85 sm:max-w-md">
            <div className="rounded-lg border border-white/15 bg-white/10 p-3 backdrop-blur-md">
              <p className="font-semibold text-white">Stateless JWT</p>
              <p className="mt-0.5 text-white/75">HS256 bearer tokens with role hierarchy claims</p>
            </div>
            <div className="rounded-lg border border-white/15 bg-white/10 p-3 backdrop-blur-md">
              <p className="font-semibold text-white">Scoped Actions</p>
              <p className="mt-0.5 text-white/75">API + UI enforce Viewer → Admin permissions</p>
            </div>
          </div>
        </div>

        <div className="rounded-2xl border border-white/25 bg-background/80 p-6 shadow-2xl backdrop-blur-xl sm:p-7">
          <div className="space-y-1">
            <h2 className="text-xl font-semibold tracking-tight">Sign in</h2>
            <p className="text-xs text-muted-foreground">
              Pick a demo role for instant access, or sign in with credentials.
            </p>
          </div>

          <div className="mt-5 space-y-2">
            <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
              One-Click Demo Roles
            </p>
            <div className="grid grid-cols-2 gap-2">
              {DEMO_ACCOUNTS.map((account) => {
                const meta = ROLE_META[account.role];
                const Icon = account.icon;
                const isLoading = submitting && activeDemoRole === account.role;
                return (
                  <button
                    key={account.role}
                    type="button"
                    disabled={submitting}
                    onClick={() => handleDemoLogin(account)}
                    className="group flex flex-col items-start gap-1 rounded-xl border border-border/80 bg-card/70 p-3 text-left transition hover:border-primary/60 hover:bg-accent/70 disabled:opacity-50"
                  >
                    <div className="flex w-full items-center justify-between">
                      <span className="flex items-center gap-1.5 text-xs font-semibold">
                        <Icon className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
                        {isLoading ? "Signing in..." : meta.label}
                      </span>
                      <span
                        className={`rounded-full border px-1.5 py-0.5 text-[10px] font-medium ${meta.badgeClass}`}
                      >
                        {account.role}
                      </span>
                    </div>
                    <p className="line-clamp-2 text-[11px] leading-snug text-muted-foreground">
                      {meta.summary}
                    </p>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="my-5 flex items-center gap-3">
            <div className="h-px flex-1 bg-border" />
            <span className="text-[11px] uppercase tracking-wider text-muted-foreground">
              Or email &amp; Google
            </span>
            <div className="h-px flex-1 bg-border" />
          </div>

          {googleClientId ? (
            <div ref={googleButtonRef} className="mb-4 flex justify-center" />
          ) : (
            <Button
              type="button"
              variant="outline"
              className="mb-4 w-full gap-2 bg-card/70"
              disabled={submitting}
              onClick={() =>
                toast.info(
                  "Google OAuth is wired at /api/v1/auth/google — set VITE_GOOGLE_CLIENT_ID & GOOGLE_CLIENT_ID to enable live Google Sign-In.",
                )
              }
            >
              <svg className="h-4 w-4" viewBox="0 0 24 24" aria-hidden="true">
                <path
                  fill="currentColor"
                  d="M21.35 11.1h-9.17v2.73h6.51c-.33 3.81-3.5 5.44-6.5 5.44C8.36 19.27 5 16.25 5 12c0-4.1 3.2-7.27 7.2-7.27 3.09 0 4.9 1.97 4.9 1.97L19 4.72S16.56 2 12.1 2C6.42 2 2.03 6.8 2.03 12c0 5.05 4.13 10 10.22 10 5.35 0 9.25-3.67 9.25-9.09 0-1.15-.15-1.81-.15-1.81Z"
                />
              </svg>
              Continue with Google
            </Button>
          )}

          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="space-y-1.5">
              <Label htmlFor="login-email" className="text-xs">
                Email
              </Label>
              <div className="relative">
                <Mail className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  id="login-email"
                  type="email"
                  placeholder="configurator@windconfig.demo"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="bg-card/80 pl-9"
                  autoComplete="email"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="login-password" className="text-xs">
                Password
              </Label>
              <div className="relative">
                <Lock className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  id="login-password"
                  type="password"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="bg-card/80 pl-9"
                  autoComplete="current-password"
                />
              </div>
            </div>

            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting && !activeDemoRole ? "Signing in..." : "Sign in with Email"}
            </Button>
          </form>
        </div>
      </section>

      <footer className="relative z-10 mx-auto w-full max-w-6xl text-center text-xs text-white/70">
        All contracts, wind farms, and demo credentials are synthetic.
      </footer>
    </main>
  );
}
