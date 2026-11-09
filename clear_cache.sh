#!/bin/bash
echo "[+] Flushing historical system logs and process cache..."
pm2 flush
pm2 reloadall
echo "[+] Workspace optimization complete."
