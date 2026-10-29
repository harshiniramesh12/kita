"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { AlertTriangle, BarChart3, CheckCircle2, Loader2, Mic } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { Composer, type Clip } from "@/components/chat/Composer";
import { Selectors } from "@/components/chat/Selectors";
import { useOptions } from "@/hooks/useOptions";
import { usePreferences } from "@/hooks/usePreferences";
import { errorMessage, recordingsApi } from "@/lib/api";
import { labelFor } from "@/lib/format";
import type { Recording } from "@/types";

export default function ChatPage() {
  const { options, error: optionsError } = useOptions();
  const { preferences, update } = usePreferences(options);
  const [messages, setMessages] = useState<Recording[]>([]);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  const canSend = Boolean(preferences.language && preferences.model && preferences.speakerNativeness);

  const replace = (updated: Recording) =>
    setMessages((previous) => previous.map((item) => (item.id === updated.id ? updated : item)));

  const autoAnalyze = async (recording: Recording) => {
    replace({ ...recording, status: "analyzing" });
    try {
      replace(await recordingsApi.analyze(recording.id));
    } catch (err) {
      replace({ ...recording, status: "failed", error: errorMessage(err) });
    }
  };

  const send = async (clip: Clip) => {
    setError(null);
    try {
      const recording = await recordingsApi.create({
        audio: clip.blob,
        filename: clip.filename,
        source: clip.source,
        durationSeconds: clip.durationSeconds,
        language: preferences.language,
        model: preferences.model,
        speakerNativeness: preferences.speakerNativeness,
      });
      setMessages((previous) => [...previous, recording]);
      if (preferences.autoAnalyze) void autoAnalyze(recording);
    } catch (err) {
      setError(errorMessage(err));
      throw err;
    }
  };

  return (
    <AppShell title="Chat">
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-4">
        <div className="mx-auto max-w-2xl space-y-3">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center pt-20 text-center text-neutral-400">
              <Mic className="mb-3 h-7 w-7 text-neutral-600" />
              <p className="text-sm font-medium text-neutral-200">Speak, and we&apos;ll save it for analysis.</p>
              <p className="mt-1 max-w-sm text-xs">
                Choose the language, model and speaker type below, then record or upload a clip. Saved clips appear
                in Insights, where you can analyse grammar and pronunciation.
              </p>
            </div>
          ) : (
            messages.map((recording) => (
              <div key={recording.id} className="flex justify-end">
                <div className="w-full max-w-sm space-y-1.5 rounded-xl rounded-br-sm bg-neutral-900 p-2.5">
                  <audio src={recordingsApi.audioUrl(recording.id)} controls className="h-8 w-full" />
                  <div className="flex flex-wrap gap-1 text-[11px] text-neutral-300">
                    <span className="rounded bg-neutral-800 px-1.5 py-0.5">
                      {labelFor(options?.languages, recording.language)}
                    </span>
                    <span className="rounded bg-neutral-800 px-1.5 py-0.5">
                      {options?.models.find((m) => m.id === recording.model)?.label ?? recording.model}
                    </span>
                    <span className="rounded bg-neutral-800 px-1.5 py-0.5">
                      {labelFor(options?.speaker_types, recording.speaker_nativeness)}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-[11px]">
                    {recording.status === "analyzing" ? (
                      <span className="flex items-center gap-1 text-sky-300">
                        <Loader2 className="h-3 w-3 animate-spin" /> Analysing…
                      </span>
                    ) : recording.status === "failed" ? (
                      <span className="flex items-center gap-1 text-red-300" title={recording.error ?? undefined}>
                        <AlertTriangle className="h-3 w-3" /> Analysis failed
                      </span>
                    ) : (
                      <span className="flex items-center gap-1 text-secondary">
                        <CheckCircle2 className="h-3 w-3" />
                        {recording.status === "analyzed" ? "Analysed" : "Saved"}
                      </span>
                    )}
                    <Link
                      href={`/insights?open=${recording.id}`}
                      className="flex items-center gap-1 text-neutral-300 hover:text-white"
                    >
                      <BarChart3 className="h-3 w-3" />
                      {recording.status === "analyzed" ? "View results" : "Analyse in Insights"}
                    </Link>
                  </div>
                </div>
              </div>
            ))
          )}
          <div ref={bottomRef} />
        </div>
      </div>

      <div className="border-t border-neutral-800 px-4 py-3">
        <div className="mx-auto max-w-2xl space-y-2">
          {(error || optionsError) && (
            <p className="rounded-md border border-red-500/40 bg-red-500/10 px-2.5 py-1.5 text-xs text-red-300">
              {error ?? `Could not load options: ${optionsError}`}
            </p>
          )}
          <Composer
            canSend={canSend}
            audioFilter={preferences.audioFilter}
            maxRecordingSeconds={preferences.maxRecordingSeconds}
            onSend={send}
          />
          <Selectors options={options} preferences={preferences} onChange={update} />
        </div>
      </div>
    </AppShell>
  );
}
