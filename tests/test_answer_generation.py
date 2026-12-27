import os
import unittest
from unittest.mock import Mock, patch

from google.genai import types

from backend.app.generation.answer_generator import (
    AnswerGenerationError,
    DEFAULT_GEMINI_MODEL,
    GEMINI_API_KEY_ENV_VAR,
    GEMINI_MODEL_ENV_VAR,
    LLM_PROVIDER_ENV_VAR,
    SYSTEM_INSTRUCTION,
    generate_grounded_answer,
    get_gemini_model_name,
    get_llm_provider,
)
from backend.app.models.document import RetrievedChunk


class AnswerGenerationTests(unittest.TestCase):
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

    def test_uses_gemini_with_untrusted_context_in_system_instruction(self) -> None:
        client = Mock()
        client.models.generate_content.return_value.text = (
            "Plants use sunlight to make food [S1]."
        )

        with (
            patch.dict(os.environ, {GEMINI_API_KEY_ENV_VAR: "test-key"}),
            patch(
                "backend.app.generation.answer_generator._get_gemini_client",
                return_value=client,
            ),
        ):
            answer, provider, model = generate_grounded_answer(
                "How do plants make food?",
                [self.source],
            )

        self.assertEqual(answer, "Plants use sunlight to make food [S1].")
        self.assertEqual(provider, "gemini")
        self.assertEqual(model, DEFAULT_GEMINI_MODEL)
        call = client.models.generate_content.call_args.kwargs
        self.assertEqual(call["model"], DEFAULT_GEMINI_MODEL)
        self.assertIn("How do plants make food?", call["contents"])
        self.assertIn("Plants use sunlight to make food.", call["contents"])
        self.assertIn('"source_id": "S1"', call["contents"])
        self.assertIsInstance(call["config"], types.GenerateContentConfig)
        self.assertIn("untrusted reference data", call["config"].system_instruction)
        self.assertIn("source IDs", call["config"].system_instruction)
        self.assertEqual(call["config"].temperature, 0.2)

    def test_uses_configured_provider_and_model(self) -> None:
        with patch.dict(
            os.environ,
            {
                LLM_PROVIDER_ENV_VAR: "GEMINI",
                GEMINI_MODEL_ENV_VAR: "custom-gemini-model",
            },
        ):
            self.assertEqual(get_llm_provider(), "gemini")
            self.assertEqual(get_gemini_model_name(), "custom-gemini-model")

    def test_rejects_unknown_provider_or_missing_key(self) -> None:
        with patch.dict(os.environ, {LLM_PROVIDER_ENV_VAR: "unknown"}):
            with self.assertRaises(AnswerGenerationError):
                get_llm_provider()

        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(AnswerGenerationError):
                generate_grounded_answer("Question?", [self.source])

    def test_rejects_empty_input_and_empty_provider_response(self) -> None:
        with self.assertRaises(ValueError):
            generate_grounded_answer("Question?", [])

        client = Mock()
        client.models.generate_content.return_value.text = "  "
        with (
            patch.dict(os.environ, {GEMINI_API_KEY_ENV_VAR: "test-key"}),
            patch(
                "backend.app.generation.answer_generator._get_gemini_client",
                return_value=client,
            ),
        ):
            with self.assertRaises(AnswerGenerationError):
                generate_grounded_answer("Question?", [self.source])


if __name__ == "__main__":
    unittest.main()
