from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.adapters.base import NormalizedJob
from src.core.classifier import classify_job
from src.core.fingerprint import generate_fingerprint
from src.models.job import Job, JobStatus


@dataclass
class DiffResult:
    """Result of comparing current ATS data with database."""

    new_jobs: list[Job] = field(default_factory=list)
    closed_jobs: list[Job] = field(default_factory=list)
    reopened_jobs: list[Job] = field(default_factory=list)

    @property
    def has_changes(self) -> bool:
        return bool(self.new_jobs or self.closed_jobs or self.reopened_jobs)


class DiffEngine:
    """Detects changes between ATS data and database."""

    def __init__(self, session: Session):
        self.session = session

    def diff(self, company: str, current_jobs: list[NormalizedJob]) -> DiffResult:
        """Compare current jobs from ATS with database.

        Returns:
            DiffResult containing new, closed, and reopened jobs.
        """
        result = DiffResult()

        db_jobs = self._get_company_jobs(company)
        db_job_map = {job.external_id: job for job in db_jobs}
        current_ids = {job.external_id for job in current_jobs}

        for normalized in current_jobs:
            existing = db_job_map.get(normalized.external_id)

            if existing is None:
                closed_job = self._find_closed_job(company, normalized.external_id)
                if closed_job:
                    self._reopen_job(closed_job)
                    result.reopened_jobs.append(closed_job)
                else:
                    new_job = self._create_job(normalized)
                    self.session.add(new_job)
                    result.new_jobs.append(new_job)
            else:
                self._update_last_seen(existing)

        for external_id, db_job in db_job_map.items():
            if external_id not in current_ids and db_job.status != JobStatus.CLOSED:
                self._close_job(db_job)
                result.closed_jobs.append(db_job)

        return result

    def _get_company_jobs(self, company: str) -> list[Job]:
        stmt = select(Job).where(Job.company == company, Job.status != JobStatus.CLOSED)
        return list(self.session.scalars(stmt))

    def _find_closed_job(self, company: str, external_id: str) -> Job | None:
        stmt = select(Job).where(
            Job.company == company,
            Job.external_id == external_id,
            Job.status == JobStatus.CLOSED,
        )
        return self.session.scalar(stmt)

    def _create_job(self, normalized: NormalizedJob) -> Job:
        classification = classify_job(normalized.title, normalized.location)
        fingerprint = generate_fingerprint(
            normalized.company, normalized.title, normalized.location
        )

        return Job(
            external_id=normalized.external_id,
            fingerprint=fingerprint,
            company=normalized.company,
            title=normalized.title,
            location=normalized.location,
            url=normalized.url,
            ats_type=normalized.ats_type,
            level=classification.level,
            role_type=classification.role_type,
            is_north_america=classification.is_north_america,
            status=JobStatus.ACTIVE,
            raw_data=normalized.raw_data,
        )

    def _update_last_seen(self, job: Job) -> None:
        job.last_seen_at = datetime.utcnow()

    def _close_job(self, job: Job) -> None:
        job.status = JobStatus.CLOSED
        job.closed_at = datetime.utcnow()

    def _reopen_job(self, job: Job) -> None:
        job.status = JobStatus.REOPENED
        job.closed_at = None
        job.last_seen_at = datetime.utcnow()
