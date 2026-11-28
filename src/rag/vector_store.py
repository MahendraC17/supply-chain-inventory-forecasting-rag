
import json
import os
from pathlib import Path

import faiss
import numpy as np
from dotenv import load_dotenv

from src.rag.embeddings import (
    embed_documents,
    embed_query,
    get_embedding_dimension
)

load_dotenv()

VECTOR_INDEX_DIR = Path(
    os.getenv("VECTOR_INDEX_DIR", "data/vector_store")
)

INDEX_PATH = VECTOR_INDEX_DIR / "index.faiss"
METADATA_PATH = VECTOR_INDEX_DIR / "chunks.json"


def build_vector_store(chunks):
    if not chunks:
        raise ValueError("No chunks provided")

    texts = [chunk["content"] for chunk in chunks]

    embeddings = embed_documents(texts)
    embeddings = np.asarray(embeddings, dtype=np.float32)

    index = faiss.IndexFlatIP(get_embedding_dimension())
    index.add(embeddings)

    VECTOR_INDEX_DIR.mkdir(parents=True, exist_ok=True)

    faiss.write_index(index, str(INDEX_PATH))

    with open(METADATA_PATH, "w", encoding="utf-8") as file:
        json.dump(chunks, file, ensure_ascii=False, indent=2)

    return index


def load_vector_store():
    if not INDEX_PATH.exists() or not METADATA_PATH.exists():
        raise FileNotFoundError("Vector store has not been built")

    index = faiss.read_index(str(INDEX_PATH))

    with open(METADATA_PATH, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    if index.ntotal != len(chunks):
        raise ValueError("FAISS index and chunk metadata are inconsistent")

    return index, chunks


def search_vector_store(query, index, chunks, top_k=5):
    query_embedding = embed_query(query)
    query_embedding = np.asarray(
        [query_embedding],
        dtype=np.float32
    )

    scores, indices = index.search(
        query_embedding,
        min(top_k, index.ntotal)
    )

    results = []

    for score, idx in zip(scores[0], indices[0]):
        if idx == -1:
            continue

        results.append({
            **chunks[idx],
            "score": float(score)
        })

    return results
