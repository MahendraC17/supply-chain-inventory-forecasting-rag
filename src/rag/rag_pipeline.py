
from src.rag.document_loader import load_documents
from src.rag.chunker import chunk_documents
from src.rag.bm25_retriever import build_bm25_index
from src.rag.vector_store import load_vector_store
from src.rag.hybrid_retriever import search_hybrid
from src.rag.context_builder import build_context
from src.rag.prompt_builder import (
    build_system_prompt,
    build_user_prompt
)
from src.rag.llm_client import generate_answer
from src.rag.response_formatter import format_response


def load_retrieval_components():
    documents = load_documents()
    chunks = chunk_documents(documents)

    bm25_index = build_bm25_index(chunks)

    vector_index, vector_chunks = load_vector_store()

    vector_by_id = {
        chunk["chunk_id"]: chunk["content"]
        for chunk in vector_chunks
    }

    bm25_by_id = {
        chunk["chunk_id"]: chunk["content"]
        for chunk in chunks
    }

    if vector_by_id != bm25_by_id:
        raise ValueError(
            "FAISS and BM25 are using different chunk corpora"
        )

    return {
        "vector_index": vector_index,
        "vector_chunks": vector_chunks,
        "bm25_index": bm25_index,
        "bm25_chunks": chunks
    }


def rag_pipeline(query, components=None):
    if not query or not query.strip():
        raise ValueError("Query cannot be empty")

    if components is None:
        components = load_retrieval_components()

    retrieved_chunks = search_hybrid(
        query=query,
        vector_index=components["vector_index"],
        vector_chunks=components["vector_chunks"],
        bm25_index=components["bm25_index"],
        bm25_chunks=components["bm25_chunks"]
    )

    context_data = build_context(retrieved_chunks)

    if not context_data["context"]:
        raise ValueError("No relevant context retrieved")

    system_prompt = build_system_prompt()

    user_prompt = build_user_prompt(
        query=query,
        context=context_data["context"]
    )

    llm_response = generate_answer(
        system_prompt=system_prompt,
        user_prompt=user_prompt
    )

    final_response = format_response(
        llm_response=llm_response,
        context_data=context_data,
        query=query
    )

    return final_response
