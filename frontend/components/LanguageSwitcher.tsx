"use client";

import { Check, Languages } from "lucide-react";
import { UI_LANGUAGES, useI18n } from "@/lib/i18n";
import type { UiLanguage } from "@/types";

const SHORT: Record<UiLanguage, string> = { ms: "BM", en: "EN" };

/** Compact segmented control (BM / EN) for headers and the sidebar. */
export function LanguageSwitcher({ className = "" }: { className?: string }) {
  const { language, setLanguage, t } = useI18n();
  return (
    <div
      role="radiogroup"
      aria-label={t.common.interfaceLanguage}
      className={`inline-flex items-center gap-1 rounded-xl border border-line bg-white p-1 ${className}`}
    >
      <Languages className="ml-1.5 h-4 w-4 text-ink-muted" aria-hidden />
      {UI_LANGUAGES.map((code) => {
        const active = code === language;
        return (
          <button
            key={code}
            type="button"
            role="radio"
            aria-checked={active}
            title={t.common.languageNames[code]}
            onClick={() => setLanguage(code)}
            className={`min-h-8 rounded-lg px-2.5 text-sm font-semibold transition ${
              active ? "bg-brand-gradient text-white shadow-sm" : "text-ink-soft hover:bg-brand-ice hover:text-brand-navy"
            }`}
          >
            <span aria-hidden>{SHORT[code]}</span>
            <span className="sr-only">{t.common.languageNames[code]}</span>
          </button>
        );
      })}
    </div>
  );
}

/** Large option cards for the welcome page and Settings. */
export function LanguageCards() {
  const { language, setLanguage, t } = useI18n();
  return (
    <div role="radiogroup" aria-label={t.common.interfaceLanguage} className="grid gap-3 sm:grid-cols-2">
      {UI_LANGUAGES.map((code) => {
        const active = code === language;
        return (
          <button
            key={code}
            type="button"
            role="radio"
            aria-checked={active}
            onClick={() => setLanguage(code)}
            className={`flex min-h-14 items-center justify-between gap-3 rounded-xl border-2 px-4 py-3 text-left transition ${
              active
                ? "border-grape-royal bg-grape-mist text-grape-deep"
                : "border-line bg-white text-ink hover:border-brand-sky hover:bg-brand-ice"
            }`}
          >
            <span>
              <span className="block font-semibold">{t.common.languageNames[code]}</span>
              <span className="block text-xs text-ink-soft">{SHORT[code]}</span>
            </span>
            <span
              className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2 ${
                active ? "border-grape-royal bg-grape-royal text-white" : "border-line"
              }`}
              aria-hidden
            >
              {active && <Check className="h-3.5 w-3.5" />}
            </span>
          </button>
        );
      })}
    </div>
  );
}
