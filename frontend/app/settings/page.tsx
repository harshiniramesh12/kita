"use client";

import { useCallback, useEffect, useState } from "react";
import { Eye, EyeOff, KeyRound, Loader2, RefreshCw, Trash2 } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Selectors } from "@/components/chat/Selectors";
import { Select, Toggle, controlClass } from "@/components/ui/Field";
import { useOptions } from "@/hooks/useOptions";
import { usePreferences } from "@/hooks/usePreferences";
import { API_BASE_URL, apiKeysApi, errorMessage, healthApi } from "@/lib/api";
import type { ApiKeyStatus, AudioFilter } from "@/types";

type Health = { state: "checking" } | { state: "ok"; database: string } | { state: "error"; message: string };

const AUDIO_FILTERS: { value: AudioFilter; label: string }[] = [
  { value: "none", label: "No filter" },
  { value: "low-cut", label: "Low-cut (reduce rumble)" },
  { value: "voice-clarity", label: "Voice clarity" },
];

const RECORDING_LIMITS = [30, 60, 120, 300, 0];

function limitLabel(seconds: number) {
  if (seconds === 0) return "No limit";
  return seconds < 60 ? `${seconds} seconds` : `${seconds / 60} minute${seconds === 60 ? "" : "s"}`;
}

function Card({ title, description, children }: { title: string; description?: string; children: React.ReactNode }) {
  return (
    <section className="space-y-3 rounded-lg border border-neutral-800 p-4">
      <div>
        <h2 className="text-sm font-semibold text-white">{title}</h2>
        {description && <p className="text-xs text-neutral-400">{description}</p>}
      </div>
      {children}
    </section>
  );
}

function Row({ label, hint, children }: { label: string; hint?: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1.5 border-t border-neutral-900 pt-3 first:border-t-0 first:pt-0 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
      <div className="min-w-0">
        <p className="text-sm text-neutral-100">{label}</p>
        {hint && <p className="text-xs text-neutral-500">{hint}</p>}
      </div>
      <div className="sm:w-56 sm:shrink-0 sm:[&>*]:ml-auto">{children}</div>
    </div>
  );
}

