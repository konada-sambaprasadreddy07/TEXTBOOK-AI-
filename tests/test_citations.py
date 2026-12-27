import unittest

from backend.app.generation.citations import (
    CitationValidationError,
    build_validated_citations,
)
from backend.app.models.document import RetrievedChunk


class CitationValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.source = RetrievedChunk(
            chunk_id="ac8f12d2-d64a-4467-b29e-5ff8c73ef8fc",
            book_id="book-1",
            book_name="science.pdf",
            chapter="Chapter 1",
            section="1.1 Plants",
            page_number=7,
            content="Plants use sunlight to make food.",
            score=0.91,
        )

    def test_maps_answer_source_reference_to_real_page_metadata(self) -> None:
        citations = build_validated_citations(
            "Plants use sunlight [S1].",
            [self.source],
        )

        self.assertEqual(len(citations), 1)
        self.assertEqual(citations[0].source_id, "S1")
        self.assertEqual(citations[0].page_number, 7)
        self.assertEqual(citations[0].book_name, "science.pdf")

    def test_rejects_missing_or_unknown_source_references(self) -> None:
        with self.assertRaises(CitationValidationError):
            build_validated_citations("Plants use sunlight.", [self.source])
        with self.assertRaises(CitationValidationError):
            build_validated_citations("Plants use sunlight [S2].", [self.source])


if __name__ == "__main__":
    unittest.main()
