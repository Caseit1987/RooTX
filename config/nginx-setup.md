# Nginx gateway setup (ROOTX)

Verified 2026-11-09 on Termux. This wires `config/rootx_gateway.conf` into
nginx so the dashboard and the webhook are served through one TLS endpoint.

## What the gateway config does

`config/rootx_gateway.conf` defines two upstreams and two servers:

- `dashboard_cluster` → `127.0.0.1:3000` (the dashboard)
- `telemetry_cluster` → `127.0.0.1:9550` (the webhook)
- Port 80 redirects everything to https (`301`)
- Port 443 (TLS) proxies `/` to the dashboard and `/telemetry` to the webhook

## 1. Generate a self-signed certificate (localhost only)

The 443 listener needs a certificate. Generate one into nginx's own config
directory — **not** into the repo, so no private key is ever committed:

```
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /data/data/com.termux/files/usr/etc/nginx/rootx.key \
  -out /data/data/com.termux/files/usr/etc/nginx/rootx.crt \
  -subj "/CN=localhost"
```

This certificate is for local demo use only. It is self-signed, so clients
must skip verification (`curl -k`).

## 2. Point the config at the certificate

`config/rootx_gateway.conf` already carries these lines in its 443 server
block (committed 2026-11-09):

```
ssl_certificate /data/data/com.termux/files/usr/etc/nginx/rootx.crt;
ssl_certificate_key /data/data/com.termux/files/usr/etc/nginx/rootx.key;
```

Note: those are absolute Termux paths. On a fresh clone on another machine,
adjust them to wherever the certificate lives there.

## 3. Include the gateway config in nginx

The default `nginx.conf` does not load this file. Add one line inside its
`http` block, after the `mime.types` include:

```
include /data/data/com.termux/files/home/downloads/sherlock/config/rootx_gateway.conf;
```

(Again, an absolute path — adjust it to the repo's location on a fresh clone.)

## 4. Test and start

```
nginx -t
nginx
```

`nginx -t` must report syntax ok / test successful. One warning is expected
and harmless: `the "listen ... http2" directive is deprecated, use the "http2"
directive instead` — the server runs fine with it.

Termux runs non-root and still binds ports 80 and 443 (verified 2026-11-09).
If nginx ever fails to start with a permission error on those ports, move the
listeners to high ports (8080/8443) instead.

## 5. Verify the routing

```
curl -s -o /dev/null -w "80: %{http_code}\n" http://localhost:80/
curl -sk https://localhost/ | grep -i "TOTAL TRANSACTIONS"
echo '{"gate_id": 9550, "metric_signature": "sig_walkthrough_pass"}' \
  | python3 core/fuzzer.py | python3 core/engine.py \
  | curl -sk -X POST -H "Content-Type: application/json" -d @- https://localhost/telemetry
curl -s http://localhost:3000/status
```

Expected: port 80 returns `301`; the https page shows the dashboard's
`TOTAL TRANSACTIONS` line; the `/telemetry` POST returns `PROCESSED`; and
`/status` shows the total up by exactly 1.

## What not to touch

The default `nginx.conf` also contains a separate server on port 8888 that
rate-limits (2/sec, burst 5) and proxies `/` to `127.0.0.1:5000`. That is a
different setup, not the ROOTX gateway — leave it alone.
