#!/usr/bin/env python3
import http.server
import json
import time

class TelemetryIngestionHandler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        """
        Layer 1: Receives validation telemetry and security alerts.
        Differentiates normal ingestion from blocked threat events.
        """
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            payload = json.loads(post_data.decode('utf-8'))
            
            # Detect threat alert indicators from Layer 0 gate logic
            is_alert = payload.get("status") in ["FUZZ_BLOCKED", "FUZZ_REJECTED", "BLOCKED"]
            
            event_log = {
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "type": "SECURITY_ALERT" if is_alert else "TRANSACTION_INGEST",
                "gate_id": payload.get("gate_id", "GLOBAL_GATE"),
                "reason": payload.get("reason", "N/A"),
                "verdict": "BLOCKED" if is_alert else "ALLOWED",
                "id": f"indicator--{int(time.time())}"
            }
            
            # Append incident events dynamically to the threat database feed
            with open("dashboard/public/live_feed.json", "a+") as f:
                f.write(json.dumps(event_log) + "\n")
                
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            response = {"status": "PROCESSED", "event_id": event_log["id"]}
            self.wfile.write(json.dumps(response).encode('utf-8'))
            
        except (json.JSONDecodeError, KeyError, ValueError):
            self.send_response(400)
            self.end_headers()

if __name__ == "__main__":
    server = http.server.HTTPServer(('0.0.0.0', 9550), TelemetryIngestionHandler)
    print("Layer 1 Telemetry Engine listening securely on port 9550...")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
