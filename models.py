from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Text, DateTime, Float, Boolean, ForeignKey, Index
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Site(Base):
    __tablename__ = "sites"
    id = Column(String(64), primary_key=True)
    name = Column(String(256))
    url = Column(String(1024))
    interval_minutes = Column(Integer, default=60)
    enabled = Column(Boolean, default=True)
    last_run = Column(DateTime, nullable=True)
    jobs = relationship("Job", back_populates="site", cascade="all, delete-orphan")
    records = relationship("ScrapedRecord", back_populates="site", cascade="all, delete-orphan")


class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    site_id = Column(String(64), ForeignKey("sites.id"))
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    status = Column(String(32), default="pending")  # pending/running/success/failed
    records_scraped = Column(Integer, default=0)
    records_new = Column(Integer, default=0)
    error = Column(Text, nullable=True)
    duration_seconds = Column(Float, nullable=True)
    site = relationship("Site", back_populates="jobs")


class ScrapedRecord(Base):
    __tablename__ = "scraped_records"
    id = Column(Integer, primary_key=True, autoincrement=True)
    site_id = Column(String(64), ForeignKey("sites.id"))
    job_id = Column(Integer, ForeignKey("jobs.id"))
    content_hash = Column(String(64), nullable=False)
    data = Column(Text)  # JSON blob of parsed fields
    scraped_at = Column(DateTime, default=datetime.utcnow)
    site = relationship("Site", back_populates="records")

    __table_args__ = (
        Index("idx_hash_site", "content_hash", "site_id", unique=True),
    )
