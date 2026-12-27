import json
import unittest
from unittest.mock import patch

from evaluation.evaluate_retrieval import (
    EvaluationCase,
    EvaluationError,
    parse_dataset,
    retrieve_case,
    score_retrieval,
)


class RetrievalEvaluationTests(unittest.TestCase):
    def test_scores_unique_relevant_pages_and_first_relevant_rank(self) -> None:
        case = EvaluationCase(
            question="How do plants make food?",
            book_name="science.pdf",
            relevant_pages=frozenset({7, 9}),
        )

        scores = score_retrieval(
            [
                {"book_name": "science.pdf", "page_number": 8},
                {"book_name": "science.pdf", "page_number": 7},
                {"book_name": "science.pdf", "page_number": 7},
                {"book_name": "history.pdf", "page_number": 9},
                {"book_name": "science.pdf", "page_number": 9},
            ],
            case,
            5,
        )

        self.assertEqual(scores["hit"], 1)
        self.assertAlmostEqual(scores["precision_at_k"], 2 / 5)
        self.assertEqual(scores["recall_at_k"], 1.0)
        self.assertEqual(scores["reciprocal_rank"], 0.5)

    def test_scores_zero_when_no_expected_page_is_retrieved(self) -> None:
        case = EvaluationCase(
            question="How do plants make food?",
            book_name="science.pdf",
            relevant_pages=frozenset({7}),
        )

        scores = score_retrieval(
            [{"book_name": "science.pdf", "page_number": 8}],
            case,
            5,
        )

        self.assertEqual(scores["hit"], 0)
        self.assertEqual(scores["recall_at_k"], 0.0)
        self.assertEqual(scores["reciprocal_rank"], 0.0)

    def test_rejects_invalid_or_empty_gold_cases(self) -> None:
        with self.assertRaises(EvaluationError):
            parse_dataset({"cases": []})
        with self.assertRaises(EvaluationError):
            parse_dataset(
                {
                    "cases": [
                        {
                            "question": "Question",
                            "book_name": "science.pdf",
                            "relevant_pages": [0],
                        }
                    ]
                }
            )

    def test_sends_book_filter_and_parses_hybrid_search_results(self) -> None:
        case = EvaluationCase(
            question="How do plants make food?",
            book_name="science.pdf",
            relevant_pages=frozenset({7}),
            book_id="book-1",
        )

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return None

            def read(self):
                return b'{"results":[{"book_name":"science.pdf","page_number":7}]}'

        with patch(
            "evaluation.evaluate_retrieval.urlopen",
            return_value=FakeResponse(),
        ) as open_url:
            results = retrieve_case(
                "http://127.0.0.1:8001/hybrid-search",
                case,
                5,
            )

        request = open_url.call_args.args[0]
        self.assertEqual(
            json.loads(request.data),
            {"query": case.question, "top_k": 5, "book_id": "book-1"},
        )
        self.assertEqual(results[0]["page_number"], 7)


if __name__ == "__main__":
    unittest.main()
