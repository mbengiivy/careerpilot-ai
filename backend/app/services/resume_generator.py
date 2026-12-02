import hashlib
import json
import re
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt
from openai import OpenAI

from app.config import settings


OUTPUT_DIR = Path("/app/documents/generated")


def _value(item, keys, default=""):
    if not isinstance(item, dict):
        return str(item) if item else default
    for key in keys:
        value = item.get(key)
        if value:
            return value
    return default


def _as_text(value):
    if isinstance(value, list):
        return "; ".join(str(part) for part in value if part)
    if isinstance(value, dict):
        return "; ".join(
            f"{key}: {part}" for key, part in value.items() if part
        )
    return str(value) if value else ""


def _clean_filename(value):
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def _rank_profile_for_job(candidate, job, resume_details):
    """Use AI only to rank verified profile entries; it cannot invent CV facts."""
    if not settings.OPENAI_API_KEY:
        raise RuntimeError(
            "Job-tailored CV generation needs OPENAI_API_KEY. "
            "Add your OpenAI API key to the local .env file, then restart the API."
        )

    experience = resume_details.experience or []
    projects = resume_details.projects or []
    skills = candidate.skills or []
    certifications = candidate.certifications or []

    evidence = {
        "experience": experience,
        "projects": projects,
        "skills": skills,
        "certifications": certifications,
        "education": resume_details.education or [],
        "candidate_headline": candidate.headline or "",
        "candidate_summary": candidate.summary or "",
    }

    prompt = f"""
You are ranking a candidate's verified CV content for one specific vacancy.

JOB
Title: {job.title}
Company: {job.company}
Description:
{(job.description or "")[:14000]}

VERIFIED CANDIDATE PROFILE (JSON)
{json.dumps(evidence, ensure_ascii=False, default=str)}

Return one JSON object with exactly these keys:
- experience_order: array of integer indices into experience
- project_order: array of integer indices into projects
- skills_order: array of exact skill strings copied from skills
- certifications_order: array of exact certification strings copied from certifications

Rank the most relevant entries first. Include every supplied index/string exactly once.
Do not create, rewrite, infer, rename, or add any experience, project, skill, certification,
qualification, metric, employer, date, or achievement. Do not output prose.
If the job description is vague, preserve the source order.
"""

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a conservative CV relevance-ranking engine. "
                    "Return valid JSON only and never invent candidate facts."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )

    raw = response.choices[0].message.content
    if not raw:
        raise ValueError("The CV tailoring service returned an empty response.")

    ranking = json.loads(raw)

    def valid_order(key, size):
        values = ranking.get(key)
        if not isinstance(values, list):
            raise ValueError(f"Invalid CV tailoring response: {key} is not a list.")
        if any(type(value) is not int or value < 0 or value >= size for value in values):
            raise ValueError(f"Invalid CV tailoring response: {key} contains invalid indices.")
        if len(values) != len(set(values)) or set(values) != set(range(size)):
            raise ValueError(f"Invalid CV tailoring response: {key} must include each source entry once.")
        return values

    experience_order = valid_order("experience_order", len(experience))
    project_order = valid_order("project_order", len(projects))

    skills_order = ranking.get("skills_order")
    certifications_order = ranking.get("certifications_order")
    if (
        not isinstance(skills_order, list)
        or len(skills_order) != len(skills)
        or set(skills_order) != set(skills)
        or not isinstance(certifications_order, list)
        or len(certifications_order) != len(certifications)
        or set(certifications_order) != set(certifications)
    ):
        raise ValueError("Invalid CV tailoring response: skills or certifications were changed.")

    return {
        "experience": [experience[index] for index in experience_order],
        "projects": [projects[index] for index in project_order],
        "skills": skills_order,
        "certifications": certifications_order,
    }


def _add_bullets(document, value):
    if isinstance(value, list):
        for item in value:
            if item:
                document.add_paragraph(str(item), style="List Bullet")
    elif value:
        document.add_paragraph(str(value), style="List Bullet")


