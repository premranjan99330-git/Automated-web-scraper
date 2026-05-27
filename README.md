# Web Scraper — Automated Scraping with Scheduler

A production-ready web scraper using Selenium + BeautifulSoup + Celery + SQLite + Flask.

## Stack
- **Selenium** — dynamic page rendering
- **BeautifulSoup** — HTML parsing
- **Celery** — task queue and scheduler
- **SQLite** — persistent storage
- **Flask** — dashboard and REST API

---

## Setup

### 1. Clone / enter project
```bash
cd web-scraper
```

### 2. Create virtual environment
```bash
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Install Chrome + ChromeDriver
- Chrome must be installed on your system.
- `webdriver-manager` handles ChromeDriver automatically.

### 5. (Optional) Redis — for Celery scheduler
```bash
# macOS
brew install redis && brew services start redis

# Ubuntu/Debian
sudo apt install redis-server && sudo systemctl start redis

# Docker
docker run -d -p 6379:6379 redis:alpine
```

### 6. Environment variables (optional overrides)
```bash
export DB_PATH=./database/scraper.db
export EXPORT_DIR=./exports
export LOG_DIR=./logs
export REDIS_URL=redis://localhost:6379/0
export SELENIUM_HEADLESS=true
export PAGE_LOAD_TIMEOUT=20
export SCRAPE_DELAY=2.0
```

---

## Running

### Initialize database
```bash
python run.py init
```

### Scrape a single site (no Redis needed)
```bash
python run.py scrape quotes_toscrape
python run.py scrape books_toscrape
```

### Scrape all enabled sites
```bash
python run.py scrape-all
```

### Export data to CSV
```bash
python run.py export quotes_toscrape
# Output: exports/quotes_toscrape_YYYYMMDD_HHMMSS.csv
```

### Launch dashboard (http://localhost:5000)
```bash
python run.py dashboard
```

### Start Celery worker (requires Redis)
```bash
python run.py worker
# or directly:
celery -A scheduler.celery_app worker --loglevel=info
```

### Start Celery beat scheduler (requires Redis)
```bash
python run.py beat
# or directly:
celery -A scheduler.celery_app beat --loglevel=info
```

---

## Test Workflow

```bash
# 1. Init DB
python run.py init

# 2. Run one scrape
python run.py scrape quotes_toscrape

# 3. Export
python run.py export quotes_toscrape

# 4. Open dashboard
python run.py dashboard
# Visit: http://localhost:5000
```

---

## REST API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/sites` | List all configured sites |
| GET | `/api/jobs?site_id=&limit=` | Job history |
| GET | `/api/records/<site_id>?limit=&offset=` | Scraped records |
| POST | `/api/trigger/<site_id>` | Queue a scrape job |
| GET | `/api/export/<site_id>?format=csv\|json` | Download export |

---

## Adding a New Site

Edit `scraper/config.py` and add an entry to the `SITES` list:

```python
{
    "id": "my_site",
    "name": "My Site",
    "url": "https://example.com",
    "interval_minutes": 30,
    "enabled": True,
    "wait_for_selector": ".item",
    "pagination": {
        "enabled": True,
        "next_selector": "a.next",
        "max_pages": 5,
    },
    "fields": [
        {"name": "title", "selector": ".item h2", "attr": "text"},
        {"name": "link",  "selector": ".item a",  "attr": "href"},
    ],
}
```

---

## Architecture

```
run.py
  ↓
selenium_scraper.py   → fetch dynamic HTML pages
  ↓
parser.py             → extract structured fields via CSS selectors
  ↓
db.py / models.py     → store in SQLite, deduplicate by content hash
  ↓
tasks.py (Celery)     → async job execution, retries, error logging
  ↓
celery_app.py (Beat)  → scheduled periodic execution
  ↓
dashboard/app.py      → Flask API + HTML dashboard
  ↓
exports/              → CSV / JSON downloads
logs/                 → scraper.log
```

---

## Duplicate Prevention

Records are hashed (SHA-256) from their field content. Re-running a scrape on unchanged data will produce `0 new` records — no duplicates stored.

## Retry Logic

Celery tasks retry up to 3 times with a 90-second delay on failure. All errors are logged to `logs/scraper.log` and stored in the `jobs` table.
