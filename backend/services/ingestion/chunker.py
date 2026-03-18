"""Advanced chunking strategies: semantic splitting + sliding window."""
from typing import Optional

import structlog

from core.config import settings

logger = structlog.get_logger(__name__)

# Lazy-load spaCy to avoid slow startup on import
_nlp = None


def _get_nlp():
    """Lazy-load the spaCy English model."""
    global _nlp
    if _nlp is None:
        import spacy

        _nlp = spacy.load("en_core_web_sm")
    return _nlp


def sentence_split(text: str) -> list[str]:
    """Split text into sentences using spaCy."""
    nlp = _get_nlp()
    doc = nlp(text)
    return [sent.text.strip() for sent in doc.sents if sent.text.strip()]


def approximate_token_count(text: str) -> int:
    """Rough token estimate: whitespace-split word count."""
    return len(text.split())


def detect_section_header(line: str) -> bool:
    """Heuristic: a line is a section header if it's short and title-cased."""
    stripped = line.strip()
    return (
        len(stripped) < 100
        and stripped.istitle()
        and not stripped.endswith(".")
    )


def semantic_sliding_chunk(
    text: str,
    chunk_size: int = None,
    chunk_overlap: int = None,
) -> list[dict]:
    """
    Hybrid chunking:
    1. Split into sentences using spaCy.
    2. Build sliding-window chunks of ~chunk_size tokens.
    3. Preserve detected section headers as metadata.

    Returns list of dicts with keys: content, chunk_index, section_title.
    """
    chunk_size = chunk_size or settings.chunk_size
    chunk_overlap = chunk_overlap or settings.chunk_overlap

    sentences = sentence_split(text)
    if not sentences:
        return []

    # Detect section boundaries
    current_section: Optional[str] = None
    annotated: list[dict] = []
    for sent in sentences:
        if detect_section_header(sent):
            current_section = sent
        annotated.append({"text": sent, "section": current_section})

    chunks: list[dict] = []
    chunk_idx = 0
    i = 0

    while i < len(annotated):
        window: list[str] = []
        token_count = 0
        section_title = annotated[i]["section"]

        j = i
        while j < len(annotated) and token_count < chunk_size:
            sent_text = annotated[j]["text"]
            window.append(sent_text)
            token_count += approximate_token_count(sent_text)
            j += 1

        content = " ".join(window).strip()
        if content:
            chunks.append(
                {
                    "content": content,
                    "chunk_index": chunk_idx,
                    "section_title": section_title,
                }
            )
            chunk_idx += 1

        # Slide forward by (chunk_size - chunk_overlap) worth of sentences
        overlap_tokens = 0
        step = j - i
        while step > 0 and overlap_tokens < chunk_overlap:
            step -= 1
            overlap_tokens += approximate_token_count(annotated[i + step]["text"])
        advance = max(1, j - i - step)
        i += advance

    return chunks
