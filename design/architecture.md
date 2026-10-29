# BicaraKita – Code Architecture

> Source of truth for project structure. Code must follow this file.

## 1. Context

BicaraKita is a **speech-only** pronunciation and grammar coach. A user records (or uploads) speech,
chooses the spoken language, the analysis model (LLM) and whether they are a native or non-native
speaker. Every recording is stored in MongoDB. The **Insights** page lists all stored recordings as
accordions; clicking **Analyse** in an accordion header asks the chosen model whether the speech is
grammatically correct and well pronounced, and returns detailed pronunciation corrections.

There is **no text chat input** – the app only accepts audio.

## 2. User flow

```
Chat page                               Backend                          MongoDB
──────────                              ───────                          ───────
pick language / model / nativeness
record (mic)  or  upload audio file
preview ─► Send ───────────────► POST /api/recordings ───────────► GridFS (audio)
                                                                  recordings (metadata)

Insights page
list accordions ◄──────────────── GET /api/recordings ◄─────────── recordings
expand ► play audio ◄──────────── GET /api/recordings/{id}/audio ◄ GridFS
Analyse ───────────────────────► POST /api/recordings/{id}/analyze
                                   └► src/insights (LLM) ──────────► recordings.analysis
result rendered in accordion body
```

## 3. Frontend (`frontend/`, Next.js 14 App Router, TypeScript, Tailwind)

### 3.1 Layout
- Left sidebar (`components/layout/Sidebar.tsx`)
  - top: brand **BicaraKita**
  - menu: **Chat** (`/chats`), **Insights** (`/insights`)
  - bottom: **Settings** (`/settings`)
- Main area: page header + page content. Dark theme with teal/mint accents.

### 3.2 Chat page (`app/chats/page.tsx`)
- Message area: recordings sent in this session, shown as audio bubbles with their metadata
  and a link to Insights.
- Composer (speech only – no text box):
  1. **Upload** button – pick an audio file
  2. **Record / Stop** button – MediaRecorder with live waveform + timer
  3. Preview of the pending clip (play, discard)
  4. **Send** button – saves the clip to the backend
- Selectors under the composer (options are loaded from `GET /api/options`, never hard-coded):
  1. **Language** – Malay, English, Tamil, Mandarin
  2. **Model (LLM)** – Gemini, OpenAI audio, Whisper + text LLM (models without API key shown disabled)
  3. **Speaker** – Native / Non-native

### 3.3 Insights page (`app/insights/page.tsx`)
- One accordion per stored recording, newest first.
- Accordion header: date/time, language, model, speaker badge, status badge,
  **Analyse** button (re-analyse when already analysed), delete button.
- Accordion body:
  - audio player
  - transcript
  - **Grammar**: correct / incorrect, score, corrected sentence, list of issues
    (original → correction, explanation)
  - **Pronunciation**: well pronounced / needs work, score, per-word issues
    (heard as, correct pronunciation, IPA, explanation, practice tip)
  - overall feedback, which model was used and whether pronunciation was judged from
    audio or from the transcript

### 3.4 Settings page (`app/settings/page.tsx`)
- **API keys**: one row per provider (Gemini, OpenAI) – password input, Save, Remove. Shows
  status only (`Not set` / `Saved ••••abcd` / `From .env ••••abcd`); the key is never sent back.
- **Default selections**: language, model, speaker type (browser `localStorage`, used by Chat).
- **General** (browser `localStorage`): recording filter (none / low-cut / voice clarity),
  maximum recording length (auto-stop), analyse automatically after saving, confirm before deleting.
- **Backend**: API URL and health status.
- UI density: compact (text-sm base, 32px controls, 208px sidebar).

