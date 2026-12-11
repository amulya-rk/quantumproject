"""
Data Source Layer (Block 1 & 2): Local Flask Web Application on localhost:8001.
Features:
- User registration (/register)
- User login success & failure (/login)
- User profile & dashboard (/dashboard, /profile)
- REST APIs (/api/items, /api/orders, /api/search)
- Request Capture & Telemetry Middleware (stores in-memory buffer & persists to SQLite telemetry.db)
- Live Normal & Abnormal Traffic Simulator (Normal browsing, Brute-force, DoS burst, Error storm)
"""

import os
import sys
import time
import json
import random
import threading
from typing import Dict, Any, Optional

try:
    from flask import Flask, request, jsonify, render_template_string
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False

from backend.app.core.db import storage_instance

# Global in-memory request buffer shared with the pipeline
flask_telemetry_listeners = []

def register_telemetry_listener(callback):
    """Registers a callback (e.g., TimeWindowManager.add_request) to receive real-time HTTP requests."""
    flask_telemetry_listeners.append(callback)

def broadcast_telemetry(req_record: Dict[str, Any]):
    """Stores in SQLite and pushes to all in-memory streaming window listeners."""
    try:
        storage_instance.log_telemetry(req_record)
    except Exception:
        pass

    for listener in flask_telemetry_listeners:
        try:
            listener(req_record)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# HTML Templates for the Flask Web Application
