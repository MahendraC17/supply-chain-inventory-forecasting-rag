
import os
import re

from dotenv import load_dotenv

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
                "applicability_rule": document.get("applicability_rule")
            })

    return chunks


def chunk_documents(documents):
    all_chunks = []

    for document in documents:
        all_chunks.extend(chunk_document(document))

    return all_chunks
