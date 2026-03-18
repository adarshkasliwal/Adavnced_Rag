"""Cross-encoder re-ranking using sentence-transformers."""
from functools import lru_cache
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"


@lru_cache(maxsize=1)
def _get_cross_encoder():
    """Lazy-load the cross-encoder model (cached after first load)."""
    from sentence_transformers import CrossEncoder

    logger.info("Loading cross-encoder model", model=RERANKER_MODEL)
    return CrossEncoder(RERANKER_MODEL)


async def rerank(
    query: str,
    chunks: list[dict[str, Any]],
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """
    Re-rank a list of retrieved chunks using a cross-encoder.

    Scores each (query, chunk.content) pair and returns top_k results
    sorted by descending cross-encoder score.

    Args:
        query: The user's search query.
        chunks: Merged dense+sparse results with 'content' key.
        top_k: Number of results to return after re-ranking.

    Returns:
        Top-k chunks sorted by relevance score.
    """
    if not chunks:
        return []

    cross_encoder = _get_cross_encoder()
    pairs = [(query, chunk["content"]) for chunk in chunks]

    try:
        scores = cross_encoder.predict(pairs).tolist()
    except Exception as exc:
        logger.error("Cross-encoder prediction failed", error=str(exc))
        # Fall back to original order
        return chunks[:top_k]

    scored = sorted(
        zip(chunks, scores),
        key=lambda x: x[1],
        reverse=True,
    )

    reranked = []
    for chunk, score in scored[:top_k]:
        entry = chunk.copy()
        entry["rerank_score"] = score
        reranked.append(entry)

    logger.info("Reranking complete", input=len(chunks), output=len(reranked))
    return reranked
