"use client";

import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { Menu, X } from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { Sidebar } from "@/components/layout/Sidebar";
import { useI18n } from "@/lib/i18n";

interface AppShellProps {
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
  /** Chat layout: fills the viewport; the page manages its own scrolling area. */
  fullHeight?: boolean;
  children: React.ReactNode;
}

export function AppShell({ title, subtitle, actions, fullHeight = false, children }: AppShellProps) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const pathname = usePathname();
  const { t } = useI18n();

  useEffect(() => setMobileOpen(false), [pathname]);

  useEffect(() => {
    if (!mobileOpen) return;
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && setMobileOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [mobileOpen]);

  const menuButton = (
    <button
      type="button"
      onClick={() => setMobileOpen((open) => !open)}
      aria-label={mobileOpen ? t.common.closeMenu : t.common.openMenu}
      aria-expanded={mobileOpen}
      className="rounded-lg p-2 text-ink-soft hover:bg-brand-ice lg:hidden"
    >
      {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
    </button>
  );

  return (
    <div className={`flex bg-canvas ${fullHeight ? "h-[100dvh] overflow-hidden" : "min-h-screen"}`}>
      <div className="sticky top-0 hidden h-[100dvh] lg:block">
        <Sidebar />
      </div>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <button
            type="button"
            aria-label={t.common.closeMenu}
            className="absolute inset-0 bg-brand-navy/40 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <div className="relative h-full shadow-2xl">
            <Sidebar onNavigate={() => setMobileOpen(false)} />
          </div>
        </div>
      )}

      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        {fullHeight ? (
          <header className="flex h-14 shrink-0 items-center gap-2 border-b border-line bg-white/85 px-3 backdrop-blur sm:px-5">
            {menuButton}
            <h1 className="min-w-0 flex-1 truncate text-base font-semibold text-ink sm:text-lg">{title}</h1>
            {actions}
          </header>
        ) : (
          <header className="sticky top-0 z-30 border-b border-line bg-white/85 backdrop-blur">
            <div className="flex h-16 items-center gap-3 px-4 sm:px-6 lg:hidden">
              {menuButton}
              <Logo href="/workspace" />
            </div>
            <div className="flex flex-wrap items-center gap-3 px-4 py-4 sm:px-6 lg:px-8 lg:py-5">
              <div className="min-w-0 flex-1">
                <h1 className="text-xl font-bold text-ink sm:text-2xl">{title}</h1>
                {subtitle && <p className="mt-0.5 text-sm text-ink-soft">{subtitle}</p>}
              </div>
              {actions}
            </div>
          </header>
        )}
        <main className={fullHeight ? "flex min-h-0 flex-1 flex-col" : "flex-1 px-4 py-6 sm:px-6 lg:px-8"}>
          {children}
        </main>
      </div>
    </div>
  );
}
