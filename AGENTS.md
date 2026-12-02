# KitaBicara - Project Documentation for Agents

## Project Overview

KitaBicara is a Malay pronunciation error detection system for non-Malay students at Universiti Utara Malaysia (UUM). The system helps users improve their Malay pronunciation through audio recording, speech recognition, pronunciation analysis, and learning feedback.

## Technology Stack

### Frontend
- **Framework**: Next.js 14 with App Router
- **Language**: TypeScript
- **Styling**: Tailwind CSS with custom color palette
- **State Management**: React Hooks
- **HTTP Client**: Axios
- **Form Validation**: React Hook Form + Zod
- **Audio Recording**: MediaRecorder API (browser native)
- **Icons**: Lucide React

### Backend
- **Framework**: FastAPI
- **Language**: Python 3.10+
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy
- **Data Validation**: Pydantic v2
- **ASGI Server**: Uvicorn

## Build Commands

### Frontend
```bash
cd frontend
npm install              # Install dependencies
npm run dev              # Start development server (localhost:3000)
npm run build            # Build for production
npm run start            # Start production server
npm run lint             # Run ESLint
```

### Backend
```bash
cd backend
python -m venv .venv                    # Create virtual environment
.venv\Scripts\activate                  # Activate venv (Windows)
source .venv/bin/activate               # Activate venv (Unix)
pip install -r requirements.txt         # Install dependencies
uvicorn app.main:app --reload           # Start development server (localhost:8000)
```

## Database Setup

```bash
# Create database
createdb kitabicara

# Create tables (from backend directory with venv activated)
python -c "from app.database import engine, Base; Base.metadata.create_all(bind=engine)"
```

## Environment Configuration

### Frontend (.env.local)
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Backend (.env)
```
DATABASE_URL=postgresql://user:password@localhost:5432/kitabicara
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
BACKEND_CORS_ORIGINS=["http://localhost:3000","http://localhost:3001"]
MAX_UPLOAD_SIZE=10485760
UPLOAD_DIR=uploads
ASR_LANGUAGE=ms
```

## Project Structure

### Frontend Key Files
- `app/page.tsx` - Landing page
- `app/dashboard/page.tsx` - Dashboard with stats and activity
- `app/workspace/page.tsx` - Main pronunciation workspace
- `components/layout/Sidebar.tsx` - Navigation sidebar
- `hooks/useAudioRecorder.ts` - Audio recording hook
- `lib/api.ts` - API client with axios
- `lib/data.ts` - Sample target words data
- `types/index.ts` - TypeScript type definitions

### Backend Key Files
- `app/main.py` - FastAPI application entry point
- `app/core/config.py` - Configuration settings
- `app/database/__init__.py` - Database connection
- `app/models/` - SQLAlchemy database models
- `app/schemas/` - Pydantic schemas for API
- `app/api/routers/` - API route handlers

## Color Palette

The design system uses a teal/mint green color scheme:
- Primary Dark: `#0D4F4F` (Dark teal green)
- Primary Light: `#1A6B6B`
- Secondary: `#A8D5BA` (Soft mint green)
- Background: `#F8F9FA` (Off-white)
- Text Primary: `#2D3436` (Charcoal gray)
- Text Secondary: `#636E72`
- Success: `#2ECC71` (Green)
- Warning: `#F39C12` (Amber)
- Error: `#E74C3C` (Soft red)

## Current Implementation Status

### Completed ✅
- Full frontend with all pages (Landing, Dashboard, Workspace, Error Detection, Feedback, History, Settings)
- Audio recording using MediaRecorder API
- Responsive sidebar navigation
- Design system with reusable UI components
- Backend FastAPI structure with all routers
- Database models for all entities
- API schemas with Pydantic
- Placeholder implementations for ASR and pronunciation analysis

### Needs Integration 🔄
- Real speech recognition (currently using placeholder)
- Real pronunciation analysis (currently using placeholder)
- User authentication system
- Cloud storage for audio files

### Limitations ⚠️
- Backend returns placeholder data for transcription and analysis
- No user authentication implemented yet
- Audio files stored locally
- Pronunciation analysis based on basic text comparison

## Development Notes

### Adding New Target Words
Edit `frontend/lib/data.ts` and add to `sampleTargetWords` array. Each word should have:
- id (string)
- word (string)
- meaning (string, optional)
- example (string, optional)
- pronunciation (string, optional)
- category (string, optional)

### Adding New Pages
1. Create page in `frontend/app/[page-name]/page.tsx`
2. Use `Sidebar` component for consistent layout
3. Add menu item in `components/layout/Sidebar.tsx` menuItems array

### Adding API Endpoints
1. Create router in `backend/app/api/routers/[name].py`
2. Register in `backend/app/main.py`
3. Add schema in `backend/app/schemas/` if needed
4. Add model in `backend/app/models/` if needed

## API Endpoints

- `POST /api/audio/upload` - Upload audio recording
- `POST /api/speech-to-text` - Transcribe audio
- `POST /api/pronunciation/analyze` - Analyze pronunciation
- `GET /api/pronunciation/feedback/{analysis_id}` - Get feedback
- `GET /api/history` - Get recording history
- `GET /api/history/{recording_id}` - Get specific recording
- `DELETE /api/history/{recording_id}` - Delete recording
- `GET /api/settings` - Get user settings
- `PUT /api/settings` - Update user settings

## Testing

The project currently has basic structure for testing but comprehensive tests are not yet implemented. When adding tests:
- Frontend: Use React Testing Library
- Backend: Use pytest with pytest-asyncio

## Important Notes

1. **PowerShell Execution Policy**: On Windows, npx may be blocked. Use `cmd /c` prefix for npm commands.
2. **Database**: PostgreSQL must be running before starting backend.
3. **Virtual Environment**: Always activate Python venv before running backend commands.
4. **Port Conflicts**: Ensure ports 3000 (frontend) and 8000 (backend) are available.
5. **Placeholder Data**: Current backend implementations return placeholder data. Real integration needed for production.

## Future Work

- Fine-tune a phoneme recognizer on Malay speech for more accurate pronunciation checks
- Implement phoneme-level pronunciation analysis
- Add user authentication with JWT
- Implement cloud storage for audio files
- Add comprehensive testing suite
- Implement caching for frequently accessed data
- Add rate limiting to API endpoints
- Implement logging and monitoring
