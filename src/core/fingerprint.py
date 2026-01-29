import hashlib


def generate_fingerprint(company: str, title: str, location: str | None = None) -> str:
    """Generate a stable fingerprint for a job posting.

    Used when ATS doesn't provide a stable external ID.
    """
    parts = [
        company.lower().strip(),
        title.lower().strip(),
        (location or "").lower().strip(),
    ]
    content = "|".join(parts)
    return hashlib.sha256(content.encode()).hexdigest()[:32]
