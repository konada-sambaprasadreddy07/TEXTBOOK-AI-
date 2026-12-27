from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from starlette.concurrency import run_in_threadpool

from ..embeddings.generator import generate_embeddings, get_embedding_model_name
from ..ingestion.pdf_extractor import PDFExtractionError, extract_pdf_pages
from ..ingestion.text_chunker import chunk_pages
from ..models.document import (
    ChunkedDocument,
    EmbeddingSummary,
    ExtractedDocument,
    ExtractedPage,
    IndexingSummary,
)
from ..retrieval.vector_store import get_collection_name, upsert_chunk_vectors

router = APIRouter(prefix="/documents", tags=["documents"])

MAX_PDF_SIZE_BYTES = 20 * 1024 * 1024


async def _read_pdf_upload(file: UploadFile) -> tuple[str, bytes]:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Please upload a file with a .pdf extension.",
        )

    pdf_bytes = await file.read(MAX_PDF_SIZE_BYTES + 1)
    if len(pdf_bytes) > MAX_PDF_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="The PDF must be 20 MB or smaller.",
        )

    return file.filename, pdf_bytes


def _extract_pages(pdf_bytes: bytes) -> list[ExtractedPage]:
    try:
        return extract_pdf_pages(pdf_bytes)
    except PDFExtractionError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


def _chunk_pdf(filename: str, pdf_bytes: bytes) -> ChunkedDocument:
    pages = _extract_pages(pdf_bytes)
    book_id = str(uuid4())
    chunks = chunk_pages(pages, book_id=book_id, book_name=filename)
    return ChunkedDocument(
        filename=filename,
        book_id=book_id,
        page_count=len(pages),
        chunk_count=len(chunks),
        chunks=chunks,
    )


@router.post("/extract", response_model=ExtractedDocument)
async def extract_document(file: UploadFile = File(...)) -> ExtractedDocument:
    filename, pdf_bytes = await _read_pdf_upload(file)
    pages = _extract_pages(pdf_bytes)

    return ExtractedDocument(
        filename=filename,
        page_count=len(pages),
        pages=pages,
    )


@router.post("/chunk", response_model=ChunkedDocument)
async def chunk_document(file: UploadFile = File(...)) -> ChunkedDocument:
    filename, pdf_bytes = await _read_pdf_upload(file)
    return _chunk_pdf(filename, pdf_bytes)


@router.post("/embed", response_model=EmbeddingSummary)
async def embed_document(file: UploadFile = File(...)) -> EmbeddingSummary:
    filename, pdf_bytes = await _read_pdf_upload(file)
    chunked_document = _chunk_pdf(filename, pdf_bytes)
    model_name = get_embedding_model_name()
    vectors = await run_in_threadpool(
        generate_embeddings,
        [chunk.content for chunk in chunked_document.chunks],
        model_name,
    )

    return EmbeddingSummary(
        filename=filename,
        book_id=chunked_document.book_id,
        embedding_model=model_name,
        embedding_dimension=len(vectors[0]) if vectors else None,
        page_count=chunked_document.page_count,
        embedded_chunk_count=len(vectors),
    )


@router.post("/index", response_model=IndexingSummary)
async def index_document(file: UploadFile = File(...)) -> IndexingSummary:
    filename, pdf_bytes = await _read_pdf_upload(file)
    chunked_document = _chunk_pdf(filename, pdf_bytes)
    model_name = get_embedding_model_name()
    vectors = await run_in_threadpool(
        generate_embeddings,
        [chunk.content for chunk in chunked_document.chunks],
        model_name,
    )
    if not vectors:
        return IndexingSummary(
            filename=filename,
            book_id=chunked_document.book_id,
            collection_name=get_collection_name(),
            page_count=chunked_document.page_count,
            vector_dimension=0,
            indexed_chunk_count=0,
        )

    indexed_count = await run_in_threadpool(
        upsert_chunk_vectors,
        chunked_document.chunks,
        vectors,
        get_collection_name(),
    )
    return IndexingSummary(
        filename=filename,
        book_id=chunked_document.book_id,
        collection_name=get_collection_name(),
        page_count=chunked_document.page_count,
        vector_dimension=len(vectors[0]),
        indexed_chunk_count=indexed_count,
    )
