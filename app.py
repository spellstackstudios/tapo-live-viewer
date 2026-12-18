#!/usr/bin/env python3
"""
TAPO Live Viewer - Modern IP Camera Experience
Persistent cameras, multi-view grid, low-latency streaming, virtual cam for OBS.
"""

from version import get_version, bump_version
REVISION = get_version()
# Auto-bump on each start (Maistro-style). Comment the next line to disable.
REVISION = bump_version()

import os
import socket
import threading
import time
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from flask import Flask, render_template, Response, request, jsonify
try:
    from flask_sock import Sock
    SOCK_AVAILABLE = True
except ImportError:
    SOCK_AVAILABLE = False
    Sock = None

import cv2
import numpy as np

try:
    import pyvirtualcam
    from pyvirtualcam import PixelFormat
    VIRTUALCAM_AVAILABLE = True
except ImportError:
    VIRTUALCAM_AVAILABLE = False

app = Flask(__name__)
if SOCK_AVAILABLE:
    sock = Sock(app)
else:
    sock = None
app.config['SECRET_KEY'] = 'tapo-viewer-secret'

# Persistence
DATA_FILE = Path(__file__).parent / "cameras.json"

def load_cameras():
    if DATA_FILE.exists():
        try:
            with open(DATA_FILE) as f:
                data = json.load(f)
                return data.get("cameras", {}), data.get("next_id", 1)
        except Exception:
            pass
    return {}, 1

def save_cameras():
    try:
        with open(DATA_FILE, "w") as f:
            json.dump({"cameras": cameras, "next_id": camera_id_counter}, f, indent=2)
    except Exception as e:
        print(f"Save error: {e}")

cameras, camera_id_counter = load_cameras()
virtual_cam_thread = None
virtual_cam_running = False
virtual_cam_camera_id = None
lock = threading.Lock()

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def get_subnet(ip):
    parts = ip.split('.')
    return f"{parts[0]}.{parts[1]}.{parts[2]}"

def check_port(ip, port, timeout=0.4):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
    except Exception:
        return False

def discover_cameras(subnet=None, ports=(554, 2020)):
    if not subnet:
        local_ip = get_local_ip()
        subnet = get_subnet(local_ip)
    found = []
    ips = [f"{subnet}.{i}" for i in range(1, 255)]
    def check_ip(ip):
        for port in ports:
            if check_port(ip, port):
                return {"ip": ip, "port": port, "type": "RTSP" if port == 554 else "ONVIF"}
        return None
    with ThreadPoolExecutor(max_workers=60) as executor:
        futures = {executor.submit(check_ip, ip): ip for ip in ips}
        for future in as_completed(futures):
            result = future.result()
            if result:
                found.append(result)
    return found

def build_rtsp_url(ip, username, password, stream="stream2", port=554):
    return f"rtsp://{username}:{password}@{ip}:{port}/{stream}"

def open_rtsp_low_latency(url):
    os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = (
        "rtsp_transport;tcp|fflags;nobuffer|flags;low_delay|max_delay;0|"
        "reorder_queue_size;0|buffer_size;512000"
    )
    cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
    if cap.isOpened():
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


PRESETS = {
    "ultra": {"stream": "stream2", "max_w": 480, "quality": 40, "drop": 5, "label": "Ultra Low Latency"},
    "highfps": {"stream": "stream2", "max_w": 640, "quality": 50, "drop": 0, "label": "High FPS"},
    "highfps_hd": {"stream": "stream1", "max_w": 960, "quality": 55, "drop": 0, "label": "High FPS HD"},
    "fast": {"stream": "stream2", "max_w": 960, "quality": 60, "drop": 1, "label": "Fast"},
    "balanced": {"stream": "stream2", "max_w": 1280, "quality": 70, "drop": 0, "label": "Balanced"},
    "hd": {"stream": "stream1", "max_w": 1920, "quality": 80, "drop": 0, "label": "HD"},
    "max": {"stream": "stream1", "max_w": 2560, "quality": 90, "drop": 0, "label": "Max Quality"},
}
current_preset = "highfps"

