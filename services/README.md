# Windows services

Runs BicaraKita as two Windows services using [WinSW](https://github.com/winsw/winsw):

| Service | Runs | Port | Depends on |
|---|---|---|---|
| `kita-backend` | `backend\.venv\Scripts\python.exe server.py` (auto-reload off) | `SERVER_PORT` in `backend\.env` (8000) | `MongoDB` |
| `kita-frontend` | `next start` (production build) | `-p` in `frontend\kita-frontend.xml` (3001) | `kita-backend` |

Both start automatically at boot (delayed) and restart on failure.

## Install / update
Stop your dev servers (ports 8000 / 3001 must be free), then:

```powershell
powershell -ExecutionPolicy Bypass -File D:\kita\services\install.ps1
```

It asks for Administrator rights, downloads WinSW (pinned, not committed), builds the frontend
and installs + starts both services. Re-run it after pulling changes to rebuild and restart.
Use `-SkipBuild` to reinstall without rebuilding.

## Manage
```powershell
Get-Service kita-*                 # status
Restart-Service kita-backend       # after editing backend code or .env (admin)
services\backend\kita-backend.exe status
```
Logs: `services\logs\` (`*.out.log`, `*.err.log`, `*.wrapper.log`).

## Remove
```powershell
powershell -ExecutionPolicy Bypass -File D:\kita\services\uninstall.ps1
```

## Notes
- Services run as LocalSystem, so the phoneme model (wav2vec2) is cached under the system profile
  (downloaded again on first use).
- `NEXT_PUBLIC_API_URL` is baked into the frontend at build time; re-run `install.ps1` after changing it.
- The frontend port must be in the backend's `BACKEND_CORS_ORIGINS`.