### 3.5 Frontend files
```
frontend/
  app/
    layout.tsx
    page.tsx               landing → links to /chats
    auth/page.tsx          (Supabase auth, unchanged)
    chats/page.tsx
    insights/page.tsx
    settings/page.tsx
  components/
    layout/Sidebar.tsx
    layout/AppShell.tsx    sidebar + header wrapper
    chat/Composer.tsx
    chat/Selectors.tsx
    insights/RecordingAccordion.tsx
    insights/AnalysisView.tsx
  hooks/
    useAudioRecorder.ts
    useOptions.ts          GET /api/options
    usePreferences.ts      default selections (localStorage)
  lib/api.ts               axios client, base URL from NEXT_PUBLIC_API_URL
  types/index.ts
```

## 4. Backend (`backend/`, Python, FastAPI, Uvicorn, MongoDB)

### 4.1 Layers
```
backend/
  app.py                  FastAPI app: lifespan (Mongo connect, API-key cache), CORS, routers, /health
  server.py               entry point: runs uvicorn with SERVER_HOST / SERVER_PORT / SERVER_RELOAD
  api/                    HTTP layer only – no business logic
    schemas/              Pydantic request/response models
      options.py
      recording.py
      analysis.py
    endpoints/            handler functions (validate input, call src/, map errors → HTTP)
      options.py
      recordings.py
      analysis.py
    routers/              APIRouter objects that bind paths → endpoint handlers
      options.py
      recordings.py
      __init__.py         api_router (mounted at /api)
  src/                    domain + infrastructure
    config.py             pydantic-settings, everything from .env
    db/                   MongoDB infrastructure
      client.py           AsyncMongoClient lifecycle, database + GridFS bucket accessors
      recordings.py       recordings repository (GridFS audio + metadata documents)
      api_keys.py         encrypted provider API keys + in-memory cache (.env fallback)
    insights/             analysis logic
      catalog.py          languages, speaker types, model catalog (+ availability by API key)
      models.py           AnalysisResult domain models
      prompts.py          prompt builders
      audio.py            audio decoding / conversion to WAV (PyAV)
      service.py          analyse(recording) → dispatch to engine
      engines/
        gemini.py         audio → Gemini (native audio, structured JSON)
        openai_audio.py   audio → OpenAI gpt-4o-audio (WAV input, JSON)
        whisper_text.py   audio → faster-whisper transcript + word confidence → text LLM
```

Dependency direction: `server.py → app.py → api/routers → api/endpoints → src/*`. `src/` never imports `api/`.

### 4.2 Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | liveness + Mongo ping |
| GET | `/api/options` | languages, speaker types, models (with `available`) |
| POST | `/api/recordings` | multipart: `audio`, `language`, `model`, `speaker_nativeness`, `source`, `duration_seconds?` |
| GET | `/api/recordings` | list recordings (newest first) |
| GET | `/api/recordings/{id}` | one recording |
| GET | `/api/recordings/{id}/audio` | stream audio from GridFS |
| DELETE | `/api/recordings/{id}` | delete metadata + audio |
| POST | `/api/recordings/{id}/analyze` | run analysis; body `{ "model"?: string }` overrides stored model |
| GET | `/api/settings/api-keys` | per provider: `configured`, `source` (`database`/`env`), masked `hint` |
| PUT | `/api/settings/api-keys/{provider}` | body `{ "api_key": string }` – save (encrypted) |
| DELETE | `/api/settings/api-keys/{provider}` | remove saved key (falls back to .env) |

### 4.3 MongoDB
- Database: `MONGODB_DB_NAME`
- GridFS bucket `audio` – raw audio bytes
- Collection `recordings`
  ```
  {
    _id, audio_file_id, filename, content_type, size_bytes, duration_seconds,
    language, model, speaker_nativeness, source: "recorded" | "uploaded",
    status: "pending" | "analyzing" | "analyzed" | "failed",
    error, analysis: { result, model, assessed_from: "audio" | "transcript", analyzed_at },
    created_at, updated_at
  }
  ```
- Collection `api_keys` – `{ _id: "gemini" | "openai", encrypted_key, updated_at }`.
  Encrypted with Fernet, key derived from `SECRET_KEY` (changing `SECRET_KEY` invalidates saved keys).
  Loaded into memory on startup; database key takes precedence over `.env`.

