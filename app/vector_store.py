import hashlib
import pickle
from pathlib import Path

import faiss
import numpy as np


def create_index(vectors):
    vectors = np.asarray(vectors, dtype=np.float32).copy()
    faiss.normalize_L2(vectors)
    dimension = vectors.shape[1]
    index = faiss.IndexFlatIP(dimension)
    index.add(vectors)
    return index


def save_index(index, chunks, source_text, path_prefix="database"):
    Path(path_prefix).mkdir(parents=True, exist_ok=True)
    source_hash = hashlib.md5(source_text.encode("utf-8")).hexdigest()
    faiss.write_index(index, f"{path_prefix}/faiss_index.bin")
    metadata = {
        "chunks": chunks,
        "source_hash": source_hash,
    }
    with open(f"{path_prefix}/metadata.pkl", "wb") as f:
        pickle.dump(metadata, f)
    return source_hash


def load_index(path_prefix="database"):
    index = faiss.read_index(f"{path_prefix}/faiss_index.bin")
    with open(f"{path_prefix}/metadata.pkl", "rb") as f:
        metadata = pickle.load(f)
    if isinstance(metadata, dict):
        return index, metadata["chunks"], metadata.get("source_hash")
    return index, metadata, None
