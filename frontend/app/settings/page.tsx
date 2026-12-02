"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ChevronDown, Eye, EyeOff, KeyRound, Loader2, LogOut, RefreshCw, Trash2 } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { LanguageCards } from "@/components/LanguageSwitcher";
import { Select, Toggle } from "@/components/ui/Field";
import { useAuth } from "@/contexts/AuthContext";
import { useOptions } from "@/hooks/useOptions";
import { usePreferences } from "@/hooks/usePreferences";
import { apiKeysApi, errorMessage, healthApi } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { ApiKeyStatus, AudioFilter, ModelChoice } from "@/types";

const AUDIO_FILTERS: AudioFilter[] = ["none", "low-cut", "voice-clarity"];
const RECORDING_LIMITS = [15, 30, 60, 0];
const ENGINES: ModelChoice["engine"][] = ["gemini", "openai_audio", "whisper"];

function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="card space-y-4 p-5">
      <h2 className="text-lg font-semibold text-ink">{title}</h2>
      {children}
    </section>
  );
}

function Row({ label, htmlFor, children }: { label: string; htmlFor?: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between sm:gap-6">
      <label htmlFor={htmlFor} className="font-medium text-ink">
        {label}
      </label>
      <div className="sm:w-64 sm:shrink-0 sm:[&>*]:ml-auto">{children}</div>
    </div>
  );
}

function ApiKeyRow({ status, onChanged }: { status: ApiKeyStatus; onChanged: () => Promise<void> }) {
  const { t } = useI18n();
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
    ? t.settings.keyNotSet
    : status.source === "database"
      ? t.settings.keySaved(status.hint ?? "")
      : t.settings.keyFromEnv(status.hint ?? "");

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="flex items-center gap-2 font-medium text-ink">
          <KeyRound className="h-4 w-4 text-grape-royal" aria-hidden />
          {status.label}
        </p>
        <span className={`chip font-mono ${status.configured ? "bg-success-soft text-success-ink" : "bg-slate-100 text-ink-soft"}`}>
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
            placeholder={status.configured ? t.settings.keyReplace : t.settings.keyPaste(status.label)}
            aria-label={t.settings.keyPaste(status.label)}
            autoComplete="off"
            spellCheck={false}
            className="field pr-11 font-mono text-sm"
          />
          <button
            type="button"
            onClick={() => setVisible((shown) => !shown)}
            aria-label={visible ? t.settings.keyHide : t.settings.keyShow}
            className="absolute right-2 top-1/2 -translate-y-1/2 rounded-lg p-1.5 text-ink-muted hover:bg-brand-ice"
          >
            {visible ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        </div>
        <button type="submit" disabled={busy || value.trim().length < 8} className="btn-primary min-h-11 px-4 text-sm">
          {busy && <Loader2 className="h-4 w-4 animate-spin" aria-hidden />}
          {t.common.save}
        </button>
        {status.source === "database" && (
          <button
            type="button"
            disabled={busy}
            onClick={() => void run(() => apiKeysApi.delete(status.provider))}
            aria-label={t.settings.keyRemove}
            title={t.settings.keyRemove}
            className="btn-danger min-h-11 px-3"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        )}
      </form>
      {error && <p className="text-sm text-error-ink">{error}</p>}
    </div>
  );
}

