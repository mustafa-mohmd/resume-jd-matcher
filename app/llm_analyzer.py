import json
import os
import re

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

MODEL = "llama-3.3-70b-versatile"
_client = None


def _get_client():
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            return None
        _client = Groq(api_key=api_key)
    return _client


def _parse_json_response(content):
    content = content.strip()
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\s*", "", content)
        content = re.sub(r"\s*```$", "", content)

    candidates = [content]
    start = content.find("{")
    end = content.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidates.insert(0, content[start : end + 1])

    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            cleaned = re.sub(r",(\s*[}\]])", r"\1", candidate)
            if cleaned != candidate:
                try:
                    return json.loads(cleaned)
                except json.JSONDecodeError:
                    pass

    raise json.JSONDecodeError("Unable to parse JSON response", content, 0)


def _normalize_list(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return [f"{key}: {val}" for key, val in value.items()]
    if value is None:
        return []
    return [str(value)]


def _offline_result(score_result=None, resume_skills=None, job_skills=None):
    score_result = score_result or {}
    resume_skills = resume_skills or []
    job_skills = job_skills or []
    matched = score_result.get("matched", []) or [skill for skill in job_skills if skill in resume_skills]
    missing_required = score_result.get("missing_required", [])
    missing_preferred = score_result.get("missing_preferred", [])

    if missing_required:
        recommendation = "Review before interview"
    elif missing_preferred:
        recommendation = "Good match with some gaps"
    else:
        recommendation = "Strong match"

    return {
        "match_score": score_result.get("total_score", "N/A"),
        "strengths": matched[:5],
        "matching_skills": matched,
        "missing_skills": (missing_required + missing_preferred)[:8],
        "resume_improvements": [f"Strengthen evidence for {skill}" for skill in missing_required[:5]],
        "interview_topics": missing_required[:5] or job_skills[:5],
        "recommendation": recommendation,
        "_source": "offline",
    }


def analyze(resume, job, retrieved_chunks, resume_skills=None, job_skills=None, score_result=None):
    client = _get_client()
    if client is None:
        return _offline_result(score_result, resume_skills, job_skills)

    context_parts = []
    for chunk in retrieved_chunks:
        if isinstance(chunk, (list, tuple)) and chunk:
            context_parts.append(str(chunk[0]))
        else:
            context_parts.append(str(chunk))
    context = "\n".join(context_parts)

    prompt = f"""
You are an experienced technical recruiter.

Return ONLY valid JSON with these keys:
- match_score: number between 0 and 100
- strengths: array of short strings
- matching_skills: array of skills or phrases
- missing_skills: array of skills or phrases
- resume_improvements: array of short actionable strings
- interview_topics: array of short strings
- recommendation: short string

Resume:
{resume}

Job Description:
{job}

Relevant Resume Sections:
{context}
"""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=1000,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content
        result = _parse_json_response(content)
        result["strengths"] = _normalize_list(result.get("strengths", []))
        result["matching_skills"] = _normalize_list(result.get("matching_skills", []))
        result["missing_skills"] = _normalize_list(result.get("missing_skills", []))
        result["resume_improvements"] = _normalize_list(result.get("resume_improvements", []))
        result["interview_topics"] = _normalize_list(result.get("interview_topics", []))
        result.setdefault("recommendation", "Review manually")
        result.setdefault("match_score", score_result.get("total_score", "N/A") if score_result else "N/A")
        result["_source"] = "groq"
        return result
    except Exception:
        return _offline_result(score_result, resume_skills, job_skills)
