import os
import unittest
from unittest.mock import Mock, patch

from backend.app.embeddings.generator import (
    DEFAULT_EMBEDDING_MODEL,
    EMBEDDING_MODEL_ENV_VAR,
    generate_embeddings,
    get_embedding_model_name,
)


class FakeVectors(list):
    def tolist(self) -> list[list[float]]:
        return list(self)


class EmbeddingGeneratorTests(unittest.TestCase):
    def test_uses_configured_model_and_normalized_batch_encoding(self) -> None:
        model = Mock()
        model.encode.return_value = FakeVectors([[0.6, 0.8], [0.8, 0.6]])

        with patch(
            "backend.app.embeddings.generator._load_model",
            return_value=model,
        ) as load_model:
            vectors = generate_embeddings(["first passage", "second passage"])

        load_model.assert_called_once_with(DEFAULT_EMBEDDING_MODEL)
        model.encode.assert_called_once_with(
            ["first passage", "second passage"],
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        self.assertEqual(vectors, [[0.6, 0.8], [0.8, 0.6]])

    def test_reads_model_name_from_environment(self) -> None:
        with patch.dict(os.environ, {EMBEDDING_MODEL_ENV_VAR: "custom/model"}):
            self.assertEqual(get_embedding_model_name(), "custom/model")

    def test_empty_input_returns_no_vectors(self) -> None:
        with patch("backend.app.embeddings.generator._load_model") as load_model:
            self.assertEqual(generate_embeddings([]), [])
        load_model.assert_not_called()

    def test_rejects_blank_passages(self) -> None:
        with self.assertRaises(ValueError):
            generate_embeddings(["useful passage", "   "])


if __name__ == "__main__":
    unittest.main()
