# Resume-JD Matcher

RAG-based pipeline that matches a resume against one or more job descriptions using skill extraction, weighted scoring, vector retrieval, and optional LLM analysis.

## Setup

```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -c "import nltk; nltk.download('punkt')"
```

Optional — enable LLM reports:

```bash
# create .env with:
GROQ_API_KEY=your_key_here
```

## Usage

1. Run:

```bash
python run.py
# or
python -m app
```

2. Select the resume PDF when the file picker opens.
3. Paste the job description text when prompted, then type `END` on its own line.

Reports are written to `output/{job_label}_report.json` and `output/{job_label}_report.md`.

A summary table is printed to stdout:

```
JD Name                        | Total Score  | Top 3 Missing Required Skills
```

## Project Structure

```
app/
  chunker.py          # NLTK sentence-based chunking with overlap
  skill_extractor.py  # spaCy + rapidfuzz skill detection
  scorer.py           # Weighted required/preferred skill scoring
  embeddings.py       # Sentence-transformer embeddings
  vector_store.py     # FAISS IndexFlatIP with L2-normalized vectors
  retriever.py        # Cosine similarity retrieval (threshold 0.4)
  llm_analyzer.py     # Groq LLM match analysis (JSON output)
  gap_analyzer.py     # Groq LLM skill gap roadmap
  parser.py           # PDF text extraction
run.py                # CLI entry point
app/pipeline.py       # Main pipeline orchestrator
data/
  resumes/resume.pdf
  jobs/*.txt
output/               # Generated reports
database/             # FAISS cache (auto-managed)
prompts/              # LLM system prompts
```

## Scoring

Skills are classified as **required** or **preferred** based on JD section headers, sentence context, or a ±150-char window around each mention. Default is required when no signal is found.

```
score = (required_matched × 1.0 + preferred_matched × 0.4)
        / (required_total + preferred_total × 0.4) × 100
```

Without `GROQ_API_KEY`, the pipeline still runs and produces skill scores plus offline fallback LLM sections.
