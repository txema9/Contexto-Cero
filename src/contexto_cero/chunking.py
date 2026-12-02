"""Fragmentación Markdown conservando encabezados y líneas de origen."""

from __future__ import annotations

import re
from bisect import bisect_right
from dataclasses import dataclass

from contexto_cero.markdown import MarkdownDocument

_HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
_FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
_CLOSING_FENCE = re.compile(r"^\s{0,3}([`~]+)\s*$")


@dataclass(frozen=True)
class SourceChunk:
    text: str
    relative_path: str
    heading: str
    start_line: int


@dataclass(frozen=True)
class _Section:
    heading: str
    lines: tuple[tuple[int, str], ...]


def split_markdown_document(
    document: MarkdownDocument,
    *,
    chunk_size: int = 900,
    overlap: int = 120,
) -> tuple[SourceChunk, ...]:
    """Divide el texto en ventanas y conserva la ubicación de origen aproximada."""

    if chunk_size < 1:
        raise ValueError("chunk_size debe ser mayor que cero")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap debe ser mayor o igual a cero y menor que chunk_size")

    chunks: list[SourceChunk] = []
    for section in _extract_sections(document.content):
        chunks.extend(_split_section(document.relative_path, section, chunk_size, overlap))
    return tuple(chunks)


def _extract_sections(content: str) -> tuple[_Section, ...]:
    sections: list[_Section] = []
    heading_stack: list[str] = []
    section_lines: list[tuple[int, str]] = []
    in_fence = False
    fence_marker = ""
    fence_length = 0

    def finish_section() -> None:
        if any(line.strip() for _, line in section_lines):
            sections.append(_Section(" > ".join(heading_stack), tuple(section_lines)))
        section_lines.clear()

    for line_number, line in enumerate(content.splitlines(), start=1):
        fence_match = _FENCE.match(line)
        if not in_fence and fence_match:
            marker = fence_match.group(1)
            in_fence = True
            fence_marker = marker[0]
            fence_length = len(marker)
            section_lines.append((line_number, line))
            continue

        if in_fence:
            closing_match = _CLOSING_FENCE.match(line)
            if closing_match:
                marker = closing_match.group(1)
                if marker[0] == fence_marker and len(marker) >= fence_length:
                    in_fence = False
                    fence_marker = ""
                    fence_length = 0
            section_lines.append((line_number, line))
            continue

        heading_match = _HEADING.match(line)
        if heading_match:
            finish_section()
            level = len(heading_match.group(1))
            heading_stack = heading_stack[: level - 1]
            heading_stack.append(heading_match.group(2).strip())
            continue

        section_lines.append((line_number, line))

    finish_section()
    return tuple(sections)


def _split_section(
    relative_path: str,
    section: _Section,
    chunk_size: int,
    overlap: int,
) -> list[SourceChunk]:
    raw_text = "\n".join(line for _, line in section.lines)
    leading_whitespace = len(raw_text) - len(raw_text.lstrip())
    text = raw_text.strip()
    if not text:
        return []

    line_offsets: list[int] = []
    offset = 0
    for _, line in section.lines:
        line_offsets.append(offset)
        offset += len(line) + 1
    line_numbers = [line_number for line_number, _ in section.lines]

    chunks: list[SourceChunk] = []
    start = 0
    text_end = len(text)
    while start < text_end:
        target_end = min(start + chunk_size, text_end)
        end = _prefer_paragraph_end(text, start, target_end, text_end, chunk_size)
        body = text[start:end].strip()
        if body:
            source_offset = start + leading_whitespace
            line_index = max(0, bisect_right(line_offsets, source_offset) - 1)
            chunks.append(
                SourceChunk(
                    text=body,
                    relative_path=relative_path,
                    heading=section.heading,
                    start_line=line_numbers[line_index],
                )
            )

        if end >= text_end:
            break
        start = max(start + 1, end - overlap)
        # Mover el inicio al espacio próximo evita partir una palabra entre ventanas.
        while start < end and start < text_end and not text[start].isspace():
            start += 1

    return chunks


def _prefer_paragraph_end(
    text: str,
    start: int,
    target_end: int,
    text_end: int,
    chunk_size: int,
) -> int:
    if target_end == text_end:
        return target_end
    search_start = max(start + 1, target_end - chunk_size // 3)
    paragraph_end = text.rfind("\n\n", search_start, target_end)
    if paragraph_end > start:
        return paragraph_end
    word_end = text.rfind(" ", search_start, target_end)
    return word_end if word_end > start else target_end
