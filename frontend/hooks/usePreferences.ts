"use client";

import { useCallback, useEffect, useState } from "react";
import type { AudioFilter, Options, Preferences } from "@/types";

const STORAGE_KEY = "bicarakita.preferences";
const AUDIO_FILTERS: AudioFilter[] = ["none", "low-cut", "voice-clarity"];

export const DEFAULT_PREFERENCES: Preferences = {
  language: "",
  model: "",
  speakerNativeness: "",
  audioFilter: "none",
  maxRecordingSeconds: 60,
  autoAnalyze: false,
  confirmDelete: true,
};

function load(): Partial<Preferences> {
  try {
    return JSON.parse(window.localStorage.getItem(STORAGE_KEY) ?? "{}");
  } catch {
    return {};
  }
}

function save(preferences: Preferences) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(preferences));
  } catch {
    // Storage unavailable (private mode); settings still work for this session.
  }
}

/** Resolve stored preferences against the backend options, falling back to the first valid choice. */
function resolve(stored: Partial<Preferences>, options: Options | null): Preferences {
  const pick = (value: string | undefined, valid: string[]) =>
    value && valid.includes(value) ? value : valid[0] ?? "";
  const availableModels = options?.models.filter((m) => m.available).map((m) => m.id) ?? [];
  return {
    language: pick(stored.language, options?.languages.map((l) => l.value) ?? []),
    model: pick(stored.model, availableModels.length ? availableModels : options?.models.map((m) => m.id) ?? []),
    speakerNativeness: pick(stored.speakerNativeness, options?.speaker_types.map((s) => s.value) ?? []),
    audioFilter: AUDIO_FILTERS.includes(stored.audioFilter as AudioFilter)
      ? (stored.audioFilter as AudioFilter)
      : DEFAULT_PREFERENCES.audioFilter,
    maxRecordingSeconds:
      typeof stored.maxRecordingSeconds === "number" && stored.maxRecordingSeconds >= 0
        ? stored.maxRecordingSeconds
        : DEFAULT_PREFERENCES.maxRecordingSeconds,
    autoAnalyze: stored.autoAnalyze ?? DEFAULT_PREFERENCES.autoAnalyze,
    confirmDelete: stored.confirmDelete ?? DEFAULT_PREFERENCES.confirmDelete,
  };
}

export function usePreferences(options: Options | null) {
  const [preferences, setPreferences] = useState<Preferences>(DEFAULT_PREFERENCES);

  useEffect(() => {
    setPreferences(resolve(load(), options));
  }, [options]);

  const update = useCallback((patch: Partial<Preferences>) => {
    setPreferences((previous) => {
      const next = { ...previous, ...patch };
      save(next);
      return next;
    });
  }, []);

  return { preferences, update };
}
