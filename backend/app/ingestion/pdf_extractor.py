import pymupdf

from ..models.document import ExtractedPage
from .text_cleaner import clean_text


class PDFExtractionError(Exception):
    """Raised when an uploaded file cannot be read as a supported PDF."""


def extract_pdf_pages(pdf_bytes: bytes) -> list[ExtractedPage]:
    if b"%PDF-" not in pdf_bytes[:1024]:
        raise PDFExtractionError("The uploaded file is not a valid PDF.")

    try:
        document = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except (pymupdf.FileDataError, ValueError) as exc:
        raise PDFExtractionError(
            "The PDF could not be opened. It may be damaged or invalid."
        ) from exc

    try:
        if document.needs_pass:
            raise PDFExtractionError("Password-protected PDFs are not supported yet.")

        return [
            ExtractedPage(
                page_number=page_number,
                text=clean_text(page.get_text("text")),
            )
            for page_number, page in enumerate(document, start=1)
        ]
    finally:
        document.close()
