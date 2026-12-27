import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class EvaluationError(Exception):
    """Raised when evaluation data or a retrieval response is invalid."""


@dataclass(frozen=True)
class EvaluationCase:
    question: str
    book_name: str
    relevant_pages: frozenset[int]
    book_id: str | None = None


@dataclass(frozen=True)
class EvaluationDataset:
    top_k: int
    cases: list[EvaluationCase]


def parse_dataset(data: Any) -> EvaluationDataset:
    if not isinstance(data, dict):
        raise EvaluationError("The evaluation file must contain a JSON object.")

    top_k = data.get("top_k", 5)
    if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 20:
        raise EvaluationError("'top_k' must be an integer from 1 to 20.")

    raw_cases = data.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise EvaluationError(
            "'cases' must contain at least one question with known relevant pages."
        )

    cases = []
    for index, raw_case in enumerate(raw_cases, start=1):
        prefix = f"Case {index}"
        if not isinstance(raw_case, dict):
            raise EvaluationError(f"{prefix} must be a JSON object.")

        question = raw_case.get("question")
        if not isinstance(question, str) or not question.strip():
            raise EvaluationError(f"{prefix} needs a non-empty 'question'.")
        if len(question.strip()) > 2000:
            raise EvaluationError(f"{prefix} question must be 2000 characters or fewer.")

        book_name = raw_case.get("book_name")
        if not isinstance(book_name, str) or not book_name.strip():
            raise EvaluationError(f"{prefix} needs a non-empty 'book_name'.")

        raw_pages = raw_case.get("relevant_pages")
        if not isinstance(raw_pages, list) or not raw_pages:
            raise EvaluationError(f"{prefix} needs at least one 'relevant_pages' entry.")
        if any(
            isinstance(page, bool) or not isinstance(page, int) or page < 1
            for page in raw_pages
        ):
            raise EvaluationError(
                f"{prefix} relevant pages must be positive page numbers."
            )

        book_id = raw_case.get("book_id")
        if book_id is not None and (
            not isinstance(book_id, str) or not book_id.strip()
        ):
            raise EvaluationError(f"{prefix} 'book_id' must be a non-empty string.")

        cases.append(
            EvaluationCase(
                question=question.strip(),
                book_name=book_name.strip(),
                relevant_pages=frozenset(raw_pages),
                book_id=book_id.strip() if book_id else None,
            )
        )

    return EvaluationDataset(top_k=top_k, cases=cases)


def load_dataset(path: Path) -> EvaluationDataset:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise EvaluationError(f"Could not read evaluation file '{path}': {exc}") from exc
    except json.JSONDecodeError as exc:
        raise EvaluationError(
            f"Evaluation file '{path}' is not valid JSON: {exc}"
        ) from exc
    return parse_dataset(data)


def score_retrieval(
    results: list[dict[str, Any]],
    case: EvaluationCase,
    top_k: int,
) -> dict[str, Any]:
    if top_k < 1:
        raise EvaluationError("'top_k' must be greater than zero.")

    retrieved_pages = []
    seen_pages = set()
    for index, result in enumerate(results[:top_k], start=1):
        book_name = result.get("book_name")
        page_number = result.get("page_number")
        if not isinstance(book_name, str):
            raise EvaluationError(f"Retrieved result {index} has no valid book_name.")
        if (
            isinstance(page_number, bool)
            or not isinstance(page_number, int)
            or page_number < 1
        ):
            raise EvaluationError(
                f"Retrieved result {index} has no valid page_number."
            )

        page_key = (book_name, page_number)
        if page_key not in seen_pages:
            seen_pages.add(page_key)
            retrieved_pages.append(page_key)

    relevant_ranks = [
        rank
        for rank, (book_name, page_number) in enumerate(retrieved_pages, start=1)
        if book_name == case.book_name and page_number in case.relevant_pages
    ]
    relevant_retrieved = len(relevant_ranks)
    return {
        "hit": int(bool(relevant_ranks)),
        "precision_at_k": relevant_retrieved / top_k,
        "recall_at_k": relevant_retrieved / len(case.relevant_pages),
        "reciprocal_rank": 1 / relevant_ranks[0] if relevant_ranks else 0.0,
        "retrieved_pages": [
            {"book_name": book_name, "page_number": page_number}
            for book_name, page_number in retrieved_pages
        ],
    }


def retrieve_case(
    endpoint: str,
    case: EvaluationCase,
    top_k: int,
) -> list[dict[str, Any]]:
    payload: dict[str, Any] = {"query": case.question, "top_k": top_k}
    if case.book_id:
        payload["book_id"] = case.book_id

    request = Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=90) as response:
            body = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise EvaluationError(
            f"Retrieval API returned HTTP {exc.code}: {detail}"
        ) from exc
    except URLError as exc:
        raise EvaluationError(f"Could not reach retrieval API: {exc.reason}") from exc
    except (TimeoutError, OSError) as exc:
        raise EvaluationError(f"Retrieval API request failed: {exc}") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvaluationError("Retrieval API returned invalid JSON.") from exc

    if not isinstance(body, dict) or not isinstance(body.get("results"), list):
        raise EvaluationError("Retrieval API response must contain a results list.")
    if not all(isinstance(result, dict) for result in body["results"]):
        raise EvaluationError("Retrieval API results must be JSON objects.")
    return body["results"]


def evaluate_dataset(
    endpoint: str,
    dataset: EvaluationDataset,
) -> dict[str, Any]:
    case_results = []
    for case in dataset.cases:
        scores = score_retrieval(
            retrieve_case(endpoint, case, dataset.top_k),
            case,
            dataset.top_k,
        )
        case_results.append(
            {
                "question": case.question,
                "book_name": case.book_name,
                "relevant_pages": sorted(case.relevant_pages),
                **scores,
            }
        )

    case_count = len(case_results)
    return {
        "endpoint": endpoint,
        "top_k": dataset.top_k,
        "case_count": case_count,
        "hit_rate_at_k": sum(result["hit"] for result in case_results) / case_count,
        "mean_precision_at_k": sum(
            result["precision_at_k"] for result in case_results
        )
        / case_count,
        "mean_recall_at_k": sum(
            result["recall_at_k"] for result in case_results
        )
        / case_count,
        "mean_reciprocal_rank": sum(
            result["reciprocal_rank"] for result in case_results
        )
        / case_count,
        "cases": case_results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Measure how well hybrid search retrieves known textbook pages."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("evaluation/cases.json"),
        help="JSON file containing questions and their known relevant pages.",
    )
    parser.add_argument(
        "--endpoint",
        default="http://127.0.0.1:8001/hybrid-search",
        help="Full URL of the TextBookAI hybrid-search endpoint.",
    )
    args = parser.parse_args()

    try:
        report = evaluate_dataset(args.endpoint, load_dataset(args.dataset))
    except EvaluationError as exc:
        print(f"Evaluation failed: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
