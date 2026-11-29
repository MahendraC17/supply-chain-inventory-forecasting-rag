import json

from src.sql_assistant.sql_prompt_builder import (
    build_sql_system_prompt,
    build_sql_user_prompt,
)
from src.rag.llm_client import generate_answer


def sql_generator(query, resolved_products=None):
    """Generate a read-only PostgreSQL query from a business question."""
    if not isinstance(query, str) or not query.strip():
        return {
            "status": "error",
            "sql": None,
            "explanation": "The user query cannot be empty.",
            "model": None,
            "usage": None,
            "raw_response": None,
            "finish_reason": None,
        }

    resolved_products = resolved_products or []

    system_prompt = build_sql_system_prompt()
    user_prompt = build_sql_user_prompt(
        query=query.strip(),
        resolved_products=resolved_products,
    )

    try:
        llm_response = generate_answer(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )
    except Exception as exc:
        return {
            "status": "error",
            "sql": None,
            "explanation": (
                f"LLM generation failed: {type(exc).__name__}: {exc}"
            ),
            "model": None,
            "usage": None,
            "raw_response": None,
            "finish_reason": None,
        }

    if not isinstance(llm_response, dict):
        return {
            "status": "error",
            "sql": None,
            "explanation": (
                "LLM client returned an unexpected response type: "
                f"{type(llm_response).__name__}."
            ),
            "model": None,
            "usage": None,
            "raw_response": repr(llm_response),
            "finish_reason": None,
        }

    raw_answer = llm_response.get("raw_response")
    if raw_answer is None:
        raw_answer = llm_response.get("answer")

    model = llm_response.get("model")
    usage = llm_response.get("usage")
    finish_reason = llm_response.get("finish_reason")

    if not isinstance(raw_answer, str) or not raw_answer.strip():
        return {
            "status": "error",
            "sql": None,
            "explanation": (
                "LLM returned an empty or non-text response. "
                f"Finish reason: {finish_reason!r}."
            ),
            "model": model,
            "usage": usage,
            "raw_response": raw_answer,
            "finish_reason": finish_reason,
        }

    try:
        parsed_response = json.loads(raw_answer)
    except json.JSONDecodeError as exc:
        return {
            "status": "error",
            "sql": None,
            "explanation": (
                "LLM returned invalid JSON. "
                f"Parsing error: {exc.msg} at line {exc.lineno}, "
                f"column {exc.colno}. Finish reason: {finish_reason!r}."
            ),
            "model": model,
            "usage": usage,
            "raw_response": raw_answer,
            "finish_reason": finish_reason,
        }

    if not isinstance(parsed_response, dict):
        return {
            "status": "error",
            "sql": None,
            "explanation": "LLM JSON response must be a JSON object.",
            "model": model,
            "usage": usage,
            "raw_response": raw_answer,
            "finish_reason": finish_reason,
        }

    status = parsed_response.get("status")
    sql = parsed_response.get("sql")
    explanation = parsed_response.get("explanation", "")

    if status == "success" and isinstance(sql, str) and sql.strip():
        return {
            "status": "success",
            "sql": sql.strip(),
            "explanation": explanation,
            "model": model,
            "usage": usage,
            "raw_response": raw_answer,
            "finish_reason": finish_reason,
        }

    return {
        "status": "error",
        "sql": None,
        "explanation": explanation or "Unable to generate SQL.",
        "model": model,
        "usage": usage,
        "raw_response": raw_answer,
        "finish_reason": finish_reason,
    }
