import faiss
import pickle 

from src.embeddings import get_embedding

index = faiss.read_index(
    "database/faiss_index.bin"
)
with open(
    "database/metadata.pkl",
    "rb"
)as f:
    chunks = pickle.load(f)
    
def search(query, k = 5):
    q = get_embedding(query)

    distances, indices = index.search(
        q,
        k
    )
    results = []

    for idx in indices[0]:
        results.append(chunks[idx])
    return results