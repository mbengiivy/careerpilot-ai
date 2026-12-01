from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.candidate import CandidateProfile
from app.models.job import Job
from app.models.job_match import JobMatch

from app.services.firecrawl import search_web, extract_job_details
from app.services.job_ingestion import ingest_job
from app.services.matching import calculate_match


SEARCHES = [
    {
        "name": "Kenya opportunities",
        "query": (
            "Cloud Engineer DevOps Engineer SRE Infrastructure "
            "jobs Nairobi Kenya"
        ),
        "kenya_only": True,
    },
    {
        "name": "Global remote opportunities",
        "query": (
            "remote worldwide remote Africa EMEA "
            "Cloud Engineer DevOps SRE Infrastructure jobs"
        ),
        "kenya_only": False,
    },
]

MAX_PAGES_PER_RUN = 3

ROLE_KEYWORDS = (
    "cloud",
    "devops",
    "site reliability",
    "sre",
    "infrastructure",
    "platform engineer",
    "systems engineer",
)


def is_relevant_result(result: dict) -> bool:
    text = " ".join([
        result.get("title") or "",
        result.get("description") or "",
        result.get("url") or "",
    ]).lower()

    return any(keyword in text for keyword in ROLE_KEYWORDS)


def save_match(db: Session, candidate, job):
    existing = db.scalar(
        select(JobMatch).where(
            JobMatch.candidate_id == candidate.id,
            JobMatch.job_id == job.id,
        )
    )

    match_data = calculate_match(candidate, job)

    if existing:
        for key, value in match_data.items():
            setattr(existing, key, value)
        match = existing
    else:
        match = JobMatch(
            candidate_id=candidate.id,
            job_id=job.id,
            **match_data,
        )
        db.add(match)

    db.commit()
    db.refresh(match)

    return match


def run_discovery(db: Session, candidate_id: int):
    candidate = db.get(CandidateProfile, candidate_id)

    if candidate is None:
        raise ValueError("Candidate profile not found.")

    report = {
        "candidate_id": candidate_id,
        "searches": [],
        "search_results_found": 0,
        "relevant_results_found": 0,
        "unique_pages_selected": 0,
        "pages_extracted": 0,
        "saved_discovered": 0,
        "saved_needs_review": 0,
        "duplicates_skipped": 0,
        "excluded": 0,
        "matches_created_or_updated": 0,
        "errors": [],
        "jobs": [],
    }

    selected_pages = []
    seen_urls = set()

    # Stage 1: Search for opportunities.
    for search in SEARCHES:
        try:
            search_result = search_web(
                query=search["query"],
                limit=5,
                kenya_only=search["kenya_only"],
            )

            results = search_result.get("results", [])

            report["searches"].append({
                "name": search["name"],
                "query": search["query"],
                "results_found": len(results),
                "credits_used": search_result.get("credits_used"),
            })

            report["search_results_found"] += len(results)

            for result in results:
                if not is_relevant_result(result):
                    continue

                report["relevant_results_found"] += 1

                url = result.get("url")
                if not url or url in seen_urls:
                    continue

                seen_urls.add(url)

                selected_pages.append({
                    "url": url,
                    "title": result.get("title"),
                })

        except Exception as error:
            report["errors"].append({
                "stage": "search",
                "search": search["name"],
                "message": str(error)[:300],
            })

    # Stage 2: Process a limited number of unique pages.
    pages_to_process = selected_pages[:MAX_PAGES_PER_RUN]

    report["unique_pages_selected"] = len(selected_pages)
    report["pages_selected_for_extraction"] = len(pages_to_process)

    for page in pages_to_process:
        url = page["url"]

        try:
            extraction = extract_job_details(url)
            job_data = extraction.get("job")

            if not isinstance(job_data, dict):
                raise ValueError("No structured job data was returned.")

            report["pages_extracted"] += 1

            ingestion = ingest_job(
                db=db,
                source_url=url,
                job_data=job_data,
            )

            result_type = ingestion.get("result")

            item = {
                "search_title": page.get("title"),
                "source_url": url,
                "result": result_type,
                "job_id": ingestion.get("job_id"),
            }

            if result_type == "saved":
                if ingestion.get("status") == "discovered":
                    report["saved_discovered"] += 1

                    job = db.get(Job, ingestion["job_id"])

                    if job:
                        match = save_match(db, candidate, job)
                        item["match_score"] = match.score
                        report["matches_created_or_updated"] += 1

                elif ingestion.get("status") == "needs_review":
                    report["saved_needs_review"] += 1

            elif result_type == "duplicate":
                report["duplicates_skipped"] += 1

                existing_job = db.get(Job, ingestion.get("job_id"))

                if existing_job and existing_job.status == "discovered":
                    match = save_match(db, candidate, existing_job)
                    item["match_score"] = match.score
                    report["matches_created_or_updated"] += 1

            elif result_type == "excluded":
                report["excluded"] += 1

            elif result_type == "needs_review":
                if ingestion.get("saved"):
                    report["saved_needs_review"] += 1
                else:
                    item["reason"] = ingestion.get("reason")

            report["jobs"].append(item)

        except Exception as error:
            db.rollback()

            report["errors"].append({
                "stage": "extraction_or_ingestion",
                "url": url,
                "message": str(error)[:300],
            })

    return report
