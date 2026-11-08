#!/usr/bin/env python3
import sys
import json

def structural_fuzz_check(raw_input):
    if len(raw_input) < 10 or len(raw_input) > 2048:
        return {"status": "FUZZ_REJECTED", "reason": "CRITICAL_BOUNDS_VIOLATION"}
    malicious_patterns = ["../", "boot.ini", "/etc/passwd", "system32", "<script>"]
    if any(pattern in raw_input.lower() for pattern in malicious_patterns):
        return {"status": "FUZZ_BLOCKED", "reason": "SIGNATURE_ANOMALY_DETECTED"}
    try:
        json.loads(raw_input)
        # Pass the raw valid JSON payload directly out so the next engine pipe can read it seamlessly
        return raw_input
    except json.JSONDecodeError:
        return {"status": "FUZZ_BLOCKED", "reason": "STRUCTURAL_MALFORMATION"}

if __name__ == "__main__":
    for line in sys.stdin:
        result = structural_fuzz_check(line.strip())
        if isinstance(result, dict):
            print(json.dumps(result))
        else:
            print(result)
