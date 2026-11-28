
import os
import re

from dotenv import load_dotenv
from src.rag.embeddings import load_embedding_model

load_dotenv()

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 1800))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 250))


def split_into_sections(content):
    sections = []
    current_section = "Document overview"
    current_content = []

    for line in content.splitlines():
        heading_match = re.match(r"^(#{2,})\s+(.+)", line.strip())

        if heading_match:
            if current_content:
                sections.append({
                    "section": current_section,
                    "content": "\n".join(current_content).strip()
                })

            current_section = heading_match.group(2).strip()
            current_content = [line.strip()]
        else:
            current_content.append(line)

    if current_content:
        sections.append({
            "section": current_section,
            "content": "\n".join(current_content).strip()
        })

    return sections


def split_long_text(text):
    parts = []
    step = CHUNK_SIZE - CHUNK_OVERLAP

    for start in range(0, len(text), step):
        part = text[start:start + CHUNK_SIZE].strip()

        if part:
            parts.append(part)

    return parts


def chunk_section(section):
    content = section["content"]

    if len(content) <= CHUNK_SIZE:
        return [content]

    paragraphs = re.split(r"\n\s*\n", content)
    chunks = []
    current_chunk = ""

    for paragraph in paragraphs:
        paragraph = paragraph.strip()

        if not paragraph:
            continue

        if len(paragraph) > CHUNK_SIZE:
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = ""

            chunks.extend(split_long_text(paragraph))
            continue

        candidate = (
            current_chunk + "\n\n" + paragraph
            if current_chunk else paragraph
        )

        if len(candidate) > CHUNK_SIZE:
            chunks.append(current_chunk.strip())

            overlap = current_chunk[-CHUNK_OVERLAP:]

            if len(overlap) + len(paragraph) <= CHUNK_SIZE:
                current_chunk = overlap + "\n\n" + paragraph
            else:
                current_chunk = paragraph
        else:
            current_chunk = candidate

    if current_chunk:
        chunks.append(current_chunk.strip())

    return chunks


def chunk_document(document):
    sections = split_into_sections(document["content"])
    chunks = []

    for section in sections:
        section_chunks = chunk_section(section)

        for content in section_chunks:
            chunks.append({
                "chunk_id": f"{document['document_name']}_{len(chunks)}",
                "document_name": document["document_name"],
                "document_type": document["document_type"],
                "file_path": document["file_path"],
                "section": section["section"],
                "content": content,
                "policy_name": document.get("policy_name"),
                "policy_version": document.get("policy_version"),
                "effective_date": document.get("effective_date"),
                "supersedes": document.get("supersedes"),
                "status": document.get("status"),
                "applicability_rule": document.get("applicability_rule")})

    return chunks


def chunk_documents(documents):
    all_chunks = []

    for document in documents:
        all_chunks.extend(chunk_document(document))

    return all_chunks


def validate_chunks(chunks):
    model = load_embedding_model()
    tokenizer = model.tokenizer
    max_tokens = model.max_seq_length

    seen_content = {}
    empty_chunks = []
    internal_duplicates = []
    cross_document_duplicates = []
    oversized_chunks = []
    character_limit_exceeded = []

    token_counts = []

    for chunk in chunks:
        chunk_id = chunk["chunk_id"]
        document_name = chunk["document_name"]
        content = chunk["content"].strip()

        if not content:
            empty_chunks.append(chunk_id)
            continue

        token_count = len(
            tokenizer(
                content,
                add_special_tokens=True,
                truncation=False
            )["input_ids"]
        )

        token_counts.append(token_count)

        if token_count > max_tokens:
            oversized_chunks.append({
                "chunk_id": chunk_id,
                "tokens": token_count
            })

        if len(content) > CHUNK_SIZE:
            character_limit_exceeded.append({
                "chunk_id": chunk_id,
                "characters": len(content)
            })

        if content in seen_content:
            original = seen_content[content]

            duplicate = {
                "chunk_id": chunk_id,
                "duplicate_of": original["chunk_id"],
                "content": content[:150]
            }

            if original["document_name"] == document_name:
                internal_duplicates.append(duplicate)
            else:
                cross_document_duplicates.append(duplicate)

        else:
            seen_content[content] = {
                "chunk_id": chunk_id,
                "document_name": document_name
            }

    return {
        "total_chunks": len(chunks),
        "max_tokens_allowed": max_tokens,
        "max_tokens_found": max(token_counts, default=0),
        "average_tokens": (
            round(sum(token_counts) / len(token_counts), 2)
            if token_counts else 0
        ),
        "empty_chunks": empty_chunks,
        "internal_duplicates": internal_duplicates,
        "cross_document_duplicates": cross_document_duplicates,
        "oversized_chunks": oversized_chunks,
        "character_limit_exceeded": character_limit_exceeded
    }
