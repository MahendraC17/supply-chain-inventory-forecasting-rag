
def build_context(retrieved_chunks):
    context_parts = []
    sources = []

    for chunk in retrieved_chunks:
        content = chunk["content"].strip()

        if not content:
            continue

        source_id = len(sources) + 1

        source = {
            "source_id": source_id,
            "document_name": chunk["document_name"],
            "section": chunk["section"],
            "document_type": chunk["document_type"],
            "policy_name": chunk.get("policy_name"),
            "policy_version": chunk.get("policy_version"),
            "effective_date": chunk.get("effective_date"),
            "supersedes": chunk.get("supersedes"),
            "status": chunk.get("status"),
            "applicability_rule": chunk.get("applicability_rule"),
            "chunk_id": chunk["chunk_id"]
        }

        source_label = (
            f"[Source {source_id}]\n"
            f"Document: {source['document_name']}\n"
            f"Section: {source['section']}\n"
            f"Document type: {source['document_type']}\n"
            f"Policy version: {source['policy_version']}\n"
            f"Effective date: {source['effective_date']}\n"
            f"Status: {source['status']}\n"
            f"Supersedes: {source['supersedes']}\n"
            f"Applicability: {source['applicability_rule']}\n"
            f"Content:\n{content}"
        )

        context_parts.append(source_label)
        sources.append(source)

    return {
        "context": "\n\n---\n\n".join(context_parts),
        "sources": sources,
        "chunk_count": len(sources)
    }