# ---------------------------------------------------------------------------
HOME_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Target Web Application - SIT CSE Drift Detection</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f172a; color: #f8fafc; padding: 40px; margin: 0; }
        .card { background: #1e293b; border-radius: 12px; padding: 24px; max-width: 650px; margin: 0 auto; box-shadow: 0 10px 25px rgba(0,0,0,0.4); border: 1px solid #334155; }
        h1 { color: #38bdf8; font-size: 1.5rem; margin-top: 0; }
        p { color: #94a3b8; line-height: 1.6; font-size: 0.95rem; }
        .links a { display: inline-block; margin-right: 12px; margin-bottom: 10px; padding: 8px 16px; background: #0284c7; color: white; border-radius: 6px; text-decoration: none; font-size: 0.85rem; font-weight: 600; }
        .badge { display: inline-block; padding: 4px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 700; background: rgba(16,185,129,0.2); color: #34d399; }
    </style>
</head>
<body>
    <div class="card">
        <span class="badge">● Online (localhost:8001)</span>
        <h1>Local Web Application (Target Telemetry Source)</h1>
        <p>This is the target web application specified in <strong>Block 1 of the SIT Design Framework</strong>. Every user action and API interaction generates real-time HTTP requests captured by the telemetry ingestion layer.</p>
        <div class="links">
            <a href="/login">User Login</a>
            <a href="/register">User Registration</a>
            <a href="/dashboard">User Dashboard</a>
            <a href="/api/items">REST API: Items</a>
            <a href="/api/search?q=quantum">REST API: Search</a>
        </div>
    </div>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# Flask App Factory
# ---------------------------------------------------------------------------
def create_flask_app():
    if not FLASK_AVAILABLE:
        return None

    app = Flask(__name__)
    app.config["SECRET_KEY"] = "sit-quantum-drift-key-2026"

    # User mock database
    users_db = {"admin": "admin123", "student": "sit123", "user1": "pass123"}
    items_db = [
        {"id": 1, "name": "Quantum Computing Textbook", "price": 49.99},
        {"id": 2, "name": "Network Security Sensor", "price": 129.50},
        {"id": 3, "name": "IoT Gateway Module", "price": 89.00}
    ]

    # Telemetry Capture Middleware
    @app.before_request
    def before_req():
        request._start_time = time.time()

    @app.after_request
    def after_req(response):
        try:
            start_time = getattr(request, "_start_time", time.time())
            latency_ms = (time.time() - start_time) * 1000.0

            content_len = request.content_length or len(request.get_data()) or 0

            # Determine traffic type tag
            traffic_type = request.headers.get("X-Traffic-Type", "normal")
            is_login_fail = bool(request.path == "/login" and response.status_code in [401, 403])
            is_error = bool(response.status_code >= 400)

            user_id = request.headers.get("X-User-ID", "guest")
            if request.path == "/login" and request.is_json:
                data = request.get_json(silent=True) or {}
                user_id = data.get("username", user_id)

            record = {
                "timestamp": time.time(),
                "client_ip": request.remote_addr or "127.0.0.1",
                "method": request.method,
                "path": request.path,
                "status_code": response.status_code,
                "response_time_ms": round(latency_ms, 2),
                "payload_size": content_len,
                "user_id": user_id,
                "is_login_fail": is_login_fail,
                "is_error": is_error,
                "traffic_type": traffic_type
            }

            broadcast_telemetry(record)
        except Exception:
            pass

        return response

    # 1. Routes
    @app.route("/")
    def index():
        return render_template_string(HOME_HTML)

    @app.route("/health")
    def health():
        return jsonify({"status": "healthy", "service": "Flask Target App", "port": 8001})

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            data = request.get_json(silent=True) or request.form
            uname = data.get("username", f"user_{random.randint(100, 999)}")
            pwd = data.get("password", "pass")
            users_db[uname] = pwd
            return jsonify({"status": "success", "message": f"User {uname} registered successfully."}), 201
        return jsonify({"message": "Registration endpoint ready. Send POST with username and password."})

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            data = request.get_json(silent=True) or request.form
            uname = data.get("username", "")
            pwd = data.get("password", "")

            if uname in users_db and users_db[uname] == pwd:
                return jsonify({"status": "success", "message": f"Welcome, {uname}!", "user_id": uname}), 200
            else:
                return jsonify({"status": "error", "message": "Invalid username or password"}), 401
        return jsonify({"message": "Login endpoint ready. Send POST with username and password."})

    @app.route("/dashboard")
    def dashboard():
        return jsonify({
            "page": "User Dashboard",
            "active_sessions": len(users_db),
            "telemetry_active": True,
            "port": 8001
        })

    @app.route("/profile")
    def profile():
        return jsonify({
            "user": "student_demo",
            "role": "Researcher",
            "institution": "Siddaganga Institute of Technology"
        })

    # REST APIs
    @app.route("/api/items", methods=["GET"])
    def get_items():
        time.sleep(random.uniform(0.01, 0.05))  # normal response latency
        return jsonify({"items": items_db, "count": len(items_db)})

    @app.route("/api/orders", methods=["POST"])
    def create_order():
        data = request.get_json(silent=True) or {}
        time.sleep(random.uniform(0.02, 0.08))
        return jsonify({"status": "order_created", "order_id": random.randint(1000, 9999), "data": data}), 201

    @app.route("/api/search", methods=["GET"])
    def search():
        q = request.args.get("q", "")
        if "sql" in q.lower() or "'" in q:
            return jsonify({"status": "error", "message": "Suspicious query parameter detected"}), 400
        time.sleep(random.uniform(0.01, 0.04))
        return jsonify({"query": q, "results_count": random.randint(1, 10)})

    # Simulated traffic generator routes (internal trigger)
    @app.route("/simulate/traffic", methods=["POST"])
    def trigger_simulated_traffic():
        body = request.get_json(silent=True) or {}
        mode = body.get("mode", "normal")
        count = body.get("count", 20)

        threading.Thread(target=_run_traffic_simulation, args=(mode, count), daemon=True).start()
        return jsonify({"status": "started", "mode": mode, "count": count})

    return app


# ---------------------------------------------------------------------------
# Background Traffic Simulator Engine
# ---------------------------------------------------------------------------
_traffic_stop_event = threading.Event()

def _run_traffic_simulation(mode: str, count: int):
    """
    Simulates traffic patterns directly into the telemetry pipeline:
    - normal: Standard user browsing (200s, low latency, varied endpoints)
    - bruteforce: Credential stuffing (many failed logins, 401s, concentrated on /login)
    - dos: High-rate traffic burst with high concurrency on /api/orders and /api/search
    - errors: 404, 500 error storm with malformed payloads
    """
    now = time.time()
    for i in range(count):
        if _traffic_stop_event.is_set():
            break

        ts = time.time()
        if mode == "normal":
            paths = ["/", "/dashboard", "/api/items", "/profile", "/api/search"]
            p = random.choice(paths)
            rec = {
                "timestamp": ts,
                "client_ip": f"192.168.1.{random.randint(10, 50)}",
                "method": "GET",
                "path": p,
                "status_code": 200,
                "response_time_ms": round(random.uniform(15.0, 45.0), 2),
                "payload_size": random.randint(100, 500),
                "user_id": f"user_{random.randint(1, 10)}",
                "is_login_fail": False,
                "is_error": False,
                "traffic_type": "normal"
            }
            time.sleep(0.08)

        elif mode == "bruteforce":
            rec = {
                "timestamp": ts,
                "client_ip": f"10.0.0.{random.randint(1, 5)}",
                "method": "POST",
                "path": "/login",
                "status_code": 401,
                "response_time_ms": round(random.uniform(20.0, 60.0), 2),
                "payload_size": random.randint(200, 400),
                "user_id": f"admin_try_{i}",
                "is_login_fail": True,
                "is_error": True,
                "traffic_type": "bruteforce"
            }
            time.sleep(0.04)

        elif mode == "dos":
            rec = {
                "timestamp": ts,
                "client_ip": f"172.16.0.{random.randint(100, 200)}",
                "method": "POST",
                "path": "/api/orders",
                "status_code": 201 if random.random() > 0.3 else 503,
                "response_time_ms": round(random.uniform(180.0, 450.0), 2),
                "payload_size": random.randint(2000, 8000),
                "user_id": f"bot_{random.randint(1, 50)}",
                "is_login_fail": False,
                "is_error": bool(random.random() > 0.7),
                "traffic_type": "dos"
            }
            time.sleep(0.01)

        elif mode == "errors":
            rec = {
                "timestamp": ts,
                "client_ip": f"192.168.50.{random.randint(1, 20)}",
                "method": "GET",
                "path": f"/unknown_endpoint_{random.randint(1, 100)}",
                "status_code": random.choice([404, 500, 502, 400]),
                "response_time_ms": round(random.uniform(90.0, 250.0), 2),
                "payload_size": random.randint(500, 1500),
                "user_id": "scanner",
                "is_login_fail": False,
                "is_error": True,
                "traffic_type": "error_storm"
            }
            time.sleep(0.05)
        else:
            rec = {
                "timestamp": ts,
                "client_ip": "127.0.0.1",
                "method": "GET",
                "path": "/",
                "status_code": 200,
                "response_time_ms": 20.0,
                "payload_size": 150,
                "user_id": "guest",
                "is_login_fail": False,
                "is_error": False,
                "traffic_type": "normal"
            }

        broadcast_telemetry(rec)


def inject_traffic_and_step(mode: str, count: int = 35):
    """
    Directly injects the specified traffic pattern into telemetry.
    Ensures that features and drift events update instantly on the UI!
    """
    now = time.time()
    for i in range(count):
        ts = now - (count - i) * 0.1
        if mode == "normal":
            p = random.choice(["/", "/dashboard", "/api/items", "/profile", "/api/search"])
            rec = {
                "timestamp": ts,
                "client_ip": f"192.168.1.{random.randint(10, 50)}",
                "method": "GET",
                "path": p,
                "status_code": 200,
                "response_time_ms": round(random.uniform(15.0, 35.0), 2),
                "payload_size": random.randint(100, 450),
                "user_id": f"user_{random.randint(1, 10)}",
                "is_login_fail": False,
                "is_error": False,
                "traffic_type": "normal"
            }
        elif mode == "bruteforce":
            rec = {
                "timestamp": ts,
                "client_ip": f"10.0.0.{random.randint(1, 5)}",
                "method": "POST",
                "path": "/login",
                "status_code": 401,
                "response_time_ms": round(random.uniform(20.0, 55.0), 2),
                "payload_size": random.randint(200, 350),
                "user_id": f"admin_attacker_{i}",
                "is_login_fail": True,
                "is_error": True,
                "traffic_type": "bruteforce"
            }
        elif mode == "dos":
            rec = {
                "timestamp": ts,
                "client_ip": f"172.16.0.{random.randint(100, 200)}",
                "method": "POST",
                "path": "/api/orders",
                "status_code": 201 if random.random() > 0.4 else 503,
                "response_time_ms": round(random.uniform(220.0, 550.0), 2),
                "payload_size": random.randint(3000, 9500),
                "user_id": f"bot_{random.randint(1, 50)}",
                "is_login_fail": False,
                "is_error": bool(random.random() > 0.6),
                "traffic_type": "dos"
            }
        elif mode == "errors":
            rec = {
                "timestamp": ts,
                "client_ip": f"192.168.50.{random.randint(1, 20)}",
                "method": "GET",
                "path": f"/unknown_path_{random.randint(1, 100)}",
                "status_code": random.choice([404, 500, 502, 400]),
                "response_time_ms": round(random.uniform(80.0, 240.0), 2),
                "payload_size": random.randint(400, 1400),
                "user_id": "scanner",
                "is_login_fail": False,
                "is_error": True,
                "traffic_type": "error_storm"
            }
        else:
            rec = {
                "timestamp": ts,
                "client_ip": "127.0.0.1",
                "method": "GET",
                "path": "/",
                "status_code": 200,
                "response_time_ms": 20.0,
                "payload_size": 150,
                "user_id": "guest",
                "is_login_fail": False,
                "is_error": False,
                "traffic_type": "normal"
            }
        broadcast_telemetry(rec)

def trigger_traffic_simulation(mode: str = "normal", count: int = 35):
    inject_traffic_and_step(mode=mode, count=count)



# Standalone runner
if __name__ == "__main__":
    if FLASK_AVAILABLE:
        app = create_flask_app()
        print("Starting Flask Target Web Application on http://localhost:8001 ...")
        app.run(host="0.0.0.0", port=8001, debug=False)
    else:
        print("Flask package not installed. Please install flask>=3.0.0")
