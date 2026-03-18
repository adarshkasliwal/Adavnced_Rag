"""Context assembly: builds the final prompt with sources and chat history."""
from typing import Any
from uuid import UUID

import structlog

from services.llm.provider import chat_completion
from services.llm.prompt_templates import (
    COMPRESSION_PROMPT_TEMPLATE,
    RAG_PROMPT_TEMPLATE,
    SYSTEM_PROMPT,
)

logger = structlog.get_logger(__name__)


async def compress_chunk(query: str, content: str) -> str:
    """
    Contextual compression: extract only the relevant sentences from a chunk.
    Falls back to original content on any error.
    """
    try:
        prompt = COMPRESSION_PROMPT_TEMPLATE.format(query=query, passage=content)
        compressed = await chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=400,
            temperature=0.0,
        )
        return compressed if compressed.strip() else content
    except Exception as exc:
        logger.warning("Compression failed, using original", error=str(exc))
        return content


def format_sources(chunks: list[dict[str, Any]]) -> tuple[str, list[dict]]:
    """
    Build the context string and source citation list from reranked chunks.

    Returns:
        (context_text, source_list)
    """
    context_parts: list[str] = []
    sources: list[dict] = []

    for i, chunk in enumerate(chunks, start=1):
        filename = chunk.get("filename", "unknown")
        page_number = chunk.get("page_number", 0)
        content = chunk.get("content", "")
        chunk_id = str(chunk.get("id", ""))
        doc_id = str(chunk.get("document_id", ""))

        context_parts.append(
            f"[Source {i}: {filename}, page {page_number}]\n{content}"
        )
        sources.append(
            {
                "filename": filename,
                "page_number": page_number,
                "excerpt": content[:300] + ("..." if len(content) > 300 else ""),
                "document_id": doc_id,
                "chunk_id": chunk_id,
            }
        )

    return "\n\n---\n\n".join(context_parts), sources


def format_image_context(image_results: list[dict[str, Any]]) -> str:
    """Build context text from image captions."""
    if not image_results:
        return ""
    parts = []
    for img in image_results:
        caption = img.get("caption") or ""
        filename = img.get("filename", "")
        page = img.get("page_number", 0)
        if caption:
            parts.append(f"[Image from {filename}, page {page}]: {caption}")
    return "\n".join(parts)


def format_history(history: list[dict]) -> str:
    """Format the last 6 turns of chat history for the prompt."""
    recent = history[-6:] if len(history) > 6 else history
    return "\n".join(
        f"{turn['role'].capitalize()}: {turn['content']}" for turn in recent
    )


async def build_context(
    query: str,
    chunks: list[dict[str, Any]],
    image_results: list[dict[str, Any]],
    history: list[dict],
    compress: bool = True,
) -> tuple[str, list[dict]]:
    """
    Assemble the final context string and source list.

    Steps:
    1. Optionally compress each chunk to relevant sentences.
    2. Format chunks as numbered sources.
    3. Append image captions.
    4. Return assembled context and source list.
    """
    # Compress each chunk (can be parallelised)
    if compress and chunks:
        import asyncio

        compressed_contents = await asyncio.gather(
            *[compress_chunk(query, c["content"]) for c in chunks]
        )
        for chunk, compressed in zip(chunks, compressed_contents):
            chunk["content"] = compressed

    context_text, sources = format_sources(chunks)
    image_context = format_image_context(image_results)
    if image_context:
        context_text += f"\n\n## Image Context\n{image_context}"

    return context_text, sources


def build_final_prompt(
    query: str,
    context: str,
    history: list[dict],
) -> list[dict]:
    """Build the message list for the final LLM generation call."""
    history_text = format_history(history)
    prompt = RAG_PROMPT_TEMPLATE.format(
        system=SYSTEM_PROMPT,
        context=context,
        history=history_text,
        query=query,
    )
    return [{"role": "user", "content": prompt}]
