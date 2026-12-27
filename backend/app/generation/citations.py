import re

from ..models.document import Citation, RetrievedChunk

_SOURCE_REFERENCE = re.compile(r"\[(S\d+)\]")


class CitationValidationError(Exception):
    """Raised when an answer cites a source that was not retrieved."""


def build_validated_citations(
    answer: str,
    sources: list[RetrievedChunk],
) -> list[Citation]:
    source_by_id = {
        f"S{index}": source
        for index, source in enumerate(sources, start=1)
    }
    cited_ids = list(dict.fromkeys(_SOURCE_REFERENCE.findall(answer)))
    if not cited_ids:
        raise CitationValidationError(
            "The generated answer did not cite any retrieved textbook passages."
        )

    unknown_ids = [source_id for source_id in cited_ids if source_id not in source_by_id]
    if unknown_ids:
        raise CitationValidationError(
            "The generated answer cited a passage that was not retrieved."
        )

    citations = []
    for source_id in cited_ids:
        source = source_by_id[source_id]
        if source.page_number < 1 or not source.book_name.strip():
            raise CitationValidationError(
                f"Retrieved passage {source_id} has invalid citation metadata."
            )

        label_parts = [source.book_name]
        if source.chapter:
            label_parts.append(source.chapter)
        if source.section:
            label_parts.append(source.section)
        label_parts.append(f"p. {source.page_number}")

        citations.append(
            Citation(
                source_id=source_id,
                chunk_id=source.chunk_id,
                book_id=source.book_id,
                book_name=source.book_name,
                chapter=source.chapter,
                section=source.section,
                page_number=source.page_number,
                label=", ".join(label_parts),
            )
        )
    return citations
