"use client";

import { CheckCircle2, HelpCircle, Lightbulb, XCircle } from "lucide-react";
import { useI18n } from "@/lib/i18n";
import {
  phonemeErrorText,
  phonemeTips,
  verdictFromAnalysis,
  verdictFromVerification,
  type VerdictStatus,
} from "@/lib/verdict";
import type { Analysis, Verification } from "@/types";

const STYLE: Record<VerdictStatus, { box: string; title: string; icon: typeof CheckCircle2 }> = {
  correct: { box: "border-success/40 bg-success-soft", title: "text-success-ink", icon: CheckCircle2 },
  incorrect: { box: "border-error/40 bg-error-soft", title: "text-error-ink", icon: XCircle },
  unclear: { box: "border-warning/40 bg-warning-soft", title: "text-warning-ink", icon: HelpCircle },
};

function Tip({ children }: { children: React.ReactNode }) {
  return (
    <p className="flex gap-2 rounded-xl bg-white/80 px-3 py-2 text-sm leading-relaxed text-ink">
      <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-grape-royal" aria-hidden />
      <span>{children}</span>
    </p>
  );
}

interface VerdictCardProps {
  /** A phoneme-level result, used when available. */
  verification?: Verification | null;
  /** The AI estimate, used otherwise. */
  analysis?: Analysis | null;
}

/** One clear answer: correct, not quite (with what to fix), or unclear. */
export function VerdictCard({ verification, analysis }: VerdictCardProps) {
  const { t } = useI18n();
  const status: VerdictStatus | null = verification
    ? verdictFromVerification(verification)
    : analysis
      ? verdictFromAnalysis(analysis)
      : null;
  if (!status) return null;

  const style = STYLE[status];
  const Icon = style.icon;
  const transcriptOnly = !verification && analysis?.assessed_from === "transcript";
  const body =
    status === "correct" ? t.verdict.correctBody : status === "incorrect" ? t.verdict.incorrectBody : transcriptOnly ? t.verdict.transcriptOnly : t.verdict.unclearBody;
  const heard = verification ? null : analysis?.result.transcript.trim();

  return (
    <div className={`space-y-3 rounded-2xl border-2 p-4 ${style.box}`}>
      <div className="flex items-center gap-3">
        <Icon className={`h-9 w-9 shrink-0 ${style.title}`} aria-hidden />
        <div className="min-w-0">
          <p className={`text-xl font-bold ${style.title}`}>{t.verdict[status]}</p>
          <p className="text-[15px] text-ink">{body}</p>
        </div>
      </div>

      {heard && status !== "correct" && (
        <p className="text-sm text-ink-soft">
          {t.verdict.heard}: <span lang="ms" className="font-semibold text-ink">“{heard}”</span>
        </p>
      )}

      {status === "incorrect" && verification && (
        <div className="space-y-2">
          {verification.incorrect_phonemes.map((error, index) => (
            <p key={index} className="text-[15px] font-medium text-ink">
              • {phonemeErrorText(t, error)}
            </p>
          ))}
          {phonemeTips(t, verification.incorrect_phonemes).map((tip) => (
            <Tip key={tip}>{tip}</Tip>
          ))}
        </div>
      )}

      {status === "incorrect" && !verification && analysis && (
        <div className="space-y-2">
          {analysis.result.pronunciation.issues.map((issue, index) => (
            <div key={index} className="space-y-2">
              <p className="text-[15px] text-ink">
                {t.verdict.sayItLike}: <span lang="ms" className="font-bold text-brand-navy">{issue.correct_pronunciation}</span>
                {issue.ipa && <span className="ipa ml-2 text-ink-soft">{issue.ipa}</span>}
              </p>
              {issue.tip && <Tip>{issue.tip}</Tip>}
              {issue.explanation && (
                <details className="text-sm text-ink-soft">
                  <summary className="cursor-pointer font-medium text-brand-royal">{t.verdict.why}</summary>
                  <p className="mt-1 leading-relaxed">{issue.explanation}</p>
                </details>
              )}
            </div>
          ))}
        </div>
      )}

      <p className="text-xs text-ink-muted">{verification ? t.verdict.phonemeChecked : t.verdict.aiEstimate}</p>
    </div>
  );
}
