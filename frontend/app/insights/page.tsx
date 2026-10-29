"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Loader2, Mic, RefreshCw } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { RecordingAccordion } from "@/components/insights/RecordingAccordion";
import { useOptions } from "@/hooks/useOptions";
import { usePreferences } from "@/hooks/usePreferences";
import { errorMessage, recordingsApi } from "@/lib/api";
import type { Recording } from "@/types";

function InsightsContent() {
  const { options } = useOptions();
  const { preferences } = usePreferences(options);
  const searchParams = useSearchParams();
  const [recordings, setRecordings] = useState<Recording[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [openIds, setOpenIds] = useState<Set<string>>(() => {
    const initial = searchParams.get("open");
    return new Set(initial ? [initial] : []);
  });
  const [analyzingIds, setAnalyzingIds] = useState<Set<string>>(new Set());
  const [errors, setErrors] = useState<Record<string, string>>({});

  const load = useCallback(async () => {
    setLoadError(null);
    try {
      setRecordings(await recordingsApi.list());
    } catch (err) {
      setLoadError(errorMessage(err));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    const target = searchParams.get("open");
    if (target && recordings) {
      document.getElementById(`recording-${target}`)?.scrollIntoView({ block: "start" });
    }
  }, [recordings, searchParams]);

  const toggleSet = (set: Set<string>, id: string, on: boolean) => {
    const next = new Set(set);
    if (on) next.add(id);
    else next.delete(id);
    return next;
  };

  const replace = (updated: Recording) =>
    setRecordings((previous) => previous?.map((item) => (item.id === updated.id ? updated : item)) ?? null);

  const analyze = async (id: string, modelId: string) => {
    setAnalyzingIds((previous) => toggleSet(previous, id, true));
    setOpenIds((previous) => toggleSet(previous, id, true));
    setErrors((previous) => {
      const next = { ...previous };
      delete next[id];
      return next;
    });
    try {
      replace(await recordingsApi.analyze(id, modelId));
    } catch (err) {
      setErrors((previous) => ({ ...previous, [id]: errorMessage(err) }));
      recordingsApi.get(id).then(replace).catch(() => undefined);
    } finally {
      setAnalyzingIds((previous) => toggleSet(previous, id, false));
    }
  };

  const remove = async (id: string) => {
    if (preferences.confirmDelete && !window.confirm("Delete this recording permanently?")) return;
    try {
      await recordingsApi.delete(id);
      setRecordings((previous) => previous?.filter((item) => item.id !== id) ?? null);
    } catch (err) {
      setErrors((previous) => ({ ...previous, [id]: errorMessage(err) }));
    }
  };

  return (
    <AppShell
      title="Insights"
      actions={
        <button
          onClick={() => void load()}
          aria-label="Refresh"
          title="Refresh"
          className="rounded-md p-1.5 text-neutral-400 hover:bg-neutral-900 hover:text-white"
        >
          <RefreshCw className="h-3.5 w-3.5" />
        </button>
      }
    >
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-4">
        <div className="mx-auto max-w-3xl space-y-2">
          {loadError && (
            <p className="rounded-md border border-red-500/40 bg-red-500/10 px-2.5 py-1.5 text-xs text-red-300">
              Could not load recordings: {loadError}
            </p>
          )}
          {recordings === null && !loadError && (
            <p className="flex items-center gap-2 text-xs text-neutral-400">
              <Loader2 className="h-4 w-4 animate-spin" /> Loading recordings…
            </p>
          )}
          {recordings?.length === 0 && (
            <div className="flex flex-col items-center pt-20 text-center text-neutral-400">
              <Mic className="mb-3 h-7 w-7 text-neutral-600" />
              <p className="text-sm font-medium text-neutral-200">No recordings yet.</p>
              <Link href="/chats" className="mt-1 text-xs text-secondary hover:underline">
                Record your first clip in Chat
              </Link>
            </div>
          )}
          {recordings?.map((recording) => (
            <RecordingAccordion
              key={recording.id}
              recording={recording}
              options={options}
              open={openIds.has(recording.id)}
              analyzing={analyzingIds.has(recording.id)}
              error={errors[recording.id] ?? null}
              onToggle={() => setOpenIds((previous) => toggleSet(previous, recording.id, !previous.has(recording.id)))}
              fallbackModel={preferences.model}
              onAnalyze={(modelId) => void analyze(recording.id, modelId)}
              onDelete={() => void remove(recording.id)}
            />
          ))}
        </div>
      </div>
    </AppShell>
  );
}

export default function InsightsPage() {
  return (
    <Suspense>
      <InsightsContent />
    </Suspense>
  );
}
