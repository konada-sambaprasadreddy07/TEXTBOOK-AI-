import os
from functools import lru_cache

from sentence_transformers import CrossEncoder

from ..models.document import HybridRetrievedChunk

DEFAULT_RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
RERANKER_MODEL_ENV_VAR = "TEXTBOOKAI_RERANKER_MODEL"


@lru_cache(maxsize=1)
def _load_reranker(model_name: str) -> CrossEncoder:
    return CrossEncoder(model_name, max_length=512)


def get_reranker_model_name() -> str:
    model_name = os.getenv(
        RERANKER_MODEL_ENV_VAR,
        DEFAULT_RERANKER_MODEL,
    ).strip()
    if not model_name:
        raise ValueError(f"{RERANKER_MODEL_ENV_VAR} cannot be empty.")
    return model_name


def rerank_chunks(
    query: str,
    candidates: list[HybridRetrievedChunk],
    model_name: str | None = None,
) -> list[HybridRetrievedChunk]:
    if not candidates:
        return []

    selected_model = (
        model_name if model_name is not None else get_reranker_model_name()
    ).strip()
    if not selected_model:
        raise ValueError("The reranker model name cannot be empty.")

    pairs = [(query, candidate.content) for candidate in candidates]
    scores = _load_reranker(selected_model).predict(
        pairs,
        show_progress_bar=False,
    )
    if len(scores) != len(candidates):
        raise ValueError("The reranker must return one score for each candidate.")
    reranked = [
        candidate.model_copy(
            update={
                "score": float(score),
                "rerank_score": float(score),
            }
        )
        for candidate, score in zip(candidates, scores)
    ]
    return sorted(reranked, key=lambda candidate: candidate.rerank_score, reverse=True)
