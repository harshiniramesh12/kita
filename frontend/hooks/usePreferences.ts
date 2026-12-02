"use client";

import { useCallback, useEffect, useState } from "react";
import type { AudioFilter, Options, Preferences } from "@/types";

const STORAGE_KEY = "bicarakita.preferences";
const AUDIO_FILTERS: AudioFilter[] = ["none", "low-cut", "voice-clarity"];

export const DEFAULT_PREFERENCES: Preferences = {
  model: "",
  audioFilter: "none",
  maxRecordingSeconds: 30,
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

/** Resolve stored preferences against the backend options. Older stored keys
 * (language, speakerNativeness, autoAnalyze) are ignored and dropped on the next save. */
function resolve(stored: Partial<Preferences>, options: Options | null): Preferences {
  const available = options?.models.filter((model) => model.available).map((model) => model.id) ?? [];
  const models = available.length ? available : options?.models.map((model) => model.id) ?? [];
  return {
    model: stored.model && models.includes(stored.model) ? stored.model : models[0] ?? "",
    audioFilter: AUDIO_FILTERS.includes(stored.audioFilter as AudioFilter)
      ? (stored.audioFilter as AudioFilter)
      : DEFAULT_PREFERENCES.audioFilter,
    maxRecordingSeconds:
      typeof stored.maxRecordingSeconds === "number" && stored.maxRecordingSeconds >= 0
        ? stored.maxRecordingSeconds
        : DEFAULT_PREFERENCES.maxRecordingSeconds,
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
