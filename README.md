# Resume-JD Matcher

A **Retrieval-Augmented Generation (RAG)** based Resume vs Job Description Matcher that analyzes how well a candidate's resume matches one or more job descriptions.

The project combines **NLP**, **semantic search**, **skill extraction**, **weighted scoring**, **FAISS vector retrieval**, and **optional LLM-powered analysis** to generate detailed compatibility reports and identify missing skills.

---

## Features

- Resume PDF parsing
- Intelligent skill extraction using **spaCy** and **RapidFuzz**
- Required vs Preferred skill classification
- Weighted Resume-JD matching score
- Semantic chunking and retrieval using **Sentence Transformers + FAISS**
- Gap analysis for missing skills
- Optional LLM-powered analysis using **Groq**
- Markdown and JSON report generation
- Works completely offline without an API key (LLM sections use fallback mode)

---

## Project Structure

```
resume-jd-matcher/
│
├── app/
│   ├── __init__.py
│   ├── __main__.py
│   ├── chunker.py            # Sentence chunking with overlap
│   ├── config.py             # Global configuration
│   ├── embeddings.py         # SentenceTransformer embeddings
│   ├── gap_analyzer.py       # Skill gap analysis
│   ├── llm_analyzer.py       # LLM-based resume evaluation
│   ├── parser.py             # Resume PDF parser
│   ├── pipeline.py           # Main pipeline
│   ├── retriever.py          # FAISS retrieval
│   ├── scorer.py             # Weighted scoring engine
│   ├── skill_extractor.py    # Skill extraction
│   └── vector_store.py       # FAISS vector database
│
├── data/
│   ├── jobs/                 # Job descriptions
│   └── resumes/              # Resume PDFs
│
├── prompts/
│   ├── analysis_prompt.txt
│   └── skill_gap_prompt.txt
│
├── README.md
├── requirements.txt
├── run.py                    # CLI entry point
└── .gitignore
```

---

# Workflow

```
Resume PDF
      │
      ▼
PDF Parsing
      │
      ▼
Text Chunking
      │
      ▼
Skill Extraction
      │
      ▼
Embedding Generation
      │
      ▼
FAISS Vector Store
      │
      ▼
Semantic Retrieval
      │
      ▼
Weighted Skill Scoring
      │
      ▼
LLM Analysis (Optional)
      │
      ▼
JSON + Markdown Reports
```

---

# Technologies Used

| Category | Technology |
|----------|------------|
| Language | Python 3.10+ |
| NLP | spaCy |
| Tokenization | NLTK |
| Fuzzy Matching | RapidFuzz |
| Embeddings | Sentence Transformers |
| Vector Database | FAISS |
| LLM | Groq API (Optional) |
| PDF Parsing | PyMuPDF |
| Environment | dotenv |

---

# Installation

Clone the repository

```bash
git clone <repository-url>
cd resume-jd-matcher
```

Create a virtual environment

```bash
python -m venv venv
```

Activate the environment

### Windows

```bash
venv\Scripts\activate
```

### Linux / macOS

```bash
source venv/bin/activate
```

Install dependencies

```bash
pip install -r requirements.txt
```

Download required NLP models

```bash
python -m spacy download en_core_web_sm
```

```bash
python -c "import nltk; nltk.download('punkt')"
```

---

# Optional LLM Setup

Create a `.env` file in the project root.

```env
GROQ_API_KEY=your_api_key_here
```

If no API key is provided, the project will still run normally using the offline scoring pipeline.

---

# Usage

Run the application

```bash
python run.py
```

or

```bash
python -m app
```

### Steps

1. Select the Resume PDF.
2. Paste the Job Description.
3. Type

```
END
```

on a new line to finish input.

The application will process the resume and generate reports automatically.

---

# Output

Generated reports include:

```
output/
│
├── Software_Engineer_report.json
└── Software_Engineer_report.md
```

Console output displays a summary table similar to:

```
JD Name                        | Match Score | Missing Required Skills
-----------------------------------------------------------------------
Software Engineer              | 86.7%       | Docker, Kubernetes, AWS
```

---

# Scoring Method

Skills are categorized as **Required** or **Preferred** based on:

- Section headers
- Sentence context
- ±150 character context window
- Default classification as Required if no indicator exists

The final score is calculated as:

```text
Score =
(required_matched × 1.0 + preferred_matched × 0.4)
──────────────────────────────────────────────────── × 100
(required_total + preferred_total × 0.4)
```

---

# Core Modules

| Module | Description |
|---------|-------------|
| parser.py | Extracts text from Resume PDFs |
| chunker.py | Splits text into semantic chunks |
| skill_extractor.py | Detects technical skills using spaCy and RapidFuzz |
| embeddings.py | Generates vector embeddings |
| vector_store.py | Builds FAISS index |
| retriever.py | Retrieves semantically relevant chunks |
| scorer.py | Calculates weighted Resume-JD score |
| llm_analyzer.py | Generates AI-based evaluation |
| gap_analyzer.py | Identifies missing skills and improvement roadmap |
| pipeline.py | Coordinates the complete workflow |

---

# Example Pipeline

```
Resume
   │
   ▼
Parse PDF
   │
   ▼
Extract Skills
   │
   ▼
Create Embeddings
   │
   ▼
Build FAISS Index
   │
   ▼
Retrieve Relevant Resume Sections
   │
   ▼
Compare Against Job Description
   │
   ▼
Compute Match Score
   │
   ▼
Generate Gap Analysis
   │
   ▼
Export Reports
```

---

# Future Improvements

- Multi-resume comparison
- Batch JD processing
- Resume recommendation engine
- ATS compatibility score
- Streamlit web interface
- Recruiter dashboard
- Custom skill taxonomy
- Support for DOCX resumes
- Experience and project relevance scoring

---

# License

This project is intended for educational and research purposes.