def get_preset():
    return PRESETS.get(current_preset, PRESETS["fast"])

def test_rtsp(url):
    cap = open_rtsp_low_latency(url)
    if not cap.isOpened():
        return False
    ret, frame = cap.read()
    cap.release()
    return ret and frame is not None

def generate_mjpeg(camera_id):
    if camera_id not in cameras:
        return
    cam = cameras[camera_id]
    preset = get_preset()
    # Rebuild URL with preset stream if different
    stream = preset["stream"]
    url = build_rtsp_url(cam["ip"], cam["username"], cam["password"], stream)
    cap = open_rtsp_low_latency(url)
    if not cap.isOpened():
        yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + b'' + b'\r\n')
        return
    try:
        while True:
            drops = preset.get("drop", 1)
            for _ in range(max(1, drops)):
                cap.grab()
            ret, frame = cap.retrieve()
            if not ret:
                time.sleep(0.005)
                continue
            h, w = frame.shape[:2]
            max_w = preset.get("max_w", 960)
            if w > max_w:
                scale = max_w / w
                frame = cv2.resize(frame, (max_w, int(h * scale)), interpolation=cv2.INTER_LINEAR)
            q = preset.get("quality", 60)
            ret, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, q])
            if not ret:
                continue
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n')
    finally:
        cap.release()

def virtual_camera_worker(camera_id):
    global virtual_cam_running
    if not VIRTUALCAM_AVAILABLE or camera_id not in cameras:
        return
    url = cameras[camera_id].get("rtsp_url")
    if not url:
        return
    cap = open_rtsp_low_latency(url)
    if not cap.isOpened():
        return
    ret, frame = cap.read()
    if not ret:
        cap.release()
        return
    h, w = frame.shape[:2]
    tw, th = (1920, 1080) if w > 1600 else (1280, 720)
    try:
        with pyvirtualcam.Camera(width=tw, height=th, fps=30, fmt=PixelFormat.BGR) as vcam:
            print(f"Virtual camera: {vcam.device}")
            virtual_cam_running = True
            while virtual_cam_running:
                for _ in range(2):
                    cap.grab()
                ret, frame = cap.retrieve()
                if not ret:
                    time.sleep(0.01)
                    continue
                frame = cv2.resize(frame, (tw, th))
                vcam.send(frame)
                vcam.sleep_until_next_frame()
    except Exception as e:
        print(f"Virtual cam error: {e}")
    finally:
        cap.release()
        virtual_cam_running = False

@app.route('/')
def index():
    return render_template('index.html', virtualcam_available=VIRTUALCAM_AVAILABLE)

@app.route('/api/discover', methods=['POST'])
def api_discover():
    data = request.get_json() or {}
    found = discover_cameras(data.get('subnet'))
    return jsonify({"found": found, "local_ip": get_local_ip()})

@app.route('/api/cameras', methods=['GET'])
def api_list_cameras():
    return jsonify(list(cameras.values()))

@app.route('/api/cameras', methods=['POST'])
def api_add_camera():
    global camera_id_counter
    data = request.get_json()
    ip = data.get('ip', '').strip()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    name = data.get('name', f'Camera {camera_id_counter}').strip()
    stream = data.get('stream', 'stream2')
    if not ip or not username or not password:
        return jsonify({"error": "IP, username, and password required"}), 400
    rtsp_url = build_rtsp_url(ip, username, password, stream)
    if not test_rtsp(rtsp_url):
        return jsonify({"error": "Could not connect. Check Camera Account in Tapo app."}), 400
    cam_id = str(camera_id_counter)
    camera_id_counter += 1
    cameras[cam_id] = {
        "id": cam_id, "ip": ip, "username": username, "password": password,
        "name": name, "stream": stream, "rtsp_url": rtsp_url, "status": "online"
    }
    save_cameras()
    return jsonify(cameras[cam_id])

