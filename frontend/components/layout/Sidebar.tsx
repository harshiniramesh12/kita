"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, MessageSquare, Settings, type LucideIcon } from "lucide-react";

interface MenuItem {
  icon: LucideIcon;
  label: string;
  href: string;
}

const menuItems: MenuItem[] = [
  { icon: MessageSquare, label: "Chat", href: "/chats" },
  { icon: BarChart3, label: "Insights", href: "/insights" },
];

const footerItems: MenuItem[] = [{ icon: Settings, label: "Settings", href: "/settings" }];

function NavLink({ item, onNavigate }: { item: MenuItem; onNavigate?: () => void }) {
  const pathname = usePathname();
  const Icon = item.icon;
  const isActive = pathname === item.href;
  return (
    <Link
      href={item.href}
      onClick={onNavigate}
      className={`flex items-center gap-2.5 rounded-md px-3 py-2 text-sm transition-colors ${
        isActive ? "bg-neutral-800 text-white" : "text-neutral-300 hover:bg-neutral-900 hover:text-white"
      }`}
    >
      <Icon className="h-4 w-4 shrink-0" />
      {item.label}
    </Link>
  );
}

export function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <aside className="flex h-full w-52 flex-col border-r border-neutral-800 bg-black">
      <div className="flex h-12 items-center border-b border-neutral-800 px-4">
        <Link href="/chats" onClick={onNavigate} className="text-base font-bold tracking-tight text-white">
          BicaraKita
        </Link>
      </div>
      <nav className="flex-1 space-y-0.5 p-2">
        {menuItems.map((item) => (
          <NavLink key={item.href} item={item} onNavigate={onNavigate} />
        ))}
      </nav>
      <div className="border-t border-neutral-800 p-2">
        {footerItems.map((item) => (
          <NavLink key={item.href} item={item} onNavigate={onNavigate} />
        ))}
      </div>
    </aside>
  );
}
