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