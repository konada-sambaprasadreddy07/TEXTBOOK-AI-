import unittest
from types import SimpleNamespace
from unittest.mock import patch

from backend.app.models.document import RetrievedChunk, TextbookChunk
from backend.app.retrieval.hybrid_search import (
    _reciprocal_rank_fusion,
    hybrid_search_chunks,
)


def make_chunk(chunk_id: str, content: str) -> TextbookChunk:
    return TextbookChunk(
        chunk_id=chunk_id,
        book_id="book-1",
        book_name="science.pdf",
        chapter="Chapter 1",
        section=None,
        page_number=1,
        content=content,
    )


class HybridSearchTests(unittest.TestCase):
    def test_rrf_combines_semantic_and_keyword_rankings(self) -> None:
        shared = make_chunk("shared", "Plants use light.")
        semantic_only = RetrievedChunk(
            **make_chunk("semantic", "Plant cells contain chlorophyll.").model_dump(),
            score=0.8,
        )
        semantic_shared = RetrievedChunk(
            **shared.model_dump(),
            score=0.7,
        )

        fused = _reciprocal_rank_fusion(
            [semantic_only, semantic_shared],
            [(shared, 4.1)],
        )

        self.assertEqual(fused[0].chunk_id, "shared")
        self.assertEqual(fused[0].semantic_score, 0.7)
        self.assertEqual(fused[0].keyword_score, 4.1)
        self.assertGreater(fused[0].rrf_score, fused[1].rrf_score)

    def test_search_combines_keyword_candidates_and_reranks(self) -> None:
        semantic_chunk = make_chunk("semantic", "Plants contain chlorophyll.")
        keyword_chunk = make_chunk("keyword", "Photosynthesis uses sunlight.")
        other_chunk = make_chunk("other", "Roots take in water from soil.")
        client = SimpleNamespace(
            scroll=lambda **kwargs: (
                [
                    SimpleNamespace(
                        id=semantic_chunk.chunk_id,
                        payload=semantic_chunk.model_dump(),
                    ),
                    SimpleNamespace(
                        id=keyword_chunk.chunk_id,
                        payload=keyword_chunk.model_dump(),
                    ),
                    SimpleNamespace(
                        id=other_chunk.chunk_id,
                        payload=other_chunk.model_dump(),
                    ),
                ],
                None,
            )
        )
        semantic_result = RetrievedChunk(
            **semantic_chunk.model_dump(),
            score=0.88,
        )

        with (
            patch(
                "backend.app.retrieval.hybrid_search.search_chunk_vectors",
                return_value=[semantic_result],
            ),
            patch(
                "backend.app.retrieval.hybrid_search.rerank_chunks",
                side_effect=lambda query, candidates: candidates,
            ) as rerank,
        ):
            results = hybrid_search_chunks(
                "sunlight",
                [0.1, 0.2],
                "textbook_chunks",
                top_k=2,
                candidate_limit=4,
                client=client,
            )

        self.assertEqual(len(results), 2)
        results_by_id = {result.chunk_id: result for result in results}
        self.assertEqual(set(results_by_id), {"keyword", "semantic"})
        self.assertIsNotNone(results_by_id["keyword"].keyword_score)
        self.assertEqual(results_by_id["semantic"].semantic_score, 0.88)
        rerank.assert_called_once()


if __name__ == "__main__":
    unittest.main()
