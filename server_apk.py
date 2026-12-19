import http.server
import socketserver
import os

PORT = 8080
DIRECTORY = os.path.dirname(os.path.abspath(__file__))

class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if path == "/" or path == "/index.html":
            return os.path.join(DIRECTORY, "index.html")
        if path == "/app-release.apk":
            return os.path.join(DIRECTORY, "android/app/build/outputs/apk/release/app-release.apk")
        if path == "/app-debug.apk":
            return os.path.join(DIRECTORY, "android/app/build/outputs/apk/debug/app-debug.apk")
        return super().translate_path(path)

with socketserver.TCPServer(("", PORT), Handler) as httpd:
    print(f"Serving TAPO Download Page on http://0.0.0.0:{PORT}")
    httpd.serve_forever()
