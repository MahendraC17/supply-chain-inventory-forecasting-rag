
import json
from pathlib import Path

from src.rag.chunker import chunk_documents
from src.rag.document_loader import load_documents
from src.rag.bm25_retriever import build_bm25_index, search_bm25
from src.rag.vector_store import load_vector_store, search_vector_store
from src.rag.hybrid_retriever import search_hybrid


TEST_CASES_PATH = Path("data/evaluation/retrieval_test_cases.json")
OUTPUT_PATH = Path("data/evaluation/retrieval_results.json")
TOP_K = 5


def load_test_cases():
    with open(TEST_CASES_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def validate_corpora(vector_chunks, bm25_chunks):
    vector_by_id = {
        chunk["chunk_id"]: chunk["content"]
        for chunk in vector_chunks
    }

    bm25_by_id = {
        chunk["chunk_id"]: chunk["content"]
        for chunk in bm25_chunks
    }

    if vector_by_id != bm25_by_id:
        raise ValueError(
            "FAISS and BM25 are using different chunk corpora"
        )


def validate_expected_ids(test_cases, chunks):
    available_ids = {
        chunk["chunk_id"]
        for chunk in chunks
    }

    errors = []

    for case in test_cases:
        expected_ids = case.get("expected_chunk_ids", [])

        if not expected_ids:
            errors.append(
                f"Missing expected_chunk_ids: {case['query']}"
            )
            continue

        missing_ids = set(expected_ids) - available_ids

        if missing_ids:
            errors.append(
                f"{case['query']}: unknown chunk IDs {sorted(missing_ids)}"
            )

    if errors:
        raise ValueError(
            "Invalid evaluation labels:\n" + "\n".join(errors)
        )


def evaluate_retriever(test_cases, retriever, retriever_name):
    results = []

    for case in test_cases:
        retrieved = retriever(case["query"], TOP_K)

        expected_ids = set(case["expected_chunk_ids"])

        retrieved_ids = [
            chunk["chunk_id"]
            for chunk in retrieved
        ]

        relevant_ranks = [
            rank
            for rank, chunk_id in enumerate(retrieved_ids, start=1)
            if chunk_id in expected_ids
        ]

        hits = len(expected_ids.intersection(retrieved_ids))

        results.append({
            "query": case["query"],
            "category": case.get("category"),
            "retriever": retriever_name,
            "expected_chunk_ids": sorted(expected_ids),
            "retrieved_chunk_ids": retrieved_ids,
            "relevant_ranks": relevant_ranks,
            "hit": int(hits > 0),
            "recall": hits / len(expected_ids),
            "reciprocal_rank": (
                1 / relevant_ranks[0]
                if relevant_ranks
                else 0
            ),
            "retrieved": retrieved
        })

    return results


def calculate_metrics(results):
    total = len(results)

    if total == 0:
        return {
            "hit_rate": 0,
            "recall": 0,
            "mrr": 0
        }

    hit_rate = sum(
        result["hit"] for result in results
    ) / total

    recall = sum(
        result["recall"] for result in results
    ) / total

    mrr = sum(
        result["reciprocal_rank"] for result in results
    ) / total

    return {
        "hit_rate": round(hit_rate, 4),
        "recall": round(recall, 4),
        "mrr": round(mrr, 4)
    }


def print_results(results):
    for result in results:
        print("\n" + "=" * 80)
        print("Query:", result["query"])
        print("Category:", result["category"])
        print("Retriever:", result["retriever"])
        print("Expected IDs:", result["expected_chunk_ids"])
        print("Retrieved IDs:", result["retrieved_chunk_ids"])
        print("Relevant ranks:", result["relevant_ranks"])
        print("Hit:", result["hit"])
        print("Recall:", result["recall"])
        print("Reciprocal Rank:", result["reciprocal_rank"])

        print("\nRetrieved results:")

        for rank, chunk in enumerate(result["retrieved"], start=1):
            if result["retriever"] == "Weighted Hybrid":
                score_details = (
                    f"Hybrid: {chunk['hybrid_score']:.4f} | "
                    f"FAISS norm: {chunk['faiss_normalized_score']:.4f} | "
                    f"BM25 norm: {chunk['bm25_normalized_score']:.4f}"
                )
            else:
                score_details = f"Score: {chunk['score']:.4f}"

            print(
                f"{rank}. {chunk['chunk_id']} | "
                f"{chunk['document_name']} | "
                f"{chunk['section']} | "
                f"{score_details}"
            )


def main():
    test_cases = load_test_cases()

    documents = load_documents()
    chunks = chunk_documents(documents)

    bm25_index = build_bm25_index(chunks)

    vector_index, vector_chunks = load_vector_store()

    validate_corpora(vector_chunks, chunks)
    validate_expected_ids(test_cases, vector_chunks)

    def faiss_retriever(query, top_k):
        return search_vector_store(
            query=query,
            index=vector_index,
            chunks=vector_chunks,
            top_k=top_k
        )

    def bm25_retriever(query, top_k):
        return search_bm25(
            query=query,
            index=bm25_index,
            chunks=chunks,
            top_k=top_k
        )

    def weighted_hybrid_retriever(query, top_k):
        return search_hybrid(
            query=query,
            vector_index=vector_index,
            vector_chunks=vector_chunks,
            bm25_index=bm25_index,
            bm25_chunks=chunks,
            top_k_final=top_k
        )

    faiss_results = evaluate_retriever(
        test_cases,
        faiss_retriever,
        "FAISS"
    )

    bm25_results = evaluate_retriever(
        test_cases,
        bm25_retriever,
        "BM25"
    )

    weighted_hybrid_results = evaluate_retriever(
        test_cases,
        weighted_hybrid_retriever,
        "Weighted Hybrid"
    )

    print_results(faiss_results)
    print_results(bm25_results)
    print_results(weighted_hybrid_results)

    all_results = {
        "faiss": {
            "metrics": calculate_metrics(faiss_results),
            "results": faiss_results
        },
        "bm25": {
            "metrics": calculate_metrics(bm25_results),
            "results": bm25_results
        },
        "weighted_hybrid": {
            "metrics": calculate_metrics(weighted_hybrid_results),
            "results": weighted_hybrid_results
        }
    }

    print("\n" + "=" * 80)
    print("RETRIEVAL EVALUATION SUMMARY")

    for name, results in [
        ("FAISS", faiss_results),
        ("BM25", bm25_results),
        ("Weighted Hybrid", weighted_hybrid_results)
    ]:
        metrics = calculate_metrics(results)

        print(f"\n{name}")
        print(f"Hit Rate@{TOP_K}: {metrics['hit_rate']}")
        print(f"Recall@{TOP_K}: {metrics['recall']}")
        print(f"MRR: {metrics['mrr']}")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(all_results, file, indent=2, ensure_ascii=False)

    print("\nResults saved to:", OUTPUT_PATH)


if __name__ == "__main__":
    main()
