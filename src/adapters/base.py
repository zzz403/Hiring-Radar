from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from src.utils.http_client import HttpClient


@dataclass
class RawJob:
    """Raw job data from an ATS before normalization."""

    external_id: str
    title: str
    location: str | None
    url: str
    raw_data: dict[str, Any]


@dataclass
class NormalizedJob:
    """Normalized job data ready for storage."""

    external_id: str
    title: str
    location: str | None
    url: str
    company: str
    ats_type: str
    raw_data: dict[str, Any]


class ATSAdapter(ABC):
    """Base class for ATS adapters."""

    ats_type: str = "unknown"

    def __init__(self, http_client: HttpClient | None = None):
        self.http = http_client or HttpClient()

    @abstractmethod
    def fetch_jobs(self, company_slug: str) -> list[RawJob]:
        """Fetch all jobs from the ATS for a given company."""
        ...

    def normalize(self, raw: RawJob, company: str) -> NormalizedJob:
        """Convert raw job to normalized format."""
        return NormalizedJob(
            external_id=raw.external_id,
            title=raw.title,
            location=raw.location,
            url=raw.url,
            company=company,
            ats_type=self.ats_type,
            raw_data=raw.raw_data,
        )
