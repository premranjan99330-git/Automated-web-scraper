import logging
import os
from celery import Task
from scheduler.celery_app import app
from scraper.config import SITE_MAP, LOG_DIR
from scraper.selenium_scraper import fetch_pages
from scraper.parser import parse_pages
from database.db import create_job, finish_job, save_records

os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "scraper.log")),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


class BaseTask(Task):
    abstract = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(f"Task {task_id} failed: {exc}")


@app.task(bind=True, base=BaseTask, max_retries=3, default_retry_delay=90, name="scheduler.tasks.run_scrape_job")
def run_scrape_job(self, site_id: str):
    site_config = SITE_MAP.get(site_id)
    if not site_config:
        logger.error(f"Unknown site_id: {site_id}")
        return {"status": "error", "error": "Unknown site"}

    if not site_config.get("enabled", True):
        return {"status": "skipped", "reason": "disabled"}

    logger.info(f"Starting scrape job for site: {site_id}")
    job_id = create_job(site_id)

    try:
        html_pages = fetch_pages(site_config)
        records = parse_pages(html_pages, site_config)
        new_count = save_records(site_id, job_id, records)
        finish_job(job_id, "success", len(records), new_count)
        logger.info(f"Job {job_id} done: {len(records)} scraped, {new_count} new")
        return {"status": "success", "job_id": job_id, "records": len(records), "new": new_count}

    except Exception as exc:
        err_msg = str(exc)
        logger.error(f"Job {job_id} failed: {err_msg}", exc_info=True)
        finish_job(job_id, "failed", 0, 0, error=err_msg)
        try:
            raise self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            return {"status": "failed", "job_id": job_id, "error": err_msg}


@app.task(name="scheduler.tasks.scrape_all")
def scrape_all():
    from scraper.config import SITES
    results = []
    for site in SITES:
        if site["enabled"]:
            result = run_scrape_job.delay(site["id"])
            results.append({"site_id": site["id"], "task_id": result.id})
    return results
