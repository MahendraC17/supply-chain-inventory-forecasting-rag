
import re


def extract_source_references(answer):
    return sorted(
        {
            int(source_id)
            for source_id in re.findall(
                r"\[Source\s+(\d+)\]",
                answer
            )
        }
    )


def validate_source_references(answer, sources):
    referenced_ids = extract_source_references(answer)

    available_ids = {
        source["source_id"]
        for source in sources
    }

    invalid_ids = [
        source_id
        for source_id in referenced_ids
        if source_id not in available_ids
    ]

    return {
        "valid": len(invalid_ids) == 0,
        "referenced_sources": referenced_ids,
        "invalid_sources": invalid_ids
    }


def format_sources(referenced_ids, sources):
    source_lookup = {
        source["source_id"]: source
        for source in sources
    }

    formatted_sources = []

    for source_id in referenced_ids:
        source = source_lookup.get(source_id)

        if not source:
            continue

        formatted_sources.append({
            "source_id": source_id,
            "document_name": source["document_name"],
            "section": source["section"],
            "document_type": source["document_type"],
            "policy_name": source.get("policy_name"),
            "policy_version": source.get("policy_version"),
            "effective_date": source.get("effective_date"),
            "status": source.get("status"),
            "chunk_id": source.get("chunk_id")
        })

    return formatted_sources


def format_response(
    llm_response,
    context_data,
    query
):
    answer = llm_response["answer"]
    sources = context_data["sources"]

    citation_validation = validate_source_references(
        answer=answer,
        sources=sources
    )

    formatted_sources = format_sources(
        referenced_ids=citation_validation["referenced_sources"],
        sources=sources
    )

    return {
        "query": query,
        "answer": answer,
        "sources": formatted_sources,
        "citation_validation": citation_validation,
        "retrieval": {
            "chunk_count": context_data["chunk_count"]
        },
        "llm": {
            "model": llm_response["model"],
            "usage": llm_response["usage"]
        }
    }
