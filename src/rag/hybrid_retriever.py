
import os

from dotenv import load_dotenv

from src.rag.vector_store import search_vector_store
from src.rag.bm25_retriever import search_bm25

load_dotenv()

TOP_K_VECTOR = int(os.getenv("TOP_K_VECTOR", 10))
TOP_K_BM25 = int(os.getenv("TOP_K_BM25", 10))
TOP_K_FINAL = int(os.getenv("TOP_K_FINAL", 5))


def search_hybrid(
    query,
    vector_index,
    vector_chunks,
    bm25_index,
    bm25_chunks,
    top_k_vector=TOP_K_VECTOR,
    top_k_bm25=TOP_K_BM25,
    top_k_final=TOP_K_FINAL
):
    vector_results = search_vector_store(
        query=query,
        index=vector_index,
        chunks=vector_chunks,
        top_k=top_k_vector
    )

    bm25_results = search_bm25(
        query=query,
        index=bm25_index,
        chunks=bm25_chunks,
        top_k=top_k_bm25
    )

    fused_results = {}

    for results in (vector_results, bm25_results):
        for rank, result in enumerate(results, start=1):
            chunk_id = result["chunk_id"]

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    **result,
                    "hybrid_score": 0.0
                }

            fused_results[chunk_id]["hybrid_score"] += 1 / (60 + rank)

    ranked_results = sorted(
        fused_results.values(),
        key=lambda result: result["hybrid_score"],
        reverse=True
    )

    return ranked_results[:top_k_final]
