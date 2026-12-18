# Changelog

## 1.20 — 2026-12-18
- Mode dropdown on the live feed overlay (change latency/quality while watching)
- High-framerate modes: High FPS, High FPS HD
- Additional presets: Ultra Low Latency, Fast, Balanced, HD, Max Quality
- Default mode set to High FPS

## 1.15 — 2026-12-18
- Maistro-style UI: glassmorphism, teal/orange palette, radial gradients
- Tabbed main page (Live, Cameras, Discover, Virtual Cam, Settings)
- Side panel with Recent cameras + Quick Connect
- Persistent credentials in cameras.json

## 1.10 — 2026-12-18
- One-click `start.bat` launcher
- `build-exe.bat` for standalone EXE via PyInstaller

## 1.05 — 2026-12-18
- Low-latency streaming (stream2 default, FFMPEG low-delay, frame dropping)
- Multi-view grid
- Persistent camera list

## 1.00 — 2026-12-17
- Initial release
- LAN discovery, RTSP viewing, virtual camera for OBS

## 1.21 — 2026-12-18
- Automated version bumping on every start (Maistro-style)
- VERSION file + version.py helper
- bump.bat / bump.sh for manual bumps (patch/minor/major)

## 1.22 — 2026-12-18
- start.bat now opens the browser automatically
- WebSocket feed endpoint (`/ws/<camera_id>`) via flask-sock (optional, MJPEG still default)
- Investigated asyncio: Flask is sync; full asyncio rewrite would use something like FastAPI + uvicorn for higher concurrency, but current threaded MJPEG + WebSocket covers most needs

## 1.30 — 2026-12-18
- Standalone desktop mode (`desktop.py`) — native window, no external browser
- Auto-update check against GitHub releases
- `build-exe.bat` produces a single EXE
- GitHub Actions workflow to build and release the EXE on tags
