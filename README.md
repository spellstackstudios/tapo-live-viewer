# TAPO Live Viewer

A local web application to discover TAPO (TP-Link) cameras on your LAN, view their live RTSP feeds in the browser, and output a selected feed as a **virtual camera** for use in OBS Studio.

## Features

- Manual camera addition with Camera Account credentials
- LAN discovery (scans for open ports 554 RTSP / 2020 ONVIF)
- Live MJPEG viewing in the browser
- Virtual camera output via `pyvirtualcam` (for OBS, Zoom, etc.)
- Clean dark UI

## Prerequisites

1. **TAPO Camera Account** (required for RTSP)
   - Open the Tapo app → select camera → Settings (gear) → Advanced Settings → **Camera Account**
   - Create a username and password
   - This is **separate** from your TP-Link cloud login

2. **Python 3.8+**
3. **FFmpeg** (usually included with `opencv-python`)
4. **Virtual Camera Driver** (for the virtual camera feature):
   - **Windows**: Install [OBS Studio](https://obsproject.com/). Its built-in Virtual Camera works with `pyvirtualcam`.
   - **Linux**: Install `v4l2loopback`
   - **macOS**: Additional setup may be needed (see pyvirtualcam docs)

## Installation

```bash
cd tapo-viewer
pip install -r requirements.txt
```

## Running

```bash
python app.py
```

Open **http://localhost:5000** in your browser.

The app binds to `0.0.0.0` so other devices on the LAN can access it if needed.

## Usage

1. **Add a camera**: Enter the camera's IP (find it in the Tapo app under Device Info, or your router's DHCP list), the Camera Account username/password, and choose stream quality.
2. Click **Add & Test** — it will verify the RTSP connection.
3. Click the camera in the list to view the live feed.
4. Click **Start Virtual Camera** to begin outputting the feed as a virtual webcam.
5. In **OBS**:
   - Add Source → **Video Capture Device**
   - Select the virtual camera that appears (often named after the pyvirtualcam device)
   
   **Alternative (recommended for best quality/lowest latency)**: In OBS, add a **Media Source**, uncheck "Local File", and paste the RTSP URL directly:
   ```
   rtsp://username:password@CAMERA_IP:554/stream1
   ```

## Discovery

Click **Scan LAN** to find devices with open RTSP (554) or ONVIF (2020) ports on your local subnet. Click a result to fill in the IP field, then enter credentials and add it.

## Notes & Limitations

- Battery-powered TAPO cameras generally do **not** support RTSP.
- Virtual camera output runs at ~20fps / 720p or 1080p by default for compatibility.
- Credentials are stored only in memory (not persisted to disk).
- Cloud account login is not implemented in this version (LAN + Camera Account is the reliable path).
- For production or multi-camera use, consider tools like **go2rtc** or **MediaMTX** which handle WebRTC/HLS more efficiently.

## Troubleshooting

- **"Could not connect"**: Double-check the Camera Account was created in the Tapo app, and the IP is correct. Test the URL in VLC first: `Media → Open Network Stream`.
- Virtual camera doesn't appear: Make sure OBS is installed (Windows) or the virtual camera backend is running. Restart the app after installing.
- High latency: Use the direct RTSP Media Source in OBS instead of the virtual camera path.

## RTSP URL Format (TAPO)

```
rtsp://USERNAME:PASSWORD@IP:554/stream1   # High quality
rtsp://USERNAME:PASSWORD@IP:554/stream2   # Lower quality / substream
```

Dual-lens models may use `/stream6` and `/stream7` for the telephoto lens.
