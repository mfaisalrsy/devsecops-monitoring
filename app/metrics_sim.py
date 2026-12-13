#!/usr/bin/env python3
"""Lightweight Security Metrics Simulator for Prometheus & Grafana."""

from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import time
import random

lock = threading.Lock()
state = {
    "http_200": 10,
    "http_401": 5,
    "http_404": 3,
    "http_500": 2,
    "auth_failed": 10,
    "lat_le_005": 8,
    "lat_le_01": 12,
    "lat_le_025": 16,
    "lat_le_05": 18,
    "lat_le_1": 19,
    "lat_inf": 20,
    "lat_sum": 2.5,
    "lat_count": 20,
}

def background_traffic():
    """Simulate realistic baseline + periodic security spikes so metrics stay live."""
    while True:
        time.sleep(5)
        with lock:
            state["http_200"] += random.randint(5, 15)
            state["http_401"] += random.randint(3, 8)
            state["http_404"] += random.randint(1, 4)
            state["http_500"] += random.randint(1, 3)
            state["auth_failed"] += random.randint(2, 5)
            d = random.uniform(0.02, 0.35)
            state["lat_count"] += 1
            state["lat_sum"] += d
            if d <= 0.05: state["lat_le_005"] += 1
            if d <= 0.10: state["lat_le_01"] += 1
            if d <= 0.25: state["lat_le_025"] += 1
            if d <= 0.50: state["lat_le_05"] += 1
            if d <= 1.00: state["lat_le_1"] += 1
            state["lat_inf"] += 1

class MetricsHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/metrics":
            with lock:
                body = (
                    "# HELP http_requests_total Total HTTP requests\n"
                    "# TYPE http_requests_total counter\n"
                    f'http_requests_total{{job="app-custom",status="200"}} {state["http_200"]}\n'
                    f'http_requests_total{{job="app-custom",status="401"}} {state["http_401"]}\n'
                    f'http_requests_total{{job="app-custom",status="404"}} {state["http_404"]}\n'
                    f'http_requests_total{{job="app-custom",status="500"}} {state["http_500"]}\n'
                    "# HELP auth_failed_total Total failed authentication attempts\n"
                    "# TYPE auth_failed_total counter\n"
                    f'auth_failed_total{{service="ssh"}} {state["auth_failed"]}\n'
                    "# HELP http_req_duration Request duration histogram\n"
                    "# TYPE http_req_duration histogram\n"
                    f'http_req_duration_bucket{{le="0.05"}} {state["lat_le_005"]}\n'
                    f'http_req_duration_bucket{{le="0.1"}} {state["lat_le_01"]}\n'
                    f'http_req_duration_bucket{{le="0.25"}} {state["lat_le_025"]}\n'
                    f'http_req_duration_bucket{{le="0.5"}} {state["lat_le_05"]}\n'
                    f'http_req_duration_bucket{{le="1"}} {state["lat_le_1"]}\n'
                    f'http_req_duration_bucket{{le="+Inf"}} {state["lat_inf"]}\n'
                    f'http_req_duration_sum {state["lat_sum"]:.3f}\n'
                    f'http_req_duration_count {state["lat_count"]}\n'
                )
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.end_headers()
            self.wfile.write(body.encode())
        elif self.path == "/trigger-attack":
            with lock:
                state["auth_failed"] += 50
                state["http_401"] += 40
                state["http_500"] += 15
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Attack spike simulated!\n")
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK\n")

    def do_POST(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Alert received\n")

    def log_message(self, format, *args):
        return

if __name__ == "__main__":
    t = threading.Thread(target=background_traffic, daemon=True)
    t.start()
    HTTPServer(("0.0.0.0", 8080), MetricsHandler).serve_forever()
