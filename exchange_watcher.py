#!/usr/bin/env python3
"""
Currency Exchange Rate Watcher
Monitors exchange rates and sends email alerts when rates drop below thresholds.
"""

import json
import logging
import logging.handlers
import os
import sys
import time
import smtplib
from email.message import EmailMessage
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

CONFIG_PATH = Path(__file__).parent / "config.json"
ENV_PATH = Path(__file__).parent / ".env"
LOG_PATH = Path(__file__).parent / "exchange_watcher.log"


def setup_logging():
    """Configure logging with daily rotation and 7-day retention."""
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    handler = logging.handlers.TimedRotatingFileHandler(
        LOG_PATH,
        when="midnight",
        interval=1,
        backupCount=7,
        encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    ))
    logger.addHandler(handler)

    return logger


def load_config():
    """Load configuration from config.json"""
    if not CONFIG_PATH.exists():
        logging.error(f"config.json not found at {CONFIG_PATH}")
        sys.exit(1)

    with open(CONFIG_PATH) as f:
        config = json.load(f)
        logging.info("Configuration loaded successfully")
        return config


def send_email_alert(config, alert_data):
    """Send email alert when rate drops below threshold"""
    email_config = config["email"]

    msg = EmailMessage()
    msg["Subject"] = f"Exchange Rate Alert: {alert_data['currency']} dropped"
    msg["From"] = email_config["sender_email"]
    msg["To"] = email_config["recipient_email"]

    content = f"""
Exchange Rate Alert

Currency: {alert_data['currency']}
Current Rate: {alert_data['current_rate']}
Threshold: {alert_data['threshold']}
Time: {alert_data['timestamp']}

The {alert_data['currency']} rate has dropped below your threshold.
Current rate: {alert_data['current_rate']} (threshold: {alert_data['threshold']})
    """.strip()

    msg.set_content(content)

    try:
        with smtplib.SMTP(email_config["smtp_server"], email_config["smtp_port"]) as server:
            server.starttls()
            server.login(email_config["sender_email"], email_config["sender_password"])
            server.send_message(msg)
        logging.info(f"Email alert sent for {alert_data['currency']} at rate {alert_data['current_rate']}")
        return True
    except Exception as e:
        logging.error(f"Failed to send email for {alert_data['currency']}: {e}")
        return False


def parse_thresholds(thresholds):
    """Parse thresholds like 'AUD_TO_CNY' into (base, symbol, threshold)"""
    conversions = []
    for key, value in thresholds.items():
        parts = key.split("_TO_")
        if len(parts) == 2:
            conversions.append((parts[0], parts[1], value))
        else:
            logging.warning(f"Invalid threshold key: {key} (expected format: FROM_TO, e.g., AUD_TO_CNY)")
    return conversions


def fetch_usd_rates(api_key, symbols):
    """
    Fetch exchange rates with USD as base from Open Exchange Rates API.
    Returns dict of {symbol: rate} where rate is how many units of symbol per 1 USD.
    """
    symbols_str = ",".join(symbols)
    url = f"https://openexchangerates.org/api/latest.json?app_id={api_key}&symbols={symbols_str}"

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()

        if "error" in data:
            logging.error(f"API Error: {data.get('description', data.get('message', 'Unknown error'))}")
            return None

        rates = data.get("rates", {})
        logging.info(f"Fetched {len(rates)} USD rates from Open Exchange Rates API")
        return rates
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to fetch USD rates: {e}")
        return None


def calculate_cross_rate(usd_rates, from_currency, to_currency):
    """
    Calculate cross exchange rate between two currencies using USD as intermediate.
    e.g., AUD/CNY = USD/CNY / USD/AUD
    Returns how many units of to_currency per 1 unit of from_currency.
    """
    if from_currency == "USD":
        return usd_rates.get(to_currency)
    if to_currency == "USD":
        return 1.0 / usd_rates.get(from_currency)

    # Cross rate via USD
    from_usd = usd_rates.get(from_currency)
    to_usd = usd_rates.get(to_currency)

    if from_usd is None or to_usd is None:
        logging.error(f"Missing USD rate for {from_currency if from_usd is None else to_currency}")
        return None

    return to_usd / from_usd


def check_rates(config, last_alerted):
    """Check if any rates have dropped below thresholds"""
    thresholds = config["thresholds"]
    api_key = config["api_key"]
    conversions = parse_thresholds(thresholds)
    alerts_sent = []
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Get list of currencies to fetch from config["symbols"]
    symbols = config.get("symbols", [])

    # Collect all unique currencies needed (from symbols list + base currencies in thresholds)
    all_currencies = set(symbols)
    for base, symbol, _ in conversions:
        all_currencies.add(base)

    # Fetch all rates with USD as base in a single API call
    usd_rates = fetch_usd_rates(api_key, list(all_currencies))

    if usd_rates is None:
        logging.error("Failed to fetch USD rates, cannot check thresholds")
        return alerts_sent

    for base, symbol, threshold in conversions:
        rate = calculate_cross_rate(usd_rates, base, symbol)

        if rate is None:
            logging.warning(f"{base}/{symbol}: Failed to calculate cross rate")
            continue

        logging.info(f"{base}/{symbol}: {rate:.6f} (threshold: {threshold})")

        if rate < threshold:
            alert_data = {
                "currency": f"{base} to {symbol}",
                "current_rate": rate,
                "threshold": threshold,
                "timestamp": timestamp
            }

            # Use combined key for rate-limiting
            rate_key = f"{base}_TO_{symbol}"
            if rate_key not in last_alerted or (time.time() - last_alerted[rate_key]) > 3600:
                send_email_alert(config, alert_data)
                last_alerted[rate_key] = time.time()
                alerts_sent.append(rate_key)
            else:
                logging.info(f"Skipping alert for {base}/{symbol}: already alerted within the last hour")

    return alerts_sent


def run_once(config):
    """Run a single check of exchange rates"""
    logging.info("Starting single exchange rate check")
    return check_rates(config, {})


def run_scheduled(config):
    """Run with scheduling info from config"""
    cron_schedule = config.get("cron_schedule", "0 */8 * * *")
    conversions = parse_thresholds(config["thresholds"])
    currency_pairs = [f"{c[0]}/{c[1]}" for c in conversions]

    logging.info("=" * 50)
    logging.info("Currency Exchange Rate Watcher started")
    logging.info(f"Monitoring: {', '.join(currency_pairs)}")
    logging.info(f"Cron schedule: {cron_schedule}")
    logging.info(f"Monthly request limit: {config.get('request_limit_monthly', 100)}")
    logging.info("=" * 50)

    last_alerted = {}
    check_rates(config, last_alerted)


def main():
    # Set up logging first
    setup_logging()
    logging.info("Exchange watcher starting")

    # Load environment variables from .env file if it exists
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH)

    config = load_config()

    # Support environment variable overrides for sensitive data
    if os.getenv("EXCHANGE_API_KEY"):
        config["api_key"] = os.getenv("EXCHANGE_API_KEY")
    if os.getenv("SENDER_EMAIL"):
        config["email"]["sender_email"] = os.getenv("SENDER_EMAIL")
    if os.getenv("SENDER_PASSWORD"):
        config["email"]["sender_password"] = os.getenv("SENDER_PASSWORD")
    if os.getenv("RECIPIENT_EMAIL"):
        config["email"]["recipient_email"] = os.getenv("RECIPIENT_EMAIL")

    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        run_once(config)
    else:
        run_scheduled(config)

    logging.info("Exchange watcher finished")


if __name__ == "__main__":
    main()
