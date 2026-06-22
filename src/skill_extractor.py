#temp hard coded skills list to be replaced with nlp based one
SKILLS = {
    "python",
    "java",
    "c++",
    "sql",
    "docker",
    "aws",
    "kubernetes",
    "react",
    "nodejs",
    "mongodb",
    "fastapi"
}

def extract_skills(text):
    text = text.lower()
    found = []

    for skill in SKILLS:
        if skill in text:
            found.append(skill)
    return set(found)