def generate_tailored_cv(candidate, job, resume_details, application_id: int) -> dict:
    if not candidate.full_name:
        raise ValueError("Candidate name is missing.")
    if not job.title or not job.company:
        raise ValueError("Job title or company is missing.")

    ranked = _rank_profile_for_job(candidate, job, resume_details)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    filename = (
        f"application_{application_id}_{_clean_filename(job.company)}_"
        f"{_clean_filename(job.title)}_tailored_cv.docx"
    )
    output_path = OUTPUT_DIR / filename

    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)

    normal = document.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(9.5)

    document.add_heading(candidate.full_name, level=0)
    if candidate.location:
        document.add_paragraph(candidate.location)

    # Keep the candidate's own headline and summary verbatim; only the role
    # context is added as a target label.
    document.add_heading(f"Target role: {job.title}", level=2)
    if candidate.headline:
        document.add_paragraph(candidate.headline)
    if candidate.summary:
        document.add_heading("Professional summary", level=1)
        document.add_paragraph(candidate.summary)

    document.add_heading("Core skills", level=1)
    if ranked["skills"]:
        document.add_paragraph(" • ".join(ranked["skills"]))

    document.add_heading("Professional experience", level=1)
    for item in ranked["experience"]:
        role = _value(item, ["role", "title", "position", "job_title"])
        employer = _value(item, ["company", "employer", "organization", "name"])
        dates = _value(item, ["dates", "date_range", "period", "duration"])
        heading = " | ".join(part for part in [role, employer] if part)
        if dates:
            heading = f"{heading} ({dates})" if heading else str(dates)
        if heading:
            document.add_heading(heading, level=2)
        details = _value(
            item,
            ["achievements", "responsibilities", "description", "summary", "highlights", "details"],
        )
        _add_bullets(document, details)
        location = _value(item, ["location"])
        if location:
            document.add_paragraph(location)

    document.add_heading("Selected projects", level=1)
    for item in ranked["projects"]:
        name = _value(item, ["name", "title", "project"], "Project")
        document.add_heading(str(name), level=2)
        details = _value(item, ["description", "summary", "details", "highlights", "achievements"])
        _add_bullets(document, details)
        technologies = _value(item, ["technologies", "tools", "stack"])
        if technologies:
            document.add_paragraph(f"Technologies: {_as_text(technologies)}")

    if resume_details.education:
        document.add_heading("Education", level=1)
        for item in resume_details.education:
            qualification = _value(item, ["qualification", "degree", "course", "title"])
            institution = _value(item, ["institution", "school", "university", "college"])
            dates = _value(item, ["dates", "date_range", "year", "period"])
            line = " | ".join(str(part) for part in [qualification, institution, dates] if part)
            if line:
                document.add_paragraph(line)

    if ranked["certifications"]:
        document.add_heading("Certifications", level=1)
        _add_bullets(document, ranked["certifications"])

    if resume_details.professional_links:
        document.add_heading("Professional links", level=1)
        for label, url in resume_details.professional_links.items():
            if url:
                document.add_paragraph(f"{label}: {url}")

    document.save(str(output_path))
    check = Document(str(output_path))
    extracted = "\n".join(p.text for p in check.paragraphs)
    required = [
        candidate.full_name,
        job.title,
        "Professional experience",
        "Selected projects",
    ]
    missing = [item for item in required if item.lower() not in extracted.lower()]
    if missing:
        output_path.unlink(missing_ok=True)
        raise ValueError(f"Generated CV is missing required content: {missing}")

    content = output_path.read_bytes()
    return {
        "filename": filename,
        "file_path": str(output_path),
        "content_sha256": hashlib.sha256(content).hexdigest(),
        "file_size_bytes": len(content),
        "validation_report": {
            "docx_readable": True,
            "required_sections_present": True,
            "source_facts_preserved": True,
            "job_relevance_selection": True,
            "missing_sections": [],
            "generation_method": "openai_relevance_ranking_with_verified_source_content",
            "model": settings.OPENAI_MODEL,
        },
    }
