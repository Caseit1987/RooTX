# ROOTX Technical Architecture & Deployment Blueprint

ROOTX is a deterministic, high-throughput Layer Zero Application Security Gateway Chassis designed to intercept, validate, and parse telemetry transactions under sub-0.15ms latency parameters.

## Core Process Architecture
* **Layer 0 (Validation Gate):** Line-rate input fuzzing (`core/fuzzer.py`) and logical path checking (`core/engine.py`).
* **Layer 1 (Telemetry pipeline):** Ingestion server (`ingestion/webhook.py`) formatting events into STIX 2.1 compliance bundles.
* **Layer 2 (UI Dashboard Chassis):** High-performance Edge runtime (`dashboard/server.js`) serving Server-Side Hydrated views optimized for search spider indexation pathways.

## Local Installation & Quickstart

### 1. Initialize Active Service Daemons
Launch the background process framework using PM2 for automated restart protection and execution tracking:
\`\`\`bash
npm install -g pm2 && \
pm2 start dashboard/server.js --name "rootx-dashboard" && \
pm2 start ingestion/webhook.py --name "rootx-telemetry" --interpreter python3 --exp-backoff 2000
\`\`\`

### 2. Run End-to-End Traffic Injection Tests
Validate the live microservice pipeline using an inline transaction string:
\`\`\`bash
curl -X POST -H "Content-Type: application/json" -d '{"gate_id": 8550, "metric_signature": "sig_verified_prod"}' http://localhost:8550
\`\`\`

### 3. Service Verification
Check operational matrix status and active log telemetry streams:
\`\`\`bash
pm2 list
pm2 logs rootx-telemetry --lines 20
\`\`\`

### 4. Advanced Blocked Signature Test Logs
When evaluating multi-vector exploitation vectors directly against our Layer 0 regular expression gate (`core/fuzzer.py`), the validation loop isolates and drops attacks natively:
* **SQL Injection Vector Check:** `echo '{"query": "UNION SELECT username..."}' | python3 core/fuzzer.py`
  * **Result:** `{"status": "FUZZ_BLOCKED", "reason": "ADVANCED_SIGNATURE_MATCHED"}`
* **XSS Script Vector Check:** `echo '{"payload": "<script>alert(1)</script>"}' | python3 core/fuzzer.py`
  * **Result:** `{"status": "FUZZ_BLOCKED", "reason": "ADVANCED_SIGNATURE_MATCHED"}`

### 4. Advanced Blocked Signature Test Logs
When evaluating multi-vector exploitation vectors directly against our Layer 0 regular expression gate (`core/fuzzer.py`), the validation loop isolates and drops attacks natively:
* **SQL Injection Vector Check:** `echo '{"query": "UNION SELECT username..."}' | python3 core/fuzzer.py`
  * **Result:** `{"status": "FUZZ_BLOCKED", "reason": "ADVANCED_SIGNATURE_MATCHED"}`
* **XSS Script Vector Check:** `echo '{"payload": "<script>alert(1)</script>"}' | python3 core/fuzzer.py`
  * **Result:** `{"status": "FUZZ_BLOCKED", "reason": "ADVANCED_SIGNATURE_MATCHED"}`
