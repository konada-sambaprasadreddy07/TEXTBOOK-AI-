import os
from functools import lru_cache

from sentence_transformers import SentenceTransformer

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_MODEL_ENV_VAR = "TEXTBOOKAI_EMBEDDING_MODEL"


@lru_cache(maxsize=1)
def _load_model(model_name: str) -> SentenceTransformer:
    return SentenceTransformer(model_name)


def get_embedding_model_name() -> str:
    model_name = os.getenv(EMBEDDING_MODEL_ENV_VAR, DEFAULT_EMBEDDING_MODEL).strip()
    if not model_name:
        raise ValueError(f"{EMBEDDING_MODEL_ENV_VAR} cannot be empty.")
    return model_name


def generate_embeddings(
    texts: list[str],
    model_name: str | None = None,
) -> list[list[float]]:
    if not texts:
        return []
    if any(not text.strip() for text in texts):
        raise ValueError("Text to embed cannot be empty.")

    selected_model = (
        model_name if model_name is not None else get_embedding_model_name()
    ).strip()
    if not selected_model.strip():
        raise ValueError("The embedding model name cannot be empty.")

    vectors = _load_model(selected_model).encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return vectors.tolist()
