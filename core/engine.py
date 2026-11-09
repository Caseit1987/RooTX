#!/usr/bin/env python3
import sys
import json

def validate_gate_policy(payload):
    try:
        if len(payload) > 4096:
            return {"status": "REJECTED", "reason": "PAYLOAD_EXCEEDS_MAX_ISOLATION_LIMIT"}
        data = json.loads(payload)
        if "gate_id" not in data or "metric_signature" not in data:
            return {"status": "BLOCKED", "reason": "MISSING_BOUNDARY_CREDENTIALS"}
        return {"status": "ALLOWED", "gate_id": data["gate_id"], "metric_signature": data["metric_signature"], "routing": "LAYER_1_TELEMETRY"}
    except json.JSONDecodeError:
        return {"status": "BLOCKED", "reason": "MALFORMED_TRANSACTION_STRUCTURE"}

if __name__ == "__main__":
    for line in sys.stdin:
        result = validate_gate_policy(line.strip())
        print(json.dumps(result))
