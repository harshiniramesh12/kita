"use client";

import Link from "next/link";
import { AlertTriangle, AudioLines, UserRound } from "lucide-react";
import { VerdictCard } from "@/components/results/VerdictCard";
import { formatDuration } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import type { PronunciationReferenceDetail, Recognition, Recording, RecordingSource, Verification } from "@/types";

export interface AiState {
  status: "unavailable" | "running" | "done" | "failed";
  recording?: Recording;
  error?: string;
}

export interface Turn {
  id: string;
  word: string;
  reference: PronunciationReferenceDetail | null;
  audioUrl: string;
  source: RecordingSource;
  durationSeconds?: number;
  /** undefined = still checking; null = phoneme-level result not available. */
  verification: Verification | null | undefined;
  ai: AiState;
  /** What the phoneme model heard (undefined = waiting, null = not available). */
  heard?: Recognition | null;
}

function HeardSounds({ heard }: { heard: Recognition }) {
  const { t } = useI18n();
  if (!heard.phonemes.length) return null;
  return (
    <dl className="mt-3 grid grid-cols-[auto_1fr] items-center gap-x-3 gap-y-1 rounded-xl bg-canvas px-3 py-2 text-sm">
      <dt className="text-ink-soft">{t.verdict.heardSounds}</dt>
      <dd className="ipa text-base text-ink">/{heard.phonemes.join(" ")}/</dd>
      {heard.reference_phonemes && (
        <>
          <dt className="text-ink-soft">{t.verdict.referenceSounds}</dt>
          <dd className="ipa text-base text-brand-navy">/{heard.reference_phonemes.join(" ")}/</dd>
        </>
      )}
    </dl>
  );
}

function Dots() {
  return (
    <span className="inline-flex gap-1" aria-hidden>
      {[0, 1, 2].map((index) => (
        <span key={index} className="h-2 w-2 animate-bounce rounded-full bg-grape-soft" style={{ animationDelay: `${index * 0.15}s` }} />
      ))}
    </span>
  );
}

export function isChecking(turn: Turn): boolean {
  return turn.verification === undefined || turn.heard === undefined || turn.ai.status === "running";
}

export function ChatTurn({ turn }: { turn: Turn }) {
  const { t } = useI18n();
  const duration = formatDuration(turn.durationSeconds ?? null);
  const analysis = turn.ai.status === "done" ? turn.ai.recording?.analysis ?? null : null;

  return (
    <div className="space-y-3">
      <div className="flex items-end justify-end gap-2">
        <div className="w-full max-w-xs rounded-2xl rounded-br-md bg-brand-gradient p-3 text-white shadow-glow">
          <div className="mb-2 flex items-baseline justify-between gap-2">
            <span lang="ms" className="text-lg font-bold">{turn.word}</span>
            <span className="text-xs text-brand-light">
              {turn.source === "uploaded" ? t.chat.uploaded : t.chat.recorded}
              {duration && ` · ${duration}`}
            </span>
          </div>
          <audio src={turn.audioUrl} controls className="h-9 w-full" />
        </div>
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-grape-mist text-grape-royal">
          <UserRound className="h-5 w-5" aria-hidden />
        </span>
      </div>

      <div className="flex items-start gap-2">
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand-gradient text-white shadow-glow">
          <AudioLines className="h-5 w-5" aria-hidden />
        </span>
        <div className="min-w-0 flex-1 rounded-2xl rounded-tl-md border border-line bg-white p-3 shadow-card sm:p-4">
          {isChecking(turn) ? (
            <p className="flex items-center gap-3 py-1 text-[15px] text-ink-soft">
              <Dots /> {t.chat.checking}
            </p>
          ) : turn.verification || analysis ? (
            <VerdictCard verification={turn.verification} analysis={analysis} />
          ) : (
            <p className="flex gap-2 rounded-xl bg-warning-soft p-3 text-[15px] text-warning-ink">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden />
              <span>
                {turn.ai.status === "unavailable" ? (
                  <>
                    {t.verdict.noModel}{" "}
                    <Link href="/settings" className="font-semibold underline">
                      {t.nav.settings}
                    </Link>
                  </>
                ) : (
                  t.verdict.failed
                )}
              </span>
            </p>
          )}
          {!isChecking(turn) && turn.heard && <HeardSounds heard={turn.heard} />}
        </div>
      </div>
    </div>
  );
}
