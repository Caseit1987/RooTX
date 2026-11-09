#!/bin/bash
echo "[+] Initializing ROOTX Environment Deployment Pipeline..."

# 1. Recreate complete target service layout folder matrices
mkdir -p core ingestion ingestion/formatters dashboard/public dashboard/assets config

# 2. Instantiate basic dynamic metadata matrices if missing
if [ ! -f config/routing_policy.json ]; then
    echo '{"gateway_configuration":{"chassis_name":"ROOTX-Gate","version":"1.0.0","isolation_mode":"STRICT_DETERMINISTIC"}}' > config/routing_policy.json
fi

# 3. Secure initial logging ledger paths
touch dashboard/public/live_feed.json

echo "[+] Service structures staged. Run 'pm2 restart all' to hydrate layers."
