#!/usr/bin/env python3
"""
TAPO Live Viewer - Standalone Desktop
Runs the viewer in a native window (no external browser).
Auto-updates from GitHub on start.
"""
import os
import sys
import threading
import time
import urllib.request
import json
from pathlib import Path

# Ensure we can import from the same folder
sys.path.insert(0, str(Path(__file__).parent))

def check_update():
    """Check GitHub for a newer release and notify."""
    try:
        url = "https://api.github.com/repos/spellstackstudios/tapo-live-viewer/releases/latest"
        with urllib.request.urlopen(url, timeout=5) as r:
            data = json.loads(r.read().decode())
            latest = data.get("tag_name", "").lstrip("v")
            from version import get_version
            current = get_version()
            if latest and latest != current:
                print(f"Update available: {current} → {latest}")
                print(f"Download: {data.get('html_url')}")
                return data.get("html_url")
    except Exception:
        pass
    return None

def run_server():
    """Start Flask in a background thread."""
    from app import app
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True, use_reloader=False)

def main():
    print("TAPO Live Viewer Desktop")
    print("Checking for updates...")
    check_update()

    # Start Flask in background
    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    time.sleep(1.5)  # let server boot

    # Open native window
    try:
        import webview
        webview.create_window(
            "TAPO Live Viewer",
            "http://127.0.0.1:5000",
            width=1400,
            height=900,
            resizable=True,
            min_size=(900, 600),
        )
        webview.start()
    except ImportError:
        print("pywebview not installed. Falling back to browser.")
        import webbrowser
        webbrowser.open("http://127.0.0.1:5000")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
