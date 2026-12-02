"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { History, LogIn, LogOut, Mic, Settings, UserRound, type LucideIcon } from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { useAuth } from "@/contexts/AuthContext";
import { useI18n } from "@/lib/i18n";
import type { Dictionary } from "@/lib/i18n/ms";

interface MenuItem {
  icon: LucideIcon;
  label: (t: Dictionary) => string;
  href: string;
}

const MENU: MenuItem[] = [
  { icon: Mic, label: (t) => t.nav.chat, href: "/workspace" },
  { icon: History, label: (t) => t.nav.history, href: "/history" },
  { icon: Settings, label: (t) => t.nav.settings, href: "/settings" },
];

export function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  const { t } = useI18n();
  const { user, signOut } = useAuth();
  const name = (user?.user_metadata?.name as string | undefined) || user?.email;

  return (
    <aside className="flex h-full w-64 flex-col border-r border-line bg-white">
      <div className="flex h-16 items-center px-5">
        <Logo href="/workspace" onClick={onNavigate} />
      </div>

      <nav aria-label={t.nav.mainNavigation} className="flex-1 space-y-1 overflow-y-auto px-3 py-2">
        {MENU.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={onNavigate}
              aria-current={active ? "page" : undefined}
              className={`flex min-h-11 items-center gap-3 rounded-xl px-3.5 text-[15px] font-medium transition ${
                active
                  ? "bg-brand-gradient text-white shadow-glow"
                  : "text-ink-soft hover:bg-brand-ice hover:text-brand-navy"
              }`}
            >
              <Icon className="h-5 w-5 shrink-0" aria-hidden />
              {item.label(t)}
            </Link>
          );
        })}
      </nav>

      <div className="space-y-3 border-t border-line p-4">
        <LanguageSwitcher className="w-full justify-between" />
        <div className="flex items-center gap-3 rounded-xl bg-canvas px-3 py-2.5">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-grape-mist text-grape-royal">
            <UserRound className="h-5 w-5" aria-hidden />
          </span>
          <p className="min-w-0 flex-1 truncate text-sm font-medium text-ink">{name ?? t.nav.guest}</p>
          {user ? (
            <button
              type="button"
              onClick={() => void signOut()}
              title={t.nav.signOut}
              aria-label={t.nav.signOut}
              className="rounded-lg p-2 text-ink-muted hover:bg-white hover:text-error-ink"
            >
              <LogOut className="h-4 w-4" />
            </button>
          ) : (
            <Link
              href="/auth"
              onClick={onNavigate}
              title={t.nav.signIn}
              aria-label={t.nav.signIn}
              className="rounded-lg p-2 text-ink-muted hover:bg-white hover:text-brand-royal"
            >
              <LogIn className="h-4 w-4" />
            </Link>
          )}
        </div>
      </div>
    </aside>
  );
}
