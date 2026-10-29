import { AlertTriangle, CheckCircle2, Lightbulb } from "lucide-react";
import type { Analysis } from "@/types";

function Verdict({ ok, okLabel, badLabel, score }: { ok: boolean; okLabel: string; badLabel: string; score: number }) {
  return (
    <div className="flex items-center gap-3">
      <span
        className={`flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ${
          ok ? "bg-success/15 text-success" : "bg-warning/15 text-warning"
        }`}
      >
        {ok ? <CheckCircle2 className="h-3 w-3" /> : <AlertTriangle className="h-3 w-3" />}
        {ok ? okLabel : badLabel}
      </span>
      <div className="flex flex-1 items-center gap-2">
        <div className="h-1 flex-1 overflow-hidden rounded-full bg-neutral-800">
          <div className="h-full rounded-full bg-secondary" style={{ width: `${score}%` }} />
        </div>
        <span className="w-11 text-right font-mono text-xs text-neutral-300">{score}/100</span>
      </div>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="space-y-2 rounded-lg border border-neutral-800 bg-neutral-950 p-3">
      <h3 className="text-[11px] font-semibold uppercase tracking-wide text-neutral-400">{title}</h3>
      {children}
    </section>
  );
}

export function AnalysisView({ analysis, modelLabel }: { analysis: Analysis; modelLabel: string }) {
  const { grammar, pronunciation, transcript, detected_language, overall_feedback } = analysis.result;

  return (
    <div className="space-y-3 text-sm">
      <Section title="Transcript">
        <p className="text-neutral-100">{transcript || <span className="text-neutral-500">(nothing recognised)</span>}</p>
        <p className="text-[11px] text-neutral-500">Detected language: {detected_language}</p>
      </Section>

      <Section title="Grammar">
        <Verdict ok={grammar.is_correct} okLabel="Grammatically correct" badLabel="Needs correction" score={grammar.score} />
        {!grammar.is_correct && grammar.corrected_text && (
          <div className="rounded-md bg-neutral-900 px-2.5 py-2">
            <p className="text-[11px] text-neutral-500">Corrected</p>
            <p className="text-neutral-100">{grammar.corrected_text}</p>
          </div>
        )}
        {grammar.issues.length > 0 && (
          <ul className="space-y-1.5">
            {grammar.issues.map((issue, index) => (
              <li key={index} className="rounded-md border border-neutral-800 px-2.5 py-2 text-xs">
                <p className="text-sm">
                  <span className="text-red-300 line-through decoration-red-400/60">{issue.original}</span>
                  <span className="mx-1.5 text-neutral-500">→</span>
                  <span className="text-success">{issue.correction}</span>
                </p>
                <p className="mt-0.5 text-neutral-400">{issue.explanation}</p>
              </li>
            ))}
          </ul>
        )}
      </Section>

      <Section title="Pronunciation">
        <Verdict
          ok={pronunciation.is_well_pronounced}
          okLabel="Well pronounced"
          badLabel="Needs practice"
          score={pronunciation.score}
        />
        {pronunciation.summary && <p className="text-xs text-neutral-300">{pronunciation.summary}</p>}
        {pronunciation.issues.length > 0 && (
          <ul className="space-y-2">
            {pronunciation.issues.map((issue, index) => (
              <li key={index} className="space-y-1.5 rounded-md border border-neutral-800 px-2.5 py-2 text-xs">
                <div className="flex flex-wrap items-baseline gap-x-3 gap-y-0.5">
                  <span className="text-sm font-semibold text-white">{issue.word}</span>
                  <span className="text-neutral-400">
                    heard as <span className="text-red-300">{issue.heard_as}</span>
                  </span>
                </div>
                <div className="grid gap-1.5 sm:grid-cols-2">
                  <div className="rounded bg-neutral-900 px-2 py-1">
                    <p className="text-[10px] text-neutral-500">Say it like</p>
                    <p className="font-medium text-success">{issue.correct_pronunciation}</p>
                  </div>
                  <div className="rounded bg-neutral-900 px-2 py-1">
                    <p className="text-[10px] text-neutral-500">IPA</p>
                    <p className="font-mono text-neutral-100">{issue.ipa}</p>
                  </div>
                </div>
                <p className="text-neutral-300">{issue.explanation}</p>
                <p className="flex gap-1.5 text-secondary">
                  <Lightbulb className="mt-0.5 h-3 w-3 shrink-0" />
                  {issue.tip}
                </p>
              </li>
            ))}
          </ul>
        )}
      </Section>

      <Section title="Overall feedback">
        <p className="text-neutral-200">{overall_feedback}</p>
        <p className="text-[11px] text-neutral-500">
          Analysed with {modelLabel} · pronunciation judged from{" "}
          {analysis.assessed_from === "audio" ? "the audio" : "the transcript only (less precise)"}
        </p>
      </Section>
    </div>
  );
}
