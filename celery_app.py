from celery import Celery
from celery.schedules import crontab
from scraper.config import REDIS_URL, SITES

app = Celery("web_scraper", broker=REDIS_URL, backend=REDIS_URL)

app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_max_retries=3,
    task_default_retry_delay=60,
)

# Build beat schedule from site configs
beat_schedule = {}
for site in SITES:
    if site["enabled"]:
        interval = site["interval_minutes"]
        beat_schedule[f"scrape_{site['id']}"] = {
            "task": "scheduler.tasks.run_scrape_job",
            "schedule": interval * 60,  # seconds
            "args": [site["id"]],
        }

app.conf.beat_schedule = beat_schedule
