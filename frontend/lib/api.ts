import axios from "axios";
import type {
  ApiKeyStatus,
  NewRecording,
  Options,
  PronunciationReference,
  PronunciationReferenceDetail,
  Recognition,
  Recording,
  RecordingSource,
  UiLanguage,
  Verification,
} from "@/types";

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "";

const api = axios.create({ baseURL: API_BASE_URL });

/** HTTP status of an axios error, if any. */
export function errorStatus(error: unknown): number | null {
  return axios.isAxiosError(error) ? error.response?.status ?? null : null;
}

/** Message from an axios/FastAPI error (backend messages are in English). */
export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((item) => item.msg).join(", ");
    return error.message;
  }
  return error instanceof Error ? error.message : String(error);
}

export const healthApi = {
  get: async (): Promise<{ status: string; database: string }> => (await api.get("/health")).data,
};

export const optionsApi = {
  get: async (refresh = false): Promise<Options> =>
    (await api.get("/api/options", { params: refresh ? { refresh: true } : undefined })).data,
};

export const apiKeysApi = {
  list: async (): Promise<ApiKeyStatus[]> => (await api.get("/api/settings/api-keys")).data,
  save: async (provider: string, apiKey: string): Promise<ApiKeyStatus> =>
    (await api.put(`/api/settings/api-keys/${provider}`, { api_key: apiKey })).data,
  delete: async (provider: string): Promise<void> => {
    await api.delete(`/api/settings/api-keys/${provider}`);
  },
};

export const recordingsApi = {
  create: async (recording: NewRecording): Promise<Recording> => {
    const form = new FormData();
    form.append("audio", recording.audio, recording.filename);
    form.append("model", recording.model);
    form.append("target_word", recording.targetWord);
    form.append("source", recording.source);
    if (recording.durationSeconds !== undefined) {
      form.append("duration_seconds", String(recording.durationSeconds));
    }
    return (await api.post("/api/recordings", form)).data;
  },
  list: async (): Promise<Recording[]> => (await api.get("/api/recordings")).data,
  get: async (id: string): Promise<Recording> => (await api.get(`/api/recordings/${id}`)).data,
  audioUrl: (id: string): string => `${API_BASE_URL}/api/recordings/${id}/audio`,
  /** feedbackLanguage = interface language for the written feedback; the assessed language is always Malay. */
  analyze: async (id: string, model: string | undefined, feedbackLanguage: UiLanguage): Promise<Recording> =>
    (await api.post(`/api/recordings/${id}/analyze`, { model, feedback_language: feedbackLanguage })).data,
  delete: async (id: string): Promise<void> => {
    await api.delete(`/api/recordings/${id}`);
  },
};

export const pronunciationApi = {
  references: async (): Promise<PronunciationReference[]> =>
    (await api.get("/api/pronunciation/references")).data,
  reference: async (word: string): Promise<PronunciationReferenceDetail> =>
    (await api.get(`/api/pronunciation/references/${encodeURIComponent(word)}`)).data,
  referenceAudioUrl: (word: string, audioId: string): string =>
    `${API_BASE_URL}/api/pronunciation/references/${encodeURIComponent(word)}/audio/${audioId}`,
  verify: async (word: string, audio: Blob, filename: string, source: RecordingSource): Promise<Verification> => {
    const form = new FormData();
    form.append("word", word);
    form.append("audio", audio, filename);
    form.append("source", source);
    return (await api.post("/api/pronunciation/verify", form)).data;
  },
  /** What the phoneme model heard; no correct/incorrect verdict. */
  recognize: async (word: string, audio: Blob, filename: string): Promise<Recognition> => {
    const form = new FormData();
    form.append("word", word);
    form.append("audio", audio, filename);
    return (await api.post("/api/pronunciation/recognize", form)).data;
  },
  history: async (word?: string): Promise<Verification[]> =>
    (await api.get("/api/pronunciation/history", { params: word ? { word } : undefined })).data,
};

export default api;
