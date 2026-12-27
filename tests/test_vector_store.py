import os
import unittest
from unittest.mock import Mock, patch

from backend.app.models.document import TextbookChunk
from backend.app.retrieval.vector_store import (
    DEFAULT_QDRANT_COLLECTION,
    QDRANT_COLLECTION_ENV_VAR,
    ensure_collection,
    get_collection_name,
    upsert_chunk_vectors,
)


class VectorStoreTests(unittest.TestCase):
    def test_uses_default_collection_name(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(get_collection_name(), DEFAULT_QDRANT_COLLECTION)

    def test_creates_collection_with_cosine_distance(self) -> None:
        client = Mock()
        client.collection_exists.return_value = False

        ensure_collection("textbook_chunks", 384, client)

        client.create_collection.assert_called_once()
        call = client.create_collection.call_args
        self.assertEqual(call.kwargs["collection_name"], "textbook_chunks")
        self.assertEqual(call.kwargs["vectors_config"].size, 384)

    def test_upserts_chunk_metadata_and_vectors(self) -> None:
        chunk = TextbookChunk(
            chunk_id="ac8f12d2-d64a-4467-b29e-5ff8c73ef8fc",
            book_id="book-1",
            book_name="science.pdf",
            chapter="Chapter 1",
            section="1.1 Plants",
            page_number=7,
            content="Plants make food with sunlight.",
        )
        client = Mock()
        client.collection_exists.return_value = True
        collection = Mock()
        collection.config.params.vectors.size = 384
        client.get_collection.return_value = collection

        count = upsert_chunk_vectors(
            [chunk],
            [[0.1] * 384],
            "textbook_chunks",
            client,
        )

        self.assertEqual(count, 1)
        client.upsert.assert_called_once()
        call = client.upsert.call_args
        point = call.kwargs["points"][0]
        self.assertEqual(point.payload["page_number"], 7)
        self.assertEqual(point.payload["content"], chunk.content)
        self.assertEqual(point.payload["chapter"], "Chapter 1")

    def test_rejects_mismatched_chunk_and_vector_counts(self) -> None:
        with self.assertRaises(ValueError):
            upsert_chunk_vectors([], [[0.1] * 384], "textbook_chunks", Mock())

    def test_reads_collection_name_from_environment(self) -> None:
        with patch.dict(os.environ, {QDRANT_COLLECTION_ENV_VAR: "custom_books"}):
            self.assertEqual(get_collection_name(), "custom_books")


if __name__ == "__main__":
    unittest.main()
