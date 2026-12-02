"use client";

import { useMemo, useState } from "react";
import { Plus, Search } from "lucide-react";
import { useI18n } from "@/lib/i18n";
import type { PronunciationReference } from "@/types";

const TARGET_FILTERS = [
  { symbol: "r", grapheme: "r" },
  { symbol: "ɲ", grapheme: "ny" },
  { symbol: "ŋ", grapheme: "ng" },
];

// Malay words: letters, optionally hyphenated (e.g. "kanak-kanak").
const WORD_PATTERN = /^\p{L}+(?:-\p{L}+)*$/u;

interface WordPickerProps {
  references: PronunciationReference[] | null;
  error: string | null;
  selected: string | null;
  onSelect: (word: string) => void;
}

export function WordPicker({ references, error, selected, onSelect }: WordPickerProps) {
  const { t } = useI18n();
  const [query, setQuery] = useState("");
  const [target, setTarget] = useState<string | null>(null);

  const normalized = query.trim().toLowerCase();
  const matches = useMemo(
    () =>
      (references ?? []).filter(
        (reference) =>
          (!target || reference.target_phonemes.includes(target)) && reference.word.includes(normalized),
      ),
    [references, target, normalized],
  );
  const exact = references?.some((reference) => reference.word === normalized) ?? false;
  const canUseCustom = Boolean(normalized) && !exact && WORD_PATTERN.test(normalized);

  return (
    <div className="space-y-3">
      <div className="relative">
        <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted" aria-hidden />
        <input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && (exact || canUseCustom)) onSelect(normalized);
          }}
          placeholder={t.picker.searchPlaceholder}
          aria-label={t.picker.searchLabel}
          lang="ms"
          className="field pl-10"
        />
      </div>

      <div role="group" aria-label={t.picker.filterLabel} className="flex flex-wrap gap-2">
        {[null, ...TARGET_FILTERS.map((filter) => filter.symbol)].map((symbol) => {
          const active = target === symbol;
          const filter = TARGET_FILTERS.find((item) => item.symbol === symbol);
          return (
            <button
              key={symbol ?? "all"}
              type="button"
              aria-pressed={active}
              onClick={() => setTarget(symbol)}
              className={`min-h-9 rounded-full border px-3.5 text-sm font-semibold transition ${
                active
                  ? "border-grape-royal bg-grape-royal text-white"
                  : "border-line bg-white text-ink-soft hover:border-grape-soft hover:text-grape-deep"
              }`}
            >
              {filter ? (
                <>
                  <span className="ipa">/{filter.symbol}/</span>
                  <span className="ml-1 font-normal opacity-80">{filter.grapheme}</span>
                </>
              ) : (
                t.picker.filterAll
              )}
            </button>
          );
        })}
      </div>

      {error && <p className="text-sm text-error-ink">{t.picker.loadError}</p>}
      {!references && !error && <p className="text-sm text-ink-muted">{t.common.loading}</p>}

      {canUseCustom && (
        <button type="button" onClick={() => onSelect(normalized)} className="btn-secondary min-h-10 text-sm">
          <Plus className="h-4 w-4" aria-hidden />
          <span lang="ms">{t.picker.useCustom(normalized)}</span>
        </button>
      )}

      {references && (
        <div className="max-h-60 overflow-y-auto rounded-xl border border-line bg-canvas p-2">
          {matches.length === 0 ? (
            <p className="px-2 py-3 text-sm text-ink-muted">{t.picker.noMatches}</p>
          ) : (
            <ul className="flex flex-wrap gap-2" lang="ms">
              {matches.map((reference) => {
                const active = reference.word === selected;
                return (
                  <li key={reference.id}>
                    <button
                      type="button"
                      onClick={() => onSelect(reference.word)}
                      aria-pressed={active}
                      className={`min-h-10 rounded-xl border px-3.5 text-[15px] font-medium transition ${
                        active
                          ? "border-transparent bg-brand-gradient text-white shadow-glow"
                          : "border-line bg-white text-ink hover:-translate-y-0.5 hover:border-brand-sky hover:text-brand-royal"
                      }`}
                    >
                      {reference.word}
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
