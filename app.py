#!/usr/bin/env python3
"""
TAPO Live Viewer Web App
Discovers TAPO cameras on LAN, views RTSP feeds, and can output as virtual camera for OBS.
Requires Camera Account created in Tapo app (Advanced Settings > Camera Account).
"""

import os
import socket
import threading
import time
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from flask import Flask, render_template, Response, request, jsonify
import cv2
import numpy as np

try:
    import pyvirtualcam
    from pyvirtualcam import PixelFormat
    VIRTUALCAM_AVAILABLE = True
except ImportError:
    VIRTUALCAM_AVAILABLE = False

app = Flask(__name__)
app.config['SECRET_KEY'] = 'tapo-viewer-secret'

# In-memory storage
cameras = {}  # id -> {ip, username, password, name, rtsp_url, status}
camera_id_counter = 1
active_streams = {}  # camera_id -> VideoCapture or frame buffer
virtual_cam_thread = None
virtual_cam_running = False
virtual_cam_camera_id = None
lock = threading.Lock()

def get_local_ip():
    """Get local IP address."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def get_subnet(ip):
    """Get /24 subnet from IP."""
    parts = ip.split('.')
    return f"{parts[0]}.{parts[1]}.{parts[2]}"

def check_port(ip, port, timeout=0.5):
    """Check if TCP port is open."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
    except Exception:
        return False

def discover_cameras(subnet=None, ports=(554, 2020)):
    """Scan local subnet for open RTSP/ONVIF ports."""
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
    
    with ThreadPoolExecutor(max_workers=50) as executor:
        futures = {executor.submit(check_ip, ip): ip for ip in ips}
        for future in as_completed(futures):
            result = future.result()
            if result:
                found.append(result)
    
    return found

def build_rtsp_url(ip, username, password, stream="stream2", port=554):
    """Build TAPO RTSP URL. Default to stream2 for lower latency."""
    return f"rtsp://{username}:{password}@{ip}:{port}/{stream}"

def open_rtsp_low_latency(url):
    """Open RTSP stream with low-latency OpenCV settings."""
    # Force FFMPEG backend and low-latency options
    os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = (
        "rtsp_transport;tcp|"
        "fflags;nobuffer|"
        "flags;low_delay|"
        "max_delay;0|"
        "reorder_queue_size;0|"
        "buffer_size;1024000"
    )
    cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
    if cap.isOpened():
        # Minimize internal buffering
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        # Prefer lower resolution / faster decoding when possible
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cap

def generate_mjpeg(camera_id):
    """Generate low-latency MJPEG stream for a camera."""
    if camera_id not in cameras:
        return
    
    cam = cameras[camera_id]
    url = cam.get("rtsp_url")
    if not url:
        return
    
    cap = open_rtsp_low_latency(url)
    if not cap.isOpened():
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + b'' + b'\r\n')
        return
    
    try:
        while True:
            # Drop any buffered frames to get the freshest one
            for _ in range(3):
                cap.grab()
            
            ret, frame = cap.retrieve()
            if not ret:
                time.sleep(0.01)
                continue
            
            # Smaller resize for lower latency / bandwidth
            height, width = frame.shape[:2]
            if width > 960:
                scale = 960 / width
                frame = cv2.resize(frame, (960, int(height * scale)), interpolation=cv2.INTER_LINEAR)
            
            # Lower quality = smaller payload = less lag
            ret, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 60])
            if not ret:
                continue
            
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n')
            
            # No forced sleep — let the client and network dictate pace
    finally:
        cap.release()

