import nltk

try:
    nltk.data.find("tokenizers/punkt")
except LookupError:
    nltk.download("punkt", quiet=True)


def chunk_text(text, chunk_size=500, overlap=50):
    sentences = nltk.sent_tokenize(text)
    if not sentences:
        return []

    chunks = []
    current = ""

    for sentence in sentences:
        candidate = f"{current} {sentence}".strip() if current else sentence

        if len(candidate) <= chunk_size:
            current = candidate
            continue

        if current:
            chunks.append(current)
            tail = current[-overlap:] if len(current) >= overlap else current
            current = f"{tail} {sentence}".strip()
        else:
            if len(sentence) <= chunk_size:
                current = sentence
            else:
                start = 0
                while start < len(sentence):
                    end = start + chunk_size
                    chunks.append(sentence[start:end])
                    start = end - overlap if end < len(sentence) else len(sentence)

    if current:
        chunks.append(current)

    return chunks
