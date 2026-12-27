import os
import unittest
from unittest.mock import patch

from backend.app.main import get_cors_origins


class CorsConfigurationTests(unittest.TestCase):
    def test_uses_development_origins_when_no_environment_value_is_set(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                get_cors_origins(),
                ["http://localhost:5173", "http://127.0.0.1:5173"],
            )

    def test_reads_and_trims_comma_separated_origins(self) -> None:
        with patch.dict(
            os.environ,
            {
                "TEXTBOOKAI_CORS_ORIGINS": (
                    " https://study.example, http://localhost:5174 "
                )
            },
            clear=True,
        ):
            self.assertEqual(
                get_cors_origins(),
                ["https://study.example", "http://localhost:5174"],
            )

    def test_rejects_an_empty_configured_origin_list(self) -> None:
        with patch.dict(
            os.environ,
            {"TEXTBOOKAI_CORS_ORIGINS": " , "},
            clear=True,
        ):
            with self.assertRaisesRegex(
                ValueError,
                "TEXTBOOKAI_CORS_ORIGINS must contain at least one origin",
            ):
                get_cors_origins()


if __name__ == "__main__":
    unittest.main()
