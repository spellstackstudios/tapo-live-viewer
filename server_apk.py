import http.server
import socketserver
import os
import glob

PORT = 8080
DIRECTORY = os.path.dirname(os.path.abspath(__file__))

class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if path == "/" or path == "/index.html":
            return os.path.join(DIRECTORY, "index.html")

        release_dir = os.path.join(DIRECTORY, "android", "app", "build", "outputs", "apk", "release")
        if path.endswith(".apk") or path == "/app-release.apk":
            apks = glob.glob(os.path.join(release_dir, "*.apk"))
            if apks:
                return apks[0]

        debug_dir = os.path.join(DIRECTORY, "android", "app", "build", "outputs", "apk", "debug")
        if path == "/app-debug.apk":
            apks = glob.glob(os.path.join(debug_dir, "*.apk"))
            if apks:
                return apks[0]

        return super().translate_path(path)

with socketserver.TCPServer(("", PORT), Handler) as httpd:
    print(f"Serving TAPO Download Page on http://0.0.0.0:{PORT}")
    httpd.serve_forever()
