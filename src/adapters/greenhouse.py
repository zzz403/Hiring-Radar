from src.adapters.base import ATSAdapter, RawJob


class GreenhouseAdapter(ATSAdapter):
    """Adapter for Greenhouse ATS.

    Greenhouse provides a public JSON API that doesn't require authentication.
    API: https://boards-api.greenhouse.io/v1/boards/{company}/jobs
    """

    ats_type = "greenhouse"
    BASE_URL = "https://boards-api.greenhouse.io/v1/boards"

    def fetch_jobs(self, company_slug: str) -> list[RawJob]:
        url = f"{self.BASE_URL}/{company_slug}/jobs"
        data = self.http.get_json(url)

        jobs = []
        for job_data in data.get("jobs", []):
            job = self._parse_job(job_data, company_slug)
            if job:
                jobs.append(job)

        return jobs

    def _parse_job(self, data: dict, company_slug: str) -> RawJob | None:
        job_id = data.get("id")
        if not job_id:
            return None

        location = self._extract_location(data)
        url = data.get("absolute_url") or f"https://boards.greenhouse.io/{company_slug}/jobs/{job_id}"

        return RawJob(
            external_id=str(job_id),
            title=data.get("title", "Unknown Title"),
            location=location,
            url=url,
            raw_data=data,
        )

    def _extract_location(self, data: dict) -> str | None:
        location = data.get("location", {})
        if isinstance(location, dict):
            return location.get("name")
        return location if isinstance(location, str) else None
