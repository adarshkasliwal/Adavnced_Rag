"""Handles image extraction and captioning/embedding for PDF pages."""
import base64
from typing import Optional

import structlog

from core.config import settings
from services.llm.provider import get_client, embed_texts
from core.exceptions import LLMError

logger = structlog.get_logger(__name__)


async def generate_image_caption(image_path: str) -> Optional[str]:
    """Generate a caption for an image using Gemini API."""
    from google.genai import types
    from pathlib import Path
    try:
        client = get_client()
        
        # Read the raw image bytes to pass to Gemini
        image_bytes = Path(image_path).read_bytes()
        
        # We assume standard JPEG/PNG based on PyMuPDF extraction
        if image_path.lower().endswith(".png"):
            mime_type = "image/png"
        else:
            mime_type = "image/jpeg"
            
        part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
        
        response = await client.aio.models.generate_content(
            model=settings.vision_model,
            contents=[
                part,
                "Describe this image in detail, focusing on any charts, graphs, text, or figures. Be concise but specific about the data shown."
            ]
        )
        caption = response.text.strip() if response.text else ""
        logger.debug("Generated image caption", image_path=image_path, len=len(caption))
        return caption
    except Exception as e:
        logger.error("Failed to generate image caption", image_path=image_path, error=str(e))
        return None


async def embed_caption(caption: str) -> Optional[list[float]]:
    """Generate embeddings for the generated caption using the embedding model."""
    if not caption:
        return None
    try:
        embeddings = await embed_texts([caption])
        return embeddings[0]
    except Exception as e:
        logger.error("Failed to embed image caption", error=str(e))
        return None
