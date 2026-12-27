from pydantic import BaseModel, Field, field_validator


class ExtractedPage(BaseModel):
    page_number: int
    text: str


class ExtractedDocument(BaseModel):
    filename: str
    page_count: int
    pages: list[ExtractedPage]


class TextbookChunk(BaseModel):
    chunk_id: str
    book_id: str
    book_name: str
    chapter: str | None
    section: str | None
    page_number: int
    content: str


class ChunkedDocument(BaseModel):
    filename: str
    book_id: str
    page_count: int
    chunk_count: int
    chunks: list[TextbookChunk]


class EmbeddingSummary(BaseModel):
    filename: str
    book_id: str
    embedding_model: str
    embedding_dimension: int | None
    page_count: int
    embedded_chunk_count: int


class IndexingSummary(BaseModel):
    filename: str
    book_id: str
    collection_name: str
    page_count: int
    vector_dimension: int
    indexed_chunk_count: int


class SemanticSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    book_id: str | None = None

    @field_validator("query")
    @classmethod
    def query_must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Question cannot be blank.")
        return cleaned


class RetrievedChunk(TextbookChunk):
    score: float


class Citation(BaseModel):
    source_id: str
    chunk_id: str
    book_id: str
    book_name: str
    chapter: str | None
    section: str | None
    page_number: int = Field(ge=1)
    label: str


class SemanticSearchResponse(BaseModel):
    query: str
    collection_name: str
    result_count: int
    results: list[RetrievedChunk]


class HybridRetrievedChunk(RetrievedChunk):
    semantic_score: float | None
    keyword_score: float | None
    rrf_score: float
    rerank_score: float


class HybridSearchResponse(BaseModel):
    query: str
    collection_name: str
    result_count: int
    results: list[HybridRetrievedChunk]


class AnswerResponse(BaseModel):
    question: str
    answer: str
    provider: str
    model: str
    sources: list[RetrievedChunk]
    citations: list[Citation]
