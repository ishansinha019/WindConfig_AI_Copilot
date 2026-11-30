import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { LogOut, Wind } from "lucide-react";

import { HealthStatus } from "./components/HealthStatus";
import { ThemeToggle } from "./components/ThemeToggle";
import { Button } from "./components/ui/button";
import { Toaster } from "./components/ui/sonner";
import { useAuth } from "./context/auth-context";
import homepageBg from "./images/contractpage.jpg";
import { ROLE_META } from "./lib/auth";
import { AvConfigWizardPage } from "./pages/AvConfigWizardPage";
import { ContractDetailPage } from "./pages/ContractDetailPage";
import { HomePage } from "./pages/HomePage";
import { LoginPage } from "./pages/LoginPage";

function ProtectedLayout() {
  const { user, isAuthenticated, logout } = useAuth();
  const location = useLocation();

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  const roleMeta = ROLE_META[user.role];

  return (
    <main
      className="relative min-h-screen bg-slate-950 bg-cover bg-center bg-fixed text-foreground"
      style={{ backgroundImage: `url(${homepageBg})` }}
    >
      <div
        className="pointer-events-none fixed inset-0 bg-slate-950/30"
        aria-hidden="true"
      />

      <header className="relative z-10 border-b border-border/80 bg-card/90 shadow-sm backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-6 py-4 sm:flex-row sm:items-center sm:justify-between">
          <Link to="/" className="flex items-center gap-3 text-sm font-semibold text-primary">
            <span className="flex h-10 w-10 items-center justify-center rounded-md bg-muted">
              <Wind className="h-5 w-5" aria-hidden="true" />
            </span>
            <span>
              <span className="block text-base text-foreground">WindConfig</span>
              <span className="block text-xs font-normal text-muted-foreground">
                Wind farm contracts
              </span>
            </span>
          </Link>
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-2 rounded-md border border-border/80 bg-background/80 px-2.5 py-1 text-xs">
              <span className="font-medium text-foreground">{user.name}</span>
              <span
                className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${roleMeta.badgeClass}`}
              >
                {roleMeta.label}
              </span>
            </div>
            <HealthStatus />
            <ThemeToggle />
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={logout}
              className="h-8 gap-1.5 text-xs"
              aria-label="Sign out"
            >
              <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
              Sign out
            </Button>
          </div>
        </div>
      </header>

      <section className="relative z-10 mx-auto max-w-7xl px-6 py-8">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/contracts/:contractId" element={<ContractDetailPage />} />
          <Route
            path="/contracts/:contractId/configurations/new"
            element={<AvConfigWizardPage />}
          />
          <Route
            path="/contracts/:contractId/configurations/:configId"
            element={<AvConfigWizardPage />}
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </section>
    </main>
  );
}

export function App() {
  return (
    <>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/*" element={<ProtectedLayout />} />
      </Routes>
      <Toaster />
    </>
  );
}
