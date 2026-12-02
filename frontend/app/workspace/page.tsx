"use client";

import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { AudioLines, ListFilter, RotateCcw, X } from "lucide-react";
import { ChatComposer, type Clip } from "@/components/chat/ChatComposer";
import { ChatTurn, isChecking, type AiState, type Turn } from "@/components/chat/ChatTurn";
import { GradientShapes } from "@/components/decor/SoundWave";
import { AppShell } from "@/components/layout/AppShell";
import { WordPicker } from "@/components/workspace/WordPicker";
import { useOptions } from "@/hooks/useOptions";
import { usePreferences } from "@/hooks/usePreferences";
import { errorMessage, pronunciationApi, recordingsApi } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { PronunciationReference, PronunciationReferenceDetail } from "@/types";

const SUGGESTED_PER_SOUND = 2;

function ChatContent() {
  const { t, language } = useI18n();
  const router = useRouter();
  const searchParams = useSearchParams();
  const { options } = useOptions();
  const { preferences } = usePreferences(options);

  const [references, setReferences] = useState<PronunciationReference[] | null>(null);
  const [referencesError, setReferencesError] = useState<string | null>(null);
  const [word, setWord] = useState<string | null>(() => searchParams.get("word")?.toLowerCase() || null);
  const [reference, setReference] = useState<PronunciationReferenceDetail | null>(null);
  const [pickerOpen, setPickerOpen] = useState(false);
  const [turns, setTurns] = useState<Turn[]>([]);
  const audioUrls = useRef<string[]>([]);

  useEffect(() => {
    pronunciationApi
      .references()
      .then(setReferences)
      .catch((error) => setReferencesError(errorMessage(error)));
    const urls = audioUrls.current;
    return () => urls.forEach((url) => URL.revokeObjectURL(url));
  }, []);

  useEffect(() => {
    if (!word) {
      setReference(null);
      return;
    }
    let cancelled = false;
    pronunciationApi
      .reference(word)
      .then((detail) => !cancelled && setReference(detail))
      .catch(() => !cancelled && setReference(null));
    return () => {
      cancelled = true;
    };
  }, [word]);

  // Scroll to the start of each new exchange so the learner's recording stays in view.
  useEffect(() => {
    if (turns.length === 0) return;
    document.getElementById(`turn-${turns[turns.length - 1].id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [turns.length]); // eslint-disable-line react-hooks/exhaustive-deps

  const suggestions = useMemo(() => {
    if (!references) return [];
    const picked: PronunciationReference[] = [];
    for (const symbol of ["r", "ɲ", "ŋ"]) {
      references
        .filter((item) => item.target_phonemes.includes(symbol) && !picked.includes(item))
        .slice(0, SUGGESTED_PER_SOUND)
        .forEach((item) => picked.push(item));
    }
    return picked;
  }, [references]);

  const selectWord = useCallback(
    (next: string) => {
      setWord(next);
      setPickerOpen(false);
      router.replace(`/workspace?word=${encodeURIComponent(next)}`, { scroll: false });
    },
    [router],
  );

  const updateTurn = (id: string, patch: Partial<Turn>) =>
    setTurns((previous) => previous.map((turn) => (turn.id === id ? { ...turn, ...patch } : turn)));

  const busy = turns.some(isChecking);

  const send = (clip: Clip) => {
    if (!word) return;
    const id = `${Date.now()}`;
    const audioUrl = URL.createObjectURL(clip.blob);
    audioUrls.current.push(audioUrl);
    const model = preferences.model;
    setTurns((previous) => [
      ...previous,
      {
        id,
        word,
        reference,
        audioUrl,
        source: clip.source,
        durationSeconds: clip.durationSeconds,
        verification: undefined,
        ai: model ? { status: "running" } : { status: "unavailable" },
      },
    ]);

    // Phoneme-level result when the server can give one; otherwise the AI estimate is used.
    pronunciationApi
      .recognize(word, clip.blob, clip.filename)
      .then((heard) => updateTurn(id, { heard }))
      .catch(() => updateTurn(id, { heard: null }));

    pronunciationApi
      .verify(word, clip.blob, clip.filename, clip.source)
      .then((verification) => updateTurn(id, { verification }))
      .catch(() => updateTurn(id, { verification: null }));

    if (!model) return;
    void (async () => {
      let ai: AiState;
      try {
        const recording = await recordingsApi.create({
          audio: clip.blob,
          filename: clip.filename,
          source: clip.source,
          durationSeconds: clip.durationSeconds,
          model,
          targetWord: word,
        });
        try {
          ai = { status: "done", recording: await recordingsApi.analyze(recording.id, model, language) };
        } catch (error) {
          ai = { status: "failed", recording, error: errorMessage(error) };
        }
      } catch (error) {
        ai = { status: "failed", error: errorMessage(error) };
      }
      updateTurn(id, { ai });
    })();
  };

  return (
    <AppShell
      title={t.chat.title}
      fullHeight
      actions={
        turns.length > 0 && (
          <button type="button" onClick={() => setTurns([])} disabled={busy} className="btn-ghost min-h-9 text-sm">
            <RotateCcw className="h-4 w-4" aria-hidden /> {t.chat.newSession}
          </button>
        )
      }
    >
      <div className="relative isolate min-h-0 flex-1 overflow-y-auto">
        <GradientShapes />
        <div className="mx-auto max-w-2xl px-4 py-6 sm:px-6">
          {turns.length === 0 ? (
            <div className="flex flex-col items-center pt-8 text-center sm:pt-14">
              <span className="flex h-16 w-16 items-center justify-center rounded-2xl bg-brand-gradient text-white shadow-glow">
                <AudioLines className="h-8 w-8" aria-hidden />
              </span>
              <h2 className="mt-5 text-2xl font-bold text-brand-navy sm:text-3xl">{t.chat.emptyTitle}</h2>
              <p className="mt-2 text-ink-soft">{t.chat.emptySubtitle}</p>
              {suggestions.length > 0 && (
                <div className="mt-8 grid w-full max-w-lg grid-cols-2 gap-2 sm:grid-cols-3" lang="ms">
                  {suggestions.map((item) => {
                    const active = item.word === word;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => selectWord(item.word)}
                        aria-pressed={active}
                        className={`rounded-2xl border p-3 text-left transition hover:-translate-y-0.5 ${
                          active
                            ? "border-transparent bg-brand-gradient text-white shadow-glow"
                            : "border-line bg-white hover:border-grape-soft hover:shadow-card"
                        }`}
                      >
                        <span className="block text-lg font-semibold">{item.word}</span>
                        <span className={`ipa block text-sm ${active ? "text-brand-light" : "text-grape-royal"}`}>
                          {item.syllable_transcription}
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
              <button type="button" onClick={() => setPickerOpen(true)} className="btn-ghost mt-3 text-sm">
                <ListFilter className="h-4 w-4" aria-hidden /> {t.chat.allWords}
              </button>
            </div>
          ) : (
            <div className="space-y-8">
              {turns.map((turn) => (
                <div key={turn.id} id={`turn-${turn.id}`} className="scroll-mt-4">
                  <ChatTurn turn={turn} />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="relative shrink-0 border-t border-line bg-white/80 px-3 pb-3 pt-3 backdrop-blur sm:px-6">
        <div className="relative mx-auto max-w-2xl">
          {pickerOpen && (
            <div className="absolute inset-x-0 bottom-full z-20 mb-3 max-h-[60vh] overflow-y-auto rounded-2xl border border-line bg-white p-4 shadow-2xl">
              <div className="mb-3 flex items-center justify-between">
                <p className="font-semibold text-ink">{t.chat.chooseWord}</p>
                <button
                  type="button"
                  onClick={() => setPickerOpen(false)}
                  aria-label={t.chat.closePicker}
                  className="rounded-lg p-1.5 text-ink-muted hover:bg-brand-ice"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
              <WordPicker references={references} error={referencesError} selected={word} onSelect={selectWord} />
            </div>
          )}
          <ChatComposer
            word={word}
            reference={reference}
            pickerOpen={pickerOpen}
            onTogglePicker={() => setPickerOpen((open) => !open)}
            audioFilter={preferences.audioFilter}
            maxRecordingSeconds={preferences.maxRecordingSeconds}
            busy={busy}
            onSend={send}
          />
        </div>
      </div>
    </AppShell>
  );
}

export default function WorkspacePage() {
  return (
    <Suspense>
      <ChatContent />
    </Suspense>
  );
}
