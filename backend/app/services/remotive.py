from datetime import datetime, timezone
from html.parser import HTMLParser

import httpx


API_URL = "https://remotive.com/api/remote-jobs"


class HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def get_text(self):
        return " ".join(self.parts).strip()


def clean_html(value):
    if not value:
        return ""

    parser = HTMLTextExtractor()
    parser.feed(value)
    return parser.get_text()


def parse_date(value):
    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed

    except ValueError:
        return None


def is_relevant_job(job):
    """
    Keep remote jobs relevant to Cloud, DevOps,
    SRE and Infrastructure career paths.
    """

    title = (job.get("title") or "").lower()
    description = clean_html(
        job.get("description") or ""
    ).lower()

    category = (job.get("category") or "").lower()

    combined = f"{title} {description} {category}"

    role_keywords = [
        "cloud engineer",
        "devops",
        "site reliability",
        "sre",
        "infrastructure engineer",
        "platform engineer",
        "cloud operations",
        "systems engineer",
        "network engineer",
        "cloud architect",
        "platform operations",
    ]

    technical_keywords = [
        "aws",
        "azure",
        "gcp",
        "kubernetes",
        "docker",
        "terraform",
        "linux",
        "ansible",
        "jenkins",
        "prometheus",
        "grafana",
        "cloudformation",
        "ci/cd",
    ]

    title_match = any(
        keyword in title for keyword in role_keywords
    )

    technical_matches = sum(
        1 for keyword in technical_keywords
        if keyword in combined
    )

    return title_match or technical_matches >= 2


def fetch_jobs(limit=300):
    response = httpx.get(
        API_URL,
        params={"limit": limit},
        timeout=30,
        headers={
            "User-Agent": "CareerPilotAI/0.1"
        },
    )

    response.raise_for_status()

    data = response.json()

    return data.get("jobs", [])


def normalize_job(job):
    description = clean_html(
        job.get("description") or ""
    )

    salary = job.get("salary")

    if salary:
        description += f"\nSalary information: {salary}"

    return {
        "source": "remotive",
        "external_id": str(job["id"]),
        "title": job.get("title") or "Untitled",
        "company": job.get("company_name") or "Unknown",
        "location": (
            job.get("candidate_required_location")
            or "Remote"
        ),
        "workplace_type": "Remote",
        "employment_type": (
            job.get("job_type") or ""
        ).replace("_", " ").title() or None,
        "description": description,
        "application_url": job.get("url") or "",
        "posted_at": parse_date(
            job.get("publication_date")
        ),
        "raw_data": job,
    }
