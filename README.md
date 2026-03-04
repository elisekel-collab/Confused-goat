# LinkedIn Post Digest

Scrapes LinkedIn posts by keyword daily and sends an HTML email digest.

## How it works

1. **Scraper** (`scraper.py`) — Uses Playwright (headless Chromium) to log in to LinkedIn and search posts by keyword, sorted by most recent. Saves a browser session to `.linkedin_session.json` to avoid repeated logins.
2. **Digest** (`digest.py`) — Renders collected posts into a clean HTML email grouped by keyword and sends it via SMTP.
3. **Scheduler** (`scheduler.py`) — Uses APScheduler to trigger the job once per day at a configurable UTC time.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure environment

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

| Variable | Description |
|---|---|
| `LINKEDIN_EMAIL` | Your LinkedIn login email |
| `LINKEDIN_PASSWORD` | Your LinkedIn password |
| `KEYWORDS` | Comma-separated keywords, e.g. `python,AI,startup` |
| `SMTP_HOST` | SMTP server (e.g. `smtp.gmail.com`) |
| `SMTP_PORT` | SMTP port (e.g. `587`) |
| `SMTP_USER` | SMTP login username |
| `SMTP_PASSWORD` | SMTP password / app password |
| `EMAIL_FROM` | Sender address |
| `EMAIL_TO` | Recipient address |
| `DIGEST_TIME` | Daily send time in UTC, e.g. `08:00` |
| `MAX_POSTS_PER_KEYWORD` | Max posts to collect per keyword (default `10`) |

> **Gmail users:** Use an [App Password](https://myaccount.google.com/apppasswords) instead of your account password and make sure 2FA is enabled.

### 3. Run

**Send digest immediately (one-off):**

```bash
python main.py run
```

**Start the daily scheduler (keeps running):**

```bash
python main.py schedule
```

## Notes

- LinkedIn may show a security checkpoint on the first login. If that happens, the scraper will raise an error with instructions to complete verification manually.
- The saved browser session (`.linkedin_session.json`) is reused across runs to minimise logins. Add it to `.gitignore` — it contains sensitive cookies.
- LinkedIn's HTML structure changes periodically. If scraping stops working, the CSS selectors in `scraper.py → _parse_card` may need updating.