function ApiKeyRow({ status, onChanged }: { status: ApiKeyStatus; onChanged: () => Promise<void> }) {
  const [value, setValue] = useState("");
  const [visible, setVisible] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async (action: () => Promise<unknown>) => {
    setBusy(true);
    setError(null);
    try {
      await action();
      setValue("");
      await onChanged();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const statusText = !status.configured
    ? "Not set"
    : status.source === "database"
      ? `Saved ${status.hint ?? ""}`
      : `From .env ${status.hint ?? ""}`;

  return (
    <div className="space-y-1.5 border-t border-neutral-900 pt-3 first:border-t-0 first:pt-0">
      <div className="flex items-center justify-between gap-2">
        <p className="flex items-center gap-1.5 text-sm text-neutral-100">
          <KeyRound className="h-3.5 w-3.5 text-neutral-500" />
          {status.label}
        </p>
        <span
          className={`rounded px-1.5 py-px font-mono text-[11px] ${
            status.configured ? "bg-success/15 text-success" : "bg-neutral-800 text-neutral-400"
          }`}
        >
          {statusText}
        </span>
      </div>
      <form
        className="flex gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          if (value.trim()) void run(() => apiKeysApi.save(status.provider, value.trim()));
        }}
      >
        <div className="relative min-w-0 flex-1">
          <input
            type={visible ? "text" : "password"}
            value={value}
            onChange={(event) => setValue(event.target.value)}
            placeholder={status.configured ? "Enter a new key to replace" : `Paste your ${status.label} API key`}
            autoComplete="off"
            spellCheck={false}
            className={`${controlClass} pr-8 font-mono`}
          />
          <button
            type="button"
            onClick={() => setVisible((shown) => !shown)}
            aria-label={visible ? "Hide key" : "Show key"}
            className="absolute right-2 top-1/2 -translate-y-1/2 text-neutral-500 hover:text-neutral-200"
          >
            {visible ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
          </button>
        </div>
        <button
          type="submit"
          disabled={busy || value.trim().length < 8}
          className="flex items-center gap-1 rounded-md bg-secondary px-3 text-xs font-semibold text-primary-dark hover:bg-secondary-light disabled:cursor-not-allowed disabled:opacity-50"
        >
          {busy && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
          Save
        </button>
        {status.source === "database" && (
          <button
            type="button"
            disabled={busy}
            onClick={() => void run(() => apiKeysApi.delete(status.provider))}
            aria-label={`Remove ${status.label} key`}
            title="Remove saved key"
            className="rounded-md border border-neutral-700 px-2 text-neutral-400 hover:border-red-500/60 hover:text-red-400 disabled:opacity-40"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        )}
      </form>
      {error && <p className="text-xs text-red-300">{error}</p>}
    </div>
  );
}

export default function SettingsPage() {
  const { options, error: optionsError, reload: reloadOptions } = useOptions();
  const { preferences, update } = usePreferences(options);
  const [health, setHealth] = useState<Health>({ state: "checking" });
  const [keys, setKeys] = useState<ApiKeyStatus[] | null>(null);
  const [keysError, setKeysError] = useState<string | null>(null);

  const loadKeys = useCallback(async () => {
    try {
      setKeys(await apiKeysApi.list());
      setKeysError(null);
    } catch (err) {
      setKeysError(errorMessage(err));
    }
  }, []);

  useEffect(() => {
    healthApi
      .get()
      .then((data) => setHealth({ state: "ok", database: data.database }))
      .catch((err) => setHealth({ state: "error", message: errorMessage(err) }));
    void loadKeys();
  }, [loadKeys]);

  const onKeyChanged = async () => {
    await Promise.all([loadKeys(), reloadOptions()]);
  };

  const [refreshing, setRefreshing] = useState(false);
  const refreshModels = async () => {
    setRefreshing(true);
    await reloadOptions(true);
    setRefreshing(false);
  };

  const audioModels = options?.models.filter((model) => model.assesses_audio).length ?? 0;
  const transcriptModels = (options?.models.length ?? 0) - audioModels;

  return (
    <AppShell title="Settings">
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-4">
        <div className="mx-auto max-w-2xl space-y-4">
          <Card
            title="API keys"
            description="Stored encrypted in the database. Only the last 4 characters are ever shown. A saved key overrides the backend .env."
          >
            {keysError && <p className="text-xs text-red-300">Could not load keys: {keysError}</p>}
            {!keys && !keysError && <p className="text-xs text-neutral-500">Loading…</p>}
            {keys?.map((status) => <ApiKeyRow key={status.provider} status={status} onChanged={onKeyChanged} />)}
            <div className="flex items-center justify-between gap-2 border-t border-neutral-900 pt-3">
              <p className="text-xs text-neutral-400">
                {options
                  ? `${audioModels} audio model${audioModels === 1 ? "" : "s"} and ${transcriptModels} Whisper + text model${transcriptModels === 1 ? "" : "s"} available for your keys.`
                  : "Checking which models your keys can use…"}
              </p>
              <button
                type="button"
                onClick={() => void refreshModels()}
                disabled={refreshing}
                className="flex shrink-0 items-center gap-1 rounded-md border border-neutral-700 px-2 py-1 text-xs text-neutral-200 hover:border-neutral-500 disabled:opacity-50"
              >
                <RefreshCw className={`h-3 w-3 ${refreshing ? "animate-spin" : ""}`} />
                {refreshing ? "Checking…" : "Refresh models"}
              </button>
            </div>
            {options?.provider_errors.map((error) => (
              <p key={error.provider} className="text-xs text-red-300">
                Could not list {error.provider} models: {error.message}
              </p>
            ))}
          </Card>

          <Card title="Default selections" description="Used by Chat for new recordings. Saved in this browser.">
            {optionsError ? (
              <p className="text-xs text-red-300">Could not load options: {optionsError}</p>
            ) : (
              <Selectors options={options} preferences={preferences} onChange={update} />
            )}
          </Card>

          <Card title="General" description="Saved in this browser.">
            <Row label="Recording filter" hint="Applied to the microphone while recording.">
              <Select
                label="Recording filter"
                value={preferences.audioFilter}
                onChange={(value) => update({ audioFilter: value as AudioFilter })}
              >
                {AUDIO_FILTERS.map((filter) => (
                  <option key={filter.value} value={filter.value}>
                    {filter.label}
                  </option>
                ))}
              </Select>
            </Row>
            <Row label="Maximum recording length" hint="Recording stops automatically at this length.">
              <Select
                label="Maximum recording length"
                value={preferences.maxRecordingSeconds}
                onChange={(value) => update({ maxRecordingSeconds: Number(value) })}
              >
                {RECORDING_LIMITS.map((seconds) => (
                  <option key={seconds} value={seconds}>
                    {limitLabel(seconds)}
                  </option>
                ))}
              </Select>
            </Row>
            <Row label="Analyse automatically" hint="Run analysis as soon as a clip is saved in Chat.">
              <Toggle
                label="Analyse automatically"
                checked={preferences.autoAnalyze}
                onChange={(autoAnalyze) => update({ autoAnalyze })}
              />
            </Row>
            <Row label="Confirm before deleting" hint="Ask before deleting a recording in Insights.">
              <Toggle
                label="Confirm before deleting"
                checked={preferences.confirmDelete}
                onChange={(confirmDelete) => update({ confirmDelete })}
              />
            </Row>
          </Card>

          <Card title="Backend">
            <div className="space-y-1 text-xs">
              <p className="text-neutral-400">
                API:{" "}
                <span className="font-mono text-neutral-200">{API_BASE_URL || "(NEXT_PUBLIC_API_URL not set)"}</span>
              </p>
              <p>
                {health.state === "checking" && <span className="text-neutral-400">Checking…</span>}
                {health.state === "ok" && (
                  <span className={health.database === "up" ? "text-success" : "text-warning"}>
                    Online · database {health.database}
                  </span>
                )}
                {health.state === "error" && <span className="text-error">Offline · {health.message}</span>}
              </p>
            </div>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
