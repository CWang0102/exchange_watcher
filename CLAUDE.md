# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Currency Exchange Rate Watcher - monitors exchange rates and sends email alerts when rates drop below configured thresholds.

## Commands

- **Run continuously (scheduled):** `python exchange_watcher.py`
- **Run single check:** `python exchange_watcher.py --once`
- **Install dependencies:** `pip install -r requirements.txt`

## Architecture

**Single-file design:** All logic is in `exchange_watcher.py` (no modules/packages).

**Data flow:**
1. Load config from `config.json` + environment variable overrides
2. Fetch USD-based rates from Open Exchange Rates API (`fetch_usd_rates`)
3. Calculate cross-rates via USD intermediate (`calculate_cross_rate`)
4. Check against thresholds, send email alerts via SMTP if breached
5. Rate-limit alerts per currency (1 hour cooldown)

**Key functions:**
- `load_config()` - reads config.json, applies env var overrides
- `fetch_usd_rates()` - calls Open Exchange Rates API
- `calculate_cross_rate()` - computes cross rates (e.g., AUD/CNY = USD/CNY ÷ USD/AUD)
- `check_rates()` - main loop: compares rates to thresholds, triggers alerts
- `send_email_alert()` - sends SMTP email

**Configuration (`config.json`):**
- `symbols` - currencies to monitor
- `thresholds` - minimum rate before alerting (format: `FROM_TO`, e.g., `AUD_TO_CNY`)
- `email` - SMTP settings
- `cron_schedule` - scheduling expression (informational; actual scheduling done externally)

**Environment variable overrides:** `EXCHANGE_API_KEY`, `SENDER_EMAIL`, `SENDER_PASSWORD`, `RECIPIENT_EMAIL`

## Cron Deployment

Use `cron_exchange.sh` to run checks on a schedule. The script logs to `exchange_watcher.log`.
