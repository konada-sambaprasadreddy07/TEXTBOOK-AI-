from fastapi import APIRouter, HTTPException, status
from starlette.concurrency import run_in_threadpool

from ..generation.answer_generator import (
    AnswerGenerationError,
    generate_grounded_answer,
    get_gemini_model_name,
    get_llm_provider,
)
from ..generation.citations import (
    CitationValidationError,
    build_validated_citations,
)
from ..models.document import AnswerResponse, SemanticSearchRequest
from .search import retrieve_hybrid_chunks

router = APIRouter(tags=["question answering"])

NO_CONTEXT_ANSWER = (
    "I couldn't find enough information in the uploaded textbook passages "
    "to answer that question."
)


@router.post("/ask", response_model=AnswerResponse)
async def ask_question(request: SemanticSearchRequest) -> AnswerResponse:
    _, sources = await retrieve_hybrid_chunks(
        request.query,
        request.top_k,
        request.book_id,
    )
    try:
        provider = get_llm_provider()
        model_name = get_gemini_model_name()
    except AnswerGenerationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    if not sources:
        return AnswerResponse(
            question=request.query,
            answer=NO_CONTEXT_ANSWER,
            provider=provider,
            model=model_name,
            sources=[],
            citations=[],
        )

    try:
        answer, provider, model_name = await run_in_threadpool(
            generate_grounded_answer,
            request.query,
            sources,
        )
    except AnswerGenerationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    try:
        citations = build_validated_citations(answer, sources)
    except CitationValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return AnswerResponse(
        question=request.query,
        answer=answer,
        provider=provider,
        model=model_name,
        sources=sources,
        citations=citations,
    )
