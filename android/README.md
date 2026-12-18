# TAPO Live Viewer — Android Client

Lightweight WebView app that connects to the TAPO Live Viewer running on your PC/server.

## Build the APK

### Option A — GitHub Actions (easiest)
Push a tag or trigger the workflow. The APK will appear in the Actions artifacts / Releases.

### Option B — Local (Android Studio)
1. Open the `android/` folder in Android Studio
2. Build → Build Bundle(s) / APK(s) → Build APK(s)
3. APK is in `android/app/build/outputs/apk/debug/`

## Sideload
1. Enable "Install unknown apps" for your browser/file manager
2. Transfer the APK to the phone
3. Open it and install
4. Enter the IP of the PC running the viewer (e.g. `192.168.12.205:5000`)

## Notes
- The viewer server must be running on a machine reachable from the phone (same Wi-Fi)
- Camera Account credentials are stored on the PC, not the phone