@app.route('/api/cameras/<cam_id>', methods=['DELETE'])
def api_delete_camera(cam_id):
    if cam_id in cameras:
        del cameras[cam_id]
        save_cameras()
        return jsonify({"success": True})
    return jsonify({"error": "Not found"}), 404

@app.route('/video_feed/<cam_id>')
def video_feed(cam_id):
    return Response(generate_mjpeg(cam_id), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/virtualcam/start', methods=['POST'])
def start_virtualcam():
    global virtual_cam_thread, virtual_cam_running, virtual_cam_camera_id
    if not VIRTUALCAM_AVAILABLE:
        return jsonify({"error": "pyvirtualcam not available"}), 400
    data = request.get_json()
    cam_id = data.get('camera_id')
    if not cam_id or cam_id not in cameras:
        return jsonify({"error": "Invalid camera"}), 400
    if virtual_cam_running:
        return jsonify({"error": "Already running"}), 400
    virtual_cam_camera_id = cam_id
    virtual_cam_thread = threading.Thread(target=virtual_camera_worker, args=(cam_id,), daemon=True)
    virtual_cam_thread.start()
    time.sleep(0.3)
    return jsonify({"success": True})

@app.route('/api/virtualcam/stop', methods=['POST'])
def stop_virtualcam():
    global virtual_cam_running
    virtual_cam_running = False
    return jsonify({"success": True})

@app.route('/api/virtualcam/status')
def virtualcam_status():
    return jsonify({
        "available": VIRTUALCAM_AVAILABLE,
        "running": virtual_cam_running,
        "camera_id": virtual_cam_camera_id
    })

@app.route('/api/info')
def api_info():
    return jsonify({
        "local_ip": get_local_ip(),
        "virtualcam_available": VIRTUALCAM_AVAILABLE,
        "camera_count": len(cameras),
        "revision": REVISION
    })


@app.route('/api/preset', methods=['GET', 'POST'])
def api_preset():
    global current_preset
    if request.method == 'POST':
        data = request.get_json() or {}
        p = data.get('preset', 'fast')
        if p in PRESETS:
            current_preset = p
            return jsonify({"success": True, "preset": current_preset, "config": PRESETS[p]})
        return jsonify({"error": "Unknown preset"}), 400
    return jsonify({"preset": current_preset, "presets": {k: v["label"] for k,v in PRESETS.items()}, "config": PRESETS.get(current_preset)})


@app.route('/ws-info')
def ws_info():
    return jsonify({"websocket": SOCK_AVAILABLE, "note": "WebSocket feed available at /ws/<camera_id> if flask-sock is installed. MJPEG remains the default."})

if SOCK_AVAILABLE:
    @sock.route('/ws/<cam_id>')
    def ws_feed(ws, cam_id):
        if cam_id not in cameras:
            return
        cam = cameras[cam_id]
        preset = get_preset()
        url = build_rtsp_url(cam["ip"], cam["username"], cam["password"], preset["stream"])
        cap = open_rtsp_low_latency(url)
        if not cap.isOpened():
            return
        try:
            while True:
                drops = preset.get("drop", 1)
                for _ in range(max(1, drops)):
                    cap.grab()
                ret, frame = cap.retrieve()
                if not ret:
                    time.sleep(0.005)
                    continue
                h, w = frame.shape[:2]
                max_w = preset.get("max_w", 960)
                if w > max_w:
                    scale = max_w / w
                    frame = cv2.resize(frame, (max_w, int(h * scale)))
                q = preset.get("quality", 60)
                ret, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, q])
                if ret:
                    ws.send(jpeg.tobytes())
        except Exception:
            pass
        finally:
            cap.release()


if __name__ == '__main__':
    print(f"TAPO Live Viewer  rev {REVISION}  (auto-bumped)")
    print("=" * 40)
    print(f"Local IP: {get_local_ip()}")
    print(f"Loaded {len(cameras)} cameras")
    print(f"Virtual camera: {VIRTUALCAM_AVAILABLE}")
    print("Open http://localhost:5000")
    print("=" * 40)
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
