from src.parser import extract_pdf_text
from src.chunker import chunk_text
from src.embeddings import get_embeddings
from src.vector_store import create_index, save_index
from src.skill_extractor import extract_skills
from src.scorer import calculate_score

resume_text = extract_pdf_text(
    "data/resumes/resume.pdf"
)
with open(
    "data/jobs/job.txt",
    "r",
    encoding = "utf-8"
) as f:
    job_text = f.read()

chunks = chunk_text(resume_text)
vectors = get_embeddings(chunks)
index = create_index(vectors)

save_index(
    index,
    chunks
)

resume_skills = extract_skills(resume_text)

job_skills = extract_skills(job_text)

score = calculate_score(
    resume_skills,
    job_skills
)

print(f"Match Score: {score}%")

from src.retriever import search

results = search(job_text)

print("\nRelevant Resume Sections:\n")

for i in results:
    print(i)
    print("-" * 50)