import hashlib
import re
from datetime import date
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt


OUTPUT_DIR = Path("/app/documents/generated")


def clean_filename(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def get_value(data, keys, default=""):
    """Get the first available value from a dictionary."""
    if not isinstance(data, dict):
        return default

    for key in keys:
        value = data.get(key)
        if value:
            return value

    return default


def format_details(value):
    """Convert stored experience or project details into readable text."""
    if isinstance(value, list):
        return "; ".join(str(item) for item in value if item)

    if isinstance(value, dict):
        return "; ".join(
            f"{key}: {item}"
            for key, item in value.items()
            if item
        )

    return str(value) if value else ""


def generate_cover_letter(
    candidate,
    job,
    resume_details,
    application_id: int,
) -> dict:

    if not candidate.full_name:
        raise ValueError("Candidate name is missing.")

    if not job.title or not job.company:
        raise ValueError("Job title or company is missing.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    company_slug = clean_filename(job.company)
    role_slug = clean_filename(job.title)

    filename = (
        f"application_{application_id}_"
        f"{company_slug}_{role_slug}_cover_letter.docx"
    )

    output_path = OUTPUT_DIR / filename

    document = Document()

    # Page layout.
    section = document.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)

    # Default font.
    styles = document.styles
    styles["Normal"].font.name = "Arial"
    styles["Normal"].font.size = Pt(10.5)

    # Candidate heading.
    heading = document.add_heading(candidate.full_name, level=0)
    heading.paragraph_format.space_after = Pt(4)

    if candidate.location:
        document.add_paragraph(candidate.location)

    document.add_paragraph(date.today().strftime("%d %B %Y"))

    document.add_paragraph("Dear Hiring Team,")

    # Opening paragraph.
    document.add_paragraph(
        f"I am writing to express my interest in the "
        f"{job.title} position at {job.company}. "
        f"I am interested in contributing my technical experience "
        f"and practical approach to solving infrastructure and "
        f"technology challenges."
    )

    # Candidate background.
    if candidate.summary:
        document.add_paragraph(candidate.summary)

    # Relevant professional experience.
    experience = resume_details.experience or []

    if experience:
        document.add_paragraph(
            "My professional experience has provided opportunities "
            "to develop and apply practical technical skills:"
        )

        for item in experience[:3]:
            if not isinstance(item, dict):
                continue

            organization = get_value(
                item,
                ["company", "employer", "organization", "name"],
            )

            role = get_value(
                item,
                ["role", "title", "position", "job_title"],
            )

            achievements = get_value(
                item,
                [
                    "achievements",
                    "responsibilities",
                    "description",
                    "summary",
                    "highlights",
                ],
            )

            if organization or role:
                paragraph = document.add_paragraph()
                paragraph.add_run(
                    " | ".join(
                        value for value in [role, organization] if value
                    )
                ).bold = True

            details = format_details(achievements)

            if details:
                document.add_paragraph(details)

    # Relevant projects.
    projects = resume_details.projects or []

    if projects:
        document.add_paragraph(
            "I have also strengthened my practical capabilities "
            "through independent and collaborative projects:"
        )

        for project in projects[:2]:
            if not isinstance(project, dict):
                continue

            name = get_value(
                project,
                ["name", "title", "project"],
                "Project",
            )

            description = get_value(
                project,
                ["description", "summary", "details", "highlights"],
            )

            paragraph = document.add_paragraph()
            paragraph.add_run(name).bold = True

            details = format_details(description)

            if details:
                document.add_paragraph(details)

    # Skills that are relevant to the vacancy.
    skills = candidate.skills or []
    job_description = (job.description or "").lower()

    matched_skills = [
        str(skill)
        for skill in skills
        if isinstance(skill, str)
        and len(skill.strip()) > 1
        and skill.lower() in job_description
    ]

    if matched_skills:
        document.add_paragraph(
            "My relevant technical skills include "
            + ", ".join(matched_skills[:8])
            + "."
        )

    # Closing.
    document.add_paragraph(
        "I would welcome the opportunity to discuss how my "
        "experience, technical foundation and willingness to "
        "continue learning could contribute to your team. "
        "Thank you for considering my application."
    )

    document.add_paragraph(
        "Yours sincerely,"
    )

    document.add_paragraph(candidate.full_name)

    # Save document.
    document.save(str(output_path))

    # Reopen and validate.
    check = Document(str(output_path))

    extracted_text = "\n".join(
        paragraph.text for paragraph in check.paragraphs
    )

    required_content = [
        candidate.full_name,
        job.company,
        job.title,
        "Dear Hiring Team",
        "Yours sincerely",
    ]

    missing = [
        item
        for item in required_content
        if item.lower() not in extracted_text.lower()
    ]

    if missing:
        output_path.unlink(missing_ok=True)
        raise ValueError(
            f"Cover letter validation failed: {missing}"
        )

    content = output_path.read_bytes()

    return {
        "filename": filename,
        "file_path": str(output_path),
        "content_sha256": hashlib.sha256(content).hexdigest(),
        "file_size_bytes": len(content),
        "validation_report": {
            "docx_readable": True,
            "required_content_present": True,
            "missing_content": [],
            "generation_method": "deterministic",
        },
    }
