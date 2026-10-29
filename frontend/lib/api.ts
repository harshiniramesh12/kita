import axios from "axios";
import type { ApiKeyStatus, NewRecording, Options, Recording } from "@/types";

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "";

const api = axios.create({ baseURL: API_BASE_URL });

/** Human-readable message from an axios/FastAPI error. */
export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((item) => item.msg).join(", ");
    return error.message;
  }
  return error instanceof Error ? error.message : "Something went wrong";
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
    form.append("language", recording.language);
    form.append("model", recording.model);
    form.append("speaker_nativeness", recording.speakerNativeness);
    form.append("source", recording.source);
    if (recording.durationSeconds !== undefined) {
      form.append("duration_seconds", String(recording.durationSeconds));
    }
    return (await api.post("/api/recordings", form)).data;
  },
  list: async (): Promise<Recording[]> => (await api.get("/api/recordings")).data,
  get: async (id: string): Promise<Recording> => (await api.get(`/api/recordings/${id}`)).data,
  audioUrl: (id: string): string => `${API_BASE_URL}/api/recordings/${id}/audio`,
  analyze: async (id: string, model?: string): Promise<Recording> =>
    (await api.post(`/api/recordings/${id}/analyze`, { model })).data,
  delete: async (id: string): Promise<void> => {
    await api.delete(`/api/recordings/${id}`);
  },
};

export default api;