export default function SettingsPage() {
  const { t } = useI18n();
  const { user, signOut } = useAuth();
  const { options, reload: reloadOptions } = useOptions();
  const { preferences, update } = usePreferences(options);
  const [online, setOnline] = useState<boolean | null>(null);
  const [keys, setKeys] = useState<ApiKeyStatus[] | null>(null);
  const [keysError, setKeysError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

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
      .then((data) => setOnline(data.database === "up"))
      .catch(() => setOnline(false));
    void loadKeys();
  }, [loadKeys]);

  const refreshModels = async () => {
    setRefreshing(true);
    await reloadOptions(true);
    setRefreshing(false);
  };

  const limitLabel = (seconds: number) =>
    seconds === 0 ? t.settings.noLimit : seconds < 60 ? t.settings.seconds(seconds) : t.settings.minutes(seconds / 60);

  return (
    <AppShell title={t.settings.title}>
      <div className="mx-auto max-w-2xl space-y-5">
        <Card title={t.settings.language}>
          <LanguageCards />
          <p className="text-sm text-ink-soft">{t.common.malayNote}</p>
        </Card>

        <Card title={t.chat.recorded}>
          <Row label={t.settings.maxLength} htmlFor="max-length">
            <Select
              id="max-length"
              label={t.settings.maxLength}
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
          <Row label={t.settings.confirmDelete}>
            <Toggle
              label={t.settings.confirmDelete}
              checked={preferences.confirmDelete}
              onChange={(confirmDelete) => update({ confirmDelete })}
            />
          </Row>
        </Card>

        <Card title={t.settings.account}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className={user ? "text-ink" : "text-ink-soft"}>
              {user ? t.settings.signedInAs(user.email ?? "") : t.settings.notSignedIn}
            </p>
            {user ? (
              <button type="button" onClick={() => void signOut()} className="btn-secondary min-h-10 text-sm">
                <LogOut className="h-4 w-4" aria-hidden /> {t.nav.signOut}
              </button>
            ) : (
              <Link href="/auth" className="btn-primary min-h-10 text-sm">
                {t.nav.signIn}
              </Link>
            )}
          </div>
        </Card>

        <details className="card group p-5">
          <summary className="flex cursor-pointer list-none items-center justify-between gap-3">
            <span>
              <span className="block text-lg font-semibold text-ink">{t.settings.advanced}</span>
              <span className="block text-sm text-ink-soft">{t.settings.advancedHint}</span>
            </span>
            <ChevronDown className="h-5 w-5 text-ink-muted transition group-open:rotate-180" aria-hidden />
          </summary>

          <div className="mt-5 space-y-5 border-t border-line pt-5">
            <Row label={t.settings.model} htmlFor="model">
              <Select
                id="model"
                label={t.settings.model}
                value={preferences.model}
                onChange={(model) => update({ model })}
                disabled={!options?.models.length}
              >
                {options && !options.models.length && <option value="">{t.settings.noModels}</option>}
                {ENGINES.map((engine) => {
                  const models = options?.models.filter((model) => model.engine === engine) ?? [];
                  if (!models.length) return null;
                  return (
                    <optgroup key={engine} label={t.settings.engines[engine]}>
                      {models.map((model) => (
                        <option key={model.id} value={model.id}>
                          {model.label}
                        </option>
                      ))}
                    </optgroup>
                  );
                })}
              </Select>
            </Row>
            <div className="flex justify-end">
              <button type="button" onClick={() => void refreshModels()} disabled={refreshing} className="btn-ghost min-h-9 text-sm">
                <RefreshCw className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`} aria-hidden />
                {refreshing ? t.settings.checking : t.settings.refreshModels}
              </button>
            </div>

            <Row label={t.settings.filter} htmlFor="filter">
              <Select
                id="filter"
                label={t.settings.filter}
                value={preferences.audioFilter}
                onChange={(value) => update({ audioFilter: value as AudioFilter })}
              >
                {AUDIO_FILTERS.map((filter) => (
                  <option key={filter} value={filter}>
                    {t.settings.filters[filter]}
                  </option>
                ))}
              </Select>
            </Row>

            <div className="space-y-4 border-t border-line pt-5">
              <p className="font-semibold text-ink">{t.settings.apiKeys}</p>
              {keysError && <p className="text-sm text-error-ink">{t.settings.keysLoadFailed}</p>}
              {!keys && !keysError && <p className="text-sm text-ink-muted">{t.common.loading}</p>}
              {keys?.map((status) => (
                <ApiKeyRow key={status.provider} status={status} onChanged={async () => { await Promise.all([loadKeys(), reloadOptions()]); }} />
              ))}
            </div>

            <p className="border-t border-line pt-5 text-sm">
              <span className="text-ink-soft">{t.settings.server}: </span>
              {online === null ? (
                <span className="text-ink-muted">{t.settings.checking}</span>
              ) : (
                <span className={`font-semibold ${online ? "text-success-ink" : "text-error-ink"}`}>
                  {online ? t.settings.online : t.settings.offline}
                </span>
              )}
            </p>
          </div>
        </details>
      </div>
    </AppShell>
  );
}
