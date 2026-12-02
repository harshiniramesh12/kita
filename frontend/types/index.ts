// Interface language (UI only). Pronunciation is always assessed in Bahasa Melayu.
export type UiLanguage = "ms" | "en";

// Options (GET /api/options)
export interface Choice {
  value: string;
  label: string;
}

export interface ModelChoice {
  id: string;
  label: string;
  engine: "gemini" | "openai_audio" | "whisper";
  assesses_audio: boolean;
  available: boolean;
}

export interface ProviderError {
  provider: string;
  message: string;
}

export interface Options {
  pronunciation_language: Choice; // fixed: Bahasa Melayu
  feedback_languages: Choice[];
  models: ModelChoice[]; // only models the configured API keys can use
  provider_errors: ProviderError[];
}

// AI analysis (LLM)
export interface GrammarIssue {
  original: string;
  correction: string;
  explanation: string;
}

export interface Grammar {
  is_correct: boolean;
  score: number;
  corrected_text: string;
  issues: GrammarIssue[];
}

export interface PronunciationIssue {
  word: string;
  heard_as: string;
  correct_pronunciation: string;
  ipa: string;
  explanation: string;
  tip: string;
}

export interface Pronunciation {
  is_well_pronounced: boolean;
  score: number;
  summary: string;
  issues: PronunciationIssue[];
}

export interface AnalysisResult {
  transcript: string;
  detected_language: string;
  grammar: Grammar;
  pronunciation: Pronunciation;
  overall_feedback: string;
}

export interface Analysis {
  result: AnalysisResult;
  model: string;
  feedback_language: UiLanguage | null;
  assessed_from: "audio" | "transcript";
  analyzed_at: string;
}

// Recording
export type RecordingSource = "recorded" | "uploaded";
export type RecordingStatus = "pending" | "analyzing" | "analyzed" | "failed";

export interface Recording {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  duration_seconds: number | null;
  language: string; // always "ms"
  model: string;
  target_word: string | null;
  source: RecordingSource;
  status: RecordingStatus;
  error: string | null;
  analysis: Analysis | null;
  created_at: string;
  updated_at: string;
}

export interface NewRecording {
  audio: Blob;
  filename: string;
  model: string;
  targetWord: string;
  source: RecordingSource;
  durationSeconds?: number;
}

// Pronunciation references (GET /api/pronunciation/references)
export type VerificationStatus = "pending_review" | "verified" | "rejected";

export interface PhonemePosition {
  phoneme: string;
  grapheme: string;
  segment_index: number;
  syllable_index: number;
  syllable: string;
  syllable_position: "onset" | "nucleus" | "coda";
  word_position: "initial" | "medial" | "final";
}

export interface ReferenceAudio {
  id: string;
  reference_id: string;
  word: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  verification_status: VerificationStatus;
  created_at: string;
}

export interface PronunciationReference {
  id: string;
  word: string;
  language: string;
  pronunciation_standard: string;
  ipa_transcription: string;
  syllable_transcription: string;
  syllable_count: number;
  syllable_phonemes: string[][];
  phonemes: string[];
  target_phonemes: string[];
  phoneme_positions: PhonemePosition[];
  reference_audio_path: string | null;
  source: string;
  verification_status: VerificationStatus;
  requires_manual_review: boolean;
  review_notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface PronunciationReferenceDetail extends PronunciationReference {
  reference_audio: ReferenceAudio[];
}

// Phoneme-level verification (POST /api/pronunciation/verify)
export type ResultStatus = "correct" | "incorrect" | "inconclusive";
export type PhonemeErrorType = "substitution" | "deletion" | "addition";
export type InconclusiveCode =
  | "no_confidence"
  | "no_speech"
  | "low_confidence"
  | "mismatch"
  | "low_phoneme_confidence"
  | "too_short"
  | "silent";

export interface PhonemeError {
  error_type: PhonemeErrorType;
  expected: string | null;
  produced: string | null;
  segment_index: number;
  syllable_index: number;
  syllable: string;
  word_position: "initial" | "medial" | "final";
  is_target: boolean;
  confidence: number | null;
}

export interface Verification {
  id: string;
  word: string;
  reference_ipa: string;
  reference_syllable_transcription: string;
  detected_phonemes: string[] | null;
  error_type: PhonemeErrorType | "multiple" | null;
  incorrect_phonemes: PhonemeError[];
  confidence: number | null;
  result_status: ResultStatus;
  inconclusive_reason: string | null;
  inconclusive_code: InconclusiveCode | null;
  feedback: string;
  feedback_details: string[];
  model: string;
  source: RecordingSource;
  duration_seconds: number;
  created_at: string;
}

// What the phoneme model heard (POST /api/pronunciation/recognize). Not a verdict.
export interface Recognition {
  word: string | null;
  reference_phonemes: string[] | null;
  reference_syllable_transcription: string | null;
  reference_verification_status: VerificationStatus | null;
  phonemes: string[];
  phoneme_confidences: number[] | null;
  confidence: number | null;
  quality_issue: string | null;
  model: string;
  duration_seconds: number;
}

// Provider API keys (GET /api/settings/api-keys)
export interface ApiKeyStatus {
  provider: string;
  label: string;
  configured: boolean;
  source: "database" | "env" | null;
  hint: string | null;
}

// Browser-saved preferences (no speaker type, no pronunciation language)
export type AudioFilter = "none" | "low-cut" | "voice-clarity";

export interface Preferences {
  model: string; // AI analysis model
  audioFilter: AudioFilter;
  maxRecordingSeconds: number; // 0 = no limit
  confirmDelete: boolean;
}
