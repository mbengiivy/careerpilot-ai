
from datetime import datetime, timezone
from html.parser import HTMLParser
import re

import httpx

API_URL = "https://api.lever.co/v0/postings"


class HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("p", "div", "br", "li", "h1", "h2", "h3"):
            self.parts.append(" ")

    def handle_data(self, data):
        self.parts.append(data)

    def get_text(self):
        return " ".join(" ".join(self.parts).split())


def clean_html(value):
    if not value:
        return ""

    parser = HTMLTextExtractor()
    parser.feed(value)
    return parser.get_text()


def validate_site(site):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", site):
        raise ValueError("Invalid Lever site identifier.")


def fetch_jobs(site, limit=500):
    validate_site(site)

    jobs = []
    page_size = 100

    with httpx.Client(timeout=30) as client:
        for skip in range(0, limit, page_size):
            response = client.get(
                f"{API_URL}/{site}",
                params={
                    "mode": "json",
                    "skip": skip,
                    "limit": min(page_size, limit - skip),
                },
                headers={"User-Agent": "CareerPilotAI/0.1"},
            )

            response.raise_for_status()
            page = response.json()

            if not isinstance(page, list):
                raise ValueError("Unexpected response from Lever API.")

            jobs.extend(page)

            if len(page) < min(page_size, limit - skip):
                break

    return jobs


def is_relevant_job(job):
    title = (job.get("text") or "").lower()
    description = (
        job.get("descriptionPlain")
        or clean_html(job.get("description") or "")
    ).lower()

    combined = f"{title} {description}"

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

    title_match = any(keyword in title for keyword in role_keywords)

    technical_matches = sum(
        1 for keyword in technical_keywords
        if keyword in combined
    )

    return title_match or technical_matches >= 2


def normalize_job(job, site, company_name):
    categories = job.get("categories") or {}
    salary = job.get("salaryRange") or {}

    workplace = (job.get("workplaceType") or "").lower()

    workplace_map = {
        "remote": "Remote",
        "hybrid": "Hybrid",
        "on-site": "On-site",
        "unspecified": None,
    }

    description = (
        job.get("descriptionPlain")
        or clean_html(job.get("description") or "")
    )

    salary_description = job.get("salaryDescriptionPlain")

    if salary_description:
        description += f"\nSalary information: {salary_description}"

    return {
        "source": "lever",
        "external_id": f"{site}:{job['id']}",
        "title": job.get("text") or "Untitled",
        "company": company_name,
        "location": (
            categories.get("location")
            or ", ".join(categories.get("allLocations") or [])
            or "Not specified"
        ),
        "workplace_type": workplace_map.get(workplace),
        "employment_type": categories.get("commitment"),
        "description": description,
        "application_url": (
            job.get("applyUrl")
            or job.get("hostedUrl")
            or ""
        ),
        "salary_min": salary.get("min"),
        "salary_max": salary.get("max"),
        "salary_currency": salary.get("currency"),
        "posted_at": None,
        "raw_data": job,
    }
