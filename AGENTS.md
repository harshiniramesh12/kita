# KitaBicara - Project Documentation for Agents

## Project Overview

KitaBicara (API title: "BicaraKita") is a Malay pronunciation error detection system for non-Malay
students at Universiti Utara Malaysia (UUM). Students record a Malay word; the system detects which
sounds (phonemes) they mispronounced and gives feedback, plus optional AI feedback on pronunciation
and grammar.

## How pronunciation is checked

Two independent paths, shown together in the chat:

1. **Phoneme-level verification (core)** - `backend/src/pronunciation/`
   - A pretrained phoneme model, **wav2vec2** (`facebook/wav2vec2-xlsr-53-espeak-cv-ft`), turns the
     audio into the IPA phonemes the student actually produced ("Heard sounds").
   - These are aligned with the reference phonemes of the target word (`alignment.py`,
     `assessment.py`) to find substitutions, deletions and additions per syllable.
   - Feedback and practice tips come from `feedback.py`.
   - References (word, IPA, syllables, target phonemes) live in MongoDB, seeded from `seed_data.py`.
   - Enabled with `PHONEME_RECOGNIZER=wav2vec2-espeak`; without it `/api/pronunciation/verify`
     returns 503 instead of guessing.
2. **AI feedback** - `backend/src/insights/`
   - **Google Gemini** or **OpenAI audio** models listen to the recording and return a transcript,
     grammar check, pronunciation feedback and tips as structured JSON.
   - Available models are discovered from the API keys (`discovery.py`, cached in `catalog.py`).

Speech-to-text transcripts (e.g. Whisper) are deliberately not used for pronunciation: a correct
word transcript is not evidence of correct pronunciation. A "Whisper + text LLM" engine existed and
was removed (commit `0adfff5`; `git revert 0adfff5` restores it).

## Technology Stack

### Frontend
- **Framework**: Next.js 14 (App Router), React 18, TypeScript
- **Styling**: Tailwind CSS (palette in `tailwind.config.ts`), Lucide icons
- **Auth**: Supabase (`lib/supabase.ts`, `contexts/AuthContext.tsx`, `components/ProtectedRoute.tsx`)
- **HTTP Client**: Axios (`lib/api.ts`)
- **Forms**: React Hook Form + Zod
- **Audio Recording**: MediaRecorder API (`hooks/useAudioRecorder.ts`)
- **Languages**: Bahasa Melayu / English interface (`lib/i18n/`)

### Backend
- **Framework**: FastAPI on Uvicorn, Python 3.10+
- **Database**: MongoDB via PyMongo async client; audio stored in GridFS
- **Validation / settings**: Pydantic v2, pydantic-settings (`src/config.py`, reads `backend/.env`)
- **Audio**: PyAV + NumPy (`src/insights/audio.py`)
- **Phoneme model**: PyTorch + Hugging Face Transformers (`src/pronunciation/wav2vec2.py`)
- **AI providers**: `google-genai`, `openai`
- **Tests**: pytest + pytest-asyncio (`backend/tests/`)

## Build Commands

### Frontend
```bash
cd frontend
npm install              # Install dependencies
npm run dev              # Development server (localhost:3000)
npm run build            # Production build
npm run start            # Production server
npm run lint             # ESLint
npx tsc --noEmit         # Type check
```

### Backend
```bash
cd backend
python -m venv .venv                    # Create virtual environment
.venv\Scripts\activate                  # Activate venv (Windows)
source .venv/bin/activate               # Activate venv (Unix)
pip install -r requirements.txt         # Install dependencies
python -m src.pronunciation.seed        # Seed pronunciation references (safe to re-run)
python server.py                        # Start server (port from SERVER_PORT, default 8000)
python -m pytest -q                     # Run tests
```

The wav2vec2 model (~1.2 GB) is downloaded from Hugging Face on first use.

### Windows services
`services/install.ps1` installs the backend and frontend as Windows services (WinSW).
See `services/README.md`.

## Environment Configuration

Full list with comments: `backend/.env.example` and `frontend/.env.example`.

### Frontend (`frontend/.env.local`)
```
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=https://your-project-id.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=your-supabase-publishable-key
```

### Backend (`backend/.env`) - main settings
```
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=kita-db
SECRET_KEY=change-me-to-a-long-random-string
BACKEND_CORS_ORIGINS=["http://localhost:3000","http://localhost:3001"]
GEMINI_API_KEY=            # optional; keys saved on the Settings page take precedence
OPENAI_API_KEY=
PHONEME_RECOGNIZER=wav2vec2-espeak
```

