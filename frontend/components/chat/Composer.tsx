"use client";

import { useEffect, useRef, useState } from "react";
import { Loader2, Mic, Paperclip, SendHorizontal, Square, X } from "lucide-react";
import { useAudioRecorder, type RecordingError } from "@/hooks/useAudioRecorder";
import type { AudioFilter, RecordingSource } from "@/types";

export interface Clip {
  blob: Blob;
  filename: string;
  source: RecordingSource;
  durationSeconds?: number;
}

const RECORDING_ERRORS: Record<RecordingError, string> = {
  unsupported: "This browser cannot record audio.",
  "permission-denied": "Microphone permission was denied.",
  "device-not-found": "No microphone was found.",
  "device-busy": "The microphone is being used by another app.",
  "filter-unavailable": "Audio filters are not available in this browser.",
  unknown: "Recording failed. Please try again.",
};

function extensionFor(mime: string) {
  if (mime.includes("ogg")) return "ogg";
  if (mime.includes("mp4")) return "m4a";
  return "webm";
}

interface ComposerProps {
  canSend: boolean;
  audioFilter: AudioFilter;
  maxRecordingSeconds: number;
  onSend: (clip: Clip) => Promise<void>;
}

export function Composer({ canSend, audioFilter, maxRecordingSeconds, onSend }: ComposerProps) {
  const recorder = useAudioRecorder();
  const { isRecording, duration, stopRecording } = recorder;
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [upload, setUpload] = useState<{ file: File; url: string } | null>(null);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    if (isRecording && maxRecordingSeconds > 0 && duration >= maxRecordingSeconds) stopRecording();
  }, [isRecording, duration, maxRecordingSeconds, stopRecording]);

  const recordedClip: Clip | null = recorder.audioBlob
    ? {
        blob: recorder.audioBlob,
        filename: `recording-${Date.now()}.${extensionFor(recorder.audioBlob.type)}`,
        source: "recorded",
        durationSeconds: recorder.duration,
      }
    : null;
  const clip: Clip | null = upload ? { blob: upload.file, filename: upload.file.name, source: "uploaded" } : recordedClip;
  const previewUrl = upload?.url ?? recorder.audioUrl;

  const discard = () => {
    if (upload) URL.revokeObjectURL(upload.url);
    setUpload(null);
    recorder.resetRecording();
  };

  const onFileSelected = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    discard();
    setUpload({ file, url: URL.createObjectURL(file) });
  };

  const startRecording = () => {
    discard();
    void recorder.startRecording(audioFilter);
  };

  const send = async () => {
    if (!clip) return;
    setSending(true);
    try {
      await onSend(clip);
      discard();
    } finally {
      setSending(false);
    }
  };

  const iconButton =
    "flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-neutral-700 text-neutral-200 transition-colors hover:border-neutral-500 hover:bg-neutral-900 disabled:cursor-not-allowed disabled:opacity-40";

  return (
    <div className="space-y-1.5">
      <div className="flex items-center gap-2 rounded-xl border border-neutral-800 bg-neutral-950 p-2">
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={isRecording || sending}
          aria-label="Upload audio file"
          title="Upload audio file"
          className="flex h-8 w-7 shrink-0 items-center justify-center text-neutral-300 hover:text-white disabled:opacity-40"
        >
          <Paperclip className="h-4 w-4" />
        </button>
        <input ref={fileInputRef} type="file" accept="audio/*" className="hidden" onChange={onFileSelected} />

        <div className="flex h-8 min-w-0 flex-1 items-center rounded-md bg-neutral-900 px-3">
          {isRecording ? (
            <div className="flex w-full items-center gap-2">
              <span className="h-2 w-2 shrink-0 animate-pulse rounded-full bg-red-500" />
              <div className="flex h-5 flex-1 items-center gap-[2px] overflow-hidden">
                {recorder.waveform.map((height, index) => (
                  <span
                    key={index}
                    className="w-[3px] shrink-0 rounded-full bg-secondary"
                    style={{ height: `${Math.max(10, height)}%` }}
                  />
                ))}
              </div>
              <span className="shrink-0 font-mono text-xs text-neutral-300">
                {recorder.formatDuration(duration)}
                {maxRecordingSeconds > 0 && (
                  <span className="text-neutral-500"> / {recorder.formatDuration(maxRecordingSeconds)}</span>
                )}
              </span>
            </div>
          ) : previewUrl ? (
            <div className="flex w-full items-center gap-1">
              <audio src={previewUrl} controls className="h-7 min-w-0 flex-1" />
              <button
                type="button"
                onClick={discard}
                disabled={sending}
                aria-label="Discard clip"
                title="Discard"
                className="rounded p-1 text-neutral-400 hover:bg-neutral-800 hover:text-white"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          ) : (
            <span className="truncate text-neutral-500">Tap the mic to record, or attach an audio file…</span>
          )}
        </div>

        {isRecording ? (
          <button
            type="button"
            onClick={stopRecording}
            aria-label="Stop recording"
            title="Stop recording"
            className={`${iconButton} border-red-500/60 text-red-400`}
          >
            <Square className="h-3.5 w-3.5 fill-current" />
          </button>
        ) : (
          <button
            type="button"
            onClick={startRecording}
            disabled={sending}
            aria-label="Start recording"
            title="Record"
            className={iconButton}
          >
            <Mic className="h-4 w-4" />
          </button>
        )}

        <button
          type="button"
          onClick={send}
          disabled={!clip || !canSend || sending || isRecording}
          aria-label="Save recording"
          title="Save recording"
          className={iconButton}
        >
          {sending ? <Loader2 className="h-4 w-4 animate-spin" /> : <SendHorizontal className="h-4 w-4" />}
        </button>
      </div>
      {recorder.error && <p className="px-1 text-xs text-red-400">{RECORDING_ERRORS[recorder.error]}</p>}
    </div>
  );
}
