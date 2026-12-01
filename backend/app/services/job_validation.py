
from datetime import date
from urllib.parse import urlsplit


def is_valid_public_url(value):
    if not isinstance(value, str):
        return False

    try:
        parsed = urlsplit(value.strip())
        return (
            parsed.scheme in ("http", "https")
            and bool(parsed.hostname)
            and not parsed.username
            and not parsed.password
        )
    except ValueError:
        return False


def validate_extracted_job(source_url: str, job: dict):
    reasons = []
    review_reasons = []

    if not is_valid_public_url(source_url):
        return {
            "decision": "excluded",
            "reasons": ["The original job-page URL is invalid."],
        }

    if not isinstance(job, dict):
        return {
            "decision": "needs_review",
            "reasons": ["Extracted job information is missing or invalid."],
        }

    # Check essential job information.
    for field in ("job_title", "company", "location"):
        if not job.get(field) or not str(job[field]).strip():
            review_reasons.append(f"Missing {field.replace('_', ' ')}.")

    # Check whether the application link is usable.
    application_url = job.get("application_url")

    if not is_valid_public_url(application_url):
        review_reasons.append(
            "A valid application URL could not be confirmed."
        )

    # Check applicant eligibility.
    kenya_status = job.get("kenya_applicants_accepted", "unclear")

    if kenya_status == "no":
        reasons.append("The vacancy explicitly excludes Kenyan applicants.")
    elif kenya_status != "yes":
        review_reasons.append(
            "The vacancy does not clearly confirm Kenyan applicant eligibility."
        )

    # Check vacancy status.
    vacancy_status = job.get("vacancy_status", "unknown")

    if vacancy_status == "closed":
        reasons.append("The vacancy is marked as closed.")
    elif vacancy_status != "open":
        review_reasons.append(
            "The vacancy's current status is not confirmed."
        )

    # Check an explicitly provided deadline.
    deadline = job.get("application_deadline")

    if deadline:
        try:
            deadline_date = date.fromisoformat(str(deadline)[:10])

            if deadline_date < date.today():
                reasons.append("The application deadline has passed.")

        except ValueError:
            review_reasons.append(
                "The application deadline could not be interpreted."
            )

    # International on-site roles may require relocation.
    workplace_type = job.get("workplace_type", "unknown")
    location = str(job.get("location") or "").lower()

    if (
        workplace_type == "onsite"
        and kenya_status == "yes"
        and "kenya" not in location
        and "nairobi" not in location
    ):
        review_reasons.append(
            "International on-site role: relocation requirements need review."
        )

    if reasons:
        decision = "excluded"
        final_reasons = reasons + review_reasons

    elif review_reasons:
        decision = "needs_review"
        final_reasons = review_reasons

    else:
        decision = "eligible"
        final_reasons = [
            "Required job details are present.",
            "Kenyan applicant eligibility is explicitly confirmed.",
            "The vacancy is marked as open.",
            "The application URL is valid.",
        ]

    return {
        "decision": decision,
        "reasons": final_reasons,
        "source_url": source_url,
        "application_url": application_url,
    }
