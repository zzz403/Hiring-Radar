import enum
import json
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.database import Base


class JobStatus(enum.Enum):
    ACTIVE = "active"
    CLOSED = "closed"
    REOPENED = "reopened"


class JobLevel(enum.Enum):
    INTERN = "intern"
    NEW_GRAD = "new_grad"
    OTHER = "other"


class RoleType(enum.Enum):
    SWE = "swe"
    MLE = "mle"
    DATA = "data"
    OTHER = "other"


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)

    company: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    location: Mapped[str] = mapped_column(String(500), nullable=True)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    ats_type: Mapped[str] = mapped_column(String(50), nullable=False)

    level: Mapped[JobLevel] = mapped_column(Enum(JobLevel), default=JobLevel.OTHER)
    role_type: Mapped[RoleType] = mapped_column(Enum(RoleType), default=RoleType.OTHER)
    is_north_america: Mapped[bool] = mapped_column(default=True, index=True)

    status: Mapped[JobStatus] = mapped_column(Enum(JobStatus), default=JobStatus.ACTIVE, index=True)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    _raw_data: Mapped[str] = mapped_column("raw_data", Text, nullable=True)

    __table_args__ = (
        Index("ix_jobs_company_external_id", "company", "external_id", unique=True),
        Index("ix_jobs_company_status", "company", "status"),
    )

    @property
    def raw_data(self) -> dict | None:
        if self._raw_data:
            return json.loads(self._raw_data)
        return None

    @raw_data.setter
    def raw_data(self, value: dict | None) -> None:
        if value:
            self._raw_data = json.dumps(value, ensure_ascii=False)
        else:
            self._raw_data = None

    def __repr__(self) -> str:
        return f"<Job {self.company}/{self.title} ({self.status.value})>"
