import unittest
from unittest.mock import Mock, patch

from backend.app.models.document import HybridRetrievedChunk
from backend.app.retrieval.reranker import rerank_chunks


class RerankerTests(unittest.TestCase):
    def test_reorders_candidates_by_cross_encoder_score(self) -> None:
        first = HybridRetrievedChunk(
            chunk_id="first",
            book_id="book-1",
            book_name="science.pdf",
            chapter=None,
            section=None,
            page_number=1,
            content="A general fact about plants.",
            score=0.03,
            semantic_score=0.6,
            keyword_score=None,
            rrf_score=0.03,
            rerank_score=0.03,
        )
        second = first.model_copy(
            update={
                "chunk_id": "second",
                "content": "Sunlight powers photosynthesis in plants.",
            }
        )
        model = Mock()
        model.predict.return_value = [0.1, 0.9]

        with patch(
            "backend.app.retrieval.reranker._load_reranker",
            return_value=model,
        ):
            results = rerank_chunks("How does sunlight help plants?", [first, second])

        self.assertEqual(results[0].chunk_id, "second")
        self.assertEqual(results[0].rerank_score, 0.9)
        self.assertEqual(results[1].score, 0.1)


if __name__ == "__main__":
    unittest.main()
