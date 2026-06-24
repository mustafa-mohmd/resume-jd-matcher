import re

REQUIRED_PATTERNS = [
    r"\brequired\b",
    r"\bmust[\s-]?have\b",
    r"\brequirements?\b",
    r"\bqualifications?\b",
    r"\bessential\b",
]

PREFERRED_PATTERNS = [
    r"\bpreferred\b",
    r"\bnice[\s-]?to[\s-]?have\b",
    r"\bbonus\b",
    r"\bdesired\b",
    r"\bplus\b",
]


def _split_jd_sections(jd_text):
    lines = jd_text.splitlines()
    sections = []
    current_label = "required"
    current_lines = []

    for line in lines:
        line_lower = line.lower().strip()
        if any(re.search(pattern, line_lower) for pattern in PREFERRED_PATTERNS):
            if current_lines:
                sections.append((current_label, "\n".join(current_lines)))
            current_label = "preferred"
            current_lines = [line]
            continue
        if any(re.search(pattern, line_lower) for pattern in REQUIRED_PATTERNS):
            if current_lines:
                sections.append((current_label, "\n".join(current_lines)))
            current_label = "required"
            current_lines = [line]
            continue
        current_lines.append(line)

    if current_lines:
        sections.append((current_label, "\n".join(current_lines)))

    return sections


def _skills_in_text(job_skills, text):
    text_lower = text.lower()
    return {skill for skill in job_skills if skill.lower() in text_lower}


def _classify_from_sections(job_skills, sections):
    required = set()
    preferred = set()

    for label, section_text in sections:
        matches = _skills_in_text(job_skills, section_text)
        if label == "preferred":
            preferred.update(matches)
        else:
            required.update(matches)

    return required, preferred


def _split_sentences(jd_text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", jd_text) if s.strip()]


def _classify_from_sentences(job_skills, jd_text):
    required = set()
    preferred = set()

    for sentence in _split_sentences(jd_text):
        sentence_lower = sentence.lower()
        has_preferred = any(
            re.search(pattern, sentence_lower) for pattern in PREFERRED_PATTERNS
        )
        has_required = any(
            re.search(pattern, sentence_lower) for pattern in REQUIRED_PATTERNS
        )

        if has_preferred:
            label = "preferred"
        elif has_required:
            label = "required"
        else:
            continue

        matches = _skills_in_text(job_skills, sentence)
        if label == "preferred":
            preferred.update(matches)
        else:
            required.update(matches)

    return required, preferred


def _classify_from_context_window(job_skills, jd_text):
    jd_lower = jd_text.lower()
    required = set()
    preferred = set()

    for skill in job_skills:
        skill_lower = skill.lower()
        idx = jd_lower.find(skill_lower)
        if idx == -1:
            required.add(skill)
            continue

        window = jd_lower[max(0, idx - 150) : idx + len(skill_lower) + 150]
        if any(re.search(pattern, window) for pattern in PREFERRED_PATTERNS):
            preferred.add(skill)
        else:
            required.add(skill)

    return required, preferred


def _classify_job_skills(job_skills, jd_text):
    skill_keys = set(job_skills)
    sections = _split_jd_sections(jd_text)
    required, preferred = _classify_from_sections(skill_keys, sections)

    if not preferred and len(required) == len(skill_keys):
        required, preferred = _classify_from_sentences(skill_keys, jd_text)

    if not preferred:
        required, preferred = _classify_from_context_window(skill_keys, jd_text)

    unclassified = skill_keys - required - preferred
    required.update(unclassified)
    return required, preferred


def calculate_score(resume_skills, job_skills, jd_text):
    required_skills, preferred_skills = _classify_job_skills(job_skills, jd_text)

    def is_matched(skill):
        return skill in resume_skills

    matched = [skill for skill in job_skills if is_matched(skill)]
    missing_required = [skill for skill in required_skills if not is_matched(skill)]
    missing_preferred = [skill for skill in preferred_skills if not is_matched(skill)]

    required_matched = len(required_skills) - len(missing_required)
    preferred_matched = len(preferred_skills) - len(missing_preferred)
    required_total = len(required_skills)
    preferred_total = len(preferred_skills)

    denominator = required_total + preferred_total * 0.4
    if denominator == 0:
        total_score = 0.0
    else:
        total_score = (
            (required_matched * 1.0 + preferred_matched * 0.4) / denominator * 100
        )

    required_score = (
        (required_matched / required_total * 100) if required_total else 0.0
    )
    preferred_score = (
        (preferred_matched / preferred_total * 100) if preferred_total else 0.0
    )

    return {
        "total_score": round(total_score, 2),
        "required_score": round(required_score, 2),
        "preferred_score": round(preferred_score, 2),
        "matched": matched,
        "missing_required": missing_required,
        "missing_preferred": missing_preferred,
    }
