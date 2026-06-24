import faiss
import pickle 

from app.embeddings import get_embedding


def load_index_and_chunks():
    index = faiss.read_index(
        "database/faiss_index.bin"
    )
    with open(
        "database/metadata.pkl",
        "rb"
    ) as f:
        chunks = pickle.load(f)
    return index, chunks


def search(query, k = 5):
    index, chunks = load_index_and_chunks()
    q = get_embedding(query)

    distances, indices = index.search(
        q,
        k
    )
    results = []

    for idx in indices[0]:
        results.append(chunks[idx])
    return results