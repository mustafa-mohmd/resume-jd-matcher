#temp hard coded skills list to be replaced with nlp based one
SKILLS = {
    "python",
    "java",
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
    "mlops",
    "mlflow",
    "langchain",
    "hugging face",
    "vector database",
    "rag",
    "prompt engineering"
}

def extract_skills(text):
    text = text.lower()
    found = []

    for skill in SKILLS:
        if skill in text:
            found.append(skill)
    return set(found)