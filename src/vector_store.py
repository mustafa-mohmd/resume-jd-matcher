import faiss
import pickle

def create_index(vectors):
    dimension = vectors.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(vectors)
    return index

def save_index(index, metadata):
    faiss.write_index(
        index,
        "database/faiss_index.bin"
    )
    with open(
        "database/metadata.pkl",
        "wb"
    ) as f:
        pickle.dump(metadata, f)