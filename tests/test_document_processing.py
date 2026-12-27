import unittest

import pymupdf

from backend.app.ingestion.pdf_extractor import (
    PDFExtractionError,
    extract_pdf_pages,
)
from backend.app.ingestion.text_chunker import chunk_pages
from backend.app.ingestion.text_cleaner import clean_text
from backend.app.models.document import ExtractedPage


class TextCleanerTests(unittest.TestCase):
    def test_normalizes_spacing_without_joining_paragraphs(self) -> None:
        self.assertEqual(
            clean_text("  First\u00a0line  \r\n\r\nSecond   line\x00 "),
            "First line\n\nSecond line",
        )


class PDFExtractorTests(unittest.TestCase):
    def make_pdf(self) -> bytes:
        document = pymupdf.open()
        first_page = document.new_page()
        first_page.insert_text((72, 72), "First page")
        document.new_page()
        third_page = document.new_page()
        third_page.insert_text((72, 72), "Third page")
        pdf_bytes = document.tobytes()
        document.close()
        return pdf_bytes

    def test_keeps_original_page_numbers_including_blank_pages(self) -> None:
        pages = extract_pdf_pages(self.make_pdf())

        self.assertEqual([page.page_number for page in pages], [1, 2, 3])
        self.assertIn("First page", pages[0].text)
        self.assertEqual(pages[1].text, "")
        self.assertIn("Third page", pages[2].text)

    def test_rejects_non_pdf_data(self) -> None:
        with self.assertRaises(PDFExtractionError):
            extract_pdf_pages(b"not a PDF")


class TextChunkerTests(unittest.TestCase):
    def test_keeps_page_and_detected_heading_metadata(self) -> None:
        pages = [
            ExtractedPage(
                page_number=4,
                text=(
                    "Chapter 2: Light\n\n"
                    "Light travels in waves.\n\n"
                    "2.1 Reflection\n\n"
                    "A mirror reflects light."
                ),
            ),
            ExtractedPage(page_number=5, text="Light can also bend."),
        ]

        chunks = chunk_pages(pages, book_id="book-1", book_name="science.pdf")

        self.assertEqual([chunk.page_number for chunk in chunks], [4, 4, 5])
        self.assertEqual(chunks[0].chapter, "Chapter 2: Light")
        self.assertIsNone(chunks[0].section)
        self.assertEqual(chunks[1].section, "2.1 Reflection")
        self.assertEqual(chunks[2].section, "2.1 Reflection")
        self.assertEqual(chunks[2].book_id, "book-1")

    def test_respects_chunk_size_and_rejects_invalid_overlap(self) -> None:
        pages = [ExtractedPage(page_number=1, text="word " * 80)]

        chunks = chunk_pages(
            pages,
            book_id="book-1",
            book_name="science.pdf",
            max_chars=40,
            overlap_chars=8,
        )

        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk.content) <= 40 for chunk in chunks))
        with self.assertRaises(ValueError):
            chunk_pages(
                pages,
                book_id="book-1",
                book_name="science.pdf",
                max_chars=40,
                overlap_chars=40,
            )


if __name__ == "__main__":
    unittest.main()
