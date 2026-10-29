# KitaBicara - Sistem Pengesanan Kesalahan Sebutan Bahasa Melayu

KitaBicara adalah sistem pengesanan kesalahan sebutan bahasa Melayu yang dibangunkan untuk membantu pelajar bukan Melayu di Universiti Utara Malaysia (UUM) meningkatkan penguasaan sebutan bahasa Melayu melalui rakaman suara, analisis pertuturan dan maklum balas pembelajaran.

## Ciri-ciri Utama

- 🎤 **Rakaman Audio** - Rakam sebutan perkataan bahasa Melayu menggunakan mikrofon peranti
- 📝 **Pengecaman Pertuturan** - Transkripsi audio kepada teks menggunakan teknologi ASR
- 🔍 **Pengesanan Kesalahan** - Analisis perbezaan sebutan dan pengenalpastian kesalahan
- 💡 **Maklum Balas Pembelajaran** - Cadangan pembetulan dan tips peningkatan
- 📊 **Sejarah Rakaman** - Semak kemajuan dan rekod latihan sebutan
- ⚙️ **Tetapan Peribadi** - Sesuaikan pengalaman pembelajaran mengikut keutamaan

## Teknologi yang Digunakan

### Frontend
- **Framework**: Next.js 14 dengan App Router
- **Bahasa**: TypeScript
- **Styling**: Tailwind CSS
- **State Management**: React Hooks
- **HTTP Client**: Axios
- **Form Validation**: React Hook Form + Zod
- **Audio Recording**: MediaRecorder API
- **Icons**: Lucide React

### Backend
- **Framework**: FastAPI
- **Bahasa**: Python 3.10+
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy
- **Data Validation**: Pydantic
- **ASGI Server**: Uvicorn

## Struktur Projek

```
kita/
├── frontend/                 # Next.js Frontend Application
│   ├── app/                 # Next.js App Router pages
│   │   ├── dashboard/      # Dashboard page
│   │   ├── workspace/      # Pronunciation workspace
│   │   ├── error-detection/ # Error detection page
│   │   ├── feedback/       # Feedback page
│   │   ├── history/        # Recording history page
│   │   └── settings/       # Settings page
│   ├── components/         # Reusable React components
│   │   ├── layout/        # Layout components (Sidebar)
│   │   └── ui/            # UI components (Button, Card, Input)
│   ├── hooks/             # Custom React hooks
│   ├── lib/               # Utility functions and API client
│   ├── types/             # TypeScript type definitions
│   └── public/            # Static assets
│
├── backend/                # FastAPI Backend Application
│   ├── app/
│   │   ├── api/           # API endpoints
│   │   │   └── routers/   # API route handlers
│   │   ├── core/          # Core configuration
│   │   ├── database/      # Database connection
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic schemas
│   │   └── services/      # Business logic services
│   ├── uploads/           # Audio file storage
│   └── requirements.txt   # Python dependencies
│
└── README.md              # This file
```

## Prasyarat Sebelum Memulakan

### Frontend
- Node.js 18.x atau lebih tinggi
- npm atau yarn

### Backend
- Python 3.10 atau lebih tinggi
- PostgreSQL 12 atau lebih tinggi
- pip (Python package manager)

## Pemasangan

### 1. Clone Repository

```bash
git clone <repository-url>
cd kita
```

### 2. Setup Frontend

```bash
cd frontend

# Install dependencies
npm install

# Create environment file
cp .env.local.example .env.local

# Configure environment variables in .env.local
# NEXT_PUBLIC_API_URL=http://localhost:8000

# Start development server
npm run dev
```

Frontend akan berjalan di `http://localhost:3000`

### 3. Setup Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create environment file
cp .env.example .env

# Configure environment variables in .env
# DATABASE_URL=postgresql://user:password@localhost:5432/kitabicara
# SECRET_KEY=your-secret-key-here

# Create database
# Using psql:
createdb kitabicara

# Or using SQLAlchemy (create a script to initialize tables)
python -c "from app.database import engine, Base; Base.metadata.create_all(bind=engine)"

# Start development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend API akan berjalan di `http://localhost:8000`

### 4. Setup PostgreSQL Database

```bash
# Create database
createdb kitabicara

# Create tables (run from backend directory with virtual environment activated)
python -c "from app.database import engine, Base; Base.metadata.create_all(bind=engine)"
```

## Penggunaan

### Memulakan Aplikasi

1. **Start Backend**:
   ```bash
   cd backend
   .venv\Scripts\activate  # Windows
   uvicorn app.main:app --reload
   ```

2. **Start Frontend** (in terminal baru):
   ```bash
   cd frontend
   npm run dev
   ```

3. **Akses Aplikasi**:
   - Buka browser dan pergi ke `http://localhost:3000`
   - Halaman utama akan dipaparkan

### Aliran Kerja Pengguna

