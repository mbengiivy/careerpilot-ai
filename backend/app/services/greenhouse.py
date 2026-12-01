from datetime import datetime, timezone
from html.parser import HTMLParser
import re

import httpx

BASE_URL = "https://boards-api.greenhouse.io/v1/boards"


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


def parse_date(value):
    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed
    except ValueError:
        return None


def validate_board_token(board_token):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", board_token):
        raise ValueError("Invalid Greenhouse board token.")


def fetch_board(board_token):
    validate_board_token(board_token)

    response = httpx.get(
        f"{BASE_URL}/{board_token}",
        timeout=30,
        headers={"User-Agent": "CareerPilotAI/0.1"},
    )

    response.raise_for_status()
    return response.json()


def fetch_jobs(board_token):
    validate_board_token(board_token)

    response = httpx.get(
        f"{BASE_URL}/{board_token}/jobs",
        params={"content": "true"},
        timeout=30,
        headers={"User-Agent": "CareerPilotAI/0.1"},
    )

    response.raise_for_status()
    return response.json().get("jobs", [])


def is_relevant_job(job):
    title = (job.get("title") or "").lower()
    description = clean_html(job.get("content") or "").lower()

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


def normalize_job(job, board_token, company_name):
    location_data = job.get("location") or {}
    location = location_data.get("name") or "Not specified"

    location_lower = location.lower()

    if "remote" in location_lower:
        workplace_type = "Remote"
    elif "hybrid" in location_lower:
        workplace_type = "Hybrid"
    elif "on-site" in location_lower or "onsite" in location_lower:
        workplace_type = "On-site"
    else:
        workplace_type = None

    return {
        "source": "greenhouse",
        "external_id": f"{board_token}:{job['id']}",
        "title": job.get("title") or "Untitled",
        "company": company_name,
        "location": location,
        "workplace_type": workplace_type,
        "employment_type": None,
        "description": clean_html(job.get("content") or ""),
        "application_url": job.get("absolute_url") or "",
        "posted_at": None,
        "raw_data": job,
    }
