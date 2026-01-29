import logging
import time

import httpx

from src.models.job import Job, JobLevel, RoleType
from src.notifiers.base import Notifier

logger = logging.getLogger(__name__)

LEVEL_EMOJI = {
    JobLevel.INTERN: "\U0001F393",  # graduation cap
    JobLevel.NEW_GRAD: "\U0001F31F",  # star
    JobLevel.OTHER: "\U0001F4BC",  # briefcase
}

ROLE_EMOJI = {
    RoleType.SWE: "\U0001F4BB",  # laptop
    RoleType.MLE: "\U0001F916",  # robot
    RoleType.DATA: "\U0001F4CA",  # chart
    RoleType.OTHER: "\U0001F527",  # wrench
}

MAX_EMBEDS_PER_MESSAGE = 10
RATE_LIMIT_DELAY = 1.0  # seconds between batches


class DiscordNotifier(Notifier):
    """Discord webhook notifier with rate limiting and batch support."""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url
        self.client = httpx.Client(timeout=10.0)

    def notify_new_job(self, job: Job) -> bool:
        embed = self._build_embed(job, is_reopened=False)
        return self._send_with_retry({"embeds": [embed]})

    def notify_reopened_job(self, job: Job) -> bool:
        embed = self._build_embed(job, is_reopened=True)
        return self._send_with_retry({"embeds": [embed]})

    def notify_jobs(self, new_jobs: list[Job], reopened_jobs: list[Job]) -> int:
        """Send notifications in batches to avoid rate limiting."""
        all_embeds = []

        for job in new_jobs:
            all_embeds.append(self._build_embed(job, is_reopened=False))
        for job in reopened_jobs:
            all_embeds.append(self._build_embed(job, is_reopened=True))

        if not all_embeds:
            return 0

        sent_count = 0
        for i in range(0, len(all_embeds), MAX_EMBEDS_PER_MESSAGE):
            batch = all_embeds[i : i + MAX_EMBEDS_PER_MESSAGE]
            if self._send_with_retry({"embeds": batch}):
                sent_count += len(batch)

            if i + MAX_EMBEDS_PER_MESSAGE < len(all_embeds):
                time.sleep(RATE_LIMIT_DELAY)

        return sent_count

    def _build_embed(self, job: Job, is_reopened: bool) -> dict:
        level_emoji = LEVEL_EMOJI.get(job.level, "")
        role_emoji = ROLE_EMOJI.get(job.role_type, "")
        status_label = "\U0001F7E0 REOPENED" if is_reopened else "\U0001F7E2 NEW"
        color = 0xFFA500 if is_reopened else 0x00FF00

        tags = []
        if job.level != JobLevel.OTHER:
            tags.append(job.level.value.replace("_", " ").title())
        if job.role_type != RoleType.OTHER:
            tags.append(job.role_type.value.upper())

        description = f"{level_emoji} {role_emoji} **{job.title}**"
        if job.location:
            description += f"\n\U0001F4CD {job.location}"
        if tags:
            description += f"\n\U0001F3F7\uFE0F {' | '.join(tags)}"

        return {
            "title": f"{status_label} | {job.company}",
            "description": description,
            "url": job.url,
            "color": color,
        }

    def _send_with_retry(self, payload: dict, max_retries: int = 3) -> bool:
        for attempt in range(max_retries):
            try:
                response = self.client.post(self.webhook_url, json=payload)

                if response.status_code in (200, 204):
                    return True

                if response.status_code == 429:
                    retry_after = float(response.headers.get("Retry-After", 5))
                    logger.warning(f"Rate limited, waiting {retry_after}s...")
                    time.sleep(retry_after)
                    continue

                logger.error(f"Discord error: {response.status_code}")
                return False

            except httpx.RequestError as e:
                logger.error(f"Request failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(1)
                    continue
                return False

        return False

    def close(self) -> None:
        self.client.close()