### 4.4 Analysis engines
Models are **discovered, not configured** (`src/insights/discovery.py`, cached in `catalog.py`):
- Gemini: list models → keep `gemini-*` with `generateContent`, drop `GEMINI_MODEL_EXCLUDE`
  (tts, image, live, embedding, …) → **probe each with a tiny request** (the list includes models
  closed to new users) → only models that answer are offered. Newest version first.
- OpenAI: list models (already scoped to the key) → `gpt-*audio*` = audio models, other `gpt-*`
  minus `OPENAI_TEXT_MODEL_EXCLUDE` = text models for Whisper.
- Cached for `MODEL_CACHE_TTL_SECONDS`; refreshed on startup (background), when a key is saved or
  removed, and via `GET /api/options?refresh=true` (Settings → Refresh models).
- `GET /api/options` returns only usable models plus `provider_errors`.
- Recordings saved with a model that is no longer offered are analysed with the user's default
  model (Insights shows the old model struck through).
- Transient provider errors (503 high demand, 429) are retried `ANALYSIS_MAX_RETRIES` times with
  exponential backoff.

Model ids are `<engine>:<model>`:
- `gemini:<model>` – audio sent directly; pronunciation judged from audio.
- `openai_audio:<model>` – audio converted to WAV and sent directly; judged from audio.
- `whisper:<provider>/<model>` – local faster-whisper transcription with per-word confidence,
  then a text LLM (`gemini` or `openai`) judges grammar; pronunciation is *inferred* from
  transcript + low-confidence words (`assessed_from: "transcript"`).

Result (`AnalysisResult`):
```
transcript, detected_language,
grammar:       { is_correct, score 0-100, corrected_text, issues[{original, correction, explanation}] },
pronunciation: { is_well_pronounced, score 0-100, summary,
                 issues[{word, heard_as, correct_pronunciation, ipa, explanation, tip}] },
overall_feedback
```

## 5. Configuration (no hard-coded values)

### backend/.env
```
SERVER_HOST=127.0.0.1
SERVER_PORT=8000
SERVER_RELOAD=true
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=kita-db
SECRET_KEY=<random string, required – encrypts stored API keys>
BACKEND_CORS_ORIGINS=["http://localhost:3000","http://localhost:3001"]
MAX_UPLOAD_SIZE=10485760
SUPPORTED_LANGUAGES={"ms":"Bahasa Melayu","en":"English","ta":"Tamil","zh":"Mandarin"}
SPEAKER_TYPES={"native":"Native speaker","non_native":"Non-native speaker"}
GEMINI_API_KEY=            (optional; Settings page keys take precedence)
OPENAI_API_KEY=
MODEL_CACHE_TTL_SECONDS=21600
MODEL_PROBE_TIMEOUT_SECONDS=20
GEMINI_MODEL_EXCLUDE=[...]  OPENAI_AUDIO_MODEL_EXCLUDE=[...]  OPENAI_TEXT_MODEL_EXCLUDE=[...]
ANALYSIS_MAX_RETRIES=2
ANALYSIS_RETRY_BASE_SECONDS=2
WHISPER_MODEL_SIZE=small
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
```

### frontend/.env.local
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 6. Tech stack
- Backend: Python 3.10+, FastAPI, Uvicorn, PyMongo async (`AsyncMongoClient`, GridFS),
  Pydantic v2, pydantic-settings, python-multipart, google-genai, openai, faster-whisper, av.
- Frontend: Next.js 14, React 18, TypeScript, Tailwind CSS, axios, lucide-react, MediaRecorder API.

## 7. Run
```
cd backend && .venv\Scripts\activate && python server.py               # :8000
cd frontend && npm run dev                                               # :3000
```

## 8. Out of scope (for now)
- Per-user scoping of recordings (Supabase auth exists on the frontend but the API is not
  authenticated yet).
