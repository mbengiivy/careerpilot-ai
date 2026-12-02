import hashlib
import re
from pathlib import Path

from docx import Document


BASE_CV = Path("/app/documents/base_cv/Ivy_Mbengi_CV.docx")
OUTPUT_DIR = Path("/app/documents/generated")


def replace_paragraph(paragraph, new_text):
    """Replace paragraph text while preserving its existing style."""
    if paragraph.runs:
        paragraph.runs[0].text = new_text

        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(new_text)


def generate_tailored_cv(candidate, job, resume_details=None, application_id: int = 0) -> dict:
    if not BASE_CV.is_file():
        raise FileNotFoundError("Base CV was not found.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    company_slug = re.sub(
        r"[^a-z0-9]+", "_", job.company.lower()
    ).strip("_")

    role_slug = re.sub(
        r"[^a-z0-9]+", "_", job.title.lower()
    ).strip("_")

    filename = (
        f"application_{application_id}_"
        f"{company_slug}_{role_slug}_cv.docx"
    )

    output_path = OUTPUT_DIR / filename

    # Always start from the original CV.
    document = Document(str(BASE_CV))

    # Tailored headline.
    replace_paragraph(
        document.paragraphs[1],
        "DevOps & Cloud Engineer | AWS, Kubernetes, "
        "GitLab CI/CD & Networking",
    )

    # Tailored professional summary.
    summary = (
        "Cloud and infrastructure engineer with hands-on experience "
        "supporting AWS environments, enterprise networks and Linux "
        "systems. Skilled in troubleshooting, Kubernetes, Docker and "
        "Ansible, with basic hands-on experience creating GitLab CI/CD "
        "pipelines. Holds five industry certifications across AWS "
        "architecture, cloud operations, AI and Kubernetes. Built a "
        "practical SRE observability lab using Prometheus, Grafana, "
        "Loki and Tempo, with experience in monitoring, alerting "
        "and failure testing."
    )

    replace_paragraph(document.paragraphs[4], summary)

    # Update the DevOps skills without duplicating the existing entry.
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if "DevOps & Automation" in cell.text:
                    if len(cell.paragraphs) >= 2:
                        replace_paragraph(
                            cell.paragraphs[1],
                            "Ansible, Git workflows, GitLab CI/CD "
                            "(basic pipeline creation), "
                            "Kubernetes, Docker, Bash",
                        )

    # Locate the project and education sections.
    education = next(
        (
            paragraph
            for paragraph in document.paragraphs
            if paragraph.text.strip() == "EDUCATION"
        ),
        None,
    )

    aria_heading = next(
        (
            paragraph
            for paragraph in document.paragraphs
            if "Project ARIA" in paragraph.text
        ),
        None,
    )

    aria_body = next(
        (
            paragraph
            for paragraph in document.paragraphs
            if "Built a serverless backend" in paragraph.text
        ),
        None,
    )

    if education is None or aria_heading is None or aria_body is None:
        raise ValueError(
            "Could not locate project and education sections."
        )

    # Add the SRE project before Education.
    heading = education.insert_paragraph_before(
        "Full Observability and SRE Lab – Kubernetes Monitoring"
    )
    heading.style = aria_heading.style

    project_points = [
        (
            "Built a Kubernetes-based microservices environment "
            "and implemented monitoring with Prometheus and Grafana."
        ),
        (
            "Configured log collection and distributed tracing "
            "using Loki and Tempo, with Alertmanager for alerting."
        ),
        (
            "Practised SLO monitoring, burn-rate alerting and "
            "failure/latency experiments using Chaos Mesh."
        ),
    ]

    for point in project_points:
        paragraph = education.insert_paragraph_before(point)
        paragraph.style = aria_body.style

    # Save the tailored CV.
    document.save(str(output_path))

    # Reopen and validate the generated document.
    check = Document(str(output_path))

    extracted_text = "\n".join(
        paragraph.text for paragraph in check.paragraphs
    )

    extracted_tables = "\n".join(
        cell.text
        for table in check.tables
        for row in table.rows
        for cell in row.cells
    )

    all_text = extracted_text + "\n" + extracted_tables

    required_content = [
        "PROFESSIONAL SUMMARY",
        "PROFESSIONAL EXPERIENCE",
        "SELECTED PROJECTS",
        "Full Observability and SRE Lab",
        "EDUCATION",
        "GitLab CI/CD",
        "Prometheus",
        "Grafana",
        "Loki",
        "Tempo",
        "Chaos Mesh",
    ]

    missing = [
        item for item in required_content
        if item.lower() not in all_text.lower()
    ]

    if missing:
        output_path.unlink(missing_ok=True)
        raise ValueError(
            f"Generated CV is missing required content: {missing}"
        )

    content = output_path.read_bytes()

    return {
        "filename": filename,
        "file_path": str(output_path),
        "content_sha256": hashlib.sha256(content).hexdigest(),
        "file_size_bytes": len(content),
        "validation_report": {
            "docx_readable": True,
            "required_sections_present": True,
            "missing_sections": [],
            "source_cv_preserved": True,
            "tailoring_method": "deterministic",
        },
    }
