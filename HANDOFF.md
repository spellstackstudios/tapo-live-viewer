# TAPO Live Viewer — Handoff

**Revision:** 1.20  
**Date:** 2026-12-18  
**Repo:** https://github.com/spellstackstudios/tapo-live-viewer

## Current state
- Flask app with persistent cameras (`cameras.json`)
- Maistro-inspired UI (glass, tabs, side panel)
- Live mode dropdown on the feed (Ultra / High FPS / High FPS HD / Fast / Balanced / HD / Max)
- Virtual camera support via pyvirtualcam
- `start.bat` and `build-exe.bat` for easy Windows run

## How to run
```powershell
git pull
start.bat
# or
python app.py
```
Open http://localhost:5000

## Key files
- `app.py` — backend, presets, streaming, persistence
- `templates/index.html` — UI
- `cameras.json` — saved cameras (created at runtime)
- `start.bat` — one-click launcher
- `CHANGELOG.md` — version history

## Notes
- Requires Camera Account created in Tapo app (Advanced Settings → Camera Account)
- Battery cameras generally do not support RTSP
- Default mode is High FPS
- Revision number prints in CLI and is available at `/api/info`

## Next ideas
- PTZ controls
- Snapshot / recording
- Multi-user or auth
- WebRTC for even lower latency

## Versioning
- Revision auto-bumps on every `python app.py` / `start.bat` run.
- Stored in `VERSION`.
- Manual bump: `python version.py` (patch), `python version.py minor`, or `python version.py major`.
- CLI prints the new revision at startup.
