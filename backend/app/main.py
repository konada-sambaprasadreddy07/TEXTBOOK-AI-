import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.documents import router as documents_router
from .api.qa import router as qa_router
from .api.search import router as search_router

CORS_ORIGINS_ENV_VAR = "TEXTBOOKAI_CORS_ORIGINS"
DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def get_cors_origins() -> list[str]:
    configured_origins = os.getenv(CORS_ORIGINS_ENV_VAR)
    if configured_origins is None:
        return DEFAULT_CORS_ORIGINS.copy()

    origins = [
        origin.strip()
        for origin in configured_origins.split(",")
        if origin.strip()
    ]
    if not origins:
        raise ValueError(f"{CORS_ORIGINS_ENV_VAR} must contain at least one origin.")
    return origins


app = FastAPI(
    title="TextBookAI",
    description="A textbook question-answering API.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Accept"],
)

app.include_router(documents_router)
app.include_router(search_router)
app.include_router(qa_router)

@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
