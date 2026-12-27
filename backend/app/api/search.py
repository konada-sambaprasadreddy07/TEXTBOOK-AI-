import httpx
from fastapi import APIRouter, HTTPException, status
from qdrant_client.http.exceptions import ApiException
from starlette.concurrency import run_in_threadpool

from ..embeddings.generator import generate_embeddings, get_embedding_model_name
from ..models.document import (
    HybridRetrievedChunk,
    HybridSearchResponse,
    RetrievedChunk,
    SemanticSearchRequest,
    SemanticSearchResponse,
)
from ..retrieval.hybrid_search import hybrid_search_chunks
from ..retrieval.vector_store import (
    CollectionNotFoundError,
    get_collection_name,
    search_chunk_vectors,
)

router = APIRouter(tags=["retrieval"])


async def retrieve_chunks(
    query: str,
    top_k: int,
    book_id: str | None,
) -> tuple[str, list[RetrievedChunk]]:
    model_name = get_embedding_model_name()
    vectors = await run_in_threadpool(
        generate_embeddings,
        [query],
        model_name,
    )
    collection_name = get_collection_name()

    try:
        results = await run_in_threadpool(
            search_chunk_vectors,
            vectors[0],
            collection_name,
            top_k,
            book_id,
        )
    except CollectionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except (ApiException, httpx.HTTPError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Qdrant is unavailable. Check that the Qdrant service is running.",
        ) from exc

    return collection_name, results


async def retrieve_hybrid_chunks(
    query: str,
    top_k: int,
    book_id: str | None,
) -> tuple[str, list[HybridRetrievedChunk]]:
    model_name = get_embedding_model_name()
    vectors = await run_in_threadpool(
        generate_embeddings,
        [query],
        model_name,
    )
    collection_name = get_collection_name()
    candidate_limit = min(top_k * 4, 80)

    try:
        results = await run_in_threadpool(
            hybrid_search_chunks,
            query,
            vectors[0],
            collection_name,
            top_k,
            book_id,
            candidate_limit,
        )
    except CollectionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except (ApiException, httpx.HTTPError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Qdrant is unavailable. Check that the Qdrant service is running.",
        ) from exc

    return collection_name, results


@router.post("/search", response_model=SemanticSearchResponse)
async def semantic_search(
    request: SemanticSearchRequest,
) -> SemanticSearchResponse:
    collection_name, results = await retrieve_chunks(
        request.query,
        request.top_k,
        request.book_id,
    )
    return SemanticSearchResponse(
        query=request.query,
        collection_name=collection_name,
        result_count=len(results),
        results=results,
    )


@router.post("/hybrid-search", response_model=HybridSearchResponse)
async def hybrid_search(
    request: SemanticSearchRequest,
) -> HybridSearchResponse:
    collection_name, results = await retrieve_hybrid_chunks(
        request.query,
        request.top_k,
        request.book_id,
    )
    return HybridSearchResponse(
        query=request.query,
        collection_name=collection_name,
        result_count=len(results),
        results=results,
    )
