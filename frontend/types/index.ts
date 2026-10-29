// Selector options (GET /api/options)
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
  languages: Choice[];
  speaker_types: Choice[];
  models: ModelChoice[]; // only models the configured API keys can use
  provider_errors: ProviderError[];
}

// Analysis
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
  language: string;
  model: string;
  speaker_nativeness: string;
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
  language: string;
  model: string;
  speakerNativeness: string;
  source: RecordingSource;
  durationSeconds?: number;
}

// Provider API keys (GET /api/settings/api-keys)
export interface ApiKeyStatus {
  provider: string;
  label: string;
  configured: boolean;
  source: "database" | "env" | null;
  hint: string | null;
}

// Default selections + general settings (stored in the browser)
export type AudioFilter = "none" | "low-cut" | "voice-clarity";

export interface Preferences {
  language: string;
  model: string;
  speakerNativeness: string;
  audioFilter: AudioFilter;
  maxRecordingSeconds: number; // 0 = no limit
  autoAnalyze: boolean;
  confirmDelete: boolean;
}
