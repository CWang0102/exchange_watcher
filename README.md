# Currency Exchange Rate Watcher

Monitors exchange rates and sends email alerts when rates drop below your configured thresholds.

## Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Get an API key:**
   - Sign up at https://openexchangerates.org/
   - Copy your API key

3. **Configure:**
   - Copy `.env.example` to `.env` and fill in your values (optional - sensitive data can also go in `config.json`)
   - Edit `config.json` to set your thresholds and email settings

4. **Run:**
   ```bash
   python exchange_watcher.py
   ```

   To run a single check (useful for testing):
   ```bash
   python exchange_watcher.py --once
   ```

## Configuration

Edit `config.json`:

| Setting | Description |
|---------|-------------|
| `api_key` | Your openexchangerates.org API key |
| `symbols` | Currencies to monitor (e.g., AUD, USD, CNY) |
| `thresholds` | Minimum rate before alerting (format: `FROM_TO`, e.g., `AUD_TO_CNY`) |
| `email.smtp_server` | SMTP server (e.g., smtp.gmail.com, smtp.qq.com) |
| `email.smtp_port` | SMTP port (e.g., 587 for TLS) |
| `email.sender_email` | Sender email address |
| `email.sender_password` | Sender email password or app password |
| `email.recipient_email` | Recipient email address |
| `cron_schedule` | Cron expression for scheduling (default: `0 */8 * * *`) |
| `request_limit_monthly` | Monthly API request limit |

### Environment Variable Overrides

Sensitive values can be set via environment variables instead of config.json:
- `EXCHANGE_API_KEY`
- `SENDER_EMAIL`
- `SENDER_PASSWORD`
- `RECIPIENT_EMAIL`

## Email Alerts

The watcher will send an email when any monitored rate drops below its threshold. It tracks alerts per currency to avoid spamming - it won't send another alert for the same currency within 1 hour.
