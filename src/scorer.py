def calculate_score(
        resume_skills,
        job_skills
):
    matched = len(
        resume_skills & job_skills
    )
    total = len(job_skills)
    if total == 0:
        return 0
    return round(
        matched / total * 100,
        2
    )