import type { Dictionary } from "@/lib/i18n/ms";
import type { Analysis, PhonemeError, Verification } from "@/types";

export type VerdictStatus = "correct" | "incorrect" | "unclear";

/** Phoneme-level verification wins when it produced a result. */
export function verdictFromVerification(result: Verification): VerdictStatus {
  return result.result_status === "inconclusive" ? "unclear" : result.result_status;
}

/**
 * AI estimate. A model that only saw a transcript cannot judge pronunciation (a correct
 * transcript is not evidence of correct pronunciation), so it is always "unclear".
 */
export function verdictFromAnalysis(analysis: Analysis): VerdictStatus {
  const { transcript, pronunciation } = analysis.result;
  if (analysis.assessed_from === "transcript" || !transcript.trim()) return "unclear";
  if (pronunciation.issues.length > 0) return "incorrect";
  return pronunciation.is_well_pronounced ? "correct" : "unclear";
}

/** Base IPA symbol without diacritics (t̚ -> t, pʰ -> p), matching the backend. */
function baseSymbol(symbol: string): string {
  return symbol.normalize("NFD").replace(/[̀-ͯʰ-˿᷀-᷿]/g, "");
}

export function phonemeErrorText(t: Dictionary, error: PhonemeError): string {
  const { syllable_index: n, syllable } = error;
  if (error.error_type === "substitution") return t.phoneme.substitution(n, syllable, error.expected ?? "", error.produced ?? "");
  if (error.error_type === "deletion") return t.phoneme.deletion(n, syllable, error.expected ?? "");
  return t.phoneme.addition(n, syllable, error.produced ?? "");
}

export function phonemeTips(t: Dictionary, errors: PhonemeError[]): string[] {
  const tips: string[] = [];
  for (const error of errors) {
    for (const symbol of [error.expected, error.produced]) {
      const tip = symbol ? t.phoneme.tips[baseSymbol(symbol)] : undefined;
      if (tip && !tips.includes(tip)) tips.push(tip);
    }
  }
  return tips;
}
