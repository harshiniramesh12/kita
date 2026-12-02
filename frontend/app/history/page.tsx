"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { CheckCircle2, ChevronDown, HelpCircle, Loader2, Mic, RotateCcw, Trash2, XCircle } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { VerdictCard } from "@/components/results/VerdictCard";
import { useOptions } from "@/hooks/useOptions";
import { usePreferences } from "@/hooks/usePreferences";
import { errorMessage, recordingsApi } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import { verdictFromAnalysis, type VerdictStatus } from "@/lib/verdict";
import type { Recording } from "@/types";

const CHIP: Record<VerdictStatus, { className: string; icon: typeof CheckCircle2 }> = {
  correct: { className: "bg-success-soft text-success-ink", icon: CheckCircle2 },
  incorrect: { className: "bg-error-soft text-error-ink", icon: XCircle },
  unclear: { className: "bg-warning-soft text-warning-ink", icon: HelpCircle },
};

function HistoryContent() {
  const { t, language, locale } = useI18n();
  const highlight = useSearchParams().get("open");
  const { options } = useOptions();
  const { preferences } = usePreferences(options);
  const [recordings, setRecordings] = useState<Recording[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [open, setOpen] = useState<Set<string>>(() => new Set(highlight ? [highlight] : []));
  const [busy, setBusy] = useState<Set<string>>(new Set());
  const [errors, setErrors] = useState<Record<string, string>>({});

  const load = useCallback(async () => {
    setLoadError(null);
    try {
      setRecordings(await recordingsApi.list());
    } catch (error) {
      setLoadError(errorMessage(error));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (highlight && recordings) document.getElementById(`recording-${highlight}`)?.scrollIntoView({ block: "center" });
  }, [highlight, recordings]);

  const toggle = (set: Set<string>, id: string, on: boolean) => {
    const next = new Set(set);
    if (on) next.add(id);
    else next.delete(id);
    return next;
  };

  const recheck = async (recording: Recording) => {
    const available = options?.models.some((model) => model.id === recording.model);
    const model = available ? recording.model : preferences.model;
    if (!model) {
      setErrors((previous) => ({ ...previous, [recording.id]: t.history.noModel }));
      return;
    }
    setBusy((previous) => toggle(previous, recording.id, true));
    setErrors(({ [recording.id]: _removed, ...rest }) => rest);
    try {
      const updated = await recordingsApi.analyze(recording.id, model, language);
      setRecordings((previous) => previous?.map((item) => (item.id === updated.id ? updated : item)) ?? null);
      setOpen((previous) => toggle(previous, recording.id, true));
    } catch (error) {
      setErrors((previous) => ({ ...previous, [recording.id]: errorMessage(error) }));
    } finally {
      setBusy((previous) => toggle(previous, recording.id, false));
    }
  };

  const remove = async (id: string) => {
    if (preferences.confirmDelete && !window.confirm(t.history.confirmDelete)) return;
    try {
      await recordingsApi.delete(id);
      setRecordings((previous) => previous?.filter((item) => item.id !== id) ?? null);
    } catch (error) {
      setErrors((previous) => ({ ...previous, [id]: errorMessage(error) }));
    }
  };

  return (
    <AppShell title={t.history.title}>
      <div className="mx-auto max-w-2xl space-y-3">
        {loadError && <p className="rounded-xl bg-error-soft px-4 py-3 text-error-ink">{t.history.loadFailed}</p>}
        {recordings === null && !loadError && (
          <p className="flex items-center gap-2 text-ink-soft">
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> {t.common.loading}
          </p>
        )}
        {recordings?.length === 0 && (
          <div className="card flex flex-col items-center gap-4 p-10 text-center">
            <span className="flex h-14 w-14 items-center justify-center rounded-full bg-grape-mist text-grape-royal">
              <Mic className="h-7 w-7" aria-hidden />
            </span>
            <p className="font-semibold text-ink">{t.history.empty}</p>
            <Link href="/workspace" className="btn-primary">
              {t.history.start}
            </Link>
          </div>
        )}

        {recordings?.map((recording) => {
          const working = busy.has(recording.id);
          const verdict = recording.analysis ? verdictFromAnalysis(recording.analysis) : null;
          const chip = verdict ? CHIP[verdict] : null;
          const ChipIcon = chip?.icon;
          const expanded = open.has(recording.id);
          const error = errors[recording.id];
          return (
            <article
              key={recording.id}
              id={`recording-${recording.id}`}
              className={`card p-4 ${highlight === recording.id ? "ring-4 ring-grape-lavender" : ""}`}
            >
              <div className="flex items-center gap-3">
                <div className="min-w-0 flex-1">
                  <p lang="ms" className={`truncate text-lg font-semibold ${recording.target_word ? "text-ink" : "text-ink-muted"}`}>
                    {recording.target_word ?? t.history.noWord}
                  </p>
                  <p className="text-sm text-ink-soft">{formatDateTime(recording.created_at, locale)}</p>
                </div>
                {working ? (
                  <span className="chip bg-brand-ice text-brand-royal">
                    <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden /> {t.history.checking}
                  </span>
                ) : chip && ChipIcon && verdict ? (
                  <span className={`chip px-3 py-1 text-sm ${chip.className}`}>
                    <ChipIcon className="h-4 w-4" aria-hidden /> {t.verdict[verdict]}
                  </span>
                ) : (
                  <span className="chip bg-slate-100 text-ink-soft">
                    {recording.status === "failed" ? t.history.failed : t.history.pending}
                  </span>
                )}
              </div>

              <audio src={recordingsApi.audioUrl(recording.id)} controls preload="none" className="mt-3 h-10 w-full" />

              {expanded && recording.analysis && (
                <div className="mt-3">
                  <VerdictCard analysis={recording.analysis} />
                </div>
              )}
              {error && <p className="mt-3 text-sm text-error-ink">{error}</p>}

              <div className="mt-3 flex flex-wrap items-center gap-2">
                {recording.analysis ? (
                  <button
                    type="button"
                    onClick={() => setOpen((previous) => toggle(previous, recording.id, !expanded))}
                    aria-expanded={expanded}
                    className="btn-secondary min-h-10 text-sm"
                  >
                    <ChevronDown className={`h-4 w-4 transition ${expanded ? "rotate-180" : ""}`} aria-hidden />
                    {expanded ? t.history.hideDetails : t.history.showDetails}
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={() => void recheck(recording)}
                    disabled={working}
                    className="btn-secondary min-h-10 text-sm"
                  >
                    <RotateCcw className="h-4 w-4" aria-hidden /> {t.history.recheck}
                  </button>
                )}
                {recording.target_word && (
                  <Link href={`/workspace?word=${encodeURIComponent(recording.target_word)}`} className="btn-ghost min-h-10 text-sm">
                    <Mic className="h-4 w-4" aria-hidden /> {t.verdict.tryAgain}
                  </Link>
                )}
                <button
                  type="button"
                  onClick={() => void remove(recording.id)}
                  disabled={working}
                  aria-label={t.history.deleteLabel}
                  title={t.history.deleteLabel}
                  className="ml-auto rounded-xl p-2.5 text-ink-muted hover:bg-error-soft hover:text-error-ink"
                >
                  <Trash2 className="h-5 w-5" />
                </button>
              </div>
            </article>
          );
        })}
      </div>
    </AppShell>
  );
}

export default function HistoryPage() {
  return (
    <Suspense>
      <HistoryContent />
    </Suspense>
  );
}
