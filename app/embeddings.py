import os

os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

def get_embeddings(texts):
    return model.encode(
        texts,
        convert_to_numpy = True,
    )


def get_embedding(text):
    # Encode a single text into a 2D numpy array suitable for FAISS
    return model.encode(
        [text],
        convert_to_numpy = True,
    )