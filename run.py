#!/usr/bin/env python3
"""
run.py — Entry point for the Web Scraper project.

Usage:
  python run.py init          # Initialize the database
  python run.py scrape <id>   # Run a single scrape job synchronously
  python run.py scrape-all    # Run all enabled sites synchronously
  python run.py export <id>   # Export site data to CSV
  python run.py dashboard     # Start the Flask dashboard
  python run.py worker        # Start Celery worker (requires Redis)
  python run.py beat          # Start Celery beat scheduler (requires Redis)
"""
import sys
import os

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def cmd_init():
    from database.db import init_db
    init_db()
    print("✅ Database initialized.")


def cmd_scrape(site_id: str):
    from database.db import init_db, create_job, finish_job, save_records
    from scraper.config import SITE_MAP
    from scraper.selenium_scraper import fetch_pages
    from scraper.parser import parse_pages

    init_db()
    site_config = SITE_MAP.get(site_id)
    if not site_config:
        print(f"❌ Unknown site_id: {site_id}")
        print(f"Available: {list(SITE_MAP.keys())}")
        sys.exit(1)

    print(f"🕷  Scraping: {site_config['name']} ({site_config['url']})")
    job_id = create_job(site_id)
    try:
        html_pages = fetch_pages(site_config)
        records = parse_pages(html_pages, site_config)
        new_count = save_records(site_id, job_id, records)
        finish_job(job_id, "success", len(records), new_count)
        print(f"✅ Job {job_id}: {len(records)} scraped, {new_count} new")
    except Exception as e:
        finish_job(job_id, "failed", 0, 0, str(e))
        print(f"❌ Job {job_id} failed: {e}")
        raise


def cmd_scrape_all():
    from scraper.config import SITES
    from database.db import init_db
    init_db()
    for site in SITES:
        if site["enabled"]:
            cmd_scrape(site["id"])


def cmd_export(site_id: str):
    import csv, json
    from database.db import get_records, init_db
    from scraper.config import EXPORT_DIR
    from datetime import datetime

    init_db()
    records = get_records(site_id, limit=100000)
    if not records:
        print(f"⚠️  No records found for {site_id}")
        return

    os.makedirs(EXPORT_DIR, exist_ok=True)
    filename = f"{site_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    filepath = os.path.join(EXPORT_DIR, filename)

    keys = [k for k in records[0].keys()]
    with open(filepath, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)

    print(f"✅ Exported {len(records)} records to {filepath}")


def cmd_dashboard():
    from database.db import init_db
    init_db()
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "dashboard"))
    from dashboard.app import app
    print("🌐 Dashboard running at http://localhost:5000")
    app.run(debug=False, host="0.0.0.0", port=5000)


def cmd_worker():
    from scheduler.celery_app import app
    app.worker_main(["worker", "--loglevel=info", "--concurrency=2"])


def cmd_beat():
    from scheduler.celery_app import app
    app.worker_main(["beat", "--loglevel=info"])


COMMANDS = {
    "init": lambda _: cmd_init(),
    "scrape": lambda args: cmd_scrape(args[0] if args else sys.exit("Usage: run.py scrape <site_id>")),
    "scrape-all": lambda _: cmd_scrape_all(),
    "export": lambda args: cmd_export(args[0] if args else sys.exit("Usage: run.py export <site_id>")),
    "dashboard": lambda _: cmd_dashboard(),
    "worker": lambda _: cmd_worker(),
    "beat": lambda _: cmd_beat(),
}

if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] not in COMMANDS:
        print(__doc__)
        sys.exit(0)
    cmd = args[0]
    COMMANDS[cmd](args[1:])