def virtual_camera_worker(camera_id):
    """Background worker to send frames to virtual camera."""
    global virtual_cam_running
    
    if not VIRTUALCAM_AVAILABLE:
        print("pyvirtualcam not available")
        return
    
    if camera_id not in cameras:
        return
    
    cam_info = cameras[camera_id]
    url = cam_info.get("rtsp_url")
    if not url:
        return
    
    cap = open_rtsp_low_latency(url)
    if not cap.isOpened():
        print(f"Failed to open RTSP for virtual cam: {url}")
        return
    
    # Get first frame to determine size
    ret, frame = cap.read()
    if not ret:
        cap.release()
        return
    
    height, width = frame.shape[:2]
    # Prefer 720p for lower latency
    target_width, target_height = 1280, 720
    if width > 1920:
        target_width, target_height = 1920, 1080
    
    fps = 30
    
    try:
        with pyvirtualcam.Camera(width=target_width, height=target_height, fps=fps, fmt=PixelFormat.BGR) as vcam:
            print(f"Virtual camera started: {vcam.device} ({target_width}x{target_height} @ {fps}fps)")
            virtual_cam_running = True
            
            while virtual_cam_running:
                # Drop buffered frames for lower latency
                for _ in range(2):
                    cap.grab()
                ret, frame = cap.retrieve()
                if not ret:
                    time.sleep(0.01)
                    continue
                
                # Resize to target
                frame = cv2.resize(frame, (target_width, target_height))
                vcam.send(frame)
                vcam.sleep_until_next_frame()
    except Exception as e:
        print(f"Virtual camera error: {e}")
    finally:
        cap.release()
        virtual_cam_running = False
        print("Virtual camera stopped")

@app.route('/')
def index():
    return render_template('index.html', virtualcam_available=VIRTUALCAM_AVAILABLE)

@app.route('/api/discover', methods=['POST'])
def api_discover():
    data = request.get_json() or {}
    subnet = data.get('subnet')
    found = discover_cameras(subnet)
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
    
    # Test connection
    if not test_rtsp(rtsp_url):
        return jsonify({"error": "Could not connect to RTSP stream. Check credentials and Camera Account in Tapo app."}), 400
    
    cam_id = str(camera_id_counter)
    camera_id_counter += 1
    
    cameras[cam_id] = {
        "id": cam_id,
        "ip": ip,
        "username": username,
        "password": password,  # Note: stored in memory only
        "name": name,
        "stream": stream,
        "rtsp_url": rtsp_url,
        "status": "online"
    }
    
    return jsonify(cameras[cam_id])

@app.route('/api/cameras/<cam_id>', methods=['DELETE'])
def api_delete_camera(cam_id):
    if cam_id in cameras:
        del cameras[cam_id]
        return jsonify({"success": True})
    return jsonify({"error": "Not found"}), 404

@app.route('/video_feed/<cam_id>')
def video_feed(cam_id):
    return Response(generate_mjpeg(cam_id),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/virtualcam/start', methods=['POST'])
def start_virtualcam():
    global virtual_cam_thread, virtual_cam_running, virtual_cam_camera_id
    
    if not VIRTUALCAM_AVAILABLE:
        return jsonify({"error": "pyvirtualcam not installed. Install OBS and pyvirtualcam."}), 400
    
    data = request.get_json()
    cam_id = data.get('camera_id')
    
    if not cam_id or cam_id not in cameras:
        return jsonify({"error": "Invalid camera"}), 400
    
    if virtual_cam_running:
        return jsonify({"error": "Virtual camera already running"}), 400
    
    virtual_cam_camera_id = cam_id
    virtual_cam_thread = threading.Thread(target=virtual_camera_worker, args=(cam_id,), daemon=True)
    virtual_cam_thread.start()
    
    # Give it a moment to start
    time.sleep(0.5)
    
    return jsonify({"success": True, "message": "Virtual camera started. Select it in OBS as Video Capture Device."})

@app.route('/api/virtualcam/stop', methods=['POST'])
def stop_virtualcam():
    global virtual_cam_running
    virtual_cam_running = False
    return jsonify({"success": True})

@app.route('/api/virtualcam/status', methods=['GET'])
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
        "note": "Create a Camera Account in the Tapo app under Advanced Settings > Camera Account. This is separate from your TP-Link login."
    })

if __name__ == '__main__':
    print("TAPO Live Viewer starting...")
    print(f"Local IP: {get_local_ip()}")
    print(f"Virtual camera support: {VIRTUALCAM_AVAILABLE}")
    print("Open http://localhost:5000 in your browser")
    print("\nNote: Create Camera Account in Tapo app first (Advanced Settings > Camera Account)")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
