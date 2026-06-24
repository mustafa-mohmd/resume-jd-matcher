import hashlib
import json
import os
import shutil
from pathlib import Path

from app.chunker import chunk_text
from app.config import DATABASE_DIR, OUTPUT_DIR
from app.embeddings import get_embeddings
from app.gap_analyzer import analyze_gap
from app.llm_analyzer import analyze as llm_analyze
from app.parser import extract_pdf_text
from app.retriever import search
from app.scorer import calculate_score
from app.skill_extractor import extract_skills
from app.vector_store import create_index, load_index, save_index

os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")


def _hash_text(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def _ensure_working_index(resume_text, resume_hash):
    cache_bin = DATABASE_DIR / f"cache_{resume_hash}.bin"
    cache_meta = DATABASE_DIR / f"cache_{resume_hash}.pkl"

    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    if cache_bin.exists() and cache_meta.exists():
        shutil.copy(cache_bin, DATABASE_DIR / "faiss_index.bin")
        shutil.copy(cache_meta, DATABASE_DIR / "metadata.pkl")
        return load_index(str(DATABASE_DIR))

    chunks = chunk_text(resume_text)
    vectors = get_embeddings(chunks)
    index = create_index(vectors)
    save_index(index, chunks, resume_text, path_prefix=str(DATABASE_DIR))
    shutil.copy(DATABASE_DIR / "faiss_index.bin", cache_bin)
    shutil.copy(DATABASE_DIR / "metadata.pkl", cache_meta)
    return index, chunks, resume_hash


def _clear_database_keep_cache(resume_hash):
    if not DATABASE_DIR.exists():
        return

    keep_files = {
        f"cache_{resume_hash}.bin",
        f"cache_{resume_hash}.pkl",
    }

    for item in DATABASE_DIR.iterdir():
        if item.name in keep_files:
            continue
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()


def _format_list_section(title, items, indent=0):
    lines = []
    prefix = " " * indent
    if not items:
        return lines
    lines.append(f"{prefix}{title}:")
    for item in items:
        lines.append(f"{prefix}  - {item}")
    return lines


def _format_roadmap(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        rows = []
        for week, items in value.items():
            if isinstance(items, list):
                rows.append(f"{week}: {', '.join(str(i) for i in items)}")
            else:
                rows.append(f"{week}: {items}")
        return rows
    return [str(value)]


def _slugify(value, fallback="analysis"):
    cleaned = "".join(char.lower() if char.isalnum() else "_" for char in value.strip())
    cleaned = "_".join(part for part in cleaned.split("_") if part)
    return cleaned or fallback


def _read_multiline_input(label):
    print(f"Paste the {label} below. Enter END on its own line when you are finished.")
    print("----")
    lines = []

    while True:
        try:
            line = input()
        except EOFError:
            break
        if line.strip() == "END":
            break
        lines.append(line)

    text = "\n".join(lines).strip()
    if not text:
        raise ValueError(f"No {label} provided.")
    return text


def _select_resume_pdf():
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        tk = None
        filedialog = None

    if tk is not None and filedialog is not None:
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        file_path = filedialog.askopenfilename(
            title="Select resume PDF",
            filetypes=[("PDF files", "*.pdf")],
        )
        root.destroy()
        if file_path:
            return Path(file_path)

    print("Enter the full path to the resume PDF:")
    file_path = input().strip().strip('"')
    if not file_path:
        raise ValueError("No resume PDF selected.")
    return Path(file_path)


def _build_job_label(job_text):
    for line in job_text.splitlines():
        candidate = line.strip()
        if candidate:
            return _slugify(candidate[:60])
    return "job_description"


def _print_llm_summary(job_label, llm, gap):
    print(f"\n{'=' * 60}")
    print(f"LLM Report: {job_label}")
    print(f"{'=' * 60}")

    source = llm.get("_source", "unknown")
    print(f"Source: {'Groq API' if source == 'groq' else 'Offline fallback'}")

    print(f"\nMatch Score: {llm.get('match_score', 'N/A')}")
    print(f"Recommendation: {llm.get('recommendation', 'N/A')}")

    for title, key in (
        ("Strengths", "strengths"),
        ("Matching Skills", "matching_skills"),
        ("Missing Skills", "missing_skills"),
        ("Resume Improvements", "resume_improvements"),
        ("Interview Topics", "interview_topics"),
    ):
        section = llm.get(key, [])
        if section:
            print()
            for line in _format_list_section(title, section):
                print(line)

    if gap:
        print(f"\n--- Skill Gap ({gap.get('_source', 'unknown')}) ---")
        for line in _format_list_section("Priority Skills", gap.get("priority_skills", [])):
            print(line)
        roadmap = _format_roadmap(gap.get("roadmap_30_days", []))
        for line in _format_list_section("30-Day Roadmap", roadmap):
            print(line)


def _write_markdown_report(job_label, report):
    lines = [
        f"# Resume-JD Match Report: {job_label}",
        "",
        f"**Total Score:** {report['score']['total_score']}",
        f"**Required Score:** {report['score']['required_score']}",
        f"**Preferred Score:** {report['score']['preferred_score']}",
        "",
        "## Matched Skills",
        "",
    ]
    for skill in report["score"]["matched"]:
        lines.append(f"- {skill}")

    lines.extend(["", "## Missing Required Skills", ""])
    for skill in report["score"]["missing_required"]:
        lines.append(f"- {skill}")

    lines.extend(["", "## Missing Preferred Skills", ""])
    for skill in report["score"]["missing_preferred"]:
        lines.append(f"- {skill}")

    llm = report.get("llm_analysis", {})
    lines.extend(["", "## LLM Analysis", ""])
    if llm:
        lines.append(f"**Match Score:** {llm.get('match_score', 'N/A')}")
        lines.append(f"**Recommendation:** {llm.get('recommendation', 'N/A')}")
        for section in (
            "strengths",
            "matching_skills",
            "missing_skills",
            "resume_improvements",
            "interview_topics",
        ):
            if section in llm and section != "_source":
                lines.extend(["", f"### {section.replace('_', ' ').title()}", ""])
                value = llm[section]
                if isinstance(value, list):
                    for item in value:
                        lines.append(f"- {item}")
                else:
                    lines.append(str(value))

    gap = report.get("gap_analysis", {})
    lines.extend(["", "## Skill Gap Analysis", ""])
    if gap:
        for section in ("priority_skills", "roadmap_30_days"):
            if section in gap and section != "_source":
                lines.extend(["", f"### {section.replace('_', ' ').title()}", ""])
                value = gap[section]
                if section == "roadmap_30_days":
                    value = _format_roadmap(value)
                if isinstance(value, list):
                    for item in value:
                        lines.append(f"- {item}")
                else:
                    lines.append(str(value))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / f"{job_label}_report.md").write_text("\n".join(lines), encoding="utf-8")


def main(resume_text=None, job_text=None, job_label=None, resume_path=None):
    resume_hash = None
    summary_rows = []

    try:
        if resume_text is None:
            if resume_path is not None:
                resume_path = Path(resume_path)
                print(f"Resume file: {resume_path}")
                resume_text = extract_pdf_text(str(resume_path))
            else:
                resume_path = _select_resume_pdf()
                print(f"Resume file: {resume_path}")
                resume_text = extract_pdf_text(str(resume_path))

        if job_text is None:
            job_text = _read_multiline_input("job description text")

        if not job_label:
            job_label = _build_job_label(job_text)

        print(f"Resume source: {'file' if resume_path else 'text input'}")
        print(f"Job label: {job_label}")

        resume_hash = _hash_text(resume_text)
        print("Building vector index...")
        _ensure_working_index(resume_text, resume_hash)

        resume_skills = extract_skills(resume_text)
        print(f"\nProcessing JD: {job_label}")

        job_skills = extract_skills(job_text)
        score_result = calculate_score(resume_skills, job_skills, job_text)
        retrieved = search(job_text, top_k=5, path_prefix=str(DATABASE_DIR))

        llm_result = llm_analyze(
            resume_text,
            job_text,
            retrieved,
            resume_skills=resume_skills,
            job_skills=job_skills,
            score_result=score_result,
        )
        gap_result = analyze_gap(resume_skills, job_skills, score_result)

        report = {
            "job_label": job_label,
            "resume_skills": resume_skills,
            "job_skills": job_skills,
            "score": score_result,
            "retrieved_sections": [
                {"text": chunk, "score": score} for chunk, score in retrieved
            ],
            "llm_analysis": llm_result,
            "gap_analysis": gap_result,
        }

        json_path = OUTPUT_DIR / f"{job_label}_report.json"
        md_path = OUTPUT_DIR / f"{job_label}_report.md"

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

        _write_markdown_report(job_label, report)
        _print_llm_summary(job_label, llm_result, gap_result)

        print(f"\nReports saved:")
        print(f"  {json_path}")
        print(f"  {md_path}")

        summary_rows.append(
            {
                "jd_name": job_label,
                "total_score": score_result["total_score"],
                "llm_score": llm_result.get("match_score", "N/A"),
                "missing_required": score_result["missing_required"],
            }
        )

        print(f"\n{'=' * 80}")
        print(f"{'JD Name':<20} | {'Skill Score':<12} | {'LLM Score':<10} | Top 3 Missing Required")
        print("-" * 80)
        for row in summary_rows:
            top_missing = ", ".join(row["missing_required"][:3]) or "None"
            print(
                f"{row['jd_name']:<20} | {row['total_score']:<12} | "
                f"{row['llm_score']!s:<10} | {top_missing}"
            )

    finally:
        if resume_hash:
            _clear_database_keep_cache(resume_hash)
