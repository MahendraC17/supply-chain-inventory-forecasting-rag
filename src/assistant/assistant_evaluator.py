
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from src.assistant.main_pipeline import (
    main_pipeline,
    load_assistant_components,
)
from src.db.database import create_database_engine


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

    answer_present = (
        isinstance(answer, str)
        and bool(answer.strip())
    )

    outcome = classify_outcome(response)

    # SQL test cases require usable numerical evidence.
    evidence_sufficient = True

    if actual_route == "SQL" and actual_status == "success":
        evidence_sufficient = has_usable_sql_evidence(
            response.get("data", {})
        )

    passed = (
        route_passed
        and status_passed
        and sources_passed
        and answer_present
        and evidence_sufficient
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
