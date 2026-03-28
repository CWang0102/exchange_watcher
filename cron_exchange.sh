#!/bin/bash
# Cron job script for exchange_watcher
# Schedule: 0 */8 * * * (every 8 hours)
# Upload this to your VPS and add to crontab

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_FILE="$SCRIPT_DIR/exchange_watcher.log"

cd "$SCRIPT_DIR" || exit 1

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Running exchange rate check..." >> "$LOG_FILE"
"$SCRIPT_DIR/venv/bin/python" exchange_watcher.py --once >> "$LOG_FILE" 2>&1
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Done" >> "$LOG_FILE"
