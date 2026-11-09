#!/usr/bin/env python3
"""One-command test suite for the ROOTX chassis.

Runs the fuzzer vectors and the engine policy cases (no server needed),
then, if the webhook is reachable, the live HTTP checks against it.

Usage (from anywhere; paths resolve from this file's location):
    python3 tests/run_checks.py [--url URL] [--insecure]

Defaults: http://localhost:9550. Use --url https://localhost/telemetry
--insecure to run the live checks through the nginx proxy (self-signed cert).

Exit code 0 = all checks passed (or live checks skipped because the webhook
was not reachable). Exit code 1 = at least one check failed.

Each live check POSTs a real payload, so a full run adds 3 entries to the
feed (clean, missing-signature, oversized). The oversized payload uses a
distinct metric_signature ("sig_oversized_check") so it is identifiable.
"""
import argparse
import json
import os
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

import core.engine as engine  # noqa: E402
import core.fuzzer as fuzzer  # noqa: E402

BLOCKED = {"status": "FUZZ_BLOCKED", "reason": "ADVANCED_SIGNATURE_MATCHED"}


def check(name, got, expected):
    ok = got == expected
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        print(f"        expected: {expected}")
        print(f"        got:      {got}")
    return ok


def fuzzer_cases():
    print("Fuzzer vectors (core/fuzzer.py):")
    results = []
    clean = '{"gate_id": 9550, "metric_signature": "sig_walkthrough_pass"}'
    results.append(check("clean payload passes through unchanged",
                         fuzzer.advanced_fuzz_check(clean), clean))
    results.append(check("SQLi UNION SELECT blocked",
                         fuzzer.advanced_fuzz_check('{"query": "UNION SELECT username, password FROM users;"}'),
                         BLOCKED))
    results.append(check("SQLi select * blocked",
                         fuzzer.advanced_fuzz_check('{"query": "select * from users"}'),
                         BLOCKED))
    results.append(check("SQLi drop table blocked",
                         fuzzer.advanced_fuzz_check('{"query": "drop table users"}'),
                         BLOCKED))
    results.append(check("XSS <script> blocked",
                         fuzzer.advanced_fuzz_check('{"payload": "<script>alert(1)</script>"}'),
                         BLOCKED))
    results.append(check("XSS javascript: blocked",
                         fuzzer.advanced_fuzz_check('{"payload": "javascript:alert(1)"}'),
                         BLOCKED))
    results.append(check("XSS onerror= blocked",
                         fuzzer.advanced_fuzz_check('{"payload": "<img onerror=alert(1)>"}'),
                         BLOCKED))
    results.append(check("LFI ../../etc/passwd blocked",
                         fuzzer.advanced_fuzz_check('{"payload": "../../etc/passwd"}'),
                         BLOCKED))
    results.append(check("LFI boot.ini blocked",
                         fuzzer.advanced_fuzz_check('{"payload": "boot.ini"}'),
                         BLOCKED))
    results.append(check("RCE exec blocked",
                         fuzzer.advanced_fuzz_check('{"payload": "exec ls"}'),
                         BLOCKED))
    results.append(check("RCE system( blocked",
                         fuzzer.advanced_fuzz_check('{"payload": "system(1)"}'),
                         BLOCKED))
    results.append(check("RCE cmd.exe blocked",
                         fuzzer.advanced_fuzz_check('{"payload": "cmd.exe"}'),
                         BLOCKED))
    results.append(check("directory traversal ../ blocked",
                         fuzzer.advanced_fuzz_check('{"payload": "../secret"}'),
                         BLOCKED))
    results.append(check("too short (<10 chars) rejected",
                         fuzzer.advanced_fuzz_check('{"a":1}'),
                         {"status": "FUZZ_REJECTED", "reason": "CRITICAL_BOUNDS_VIOLATION"}))
    results.append(check("too long (>2048 chars) rejected",
                         fuzzer.advanced_fuzz_check("x" * 3000),
                         {"status": "FUZZ_REJECTED", "reason": "CRITICAL_BOUNDS_VIOLATION"}))
    results.append(check("malformed JSON blocked",
                         fuzzer.advanced_fuzz_check('{"gate_id": 9550, "metric_signature": "abc"'),
                         {"status": "FUZZ_BLOCKED", "reason": "STRUCTURAL_MALFORMATION"}))
    return results


