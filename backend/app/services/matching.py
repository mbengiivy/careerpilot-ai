import html
import re


ROLE_ALIASES = {
    "cloud engineer": [
        "cloud engineer",
        "cloud infrastructure engineer",
        "cloud platform engineer",
        "cloud operations engineer",
        "cloud architect",
    ],
    "devops engineer": [
        "devops engineer",
        "devops",
        "platform engineer",
        "build and release engineer",
        "infrastructure automation engineer",
    ],
    "site reliability engineer": [
        "site reliability engineer",
        "sre",
        "reliability engineer",
    ],
    "infrastructure engineer": [
        "infrastructure engineer",
        "systems engineer",
        "cloud infrastructure engineer",
        "platform infrastructure engineer",
    ],
}


# Independent vocabulary: requirements are identified from the vacancy,
# not from the candidate's existing skills.
SKILL_CATALOG = {
    "AWS": ["aws", "amazon web services"],
    "Linux": ["linux", "linux administration"],
    "Networking": ["networking", "computer networking"],
    "Scripting": ["scripting", "shell scripting", "bash scripting"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Terraform": ["terraform"],
    "AWS ECS": ["aws ecs", "amazon elastic container service", "elastic container service"],
    "AWS RDS": ["aws rds", "amazon rds", "relational database service"],
    "AWS Lambda": ["aws lambda", "lambda"],
    "Python": ["python"],
    "TypeScript": ["typescript"],
    "React": ["react"],
    "FastAPI": ["fastapi"],
    "Flask": ["flask"],
    "Vue": ["vue", "vue.js"],
    "REST APIs": ["rest api", "rest apis", "restful api", "restful apis"],
    "GraphQL": ["graphql"],
    "Git": ["git", "git workflows", "merge requests"],
    "CI/CD": ["ci/cd", "continuous integration", "continuous delivery"],
    "LLMs": ["large language models", "llms"],
    "MCP Servers": ["mcp servers", "model context protocol"],
    "Agentic Workflows": ["agentic workflows", "agent loops", "multi-step workflows"],
    "Claude Code": ["claude code"],
    "GitLab Duo": ["gitlab duo"],
    "Ansible": ["ansible"],
    "CloudFormation": ["cloudformation", "aws cloudformation"],
    "IAM": ["iam", "identity and access management"],
    "VPC": ["vpc", "virtual private cloud"],
    "EC2": ["ec2", "elastic compute cloud"],
    "S3": ["s3", "simple storage service"],
    "API Gateway": ["api gateway"],
    "CloudWatch": ["cloudwatch"],
    "Serverless Architecture": ["serverless", "serverless architecture"],
}


# These mappings represent capabilities supported by the candidate's
# documented skills. They deliberately avoid treating related tools
# as interchangeable (for example, CloudFormation is not Terraform).
CAPABILITY_ALIASES = {
    "Linux": ["linux", "linux administration"],
    "Networking": [
        "networking", "tcp/ip", "lan/wan", "vlan",
        "ospf", "bgp", "cisco", "mikrotik", "firewalls",
    ],
    "Scripting": ["bash", "python", "scripting"],
    "AWS": [
        "aws", "ec2", "vpc", "s3", "iam", "lambda",
        "api gateway", "cloudfront", "sagemaker",
        "rekognition", "amazon lex", "amazon polly",
        "cloudformation", "cloudwatch",
    ],
    "AWS Lambda": ["lambda"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "React": ["react"],
    "Git": ["git"],
    "Ansible": ["ansible"],
    "CloudFormation": ["cloudformation"],
    "IAM": ["iam"],
    "VPC": ["vpc"],
    "EC2": ["ec2"],
    "S3": ["s3"],
    "API Gateway": ["api gateway"],
    "CloudWatch": ["cloudwatch"],
    "Serverless Architecture": ["serverless", "serverless architecture"],
}


ENTRY_LEVEL_TERMS = [
    "entry level",
    "entry-level",
    "junior",
    "graduate",
    "associate",
    "intern",
    "internship",
    "early career",
]

SENIOR_LEVEL_TERMS = [
    "senior",
    "staff",
    "principal",
    "lead",
    "director",
    "head of",
]

PREFERRED_TERMS = [
    "preferred",
    "preferably",
    "nice to have",
    "nice-to-have",
    "bonus",
    "optional",
    "desirable",
]


def normalize(value: str) -> str:
    value = html.unescape(str(value or "")).lower()
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"&nbsp;", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def contains_phrase(text: str, phrase: str) -> bool:
    normalized_text = normalize(text)
    normalized_phrase = normalize(phrase)

    if not normalized_phrase:
        return False

    pattern = r"(?<!\w)" + re.escape(normalized_phrase)
    pattern = pattern.replace(r"\ ", r"\s+") + r"(?!\w)"

    return bool(re.search(pattern, normalized_text))


def get_extracted_job_data(job):
    raw_data = job.raw_data or {}

    if not isinstance(raw_data, dict):
        return {}

    extracted = raw_data.get("extracted_job", {})

    return extracted if isinstance(extracted, dict) else {}


def get_job_text(job):
    return normalize(
        f"{job.title or ''} {job.description or ''}"
    )


def get_requirement_sentence(text, phrase):
    """
    Returns the sentence containing a skill mention.
    Used to distinguish required skills from preferred skills.
    """
    sentences = re.split(r"(?<=[.!?;])\s+", text)

    for sentence in sentences:
        if contains_phrase(sentence, phrase):
            return sentence

    return text


def extract_skill_requirements(job):
    """
    Detects skills from an independent vocabulary.

    Skills mentioned in optional/preferred contexts are separated
    from required skills so they do not reduce the candidate's score.
    """
    text = get_job_text(job)

    required = []
    preferred = []

    for skill, aliases in SKILL_CATALOG.items():
        matched_alias = next(
            (
                alias for alias in aliases
                if contains_phrase(text, alias)
            ),
            None,
        )

        if not matched_alias:
            continue

        sentence = get_requirement_sentence(text, matched_alias)

        if any(
            contains_phrase(sentence, term)
            for term in PREFERRED_TERMS
        ):
            preferred.append(skill)
        else:
            required.append(skill)

    extracted = get_extracted_job_data(job)

    # Structured extraction, when available, supplements text detection.
    for skill in extracted.get("required_skills", []) or []:
        if isinstance(skill, str):
            for known_skill in SKILL_CATALOG:
                if normalize(skill) == normalize(known_skill):
                    if known_skill not in required:
                        required.append(known_skill)

    for skill in extracted.get("preferred_skills", []) or []:
        if isinstance(skill, str):
            for known_skill in SKILL_CATALOG:
                if normalize(skill) == normalize(known_skill):
                    if known_skill not in preferred:
                        preferred.append(known_skill)

    # A skill cannot be both required and preferred.
    preferred = [
        skill for skill in preferred
        if skill not in required
    ]

    return required, preferred


def candidate_has_skill(candidate_skills, required_skill):
    """
    Checks whether the candidate's documented skills support
    a particular job requirement.
    """
    candidate_normalized = [
        normalize(skill)
        for skill in candidate_skills
        if isinstance(skill, str)
    ]

    aliases = CAPABILITY_ALIASES.get(
        required_skill,
        [required_skill],
    )

    # Direct or explicitly documented equivalent.
    for alias in aliases:
        if any(
            contains_phrase(candidate_skill, alias)
            or contains_phrase(alias, candidate_skill)
            for candidate_skill in candidate_normalized
        ):
            return True

    # Networking is supported by documented networking technologies.
    if required_skill == "Networking":
        network_skills = [
            "tcp/ip", "lan/wan", "vlan", "ospf",
            "bgp", "cisco", "mikrotik", "firewalls",
        ]
        return any(
            any(contains_phrase(skill, network_skill)
                for network_skill in network_skills)
            for skill in candidate_normalized
        )

    # Bash is sufficient evidence for basic scripting.
    if required_skill == "Scripting":
        return any(
            contains_phrase(skill, "bash")
            or contains_phrase(skill, "python")
            for skill in candidate_normalized
        )

    return False


def assess_experience(job):
    """
    Uses explicit seniority in the title or structured experience level.
    It does not classify a job as senior merely because the description
    mentions senior people or senior-level examples elsewhere.
    """
    extracted = get_extracted_job_data(job)

    title = normalize(job.title or "")
    level = normalize(extracted.get("experience_level") or "")

    if any(contains_phrase(title, term) for term in SENIOR_LEVEL_TERMS):
        return "senior_mismatch"

    if level:
        if any(contains_phrase(level, term) for term in SENIOR_LEVEL_TERMS):
            return "senior_mismatch"

        if any(contains_phrase(level, term) for term in ENTRY_LEVEL_TERMS):
            return "likely_fit"

        if any(term in level for term in ["mid level", "mid-level", "intermediate"]):
            return "review"

    if any(contains_phrase(title, term) for term in ENTRY_LEVEL_TERMS):
        return "likely_fit"

    if any(contains_phrase(title, term) for term in ["mid level", "mid-level"]):
        return "review"

    return "unknown"


def assess_eligibility(job):
    extracted = get_extracted_job_data(job)

    accepted = normalize(
        extracted.get("kenya_applicants_accepted") or ""
    )

    eligible_countries = [
        normalize(country)
        for country in extracted.get("eligible_countries", [])
        if isinstance(country, str)
    ]

    if accepted == "no":
        return "restricted"

    if accepted == "yes" or "kenya" in eligible_countries:
        return "eligible"

    location = normalize(job.location or "")
    workplace_type = normalize(job.workplace_type or "")

    if "kenya" in location:
        return "likely_eligible"

    # Remote does not automatically mean worldwide eligibility.
    if "remote" in workplace_type or "remote" in location:
        return "review"

    if not location:
        return "review"

    return "location_mismatch"


def assess_role_alignment(candidate, job):
    job_title = normalize(job.title or "")
    target_roles = candidate.target_roles or []

    best_score = 0
    matched_roles = []

    for role in target_roles:
        normalized_role = normalize(role)

        aliases = ROLE_ALIASES.get(
            normalized_role,
            [normalized_role],
        )

        if any(
            contains_phrase(job_title, alias)
            for alias in aliases
        ):
            matched_roles.append(role)
            best_score = max(best_score, 100)

    # A platform engineering title is related to DevOps,
    # but it is not necessarily an exact DevOps job title.
    if not matched_roles:
        for role in target_roles:
            normalized_role = normalize(role)

            if normalized_role == "devops engineer":
                if contains_phrase(job_title, "platform engineer"):
                    matched_roles.append(role)
                    best_score = max(best_score, 75)

    return best_score, matched_roles


def assess_location_score(job, eligibility):
    if eligibility in ["restricted", "location_mismatch"]:
        return 0

    if eligibility in ["eligible", "likely_eligible"]:
        return 100

    location = normalize(job.location or "")
    workplace_type = normalize(job.workplace_type or "")

    if "remote" in location or "remote" in workplace_type:
        # Remote opportunity, but international eligibility is unconfirmed.
        return 60

    if "kenya" in location:
        return 100

    return 50


def calculate_match(candidate, job):
    """
    Transparent job matching.

    Weighted score:
    - Required technical skills: 50%
    - Role alignment: 25%
    - Experience alignment: 15%
    - Location and eligibility: 10%

    Preferred skills are reported separately and do not reduce the score.
    """

    candidate_skills = [
        skill.strip()
        for skill in (candidate.skills or [])
        if isinstance(skill, str) and skill.strip()
    ]

    # 1. Identify what the vacancy actually requires.
    required_skills, preferred_skills = extract_skill_requirements(job)

    matched_skills = [
        skill for skill in required_skills
        if candidate_has_skill(candidate_skills, skill)
    ]

    missing_skills = [
        skill for skill in required_skills
        if skill not in matched_skills
    ]

    # If the description contains no recognisable skills, use a neutral
    # provisional value and explicitly flag low assessment confidence.
    if required_skills:
        skill_score = (
            len(matched_skills) / len(required_skills)
        ) * 100
        skills_confidence = "assessed"
    else:
        skill_score = 50
        skills_confidence = "insufficient_data"

    # 2. Role alignment.
    role_score, matching_roles = assess_role_alignment(
        candidate,
        job,
    )

    # 3. Experience alignment.
    experience_alignment = assess_experience(job)

    experience_scores = {
        "likely_fit": 100,
        "review": 60,
        "unknown": 60,
        "senior_mismatch": 0,
    }

    experience_score = experience_scores[experience_alignment]

    # 4. Location and eligibility.
    eligibility = assess_eligibility(job)
    location_score = assess_location_score(job, eligibility)

    # 5. Weighted final score.
    final_score = round(
        (skill_score * 0.50)
        + (role_score * 0.25)
        + (experience_score * 0.15)
        + (location_score * 0.10)
    )

    # 6. Opportunity prioritisation.
    if eligibility in ["restricted", "location_mismatch"]:
        priority = "Do Not Apply"

    elif skills_confidence == "insufficient_data":
        priority = "Review"

    elif experience_alignment == "senior_mismatch":
        priority = "Review"

    elif (
        final_score >= 80
        and eligibility in ["eligible", "likely_eligible"]
        and experience_alignment == "likely_fit"
    ):
        priority = "High Priority"

    elif (
        final_score >= 65
        and eligibility not in ["restricted", "location_mismatch"]
        and experience_alignment != "senior_mismatch"
    ):
        priority = "Good Match"

    else:
        priority = "Review"

    breakdown = {
        "skills": round(skill_score, 2),
        "role_alignment": round(role_score, 2),
        "experience_score": round(experience_score, 2),
        "location": round(location_score, 2),
        "experience_alignment": experience_alignment,
        "eligibility": eligibility,
        "priority": priority,
        "skills_confidence": skills_confidence,
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "matched_required_skills": matched_skills,
        "missing_required_skills": missing_skills,
        "matching_roles": matching_roles,
        "weights": {
            "skills": 50,
            "role_alignment": 25,
            "experience": 15,
            "location": 10,
        },
    }

    rationale = (
        f"Matched {len(matched_skills)} of "
        f"{len(required_skills)} identified required skills. "
        f"Identified {len(preferred_skills)} preferred skills. "
        f"Role alignment: {role_score}%. "
        f"Experience assessment: {experience_alignment}. "
        f"Eligibility: {eligibility}. "
        f"Priority: {priority}."
    )

    if skills_confidence == "insufficient_data":
        rationale += (
            " The job description did not contain enough recognised "
            "technical requirements for a reliable skills assessment."
        )

    return {
        "score": final_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "breakdown": breakdown,
        "rationale": rationale,
    }
