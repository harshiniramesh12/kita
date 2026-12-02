"use client";

import { useEffect, useRef, useState } from "react";
import { BookOpen, ChevronUp, Loader2, Mic, Paperclip, SendHorizontal, Square, X } from "lucide-react";
import { SoundWave } from "@/components/decor/SoundWave";
import { useAudioRecorder } from "@/hooks/useAudioRecorder";
import { audioExtension } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import type { AudioFilter, PronunciationReferenceDetail, RecordingSource } from "@/types";

export interface Clip {
  blob: Blob;
  filename: string;
  source: RecordingSource;
  durationSeconds?: number;
}

interface ChatComposerProps {
  word: string | null;
  reference: PronunciationReferenceDetail | null;
  pickerOpen: boolean;
  onTogglePicker: () => void;
  audioFilter: AudioFilter;
  maxRecordingSeconds: number;
  busy: boolean;
  onSend: (clip: Clip) => void;
}

export function ChatComposer({
  word,
  reference,
  pickerOpen,
  onTogglePicker,
  audioFilter,
  maxRecordingSeconds,
  busy,
  onSend,
}: ChatComposerProps) {
  const { t } = useI18n();
  const recorder = useAudioRecorder();
  const { isRecording, duration, stopRecording, formatDuration } = recorder;
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [upload, setUpload] = useState<{ file: File; url: string } | null>(null);

  useEffect(() => {
    if (isRecording && maxRecordingSeconds > 0 && duration >= maxRecordingSeconds) stopRecording();
  }, [isRecording, duration, maxRecordingSeconds, stopRecording]);

  const clip: Clip | null = upload
    ? { blob: upload.file, filename: upload.file.name, source: "uploaded" }
    : recorder.audioBlob
      ? {
          blob: recorder.audioBlob,
          filename: `recording-${Date.now()}.${audioExtension(recorder.audioBlob.type)}`,
          source: "recorded",
          durationSeconds: recorder.duration,
        }
      : null;
  const previewUrl = upload?.url ?? recorder.audioUrl;

  const discard = () => {
    if (upload) URL.revokeObjectURL(upload.url);
    setUpload(null);
    recorder.resetRecording();
  };

  const startRecording = () => {
    discard();
    void recorder.startRecording(audioFilter);
  };

  const onFileSelected = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    discard();
    setUpload({ file, url: URL.createObjectURL(file) });
  };

  const send = () => {
    if (!clip || !word) return;
    onSend(clip);
    // The parent keeps its own copy of the audio; clear the composer for the next attempt.
    setUpload(null);
    recorder.resetRecording();
  };

  const iconButton =
    "flex h-10 w-10 shrink-0 items-center justify-center rounded-xl transition disabled:cursor-not-allowed disabled:opacity-40";

  return (
    <div className="space-y-2">
      <div className="rounded-2xl border border-grape-lavender bg-white p-2 shadow-glow">
        <div className="flex flex-wrap items-center gap-2 px-1 pb-2">
          <button
            type="button"
            onClick={onTogglePicker}
            aria-expanded={pickerOpen}
            className={`inline-flex min-h-9 items-center gap-2 rounded-xl px-3 text-sm font-semibold transition ${
              word
                ? "bg-grape-mist text-grape-deep hover:bg-grape-lavender"
                : "bg-brand-gradient text-white shadow-sm hover:brightness-110"
            }`}
          >
            <BookOpen className="h-4 w-4" aria-hidden />
            {word ? (
              <>
                <span lang="ms" className="text-base">{word}</span>
                {reference && <span className="ipa font-normal text-grape-royal">{reference.syllable_transcription}</span>}
              </>
            ) : (
              t.chat.chooseWord
            )}
            <ChevronUp className={`h-4 w-4 transition ${pickerOpen ? "" : "rotate-180"}`} aria-hidden />
          </button>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={isRecording || busy}
            aria-label={t.chat.attach}
            title={t.chat.attach}
            className={`${iconButton} text-ink-soft hover:bg-brand-ice hover:text-brand-royal`}
          >
            <Paperclip className="h-5 w-5" />
          </button>
          <input ref={fileInputRef} type="file" accept="audio/*" className="hidden" onChange={onFileSelected} />

          <div className="flex min-h-10 min-w-0 flex-1 items-center rounded-xl bg-canvas px-3">
            {isRecording ? (
              <div className="flex w-full items-center gap-3">
                <span className="h-2.5 w-2.5 shrink-0 animate-pulse rounded-full bg-error" aria-hidden />
                <SoundWave levels={recorder.waveform} className="h-6 min-w-0 flex-1 overflow-hidden" />
                <span className="shrink-0 font-mono text-sm text-ink">
                  {formatDuration(duration)}
                  {maxRecordingSeconds > 0 && <span className="text-ink-muted"> / {formatDuration(maxRecordingSeconds)}</span>}
                </span>
              </div>
            ) : previewUrl ? (
              <div className="flex w-full items-center gap-1">
                <audio src={previewUrl} controls className="h-9 min-w-0 flex-1" />
                <button
                  type="button"
                  onClick={discard}
                  disabled={busy}
                  aria-label={t.chat.discard}
                  title={t.chat.discard}
                  className="rounded-lg p-1.5 text-ink-muted hover:bg-white hover:text-error-ink"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            ) : (
              <span className="truncate text-[15px] text-ink-muted">
                {word ? t.chat.placeholderReady : t.chat.placeholderNoWord}
              </span>
            )}
          </div>

          {isRecording ? (
            <button
              type="button"
              onClick={stopRecording}
              aria-label={t.chat.stop}
              title={t.chat.stop}
              className={`${iconButton} bg-error text-white hover:brightness-110`}
            >
              <Square className="h-4 w-4 fill-current" />
            </button>
          ) : (
            <button
              type="button"
              onClick={startRecording}
              disabled={busy}
              aria-label={t.chat.record}
              title={t.chat.record}
              className={`${iconButton} border border-grape-lavender text-grape-royal hover:bg-grape-mist`}
            >
              <Mic className="h-5 w-5" />
            </button>
          )}

          <button
            type="button"
            onClick={send}
            disabled={!clip || !word || busy || isRecording}
            aria-label={t.chat.send}
            title={t.chat.send}
            className={`${iconButton} bg-brand-gradient text-white shadow-sm hover:brightness-110`}
          >
            {busy ? <Loader2 className="h-5 w-5 animate-spin" /> : <SendHorizontal className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {recorder.error && <p role="alert" className="px-1 text-sm text-error-ink">{t.recorder[recorder.error]}</p>}
      <p className="text-center text-xs text-ink-muted">{t.common.malayNote}</p>
    </div>
  );
}
