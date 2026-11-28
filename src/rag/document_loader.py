
import re
from pathlib import Path
from datetime import datetime

KNOWLEDGE_BASE_DIR = Path("data/knowledge_base")


def parse_date(value):
    if not value:
        return None

    for date_format in ("%d %B %Y", "%d %b %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value.strip(), date_format).date().isoformat()
        except ValueError:
            continue

    return None


def extract_policy_metadata(content):
    metadata = {
        "policy_name": None,
        "policy_version": None,
        "effective_date": None,
        "supersedes": None,
        "status": "unspecified",
        "applicability_rule": None
    }

    title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)

    if title_match:
        metadata["policy_name"] = re.sub(
            r"^NorthStar Home & Living\s*[—–-]\s*",
            "",
            title_match.group(1).strip()
        )

    version_match = re.search(
        r"\*\*Version:\*\*\s*([^|\n]+)",
        content,
        re.IGNORECASE
    )

    if version_match:
        metadata["policy_version"] = version_match.group(1).strip()

    effective_match = re.search(
        r"\*\*Effective(?: date)?:\*\*\s*([^|\n]+)",
        content,
        re.IGNORECASE
    )

    if effective_match:
        metadata["effective_date"] = parse_date(
            effective_match.group(1)
        )

    supersedes_match = re.search(
        r"\*\*Supersedes:\*\*\s*([^|\n]+)",
        content,
        re.IGNORECASE
    )

    if supersedes_match:
        metadata["supersedes"] = supersedes_match.group(1).strip()

    status_match = re.search(
        r"\*\*Status:\*\*\s*([^|\n]+)",
        content,
        re.IGNORECASE
    )

    if status_match:
        status = status_match.group(1).strip()
        metadata["status"] = (
            "superseded" if "superseded" in status.lower() else status
        )
    elif re.search(r"\*\*Supersedes:\*\*", content, re.IGNORECASE):
        metadata["status"] = "unspecified"

    scope_match = re.search(
        r"^##\s*1\.\s*Scope\s*\n(.*?)(?=^##\s|\Z)",
        content,
        re.MULTILINE | re.DOTALL | re.IGNORECASE
    )

    if scope_match:
        metadata["applicability_rule"] = scope_match.group(1).strip()

    return metadata


def load_documents():
    documents = []

    for file_path in KNOWLEDGE_BASE_DIR.rglob("*.md"):
        content = file_path.read_text(encoding="utf-8").strip()

        if not content:
            continue

        document_type = (
            "product" if file_path.parent.name == "products" else "policy"
        )

        document = {
            "document_name": file_path.stem,
            "document_type": document_type,
            "file_path": str(file_path),
            "content": content
        }

        if document_type == "policy":
            document.update(extract_policy_metadata(content))
        else:
            document.update({
                "policy_name": None,
                "policy_version": None,
                "effective_date": None,
                "supersedes": None,
                "status": None,
                "applicability_rule": None
            })

        documents.append(document)

    return documents