## Project Structure

### Frontend (`frontend/`)
- `app/page.tsx` - Landing page
- `app/auth/page.tsx` - Sign in / sign up
- `app/workspace/page.tsx` - Main practice workspace (record, verify, AI feedback)
- `app/history/page.tsx`, `app/dashboard/page.tsx`, `app/feedback/page.tsx`, `app/insights/page.tsx`
- `app/settings/page.tsx` - AI model, API keys, microphone filter, recording limit
- `components/chat/` - `ChatComposer.tsx`, `ChatTurn.tsx` (shows heard vs reference sounds)
- `components/results/VerdictCard.tsx` - Correct / incorrect / unclear verdict
- `components/layout/Sidebar.tsx` - Navigation (`menuItems` array)
- `lib/verdict.ts` - Verdict rules (phoneme result wins over AI estimate)
- `types/index.ts` - TypeScript types

### Backend (`backend/`)
- `server.py` - Entry point; `app.py` - FastAPI app
- `api/routers/` - Route registration; `api/endpoints/` - Handlers; `api/schemas/` - Pydantic schemas
- `src/config.py` - Settings
- `src/db/` - MongoDB access (recordings, references, attempts, API keys)
- `src/pronunciation/` - Phoneme recognition, alignment, assessment, feedback, seed data
- `src/insights/` - AI model discovery, prompts and engines (`engines/gemini.py`, `engines/openai_audio.py`)

Dependency direction: `server.py -> app.py -> api/routers -> api/endpoints -> src/*`. `src/` never imports `api/`.

## API Endpoints

- `GET /health` - Health and database status
- `GET /api/options` - Available AI models and provider errors
- `GET /api/pronunciation/references` - List reference words
- `GET|PATCH /api/pronunciation/references/{word}` - Get / update a reference
- `POST /api/pronunciation/references/{word}/audio` - Add reference audio
- `GET /api/pronunciation/references/{word}/audio/{audio_id}` - Get reference audio
- `POST /api/pronunciation/verify` - Phoneme-level verification of a recording against a word
- `POST /api/pronunciation/recognize` - Phonemes heard in a recording (no verdict)
- `GET /api/pronunciation/history` - Verification history
- `GET|POST /api/recordings`, `GET|DELETE /api/recordings/{id}`, `GET /api/recordings/{id}/audio`
- `POST /api/recordings/{id}/analyze` - AI analysis with the selected model
- `GET /api/settings/api-keys`, `PUT|DELETE /api/settings/api-keys/{provider}` - Provider API keys

## Development Notes

### Adding reference words
Add entries to `backend/src/pronunciation/seed_data.py`, then run `python -m src.pronunciation.seed`.
Only references with `verification_status=verified` are assessed
(`PRONUNCIATION_REQUIRE_VERIFIED_REFERENCE`).

### Evaluating accuracy
`python -m evaluation.evaluate <folder>` compares the pronunciation check with an expert's
transcriptions (`labels.csv`) and writes accuracy measures. See `backend/evaluation/README.md`.

### Adding pages
1. Create `frontend/app/[page-name]/page.tsx`
2. Add a menu item in `components/layout/Sidebar.tsx`
3. Add interface text to both `lib/i18n/en.ts` and `lib/i18n/ms.ts`

### Adding API endpoints
1. Handler in `backend/api/endpoints/[name].py`, schema in `backend/api/schemas/`
2. Register in `backend/api/routers/`
3. Business logic and database access go in `backend/src/`

## Important Notes

1. **PowerShell Execution Policy**: On Windows, npx may be blocked. Use `cmd /c` prefix for npm commands.
2. **MongoDB** must be running before starting the backend.
3. **Virtual Environment**: Always activate the Python venv before running backend commands.
4. **Ports**: frontend 3000, backend `SERVER_PORT` (default 8000). `NEXT_PUBLIC_API_URL` must point
   at the backend, and the frontend origin must be in `BACKEND_CORS_ORIGINS`.

## Future Work

- Fine-tune a phoneme recognizer on Malay speech for more accurate pronunciation checks
- Verify more reference words and add native-speaker reference audio
- Cloud storage for audio files
- Frontend tests (React Testing Library)
- Rate limiting, logging and monitoring
