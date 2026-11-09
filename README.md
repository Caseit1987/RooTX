# ROOTX — Layer Zero Telemetry Validation Chassis

ROOTX is a local telemetry validation pipeline: a Layer 0 fuzzer and engine check
incoming payloads, a Layer 1 webhook ingests the ones that pass, and a Layer 2
dashboard shows live counts from the feed. It runs on a phone under Termux with
PM2. This repo also contains the Sherlock OSINT project (`sherlock_project/`)
alongside the ROOTX chassis.

## Core Process Architecture

- **Layer 0 (Validation Gate):** input fuzzing (`core/fuzzer.py`) and logical
  path checking (`core/engine.py`). Runs on demand for each payload, not as a
  service.
- **Layer 1 (Telemetry pipeline):** ingestion server (`ingestion/webhook.py`)
  on port 9550. Accepted events are appended to
  `dashboard/public/live_feed.json` as JSON lines. Payloads blocked by the
  fuzzer never reach the webhook or the feed.
- **Layer 2 (Dashboard):** Node server (`dashboard/server.js`) on port 3000.
  Reads the feed on every request and renders live counts: TOTAL TRANSACTIONS
  (`TRANSACTION_INGEST` + `ALLOWED`), blocked, feed entries, and the last 10
  entries. The feed is JSON lines, not STIX 2.1. Gate latency is not measured
  by this dashboard.

## Local Installation & Quickstart

### 1. Start the services (PM2)

```bash
pm2 start ingestion/webhook.py --name "rootx-layer1-telemetry" --interpreter python3
pm2 start dashboard/server.js --name "rootx-layer2-dashboard"
pm2 status
```

### 2. Run an end-to-end clean pass

```bash
echo '{"gate_id": 9550, "metric_signature": "sig_walkthrough_pass"}' | python3 core/fuzzer.py | python3 core/engine.py | curl -X POST -H "Content-Type: application/json" -d @- http://localhost:9550
```

Expected: `{"status": "PROCESSED", "event_id": "indicator--..."}`. The feed
gains exactly one ALLOWED entry.

### 3. Verify

```bash
curl -s http://localhost:3000/status
curl -s http://localhost:3000/ | grep -i "TOTAL TRANSACTIONS"
```

`/status` returns JSON with `total_transactions`, `blocked`, and
`feed_entries`. A clean pass adds 1 to `total_transactions` and 1 to
`feed_entries`; blocked does not move.

## Blocked signature test

SQL injection check (verified 2026-11-08):

```bash
echo '{"query": "UNION SELECT username..."}' | python3 core/fuzzer.py
```

Expected: `{"status": "FUZZ_BLOCKED", "reason": "ADVANCED_SIGNATURE_MATCHED"}`.
The payload stops at the fuzzer: it never reaches the engine, the webhook, or
the feed, so no dashboard counter moves.

Payloads with no `gate_id` are rejected at the webhook
(`MISSING_BOUNDARY_CREDENTIALS`) and logged as blocked alerts.

## Verified results (2026-11-08)

- Clean pass: PROCESSED, feed +1 ALLOWED entry, dashboard TOTAL +1.
- UNION SELECT: FUZZ_BLOCKED at the fuzzer, nothing written to the feed.
- Last verified state, 2026-11-08 20:40 CST: TOTAL TRANSACTIONS 4, blocked 3,
  feed entries 7. These move with every run — read them live from `/status`.
- Not measured: gate latency. Not claimed: STIX 2.1 output, line-rate
  processing.
