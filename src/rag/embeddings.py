
import os
from functools import lru_cache
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()

MODEL_NAME = os.getenv(
    "EMBEDDING_MODEL",
    "BAAI/bge-small-en-v1.5"
)

QUERY_INSTRUCTION = (
    "Represent this sentence for searching relevant passages: "
)


@lru_cache(maxsize=1)
def load_embedding_model():
    return SentenceTransformer(MODEL_NAME)


def embed_documents(texts: list[str]):
    model = load_embedding_model()

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True
    )

    return embeddings


def embed_query(query: str):
    model = load_embedding_model()

    query = QUERY_INSTRUCTION + query

    embedding = model.encode(
        [query],
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    return embedding[0]


def get_embedding_dimension():
    model = load_embedding_model()
    return model.get_embedding_dimension()