
import re

from rank_bm25 import BM25Okapi


def tokenize(text):
    return re.findall(r"\b[a-zA-Z0-9]+\b", text.lower())


def build_bm25_index(chunks):
    if not chunks:
        raise ValueError("No chunks provided")

    tokenized_chunks = [
        tokenize(chunk["content"])
        for chunk in chunks
    ]

    index = BM25Okapi(tokenized_chunks)

    return index


def search_bm25(query, index, chunks, top_k=5):
    if not query.strip():
        return []

    query_tokens = tokenize(query)

    if not query_tokens:
        return []

    scores = index.get_scores(query_tokens)

    ranked_indices = scores.argsort()[::-1][:top_k]

    results = []

    for idx in ranked_indices:
        score = float(scores[idx])

        if score <= 0:
            continue

        results.append({
            **chunks[idx],
            "score": score
        })

    return results
