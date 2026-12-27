import os
from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from ..models.document import RetrievedChunk, TextbookChunk

DEFAULT_QDRANT_URL = "http://localhost:6333"
DEFAULT_QDRANT_COLLECTION = "textbook_chunks"

QDRANT_URL_ENV_VAR = "TEXTBOOKAI_QDRANT_URL"
QDRANT_COLLECTION_ENV_VAR = "TEXTBOOKAI_QDRANT_COLLECTION"


class CollectionNotFoundError(Exception):
    """Raised when a search requests a collection that has not been created."""


@lru_cache(maxsize=1)
def _get_client(url: str) -> QdrantClient:
    return QdrantClient(url=url)


def get_qdrant_url() -> str:
    return os.getenv(QDRANT_URL_ENV_VAR, DEFAULT_QDRANT_URL).strip()


def get_qdrant_client() -> QdrantClient:
    return _get_client(get_qdrant_url())


def get_collection_name() -> str:
    name = os.getenv(
        QDRANT_COLLECTION_ENV_VAR,
        DEFAULT_QDRANT_COLLECTION,
    ).strip()
    if not name:
        raise ValueError(f"{QDRANT_COLLECTION_ENV_VAR} cannot be empty.")
    return name


def ensure_collection(
    collection_name: str,
    vector_dimension: int,
    client: QdrantClient | None = None,
) -> None:
    if vector_dimension < 1:
        raise ValueError("vector_dimension must be greater than zero.")

    qdrant = client or get_qdrant_client()
    if qdrant.collection_exists(collection_name):
        collection = qdrant.get_collection(collection_name)
        configured_dimension = collection.config.params.vectors.size
        if configured_dimension != vector_dimension:
            raise ValueError(
                f"Collection '{collection_name}' uses {configured_dimension}-"
                f"dimensional vectors, but this model provides "
                f"{vector_dimension} dimensions."
            )
        return

    qdrant.create_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(
            size=vector_dimension,
            distance=Distance.COSINE,
        ),
    )


def upsert_chunk_vectors(
    chunks: list[TextbookChunk],
    vectors: list[list[float]],
    collection_name: str,
    client: QdrantClient | None = None,
) -> int:
    if len(chunks) != len(vectors):
        raise ValueError("Each chunk must have one matching vector.")
    if not chunks:
        return 0

    vector_dimension = len(vectors[0])
    if any(len(vector) != vector_dimension for vector in vectors):
        raise ValueError("Every vector must have the same dimension.")

    qdrant = client or get_qdrant_client()
    ensure_collection(collection_name, vector_dimension, qdrant)

    points = [
        PointStruct(
            id=chunk.chunk_id,
            vector=vector,
            payload={
                "chunk_id": chunk.chunk_id,
                "book_id": chunk.book_id,
                "book_name": chunk.book_name,
                "chapter": chunk.chapter,
                "section": chunk.section,
                "page_number": chunk.page_number,
                "content": chunk.content,
            },
        )
        for chunk, vector in zip(chunks, vectors)
    ]
    qdrant.upsert(collection_name=collection_name, points=points)
    return len(points)


def search_chunk_vectors(
    query_vector: list[float],
    collection_name: str,
    limit: int = 5,
    book_id: str | None = None,
    client: QdrantClient | None = None,
) -> list[RetrievedChunk]:
    if not query_vector:
        raise ValueError("query_vector cannot be empty.")
    if limit < 1:
        raise ValueError("limit must be greater than zero.")

    qdrant = client or get_qdrant_client()
    if not qdrant.collection_exists(collection_name):
        raise CollectionNotFoundError(
            f"Collection '{collection_name}' does not exist. Index a textbook first."
        )

    collection = qdrant.get_collection(collection_name)
    configured_dimension = collection.config.params.vectors.size
    if configured_dimension != len(query_vector):
        raise ValueError(
            f"Collection '{collection_name}' uses {configured_dimension}-"
            f"dimensional vectors, but the query model provides "
            f"{len(query_vector)} dimensions."
        )

    query_filter = None
    if book_id is not None:
        query_filter = Filter(
            must=[
                FieldCondition(
                    key="book_id",
                    match=MatchValue(value=book_id),
                )
            ]
        )

    response = qdrant.query_points(
        collection_name=collection_name,
        query=query_vector,
        query_filter=query_filter,
        limit=limit,
        with_payload=True,
    )
    results = []
    for point in response.points:
        if point.payload is None:
            raise ValueError(f"Search result '{point.id}' is missing its payload.")
        chunk = TextbookChunk.model_validate(point.payload)
        results.append(
            RetrievedChunk(
                **chunk.model_dump(),
                score=float(point.score),
            )
        )
    return results
