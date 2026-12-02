"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { UiLanguage } from "@/types";
import { en } from "./en";
import { ms, type Dictionary } from "./ms";

const STORAGE_KEY = "bicarakita.uiLanguage";
export const DEFAULT_UI_LANGUAGE: UiLanguage = "ms";
export const UI_LANGUAGES: UiLanguage[] = ["ms", "en"];

const DICTIONARIES: Record<UiLanguage, Dictionary> = { ms, en };
const LOCALES: Record<UiLanguage, string> = { ms: "ms-MY", en: "en-GB" };

interface I18nContextValue {
  language: UiLanguage;
  setLanguage: (language: UiLanguage) => void;
  t: Dictionary;
  /** BCP 47 locale for dates and numbers. */
  locale: string;
}

const I18nContext = createContext<I18nContextValue | null>(null);

function isUiLanguage(value: unknown): value is UiLanguage {
  return value === "ms" || value === "en";
}

function readStored(): UiLanguage | null {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    return isUiLanguage(stored) ? stored : null;
  } catch {
    return null;
  }
}

/** Interface language only. It never changes the assessed language, which is always Bahasa Melayu. */
export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [language, setLanguageState] = useState<UiLanguage>(DEFAULT_UI_LANGUAGE);

  useEffect(() => {
    const stored = readStored();
    if (stored) setLanguageState(stored);
  }, []);

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  const setLanguage = useCallback((next: UiLanguage) => {
    setLanguageState(next);
    try {
      window.localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // Storage unavailable (private mode): the choice still applies for this session.
    }
  }, []);

  const value = useMemo(
    () => ({ language, setLanguage, t: DICTIONARIES[language], locale: LOCALES[language] }),
    [language, setLanguage],
  );

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nContextValue {
  const context = useContext(I18nContext);
  if (!context) throw new Error("useI18n must be used within I18nProvider");
  return context;
}
