#!/usr/bin/env python3
"""End-to-end latency benchmark for the ROOTX chassis.

Times the full demo pipeline (fuzzer -> engine -> curl POST to the webhook)
and, separately, the webhook round trip alone (curl POST only), over N runs.

What the numbers mean (read this before quoting them):
- "Full pipeline" is wall-clock time for the whole shell pipeline as the demo
  runs it, INCLUDING spawning three processes (fuzzer, engine, curl). Process
  spawn dominates this number; it is NOT the gate's compute latency.
- "Webhook round trip" is the curl POST alone: network + the webhook's gate
  re-validation + the feed write. That is the service latency.
- The in-memory engine benchmark (tests/benchmark_memory.py) measures the
  gate's compute time alone (steady-state median 0.0121 ms over 5 runs).
  These three numbers measure different things; do not mix them.

Each run POSTs a real payload, so it adds one entry to the feed (and moves the
dashboard TOTAL by 1 per run). The payload uses metric_signature
"sig_timing_benchmark" so timing entries are identifiable in the feed.
A 10-run invocation adds 22 entries (10 per leg + 1 warm-up per leg).

Usage (from anywhere; paths resolve from this file's location):
    python3 tests/benchmark_e2e.py [--runs N] [--url URL] [--insecure]

Defaults: 10 runs, http://localhost:9550. Use --url https://localhost/telemetry
--insecure to measure through the nginx proxy (self-signed cert).
"""
import argparse
import json
import math
import os
import statistics
import subprocess
import sys
import time

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUZZER = os.path.join(REPO_ROOT, "core", "fuzzer.py")
ENGINE = os.path.join(REPO_ROOT, "core", "engine.py")
PAYLOAD = json.dumps({"gate_id": 9550, "metric_signature": "sig_timing_benchmark"})


def run(cmd, input_text=None):
    return subprocess.run(cmd, input=input_text, capture_output=True, text=True)


def curl_post(url, data, insecure):
    cmd = ["curl", "-s", "-X", "POST", "-H", "Content-Type: application/json",
           "-d", data, url]
    if insecure:
        cmd.insert(2, "-k")
    return run(cmd)


def full_pipeline(url, insecure):
    f = run(["python3", FUZZER], input_text=PAYLOAD)
    e = run(["python3", ENGINE], input_text=f.stdout)
    c = curl_post(url, e.stdout, insecure)
    return c.stdout


def webhook_only(url, insecure):
    c = curl_post(url, PAYLOAD, insecure)
    return c.stdout


def percentile_nearest_rank(times, pct):
    ordered = sorted(times)
    idx = max(0, math.ceil(pct / 100.0 * len(ordered)) - 1)
    return ordered[idx]


def report(label, times):
    print(f"{label}")
    print(f"  Runs            : {len(times)}")
    print(f"  Median          : {statistics.median(times):.3f} ms")
    print(f"  p95             : {percentile_nearest_rank(times, 95):.3f} ms")
    print(f"  Min / Max       : {min(times):.3f} ms / {max(times):.3f} ms")
    print(f"  Mean            : {statistics.mean(times):.3f} ms")


def main():
    parser = argparse.ArgumentParser(description="ROOTX end-to-end latency benchmark")
    parser.add_argument("--runs", type=int, default=10,
                        help="timed runs per leg (default 10)")
    parser.add_argument("--url", default="http://localhost:9550",
                        help="webhook URL (default http://localhost:9550)")
    parser.add_argument("--insecure", action="store_true",
                        help="pass -k to curl (needed for the self-signed proxy cert)")
    args = parser.parse_args()

    if args.runs < 1:
        print("error: --runs must be at least 1")
        return 1

    # Probe + warm-up (discarded). The probe also proves the webhook is up.
    probe = webhook_only(args.url, args.insecure)
    if '"PROCESSED"' not in probe:
        print(f"error: webhook at {args.url} did not return PROCESSED.")
        print(f"  got: {probe.strip()[:200]}")
        print("  Is layer 1 running? (pm2 status / rx-status)")
        return 1
    full_pipeline(args.url, args.insecure)  # warm-up, discarded

    full_times = []
    web_times = []
    failed = 0
    for _ in range(args.runs):
        t0 = time.perf_counter()
        out = full_pipeline(args.url, args.insecure)
        full_times.append((time.perf_counter() - t0) * 1000.0)
        if '"PROCESSED"' not in out:
            failed += 1

        t0 = time.perf_counter()
        out = webhook_only(args.url, args.insecure)
        web_times.append((time.perf_counter() - t0) * 1000.0)
        if '"PROCESSED"' not in out:
            failed += 1

    print("=============================================")
    print("ROOTX END-TO-END LATENCY")
    print("=============================================")
    print(f"Target          : {args.url}")
    report("Full pipeline (fuzzer -> engine -> curl POST)", full_times)
    report("Webhook round trip (curl POST only)", web_times)
    print(f"Failed runs     : {failed}")
    print("=============================================")
    print("Note: full-pipeline time includes spawning fuzzer, engine and curl.")
    print("It is NOT the gate's compute latency (benchmark_memory.py: 0.0121 ms).")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
