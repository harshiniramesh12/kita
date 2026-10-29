"use client";

import { ChevronDown, Loader2, Sparkles, Trash2 } from "lucide-react";
import { AnalysisView } from "@/components/insights/AnalysisView";
import { recordingsApi } from "@/lib/api";
import { formatDateTime, formatDuration, labelFor } from "@/lib/format";
import type { Options, Recording, RecordingStatus } from "@/types";

const STATUS_STYLES: Record<RecordingStatus, string> = {
  pending: "bg-neutral-800 text-neutral-300",
  analyzing: "bg-sky-500/15 text-sky-300",
  analyzed: "bg-success/15 text-success",
  failed: "bg-error/15 text-error",
};

interface RecordingAccordionProps {
  recording: Recording;
  options: Options | null;
  open: boolean;
  analyzing: boolean;
  error: string | null;
  /** Used when the recording's own model is no longer available for the current keys. */
  fallbackModel: string;
  onToggle: () => void;
  onAnalyze: (modelId: string) => void;
  onDelete: () => void;
}

export function RecordingAccordion({
  recording,
  options,
  open,
  analyzing,
  error,
  fallbackModel,
  onToggle,
  onAnalyze,
  onDelete,
}: RecordingAccordionProps) {
  const modelLabel = (id: string) => options?.models.find((model) => model.id === id)?.label ?? id;
  const ownModelAvailable = options?.models.some((m) => m.id === recording.model) ?? false;
  const analysisModel = ownModelAvailable ? recording.model : fallbackModel;
  const analyseTitle = !analysisModel
    ? "No model available: add an API key in Settings"
    : ownModelAvailable
      ? `Analyse with ${modelLabel(analysisModel)}`
      : `${modelLabel(recording.model)} is no longer available; will use ${modelLabel(analysisModel)}`;
  const duration = formatDuration(recording.duration_seconds);
  const status: RecordingStatus = analyzing ? "analyzing" : recording.status;

  return (
    <div id={`recording-${recording.id}`} className="overflow-hidden rounded-lg border border-neutral-800 bg-black">
      <div className="flex items-center gap-2 px-3 py-2">
        <button
          type="button"
          onClick={onToggle}
          aria-expanded={open}
          className="flex min-w-0 flex-1 items-center gap-2 text-left"
        >
          <ChevronDown
            className={`h-4 w-4 shrink-0 text-neutral-400 transition-transform ${open ? "rotate-180" : ""}`}
          />
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium text-white">
              {formatDateTime(recording.created_at)}
              {duration && <span className="ml-2 text-xs font-normal text-neutral-500">{duration}</span>}
            </p>
            <div className="mt-0.5 flex flex-wrap gap-1 text-[11px]">
              <span className="rounded bg-neutral-900 px-1.5 py-px text-neutral-300">
                {labelFor(options?.languages, recording.language)}
              </span>
              <span
                className={`rounded bg-neutral-900 px-1.5 py-px ${
                  options && !ownModelAvailable ? "text-neutral-500 line-through" : "text-neutral-300"
                }`}
                title={options && !ownModelAvailable ? "No longer available" : undefined}
              >
                {modelLabel(recording.model)}
              </span>
              <span className="rounded bg-neutral-900 px-1.5 py-px text-neutral-300">
                {labelFor(options?.speaker_types, recording.speaker_nativeness)}
              </span>
              <span className={`rounded px-1.5 py-px capitalize ${STATUS_STYLES[status]}`}>{status}</span>
            </div>
          </div>
        </button>

        <button
          type="button"
          onClick={() => onAnalyze(analysisModel)}
          disabled={analyzing || !options || !analysisModel}
          title={analyseTitle}
          className="flex shrink-0 items-center gap-1 rounded-md bg-secondary px-2.5 py-1 text-xs font-semibold text-primary-dark transition-colors hover:bg-secondary-light disabled:cursor-not-allowed disabled:opacity-50"
        >
          {analyzing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
          {analyzing ? "Analysing…" : recording.analysis ? "Re-analyse" : "Analyse"}
        </button>
        <button
          type="button"
          onClick={onDelete}
          disabled={analyzing}
          aria-label="Delete recording"
          title="Delete"
          className="shrink-0 rounded-md p-1.5 text-neutral-500 hover:bg-neutral-900 hover:text-red-400 disabled:opacity-40"
        >
          <Trash2 className="h-3.5 w-3.5" />
        </button>
      </div>

      {open && (
        <div className="space-y-3 border-t border-neutral-800 px-3 py-3">
          <audio src={recordingsApi.audioUrl(recording.id)} controls preload="none" className="h-8 w-full" />
          {(error || (recording.status === "failed" && recording.error)) && !analyzing && (
            <p className="rounded-md border border-red-500/40 bg-red-500/10 px-2.5 py-1.5 text-xs text-red-300">
              {error ?? recording.error}
            </p>
          )}
          {analyzing ? (
            <p className="flex items-center gap-2 text-xs text-neutral-400">
              <Loader2 className="h-3.5 w-3.5 animate-spin" /> Listening and checking grammar and pronunciation…
            </p>
          ) : recording.analysis ? (
            <AnalysisView analysis={recording.analysis} modelLabel={modelLabel(recording.analysis.model)} />
          ) : (
            <p className="text-xs text-neutral-500">Not analysed yet. Press Analyse to check this recording.</p>
          )}
        </div>
      )}
    </div>
  );
}
