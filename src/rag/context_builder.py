
def build_context(retrieved_chunks):
    if not retrieved_chunks:
        return {
            "context": "",
            "sources": [],
            "chunk_count": 0
        }

    context_parts = []
    sources = []

    for index, chunk in enumerate(retrieved_chunks, start=1):
        document_name = chunk.get("document_name", "Unknown document")
        section = chunk.get("section", "Unknown section")
        document_type = chunk.get("document_type", "Unknown")
        content = chunk.get("content", "").strip()

        if not content:
            continue

        source = {
            "source_id": index,
            "document_name": document_name,
            "section": section,
            "document_type": document_type,
            "policy_name": chunk.get("policy_name"),
            "policy_version": chunk.get("policy_version"),
            "effective_date": chunk.get("effective_date"),
            "status": chunk.get("status"),
            "chunk_id": chunk.get("chunk_id")
        }

        source_label = (
            f"[Source {index}]\n"
            f"Document: {document_name}\n"
            f"Section: {section}\n"
            f"Document type: {document_type}"
        )

        if source["policy_name"]:
            source_label += (
                f"\nPolicy: {source['policy_name']}"
            )

        if source["policy_version"]:
            source_label += (
                f"\nPolicy version: {source['policy_version']}"
            )

        if source["effective_date"]:
            source_label += (
                f"\nEffective date: {source['effective_date']}"
            )

        if source["status"]:
            source_label += (
                f"\nStatus: {source['status']}"
            )

        context_parts.append(
            f"{source_label}\nContent:\n{content}"
        )

        sources.append(source)

    return {
        "context": "\n\n---\n\n".join(context_parts),
        "sources": sources,
        "chunk_count": len(sources)
    }
