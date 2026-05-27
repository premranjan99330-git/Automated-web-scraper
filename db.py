import json
import os
from datetime import datetime
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from database.models import Base, Site, Job, ScrapedRecord
from scraper.config import DB_PATH, SITES

os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db():
    Base.metadata.create_all(bind=engine)
    with session_scope() as s:
        for site_cfg in SITES:
            existing = s.get(Site, site_cfg["id"])
            if not existing:
                s.add(Site(
                    id=site_cfg["id"],
                    name=site_cfg["name"],
                    url=site_cfg["url"],
                    interval_minutes=site_cfg["interval_minutes"],
                    enabled=site_cfg["enabled"],
                ))


@contextmanager
def session_scope():
    s: Session = SessionLocal()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()


def create_job(site_id: str) -> int:
    with session_scope() as s:
        job = Job(site_id=site_id, status="running", started_at=datetime.utcnow())
        s.add(job)
        s.flush()
        return job.id


def finish_job(job_id: int, status: str, records_scraped: int, records_new: int, error: str = None):
    with session_scope() as s:
        job = s.get(Job, job_id)
        job.finished_at = datetime.utcnow()
        job.status = status
        job.records_scraped = records_scraped
        job.records_new = records_new
        job.error = error
        job.duration_seconds = (job.finished_at - job.started_at).total_seconds()

        site = s.get(Site, job.site_id)
        site.last_run = job.finished_at


def save_records(site_id: str, job_id: int, records: list[dict]) -> int:
    new_count = 0
    with session_scope() as s:
        for rec in records:
            content_hash = rec.get("content_hash")
            exists = s.query(ScrapedRecord).filter_by(
                site_id=site_id, content_hash=content_hash
            ).first()
            if exists:
                continue
            data = {k: v for k, v in rec.items() if k != "content_hash"}
            s.add(ScrapedRecord(
                site_id=site_id,
                job_id=job_id,
                content_hash=content_hash,
                data=json.dumps(data),
            ))
            new_count += 1
    return new_count


def get_all_sites() -> list[dict]:
    with session_scope() as s:
        sites = s.query(Site).all()
        return [
            {
                "id": site.id, "name": site.name, "url": site.url,
                "interval_minutes": site.interval_minutes,
                "enabled": site.enabled,
                "last_run": site.last_run.isoformat() if site.last_run else None,
            }
            for site in sites
        ]


def get_jobs(site_id: str = None, limit: int = 50) -> list[dict]:
    with session_scope() as s:
        q = s.query(Job)
        if site_id:
            q = q.filter_by(site_id=site_id)
        jobs = q.order_by(Job.id.desc()).limit(limit).all()
        return [
            {
                "id": j.id, "site_id": j.site_id, "status": j.status,
                "started_at": j.started_at.isoformat() if j.started_at else None,
                "finished_at": j.finished_at.isoformat() if j.finished_at else None,
                "records_scraped": j.records_scraped, "records_new": j.records_new,
                "duration_seconds": j.duration_seconds, "error": j.error,
            }
            for j in jobs
        ]


def get_records(site_id: str, limit: int = 100, offset: int = 0) -> list[dict]:
    with session_scope() as s:
        records = (
            s.query(ScrapedRecord)
            .filter_by(site_id=site_id)
            .order_by(ScrapedRecord.id.desc())
            .limit(limit).offset(offset).all()
        )
        result = []
        for r in records:
            row = json.loads(r.data)
            row["_id"] = r.id
            row["_scraped_at"] = r.scraped_at.isoformat()
            result.append(row)
        return result


def get_record_count(site_id: str) -> int:
    with session_scope() as s:
        return s.query(ScrapedRecord).filter_by(site_id=site_id).count()
