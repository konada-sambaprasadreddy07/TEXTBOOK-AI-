import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from backend.app.models.document import (
    SemanticSearchRequest,
    TextbookChunk,
)
from backend.app.retrieval.vector_store import (
    CollectionNotFoundError,
    search_chunk_vectors,
)


class SemanticSearchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.chunk = TextbookChunk(
            chunk_id="ac8f12d2-d64a-4467-b29e-5ff8c73ef8fc",
            book_id="book-1",
            book_name="science.pdf",
            chapter="Chapter 1",
            section="1.1 Plants",
            page_number=7,
            content="Plants make food with sunlight.",
        )
        self.client = Mock()
        self.client.collection_exists.return_value = True
        collection = Mock()
        collection.config.params.vectors.size = 384
        self.client.get_collection.return_value = collection
        self.client.query_points.return_value = SimpleNamespace(
            points=[
                SimpleNamespace(
                    id=self.chunk.chunk_id,
                    score=0.91,
                    payload=self.chunk.model_dump(),
                )
            ]
        )

    def test_returns_matching_chunk_and_page_metadata(self) -> None:
        results = search_chunk_vectors(
            [0.1] * 384,
            "textbook_chunks",
            limit=3,
            book_id="book-1",
            client=self.client,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].content, self.chunk.content)
        self.assertEqual(results[0].page_number, 7)
        self.assertEqual(results[0].score, 0.91)
        call = self.client.query_points.call_args.kwargs
        self.assertEqual(call["limit"], 3)
        self.assertEqual(call["query_filter"].must[0].key, "book_id")
        self.assertEqual(
            call["query_filter"].must[0].match.value,
            "book-1",
        )

    def test_reports_missing_collection(self) -> None:
        self.client.collection_exists.return_value = False

        with self.assertRaises(CollectionNotFoundError):
            search_chunk_vectors(
                [0.1] * 384,
                "missing_collection",
                client=self.client,
            )

    def test_rejects_query_with_incompatible_dimension(self) -> None:
        with self.assertRaises(ValueError):
            search_chunk_vectors(
                [0.1] * 10,
                "textbook_chunks",
                client=self.client,
            )
        self.client.query_points.assert_not_called()

    def test_rejects_blank_question_and_invalid_result_count(self) -> None:
        with self.assertRaises(ValueError):
            SemanticSearchRequest(query="   ")
        with self.assertRaises(ValueError):
            SemanticSearchRequest(query="plants", top_k=0)
        with self.assertRaises(ValueError):
            SemanticSearchRequest(query="plants", top_k=21)


if __name__ == "__main__":
    unittest.main()
