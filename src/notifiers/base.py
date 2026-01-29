from abc import ABC, abstractmethod

from src.models.job import Job


class Notifier(ABC):
    """Base class for notification handlers."""

    @abstractmethod
    def notify_new_job(self, job: Job) -> bool:
        """Send notification for a new job posting."""
        ...

    @abstractmethod
    def notify_reopened_job(self, job: Job) -> bool:
        """Send notification for a reopened job posting."""
        ...

    def notify_jobs(self, new_jobs: list[Job], reopened_jobs: list[Job]) -> int:
        """Send notifications for multiple jobs. Returns count of successful notifications."""
        count = 0
        for job in new_jobs:
            if self.notify_new_job(job):
                count += 1
        for job in reopened_jobs:
            if self.notify_reopened_job(job):
                count += 1
        return count
