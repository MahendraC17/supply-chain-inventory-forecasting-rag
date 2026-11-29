
import json

from src.sql_assistant.sql_prompt_builder import (
    build_sql_system_prompt,
    build_sql_user_prompt
)
from src.rag.llm_client import generate_answer


def sql_generator(query):
    """Generate a PostgreSQL query from a natural-language question."""

    if not query or not query.strip():
        return {
            "status": "error",
            "sql": None,
            "explanation": "The user query cannot be empty.",
            "model": None,
            "usage": None
        }

    system_prompt = build_sql_system_prompt()
    user_prompt = build_sql_user_prompt(query)

    try:
        llm_response = generate_answer(
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )
    except Exception as e:
        return {
            "status": "error",
            "sql": None,
            "explanation": f"LLM generation failed: {str(e)}",
            "model": None,
            "usage": None
        }

    raw_answer = llm_response["answer"]
    model = llm_response["model"]
    usage = llm_response["usage"]

    try:
        parsed_response = json.loads(raw_answer)
    except json.JSONDecodeError:
        return {
            "status": "error",
            "sql": None,
            "explanation": "LLM returned an invalid JSON response.",
            "model": model,
            "usage": usage
        }

    status = parsed_response.get("status")
    sql = parsed_response.get("sql")
    explanation = parsed_response.get("explanation", "")

    if status == "success" and sql:
        return {
            "status": "success",
            "sql": sql.strip(),
            "explanation": explanation,
            "model": model,
            "usage": usage
        }

    return {
        "status": "error",
        "sql": None,
        "explanation": explanation or "Unable to generate SQL for this question.",
        "model": model,
        "usage": usage
    }
