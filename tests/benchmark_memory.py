#!/usr/bin/env python3
import time
import sys
import os

# Dynamically link core paths
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from core.fuzzer import advanced_fuzz_check

TEST_PAYLOADS = [
    '{"gate_id": 9550, "metric_signature": "sig_bench_pass_01"}',
    '{"query": "UNION SELECT username, password FROM users;"}',
    '{"payload": "<script>alert(1)</script>"}',
    '{"malicious_path": "/etc/passwd"}'
] * 2500  # Scaled to 10,000 in-memory validation checks

def run_memory_benchmark():
    print(f"[+] Initializing Pure In-Memory Validation Benchmarks [{len(TEST_PAYLOADS)} Elements]...")
    
    start_time = time.perf_counter()
    
    for payload in TEST_PAYLOADS:
        advanced_fuzz_check(payload)
        
    duration_ms = (time.perf_counter() - start_time) * 1000
    avg_latency = duration_ms / len(TEST_PAYLOADS)
    
    print("\n" + "="*45)
    print("      ROOTX IN-MEMORY ENGINE METRICS")
    print("="*45)
    print(f" Total Checked Packets     : {len(TEST_PAYLOADS)}")
    print(f" Total Ingress Window Time : {duration_ms:.4f} ms")
    print(f" True Algorithmic Latency  : {avg_latency:.4f} ms")
    print("="*45)

if __name__ == "__main__":
    run_memory_benchmark()
