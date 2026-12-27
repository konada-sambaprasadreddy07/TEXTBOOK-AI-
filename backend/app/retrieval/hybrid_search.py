import re
from dataclasses import dataclass

from qdrant_client import QdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchValue
from rank_bm25 import BM25Okapi

from ..models.document import (
    HybridRetrievedChunk,
    RetrievedChunk,
    TextbookChunk,
)
from .reranker import rerank_chunks
from .vector_store import (
    CollectionNotFoundError,
    get_qdrant_client,
    search_chunk_vectors,
)

RRF_K = 60
SCROLL_PAGE_SIZE = 256
_TOKEN = re.compile(r"\w+")


@dataclass
class _FusedChunk:
    chunk: TextbookChunk | RetrievedChunk
    semantic_score: float | None = None
    keyword_score: float | None = None
    rrf_score: float = 0.0


def _tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.casefold())


def _load_keyword_corpus(
    collection_name: str,
    book_id: str | None,
    client: QdrantClient,
) -> list[TextbookChunk]:
    scroll_filter = None
    if book_id is not None:
        scroll_filter = Filter(
            must=[
                FieldCondition(
                    key="book_id",
                    match=MatchValue(value=book_id),
                )
            ]
        )

    chunks = []
    offset = None
    while True:
        records, offset = client.scroll(
            collection_name=collection_name,
            scroll_filter=scroll_filter,
            limit=SCROLL_PAGE_SIZE,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        for record in records:
            if record.payload is None:
                raise ValueError(f"Stored point '{record.id}' is missing its payload.")
            chunks.append(TextbookChunk.model_validate(record.payload))
        if offset is None:
            break
    return chunks


def _reciprocal_rank_fusion(
    semantic_results: list[RetrievedChunk],
    keyword_results: list[tuple[TextbookChunk, float]],
) -> list[HybridRetrievedChunk]:
    fused: dict[str, _FusedChunk] = {}

    for rank, result in enumerate(semantic_results, start=1):
        item = fused.setdefault(result.chunk_id, _FusedChunk(chunk=result))
        item.semantic_score = result.score
        item.rrf_score += 1 / (RRF_K + rank)

    for rank, (chunk, keyword_score) in enumerate(keyword_results, start=1):
        item = fused.setdefault(chunk.chunk_id, _FusedChunk(chunk=chunk))
        item.keyword_score = keyword_score
        item.rrf_score += 1 / (RRF_K + rank)

    results = []
    for item in fused.values():
        chunk = item.chunk
        results.append(
            HybridRetrievedChunk(
                chunk_id=chunk.chunk_id,
                book_id=chunk.book_id,
                book_name=chunk.book_name,
                chapter=chunk.chapter,
                section=chunk.section,
                page_number=chunk.page_number,
                content=chunk.content,
                score=item.rrf_score,
                semantic_score=item.semantic_score,
                keyword_score=item.keyword_score,
                rrf_score=item.rrf_score,
                rerank_score=item.rrf_score,
            )
        )
    return sorted(results, key=lambda result: result.rrf_score, reverse=True)


def hybrid_search_chunks(
    query: str,
    query_vector: list[float],
    collection_name: str,
    top_k: int,
    book_id: str | None = None,
    candidate_limit: int = 40,
    client: QdrantClient | None = None,
) -> list[HybridRetrievedChunk]:
    if not query.strip():
        raise ValueError("Question cannot be blank.")
    if not query_vector:
        raise ValueError("query_vector cannot be empty.")
    if top_k < 1 or candidate_limit < top_k:
        raise ValueError("candidate_limit must be at least top_k.")

    qdrant = client or get_qdrant_client()
    semantic_results = search_chunk_vectors(
        query_vector,
        collection_name,
        candidate_limit,
        book_id,
        qdrant,
    )
    corpus = _load_keyword_corpus(collection_name, book_id, qdrant)

    query_tokens = _tokenize(query)
    keyword_results: list[tuple[TextbookChunk, float]] = []
    keyword_chunks: list[TextbookChunk] = []
    tokenized_corpus: list[list[str]] = []
    for chunk in corpus:
        tokens = _tokenize(chunk.content)
        if tokens:
            keyword_chunks.append(chunk)
            tokenized_corpus.append(tokens)
    if query_tokens and tokenized_corpus:
        scores = BM25Okapi(tokenized_corpus).get_scores(query_tokens)
        ranked = sorted(
            (
                (chunk, float(score))
                for chunk, score in zip(keyword_chunks, scores)
                if float(score) != 0
            ),
            key=lambda item: item[1],
            reverse=True,
        )[:candidate_limit]
        keyword_results = ranked

    fused = _reciprocal_rank_fusion(semantic_results, keyword_results)
    reranked = rerank_chunks(query, fused[:candidate_limit])
    return reranked[:top_k]
