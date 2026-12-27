import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from backend.app.api.qa import NO_CONTEXT_ANSWER, ask_question
from backend.app.models.document import RetrievedChunk, SemanticSearchRequest


class AskQuestionApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.request = SemanticSearchRequest(query="How do plants make food?")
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

    def test_returns_not_enough_information_without_calling_gemini(self) -> None:
        with (
            patch(
                "backend.app.api.qa.retrieve_hybrid_chunks",
                new=AsyncMock(return_value=("textbook_chunks", [])),
            ),
            patch(
                "backend.app.api.qa.generate_grounded_answer",
            ) as generate_answer,
        ):
            response = asyncio.run(ask_question(self.request))

        self.assertEqual(response.answer, NO_CONTEXT_ANSWER)
        self.assertEqual(response.sources, [])
        generate_answer.assert_not_called()

    def test_returns_generated_answer_and_retrieved_sources(self) -> None:
        with (
            patch(
                "backend.app.api.qa.retrieve_hybrid_chunks",
                new=AsyncMock(return_value=("textbook_chunks", [self.source])),
            ),
            patch(
                "backend.app.api.qa.generate_grounded_answer",
                return_value=("Plants use sunlight [S1].", "gemini", "model-name"),
            ),
        ):
            response = asyncio.run(ask_question(self.request))

        self.assertEqual(response.answer, "Plants use sunlight [S1].")
        self.assertEqual(response.provider, "gemini")
        self.assertEqual(response.sources[0].page_number, 7)
        self.assertEqual(
            response.citations[0].label,
            "science.pdf, Chapter 1, 1.1 Plants, p. 7",
        )


if __name__ == "__main__":
    unittest.main()
