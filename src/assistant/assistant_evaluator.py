
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from src.assistant.main_pipeline import (
    main_pipeline,
    load_assistant_components,
)
from src.db.database import create_database_engine
from src.rag.hybrid_retriever import search_hybrid


TEST_CASES_PATH = Path("data/evaluation/assistant_test_cases.json")


# --------------------------------------------------
# TEST CASES
# --------------------------------------------------

def load_test_cases():

    with open(TEST_CASES_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


# --------------------------------------------------
# SOURCE VALIDATION
# --------------------------------------------------

def get_source_types(sources):
    """Identify whether returned sources are documents or database tables."""

    source_types = set()

    for source in sources:

        if isinstance(source, dict):

            if source.get("document_name"):
                source_types.add("documents")

        elif isinstance(source, str):

            if source.startswith("cleaned."):
                source_types.add("database")

    return source_types


# --------------------------------------------------
# SQL EVIDENCE VALIDATION
# --------------------------------------------------

def is_numeric_value(value):
    """Check whether a returned value represents a number."""

    if isinstance(value, bool):
        return False

    if isinstance(value, (int, float, Decimal)):
        return True

    if isinstance(value, str):

        try:
            Decimal(value.strip())
            return True

        except (InvalidOperation, ValueError):
            return False

    return False


def has_usable_sql_evidence(data):
    """
    Check whether SQL results contain at least one non-NULL
    numerical value.

    This prevents identifier-only or all-NULL results from
    being classified as successful business answers.
    """

    if not isinstance(data, dict):
        return False

    rows = data.get("rows", [])

    if not isinstance(rows, list) or not rows:
        return False

    for row in rows:

        if not isinstance(row, dict):
            continue

        for value in row.values():

            if is_numeric_value(value):
                return True

    return False


# --------------------------------------------------
# OUTCOME CLASSIFICATION
# --------------------------------------------------

def classify_outcome(response):
    """
    Classify the actual outcome independently of pipeline status.

    Outcomes:
        answered
        partial_answered
        insufficient_data
        unsupported
        execution_error
    """

    status = response.get("status")
    route = response.get("route")
    answer = response.get("answer")
    data = response.get("data", {})

    if status == "unsupported":
        return "unsupported"

    if status in ["error", "exception"]:
        return "execution_error"

    if not isinstance(answer, str) or not answer.strip():
        return "execution_error"

    # SQL must return usable numerical evidence
    # for the current SQL evaluation cases.
    if route == "SQL":

        if not has_usable_sql_evidence(data):
            return "insufficient_data"

        return "answered"

    # Forecast questions may have historical inventory
    # evidence even when future forecasts are unavailable.
    if route == "FORECAST":

        answer_lower = answer.lower()

        if (
            "no persisted forecast records" in answer_lower
            or "forecast data is empty" in answer_lower
            or "no future forecast" in answer_lower
        ):
            return "partial_answered"

    return "answered"


# --------------------------------------------------
# RAG RETRIEVAL EVALUATION
# --------------------------------------------------

def retrieve_document_chunks(query, rag_components):
    """Run the same hybrid retriever used by the RAG pipeline."""

    return search_hybrid(
        query=query,
        vector_index=rag_components["vector_index"],
        vector_chunks=rag_components["vector_chunks"],
        bm25_index=rag_components["bm25_index"],
        bm25_chunks=rag_components["bm25_chunks"]
    )


def normalise_text(value):
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def evaluate_retrieval(expected_evidence, retrieved_chunks):
    """Check whether expected document evidence appears in retrieved chunks."""

    expected_documents = expected_evidence.get("documents", [])
    if not expected_documents:
        return {
            "applicable": False,
            "hit": None,
            "matched_evidence": [],
            "retrieved_chunks": retrieved_chunks
        }

    matched_evidence = []

    for expected in expected_documents:
        expected_document = normalise_text(expected.get("document"))
        expected_section = normalise_text(expected.get("section"))
        required_terms = [
            normalise_text(term)
            for term in expected.get("required_terms", [])
        ]

        for rank, chunk in enumerate(retrieved_chunks, start=1):
            document_name = normalise_text(chunk.get("document_name"))
            section = normalise_text(chunk.get("section"))
            content = normalise_text(chunk.get("content"))

            document_match = bool(
                expected_document and document_name
                and (
                    expected_document in document_name
                    or document_name in expected_document
                )
            )
            section_match = bool(
                expected_section and section
                and (
                    expected_section in section
                    or section in expected_section
                )
            )

            terms_found = [
                term for term in required_terms
                if term and term in content
            ]
            terms_match = (
                not required_terms
                or len(terms_found) >= max(1, (len(required_terms) + 1) // 2)
            )

            if document_match and section_match and terms_match:
                matched_evidence.append({
                    "document": expected.get("document"),
                    "section": expected.get("section"),
                    "rank": rank,
                    "chunk_id": chunk.get("chunk_id")
                })
                break

    relevant_ranks = [item["rank"] for item in matched_evidence]
    evidence_recall = len(matched_evidence) / len(expected_documents)
    reciprocal_rank = (
        1 / min(relevant_ranks)
        if relevant_ranks
        else 0.0
    )

    return {
        "applicable": True,
        "hit": bool(matched_evidence),
        "hit_rate_at_5": bool(matched_evidence),
        "evidence_recall_at_5": evidence_recall,
        "mrr": reciprocal_rank,
        "matched_evidence": matched_evidence,
        "retrieved_chunks": retrieved_chunks
    }


# --------------------------------------------------
# EVALUATE ONE CASE
# --------------------------------------------------

def evaluate_case(case, engine, rag_components):
    """Execute and evaluate one question through the assistant."""

    response = main_pipeline(
        query=case["query"],
        engine=engine,
        rag_components=rag_components
    )

    actual_route = response.get("route")
    actual_status = response.get("status")
    sources = response.get("sources", [])

    expected_sources = set(case.get("expected_source_types", []))
    actual_sources = get_source_types(sources)

    route_passed = actual_route == case["expected_route"]
    status_passed = actual_status == case["expected_status"]
    sources_passed = expected_sources.issubset(actual_sources)

    answer = response.get("answer")
    answer_present = isinstance(answer, str) and bool(answer.strip())
    outcome = classify_outcome(response)

    evidence_sufficient = True
    if actual_route == "SQL" and actual_status == "success":
        evidence_sufficient = has_usable_sql_evidence(response.get("data", {}))

    retrieval_result = {
        "applicable": False,
        "hit": None,
        "matched_evidence": [],
        "retrieved_chunks": []
    }

    if "documents" in expected_sources and rag_components is not None:
        retrieval_query = case["query"]
        source_queries = response.get("source_queries", {})
        if isinstance(source_queries, dict):
            retrieval_query = source_queries.get("DOCUMENT") or retrieval_query

        retrieved_chunks = retrieve_document_chunks(
            query=retrieval_query,
            rag_components=rag_components
        )
        retrieval_result = evaluate_retrieval(
            expected_evidence=case.get("expected_evidence", {}),
            retrieved_chunks=retrieved_chunks[:5]
        )

    retrieval_passed = (
        retrieval_result["hit"]
        if retrieval_result["applicable"]
        else True
    )

    passed = (
        route_passed
        and status_passed
        and sources_passed
        and answer_present
        and evidence_sufficient
        and retrieval_passed
    )

    return {
        "id": case["id"],
        "query": case["query"],
        "expected_route": case["expected_route"],
        "actual_route": actual_route,
        "expected_status": case["expected_status"],
        "actual_status": actual_status,
        "expected_behaviour": case["expected_behaviour"],
        "expected_source_types": sorted(expected_sources),
        "actual_source_types": sorted(actual_sources),
        "route_passed": route_passed,
        "status_passed": status_passed,
        "sources_passed": sources_passed,
        "answer_present": answer_present,
        "outcome": outcome,
        "evidence_sufficient": evidence_sufficient,
        "retrieval_applicable": retrieval_result["applicable"],
        "retrieval_hit": retrieval_result["hit"],
        "hit_rate_at_5": retrieval_result.get("hit_rate_at_5"),
        "evidence_recall_at_5": retrieval_result.get("evidence_recall_at_5"),
        "mrr": retrieval_result.get("mrr"),
        "retrieval_matched_evidence": retrieval_result["matched_evidence"],
        "retrieved_chunks": retrieval_result["retrieved_chunks"],
        "passed": passed,
        "answer": answer
    }


# --------------------------------------------------
# PRINT RESULTS
# --------------------------------------------------

def print_results(results):
    """Print individual answers and evaluation summary."""

    for result in results:

        print("\n" + "=" * 90)
        print(f"{result['id']}: {result['query']}")

        print(f"\nExpected route: {result['expected_route']}")
        print(f"Actual route:   {result['actual_route']}")
        print(f"Route check:    {'PASS' if result['route_passed'] else 'FAIL'}")

        print(f"\nExpected status: {result['expected_status']}")
        print(f"Actual status:   {result['actual_status']}")
        print(f"Status check:    {'PASS' if result['status_passed'] else 'FAIL'}")

        print(f"\nExpected sources: {result['expected_source_types']}")
        print(f"Actual sources:   {result['actual_source_types']}")
        print(f"Source check:     {'PASS' if result['sources_passed'] else 'FAIL'}")

        print(f"\nOutcome: {result['outcome']}")

        print(
            f"Answer present: "
            f"{'PASS' if result['answer_present'] else 'FAIL'}"
        )

        print(
            f"Evidence sufficient: "
            f"{'PASS' if result['evidence_sufficient'] else 'FAIL'}"
        )

        print("\nExpected behaviour:")
        print(result["expected_behaviour"])

        if result.get("retrieval_applicable"):
            print(
                f"\\nRetrieval hit: "
                f"{'PASS' if result['retrieval_hit'] else 'FAIL'}"
            )

            for rank, chunk in enumerate(result["retrieved_chunks"], start=1):
                score = chunk.get("hybrid_score", chunk.get("score"))
                score_text = (
                    f"{score:.4f}"
                    if isinstance(score, (int, float))
                    else "n/a"
                )
                content = re.sub(
                    r"\\s+", " ", chunk.get("content", "")
                ).strip()

                print(
                    f"Retrieved {rank}: {chunk.get('chunk_id')} | "
                    f"{chunk.get('document_name')} | "
                    f"{chunk.get('section')} | Score: {score_text}"
                )
                print(f"  {content[:300]}")

            for match in result["retrieval_matched_evidence"]:
                print(
                    f"Matched expected evidence: {match['document']} | "
                    f"{match['section']} | Rank {match['rank']}"
                )

        print("\nGenerated answer:")
        print(result["answer"])

        print(
            f"\nAutomated result: "
            f"{'PASS' if result['passed'] else 'FAIL'}"
        )


# --------------------------------------------------
# MAIN EVALUATION
# --------------------------------------------------

def main():

    test_cases = load_test_cases()

    engine = create_database_engine()

    rag_components = None

    if any(
        case["expected_route"] in ["DOCUMENT", "HYBRID"]
        for case in test_cases
    ):
        rag_components = load_assistant_components()

    results = []

    try:

        for case in test_cases:

            try:

                result = evaluate_case(
                    case=case,
                    engine=engine,
                    rag_components=rag_components
                )

            except Exception as exc:

                result = {
                    "id": case["id"],
                    "query": case["query"],
                    "expected_route": case["expected_route"],
                    "actual_route": None,
                    "expected_status": case["expected_status"],
                    "actual_status": "exception",
                    "expected_behaviour": case["expected_behaviour"],
                    "expected_source_types": case.get(
                        "expected_source_types", []
                    ),
                    "actual_source_types": [],
                    "route_passed": False,
                    "status_passed": False,
                    "sources_passed": False,
                    "answer_present": False,
                    "outcome": "execution_error",
                    "evidence_sufficient": False,
                    "retrieval_applicable": False,
                    "retrieval_hit": None,
                    "hit_rate_at_5": None,
                    "evidence_recall_at_5": None,
                    "mrr": None,
                    "retrieval_matched_evidence": [],
                    "retrieved_chunks": [],
                    "passed": False,
                    "answer": f"{type(exc).__name__}: {exc}"
                }

            results.append(result)

    finally:
        engine.dispose()

    print_results(results)

    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    total = len(results)

    passed = sum(result["passed"] for result in results)
    failed = total - passed

    print("\n" + "=" * 90)
    print("NORTHSTAR ASSISTANT EVALUATION SUMMARY")
    print("=" * 90)

    print(f"Total questions:       {total}")
    print(f"Passed:                {passed}")
    print(f"Failed:                {failed}")

    print(
        f"Route accuracy:        "
        f"{sum(r['route_passed'] for r in results)}/{total}"
    )

    print(
        f"Status accuracy:       "
        f"{sum(r['status_passed'] for r in results)}/{total}"
    )

    print(
        f"Source accuracy:       "
        f"{sum(r['sources_passed'] for r in results)}/{total}"
    )

    print(
        f"Answer presence:       "
        f"{sum(r['answer_present'] for r in results)}/{total}"
    )

    print(
        f"Evidence sufficiency:  "
        f"{sum(r['evidence_sufficient'] for r in results)}/{total}"
    )

    retrieval_results = [
        result for result in results
        if result.get("retrieval_applicable")
    ]
    if retrieval_results:
        retrieval_hits = sum(
            bool(result.get("retrieval_hit"))
            for result in retrieval_results
        )
        hit_rate_at_5 = sum(
            bool(result.get("hit_rate_at_5"))
            for result in retrieval_results
        ) / len(retrieval_results)
        mean_evidence_recall_at_5 = sum(
            result.get("evidence_recall_at_5", 0.0) or 0.0
            for result in retrieval_results
        ) / len(retrieval_results)
        mean_reciprocal_rank = sum(
            result.get("mrr", 0.0) or 0.0
            for result in retrieval_results
        ) / len(retrieval_results)

        print(
            f"Hit-rate@5:             {retrieval_hits}/"
            f"{len(retrieval_results)} ({hit_rate_at_5:.1%})"
        )
        print(
            f"Evidence Recall@5:      {mean_evidence_recall_at_5:.1%}"
        )
        print(f"MRR:                    {mean_reciprocal_rank:.3f}")

    print("\nOUTCOME BREAKDOWN")

    outcomes = [
        "answered",
        "partial_answered",
        "insufficient_data",
        "unsupported",
        "execution_error"
    ]

    for outcome in outcomes:

        count = sum(
            result["outcome"] == outcome
            for result in results
        )

        print(f"{outcome:<22} {count}")

    print("=" * 90)


if __name__ == "__main__":
    main()
