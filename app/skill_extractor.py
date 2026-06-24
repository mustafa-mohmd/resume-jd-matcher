import re

import spacy
from rapidfuzz import fuzz, process

CANONICAL_SKILLS = [
    "python",
    "java",
    "javascript",
    "sql",
    "git",
    "rest api",
    "machine learning",
    "deep learning",
    "artificial intelligence",
    "nlp",
    "llm",
    "transformers",
    "scikit-learn",
    "pandas",
    "numpy",
    "tensorflow",
    "pytorch",
    "fastapi",
    "docker",
    "kubernetes",
    "aws",
    "gcp",
    "devops",
    "mlops",
    "mlflow",
    "langchain",
    "hugging face",
    "vector database",
    "rag",
    "prompt engineering",
    "django",
    "flask",
    "nosql",
    "ci/cd",
    "opencv",
]

SKILL_ALIASES = {
    "torch": "pytorch",
    "sk-learn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "tf": "tensorflow",
    "k8s": "kubernetes",
    "js": "javascript",
    "node.js": "javascript",
    "nodejs": "javascript",
    "node js": "javascript",
    "ml": "machine learning",
    "dl": "deep learning",
    "ai": "artificial intelligence",
    "hf": "hugging face",
    "huggingface": "hugging face",
}

FUZZ_THRESHOLD = 80
MAX_CANDIDATE_LEN = 60

_nlp = None


def _get_nlp():
    global _nlp
    if _nlp is None:
        _nlp = spacy.load("en_core_web_sm")
    return _nlp


def _build_variant_map():
    variant_map = {skill: skill for skill in CANONICAL_SKILLS}
    for alias, canonical in SKILL_ALIASES.items():
        variant_map[alias.lower()] = canonical
    return variant_map


VARIANT_TO_CANONICAL = _build_variant_map()
ALL_VARIANTS = list(VARIANT_TO_CANONICAL.keys())


def _variant_in_text(variant, text_lower):
    if " " in variant:
        return variant in text_lower
    return re.search(rf"(?<!\w){re.escape(variant)}(?!\w)", text_lower) is not None


def _add_candidate(candidates, text):
    candidate = text.lower().strip()
    if len(candidate) < 3 or len(candidate) > MAX_CANDIDATE_LEN:
        return
    candidates.add(candidate)


def extract_skills(text):
    text_lower = text.lower()
    found = {}

    for variant, canonical in VARIANT_TO_CANONICAL.items():
        if _variant_in_text(variant, text_lower):
            found[canonical] = max(found.get(canonical, 0.0), 1.0)

    nlp = _get_nlp()
    doc = nlp(text)
    candidates = set()

    for ent in doc.ents:
        _add_candidate(candidates, ent.text)
    for chunk in doc.noun_chunks:
        _add_candidate(candidates, chunk.text)
    for token in doc:
        if token.is_alpha and len(token.text) >= 3:
            _add_candidate(candidates, token.text)

    for candidate in candidates:
        match = process.extractOne(
            candidate,
            ALL_VARIANTS,
            scorer=fuzz.partial_ratio,
            score_cutoff=FUZZ_THRESHOLD,
        )
        if match is None:
            continue
        variant, score, _ = match
        canonical = VARIANT_TO_CANONICAL[variant]
        confidence = score / 100.0
        found[canonical] = max(found.get(canonical, 0.0), confidence)

    return found
