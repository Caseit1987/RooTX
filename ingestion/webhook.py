#!/usr/bin/env python3
import http.server
import json
import time
import sys
import os
import uuid

sys.path.append(os.getcwd())
try:
    import core.engine as layer_zero_gate
except ImportError:
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import core.engine as layer_zero_gate

# Feed path resolved from this file's location, not the working directory,
# so the webhook logs correctly no matter where it is started from.
FEED_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "dashboard", "public", "live_feed.json",
)

class TelemetryIngestionHandler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            raw_payload_str = post_data.decode('utf-8')
            
            gate_verdict = layer_zero_gate.validate_gate_policy(raw_payload_str)
            is_blocked = gate_verdict.get("status") in ("BLOCKED", "REJECTED")
            payload_data = json.loads(raw_payload_str)
            
            event_log = {
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "type": "SECURITY_ALERT" if is_blocked else "TRANSACTION_INGEST",
                "gate_id": payload_data.get("gate_id", "GLOBAL_GATE"),
                "reason": gate_verdict.get("reason", "N/A") if is_blocked else "VALIDATED_TRANSACTION",
                "verdict": "BLOCKED" if is_blocked else "ALLOWED",
                "id": f"indicator--{uuid.uuid4()}"
            }
            
            with open(FEED_PATH, "a+") as f:
                f.write(json.dumps(event_log) + "\n")
                
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            response = {"status": "BLOCKED" if is_blocked else "PROCESSED", "event_id": event_log["id"]}
            if is_blocked:
                response["reason"] = gate_verdict.get("reason")
            self.wfile.write(json.dumps(response).encode('utf-8'))
        except (json.JSONDecodeError, KeyError, ValueError):
            self.send_response(400)
            self.end_headers()

if __name__ == "__main__":
    server = http.server.HTTPServer(('0.0.0.0', 9550), TelemetryIngestionHandler)
    print("Layer 1 Telemetry Engine listening securely on port 9550 with Layer 0 Protection Enabled...")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