1. **Pilih Perkataan** - Dari senarai perkataan sasaran di workspace
2. **Rakam Sebutan** - Tekan butang "Mula Merakam" dan sebut perkataan
3. **Analisis** - Tekan "Analisis Sebutan" untuk memproses rakaman
4. **Lihat Keputusan** - Paparkan transkripsi, ketepatan, dan maklum balas
5. **Latihan Semula** - Cuba lagi atau pilih perkataan baru

## API Endpoints

### Audio
- `POST /api/audio/upload` - Muat naik rakaman audio

### Speech-to-Text
- `POST /api/speech-to-text` - Transkripsi audio kepada teks

### Pronunciation Analysis
- `POST /api/pronunciation/analyze` - Analisis kesalahan sebutan
- `GET /api/pronunciation/feedback/{analysis_id}` - Dapatkan maklum balas

### History
- `GET /api/history` - Dapatkan semua sejarah rakaman
- `GET /api/history/{recording_id}` - Dapatkan rakaman spesifik
- `DELETE /api/history/{recording_id}` - Padam rakaman

### Settings
- `GET /api/settings` - Dapatkan tetapan pengguna
- `PUT /api/settings` - Kemaskini tetapan pengguna

## Konfigurasi

### Frontend Environment Variables (.env.local)
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Backend Environment Variables (.env)
```
DATABASE_URL=postgresql://user:password@localhost:5432/kitabicara
SECRET_KEY=your-secret-key-here-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
BACKEND_CORS_ORIGINS=["http://localhost:3000","http://localhost:3001"]
MAX_UPLOAD_SIZE=10485760
UPLOAD_DIR=uploads
ASR_MODEL=whisper
ASR_LANGUAGE=ms
```

## Pembangunan

### Menambah Perkataan Baru

Untuk menambah perkataan baharu ke senarai perkataan sasaran:

1. Edit `frontend/lib/data.ts`
2. Tambah perkataan baru ke array `sampleTargetWords`
3. Contoh:
```typescript
{
  id: "16",
  word: "pergi",
  meaning: "go",
  example: "Saya pergi ke sekolah.",
  pronunciation: "pər-gi",
  category: "verbs",
}
```

### Menambah Halaman Baru

1. Buat fail baru di `frontend/app/[nama-halaman]/page.tsx`
2. Import dan gunakan komponen `Sidebar` untuk layout yang konsisten
3. Tambah item menu di `components/layout/Sidebar.tsx`

### Menambah API Endpoint Baru

1. Buat router baru di `backend/app/api/routers/[nama-router].py`
2. Daftarkan router di `backend/app/main.py`
3. Tambah schema di `backend/app/schemas/` jika perlu
4. Tambah model di `backend/app/models/` jika perlu

## Status Projek

### Fungsi yang Telah Dilaksanakan ✅
- Landing page dengan navigasi, hero, features, dan footer
- Dashboard dengan sidebar dan navigasi responsif
- Workspace sebutan dengan pemilihan perkataan
- Rakaman audio menggunakan MediaRecorder API
- Paparan transkripsi
- Panel analisis kesalahan sebutan
- Panel maklum balas dan ketepatan
- Halaman pengesanan kesalahan
- Halaman maklum balas sebutan
- Halaman sejarah rakaman
- Halaman tetapan
- Backend FastAPI dengan struktur modular
- Model database SQLAlchemy
- API schemas Pydantic
- API routers untuk semua endpoint

### Fungsi yang Memerlukan Integrasi Tambahan 🔄
- Pengecaman pertuturan sebenar (Whisper atau model lain)
- Analisis fonem terperinci
- Sistem pengesahan pengguna
- Penyimpanan audio di cloud storage

### Batasan Semasa ⚠️
- Backend menggunakan data placeholder untuk transkripsi dan analisis
- Sistem belum mempunyai pengesahan pengguna
- Rakaman audio disimpan secara lokal
- Analisis kesalahan berdasarkan perbandingan teks asas

## Pengujian

### Frontend
```bash
cd frontend
npm run lint
npm run build
```

### Backend
```bash
cd backend
pytest
```

## Pengembangan Masa Hadapan

- [ ] Integrasi model Whisper untuk pengecaman pertuturan
- [ ] Analisis fonem yang lebih terperinci
- [ ] Sistem pengesahan pengguna dengan JWT
- [ ] Penyimpanan audio di AWS S3 atau GCS
- [ ] Paparan kemajuan dan statistik lanjutan
- [ ] Mod latihan dengan pelbagai tahap kesukaran
- [ ] Sokongan untuk ayat penuh, bukan hanya perkataan tunggal
- [ ] Integrasi dengan sistem pembelajaran UUM

## Lesen

Projek ini dibangunkan sebagai Projek Tahun Akhir (FYP) untuk Universiti Utara Malaysia.

## Sokongan

Untuk sebarang pertanyaan atau isu teknikal, sila hubungi pasukan pembangun projek.

## Penghargaan

- Universiti Utara Malaysia (UUM)
- Pasukan pembangun KitaBicara
- Komuniti open source untuk perpustakaan dan alat yang digunakan
