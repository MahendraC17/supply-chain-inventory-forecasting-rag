
import os

from dotenv import load_dotenv

from src.rag.vector_store import search_vector_store
from src.rag.bm25_retriever import search_bm25

load_dotenv()

TOP_K_VECTOR = int(os.getenv("TOP_K_VECTOR", 10))
TOP_K_BM25 = int(os.getenv("TOP_K_BM25", 10))
TOP_K_FINAL = int(os.getenv("TOP_K_FINAL", 5))

FAISS_WEIGHT = 0.60
BM25_WEIGHT = 0.40


def normalize_scores(results):
    if not results:
        return {}

    scores = [result["score"] for result in results]
    min_score = min(scores)
    max_score = max(scores)

    if max_score == min_score:
        return {
            result["chunk_id"]: 1.0
            for result in results
        }

    return {
        result["chunk_id"]: (
            (result["score"] - min_score) / (max_score - min_score)
        )
        for result in results
    }


def weighted_score_fusion(
    vector_results,
    bm25_results,
    top_k=TOP_K_FINAL
):
    faiss_scores = normalize_scores(vector_results)
    bm25_scores = normalize_scores(bm25_results)

    fused_results = {}

    for result in vector_results + bm25_results:
        chunk_id = result["chunk_id"]

        if chunk_id not in fused_results:
            fused_results[chunk_id] = {
                **result,
                "faiss_score": None,
                "bm25_score": None,
                "faiss_rank": None,
                "bm25_rank": None
            }

    for rank, result in enumerate(vector_results, start=1):
        chunk_id = result["chunk_id"]

        fused_results[chunk_id]["faiss_score"] = result["score"]
        fused_results[chunk_id]["faiss_rank"] = rank

    for rank, result in enumerate(bm25_results, start=1):
        chunk_id = result["chunk_id"]

        fused_results[chunk_id]["bm25_score"] = result["score"]
        fused_results[chunk_id]["bm25_rank"] = rank

    for chunk_id, result in fused_results.items():
        faiss_score = faiss_scores.get(chunk_id, 0.0)
        bm25_score = bm25_scores.get(chunk_id, 0.0)

        result["faiss_normalized_score"] = faiss_score
        result["bm25_normalized_score"] = bm25_score

        result["hybrid_score"] = (
            FAISS_WEIGHT * faiss_score
            + BM25_WEIGHT * bm25_score
        )

    ranked_results = sorted(
        fused_results.values(),
        key=lambda result: result["hybrid_score"],
        reverse=True
    )

    return ranked_results[:top_k]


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

    hybrid_results = weighted_score_fusion(
        vector_results=vector_results,
        bm25_results=bm25_results,
        top_k=top_k_final
    )

    return hybrid_results
