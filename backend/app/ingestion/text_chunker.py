import re
from uuid import uuid4

from ..models.document import ExtractedPage, TextbookChunk

_CHAPTER_HEADING = re.compile(
    r"^(?:chapter|unit|part)\s+[\w.-]+(?:\s*[:.-]\s*.*|\s+.*)?$",
    re.IGNORECASE,
)
_SECTION_HEADING = re.compile(
    r"^(?:section\s+[\w.-]+(?:\s*[:.-]\s*.*|\s+.*)?|\d+(?:\.\d+)+[.)]?\s+\S.*)$",
    re.IGNORECASE,
)


def _heading_type(line: str) -> str | None:
    if _CHAPTER_HEADING.fullmatch(line):
        return "chapter"
    if _SECTION_HEADING.fullmatch(line):
        return "section"
    return None


def _page_blocks(
    page: ExtractedPage,
    chapter: str | None,
    section: str | None,
) -> tuple[list[tuple[str | None, str | None, str]], str | None, str | None]:
    blocks: list[tuple[str | None, str | None, str]] = []
    heading_lines: list[str] = []
    paragraph_lines: list[str] = []

    def flush_block() -> None:
        content_parts = []
        if heading_lines:
            content_parts.append("\n".join(heading_lines))
        if paragraph_lines:
            content_parts.append(" ".join(paragraph_lines))
        content = "\n".join(content_parts).strip()
        if content:
            blocks.append((chapter, section, content))
        heading_lines.clear()
        paragraph_lines.clear()

    for raw_line in page.text.splitlines():
        line = raw_line.strip()
        if not line:
            if paragraph_lines:
                flush_block()
            continue

        heading = _heading_type(line)
        if heading:
            if paragraph_lines:
                flush_block()
            if heading == "chapter":
                chapter = line
                section = None
            else:
                section = line
            heading_lines.append(line)
        else:
            paragraph_lines.append(line)

    if paragraph_lines or heading_lines:
        flush_block()

    return blocks, chapter, section


def _split_text(text: str, max_chars: int, overlap_chars: int) -> list[str]:
    chunks: list[str] = []
    start = 0

    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            boundary = max(
                text.rfind(" ", start, end),
                text.rfind("\n", start, end),
            )
            if boundary > start + max_chars // 2:
                end = boundary

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break

        start = max(start + 1, end - overlap_chars)
        if overlap_chars:
            next_space = text.find(" ", start, end)
            next_newline = text.find("\n", start, end)
            boundaries = [
                position
                for position in (next_space, next_newline)
                if position >= 0
            ]
            if boundaries:
                start = min(boundaries) + 1

    return chunks


def chunk_pages(
    pages: list[ExtractedPage],
    book_id: str,
    book_name: str,
    max_chars: int = 1000,
    overlap_chars: int = 150,
) -> list[TextbookChunk]:
    if max_chars < 1:
        raise ValueError("max_chars must be greater than zero.")
    if overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError("overlap_chars must be between zero and max_chars - 1.")

    chunks: list[TextbookChunk] = []
    chapter = None
    section = None

    for page in pages:
        blocks, chapter, section = _page_blocks(page, chapter, section)
        groups: list[tuple[str | None, str | None, list[str]]] = []

        for block_chapter, block_section, content in blocks:
            if (
                groups
                and groups[-1][0] == block_chapter
                and groups[-1][1] == block_section
            ):
                groups[-1][2].append(content)
            else:
                groups.append((block_chapter, block_section, [content]))

        for group_chapter, group_section, group_content in groups:
            page_text = "\n\n".join(group_content)
            for content in _split_text(page_text, max_chars, overlap_chars):
                chunks.append(
                    TextbookChunk(
                        chunk_id=str(uuid4()),
                        book_id=book_id,
                        book_name=book_name,
                        chapter=group_chapter,
                        section=group_section,
                        page_number=page.page_number,
                        content=content,
                    )
                )

    return chunks
