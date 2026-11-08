#!/usr/bin/env python3
import http.server
import json
import time

class TelemetryIngestionHandler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            payload = json.loads(post_data.decode('utf-8'))
            
            telemetry_event = {
                "type": "indicator",
                "spec_version": "2.1",
                "id": f"indicator--{int(time.time())}",
                "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "pattern": f"[network-traffic:src_port = {payload.get('gate_id', 0)}]",
                "pattern_type": "stix",
                "valid_from": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            }
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            response = {"status": "INGESTED", "event_id": telemetry_event["id"]}
            self.wfile.write(json.dumps(response).encode('utf-8'))
            
        except (json.JSONDecodeError, KeyError, ValueError):
            self.send_response(400)
            self.end_headers()

if __name__ == "__main__":
    server = http.server.HTTPServer(('0.0.0.0', 9550), TelemetryIngestionHandler)
    print("Layer 1 Telemetry Engine running on port 9550...")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
