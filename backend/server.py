"""BicaraKita API server entry point.

Run: python server.py   (or: uvicorn app:app --reload)
"""

import uvicorn

from src.config import BACKEND_DIR, settings

if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host=settings.SERVER_HOST,
        port=settings.SERVER_PORT,
        app_dir=str(BACKEND_DIR),
        reload=settings.SERVER_RELOAD,
        reload_dirs=[str(BACKEND_DIR)] if settings.SERVER_RELOAD else None,
        reload_excludes=[str(BACKEND_DIR / ".venv")] if settings.SERVER_RELOAD else None,
    )
