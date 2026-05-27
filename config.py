import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DB_PATH = os.getenv("DB_PATH", os.path.join(BASE_DIR, "database", "scraper.db"))
EXPORT_DIR = os.getenv("EXPORT_DIR", os.path.join(BASE_DIR, "exports"))
LOG_DIR = os.getenv("LOG_DIR", os.path.join(BASE_DIR, "logs"))
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
SELENIUM_HEADLESS = os.getenv("SELENIUM_HEADLESS", "true").lower() == "true"
PAGE_LOAD_TIMEOUT = int(os.getenv("PAGE_LOAD_TIMEOUT", "20"))
SCRAPE_DELAY = float(os.getenv("SCRAPE_DELAY", "2.0"))

# Site configurations: each entry defines one scrape target
SITES = [
    {
        "id": "quotes_toscrape",
        "name": "Quotes to Scrape",
        "url": "https://quotes.toscrape.com",
        "interval_minutes": 60,
        "enabled": True,
        "wait_for_selector": ".quote",
        "pagination": {
            "enabled": True,
            "next_selector": "li.next a",
            "max_pages": 3,
        },
        "fields": [
            {"name": "text", "selector": ".quote .text", "attr": "text"},
            {"name": "author", "selector": ".quote .author", "attr": "text"},
            {"name": "tags", "selector": ".quote .tag", "attr": "text", "multiple": True},
        ],
    },
    {
        "id": "books_toscrape",
        "name": "Books to Scrape",
        "url": "https://books.toscrape.com",
        "interval_minutes": 120,
        "enabled": True,
        "wait_for_selector": ".product_pod",
        "pagination": {
            "enabled": True,
            "next_selector": "li.next a",
            "max_pages": 2,
        },
        "fields": [
            {"name": "title", "selector": ".product_pod h3 a", "attr": "title"},
            {"name": "price", "selector": ".product_pod .price_color", "attr": "text"},
            {"name": "rating", "selector": ".product_pod .star-rating", "attr": "class"},
            {"name": "availability", "selector": ".product_pod .availability", "attr": "text"},
        ],
    },
]

SITE_MAP = {s["id"]: s for s in SITES}
