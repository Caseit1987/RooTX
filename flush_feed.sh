#!/bin/bash
FEED_FILE="dashboard/public/live_feed.json"
if [ -f "$FEED_FILE" ]; then
    > "$FEED_FILE"
    echo "[+] ROOTX Chassis Log Buffer flushed successfully."
else
    echo "[!] Target dashboard/public/live_feed.json file does not exist."
fi
