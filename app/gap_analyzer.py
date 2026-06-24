import json
import re

from groq import Groq

from app.config import PROMPTS_DIR

MODEL = "llama-3.3-70b-versatile"
_client = None


def _get_client():
    global _client
    if _client is None:
        import os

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


def _normalize_roadmap(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        lines = []
        for week, items in value.items():
            if isinstance(items, list):
                lines.append(f"{week}: {', '.join(str(i) for i in items)}")
            else:
                lines.append(f"{week}: {items}")
        return lines
    if isinstance(value, str):
        return [value]
    return []


def _offline_gap(score_result):
    missing_required = score_result.get("missing_required", [])
    missing_preferred = score_result.get("missing_preferred", [])
    return {
        "missing_required": missing_required,
        "missing_preferred": missing_preferred,
        "priority_skills": missing_required[:5],
        "roadmap_30_days": [
            f"Week {i + 1}: Study {skill}"
            for i, skill in enumerate(missing_required[:4])
        ],
        "_source": "offline",
    }


def analyze_gap(resume_skills, job_skills, score_result):
    fallback_result = _offline_gap(score_result)

    client = _get_client()
    if client is None:
        print("  [llm] GROQ_API_KEY not found — using offline gap analysis")
        return fallback_result

    system_prompt = (PROMPTS_DIR / "skill_gap_prompt.txt").read_text(encoding="utf-8")

    prompt = f"""Resume Skills:
{json.dumps(resume_skills, indent=2)}

Job Skills:
{json.dumps(job_skills, indent=2)}

Score Analysis:
{json.dumps(score_result, indent=2)}

Respond ONLY in valid JSON with keys: missing_required, missing_preferred, priority_skills, roadmap_30_days"""

    try:
        print("  [llm] Calling Groq for skill gap analysis...")
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=1500,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content
        result = _parse_json_response(content)
        result["_source"] = "groq"
        print("  [llm] Skill gap analysis complete")
    except json.JSONDecodeError:
        print("  [llm] Warning: non-JSON gap response — using offline fallback")
        return fallback_result
    except Exception as exc:
        print(f"  [llm] Warning: gap analysis failed ({exc}) — using offline fallback")
        return fallback_result

    if "priority_skills" in result and isinstance(result["priority_skills"], list):
        result["priority_skills"] = result["priority_skills"][:5]

    if "roadmap_30_days" in result:
        result["roadmap_30_days"] = _normalize_roadmap(result["roadmap_30_days"])

    if "missing_required" not in result:
        result["missing_required"] = score_result.get("missing_required", [])
    if "missing_preferred" not in result:
        result["missing_preferred"] = score_result.get("missing_preferred", [])

    return result