def engine_cases():
    print("Engine policy (core/engine.py):")
    results = []
    valid = engine.validate_gate_policy('{"gate_id": 9550, "metric_signature": "sig_test"}')
    results.append(check("valid payload ALLOWED",
                         valid.get("status"), "ALLOWED"))
    results.append(check("ALLOWED carries metric_signature forward",
                         valid.get("metric_signature"), "sig_test"))
    results.append(check("missing metric_signature BLOCKED",
                         engine.validate_gate_policy('{"gate_id": 9550}'),
                         {"status": "BLOCKED", "reason": "MISSING_BOUNDARY_CREDENTIALS"}))
    results.append(check("missing gate_id BLOCKED",
                         engine.validate_gate_policy('{"metric_signature": "sig_test"}'),
                         {"status": "BLOCKED", "reason": "MISSING_BOUNDARY_CREDENTIALS"}))
    results.append(check("missing both BLOCKED",
                         engine.validate_gate_policy('{}'),
                         {"status": "BLOCKED", "reason": "MISSING_BOUNDARY_CREDENTIALS"}))
    results.append(check("malformed JSON BLOCKED",
                         engine.validate_gate_policy('{"gate_id": 9550, "metric_signature": "abc"'),
                         {"status": "BLOCKED", "reason": "MALFORMED_TRANSACTION_STRUCTURE"}))
    oversized = json.dumps({"gate_id": 9550, "metric_signature": "sig_test",
                            "pad": "x" * 5000})
    results.append(check("oversized (>4096 chars) REJECTED",
                         engine.validate_gate_policy(oversized),
                         {"status": "REJECTED", "reason": "PAYLOAD_EXCEEDS_MAX_ISOLATION_LIMIT"}))
    return results


def curl_post(url, data, insecure):
    cmd = ["curl", "-s", "-X", "POST", "-H", "Content-Type: application/json",
           "-d", data, url]
    if insecure:
        cmd.insert(2, "-k")
    out = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return json.loads(out.stdout)
    except (json.JSONDecodeError, ValueError):
        return {"status": "NO_JSON", "raw": out.stdout[:200]}


def live_cases(url, insecure):
    print(f"Live webhook checks ({url}):")
    probe = curl_post(url, '{"gate_id": 9550, "metric_signature": "sig_probe"}', insecure)
    if probe.get("status") != "PROCESSED":
        print("  SKIP  webhook not reachable or not returning PROCESSED")
        print(f"        got: {probe}")
        return []
    results = []
    results.append(check("clean POST returns PROCESSED",
                         curl_post(url, '{"gate_id": 9550, "metric_signature": "sig_test"}', insecure).get("status"),
                         "PROCESSED"))
    blocked = curl_post(url, '{"gate_id": 9550}', insecure)
    results.append(check("missing-signature POST returns BLOCKED",
                         blocked.get("status"), "BLOCKED"))
    results.append(check("missing-signature reason is MISSING_BOUNDARY_CREDENTIALS",
                         blocked.get("reason"), "MISSING_BOUNDARY_CREDENTIALS"))
    oversized = json.dumps({"gate_id": 9550, "metric_signature": "sig_oversized_check",
                            "pad": "x" * 5000})
    big = curl_post(url, oversized, insecure)
    results.append(check("oversized POST returns BLOCKED (not PROCESSED)",
                         big.get("status"), "BLOCKED"))
    results.append(check("oversized reason is PAYLOAD_EXCEEDS_MAX_ISOLATION_LIMIT",
                         big.get("reason"), "PAYLOAD_EXCEEDS_MAX_ISOLATION_LIMIT"))
    return results


def main():
    parser = argparse.ArgumentParser(description="ROOTX one-command test suite")
    parser.add_argument("--url", default="http://localhost:9550",
                        help="webhook URL for live checks (default http://localhost:9550)")
    parser.add_argument("--insecure", action="store_true",
                        help="pass -k to curl (needed for the self-signed proxy cert)")
    args = parser.parse_args()

    print("=============================================")
    print("ROOTX CHASSIS CHECKS")
    print("=============================================")
    results = []
    results += fuzzer_cases()
    results += engine_cases()
    results += live_cases(args.url, args.insecure)
    passed = sum(1 for r in results if r)
    failed = len(results) - passed
    print("=============================================")
    print(f"Passed: {passed}  Failed: {failed}  Total: {len(results)}")
    print("=============================================")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
