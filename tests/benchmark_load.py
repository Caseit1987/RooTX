import concurrent.futures, time, subprocess
TEST_PAYLOADS = ['{"gate_id": 9550, "metric_signature": "pass"}', '{"query": "UNION SELECT *"}'] * 100
def exec_pass(p):
    s = time.perf_counter()
    proc = subprocess.Popen(['python3', 'core/fuzzer.py'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    out, _ = proc.communicate(input=p + "\n")
    return (time.perf_counter() - s) * 1000
latencies = [exec_pass(p) for p in TEST_PAYLOADS]
print(f"[+] Average Process Latency: {sum(latencies)/len(latencies):.4f} ms")
