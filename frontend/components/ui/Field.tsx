"use client";

import { ChevronDown } from "lucide-react";

interface SelectProps {
  label: string;
  value: string | number;
  onChange: (value: string) => void;
  disabled?: boolean;
  id?: string;
  children: React.ReactNode;
}

export function Select({ label, value, onChange, disabled, id, children }: SelectProps) {
  return (
    <div className="relative w-full min-w-0">
      <select
        id={id}
        aria-label={label}
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
        className="field appearance-none truncate pr-10"
      >
        {children}
      </select>
      <ChevronDown className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted" aria-hidden />
    </div>
  );
}

export function Toggle({ checked, onChange, label }: { checked: boolean; onChange: (value: boolean) => void; label: string }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      onClick={() => onChange(!checked)}
      className={`relative h-7 w-12 shrink-0 rounded-full transition-colors ${checked ? "bg-brand-gradient" : "bg-slate-300"}`}
    >
      <span
        className={`absolute left-0 top-1 h-5 w-5 rounded-full bg-white shadow transition-transform ${
          checked ? "translate-x-6" : "translate-x-1"
        }`}
      />
    </button>
  );
}

export function Notice({
  tone,
  icon,
  title,
  children,
}: {
  tone: "info" | "success" | "error" | "warning";
  icon?: React.ReactNode;
  title?: string;
  children: React.ReactNode;
}) {
  const tones = {
    info: "border-brand-light bg-brand-ice text-brand-navy",
    success: "border-success/30 bg-success-soft text-success-ink",
    error: "border-error/30 bg-error-soft text-error-ink",
    warning: "border-warning/30 bg-warning-soft text-warning-ink",
  };
  return (
    <div role={tone === "error" ? "alert" : undefined} className={`flex gap-3 rounded-xl border px-4 py-3 text-sm ${tones[tone]}`}>
      {icon && <span className="mt-0.5 shrink-0">{icon}</span>}
      <div className="min-w-0 space-y-0.5">
        {title && <p className="font-semibold">{title}</p>}
        <div className="leading-relaxed">{children}</div>
      </div>
    </div>
  );
}
