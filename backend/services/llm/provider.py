"""LLM provider abstraction using Google's Gemini API."""
from typing import AsyncGenerator
import structlog
from google import genai
from google.genai import types

from core.config import settings
from core.exceptions import LLMError

logger = structlog.get_logger(__name__)

# Reusable standard client for Gemini (synchronous methods are often fine,
# but we will use the async client helper)
_client: genai.Client | None = None

def get_client() -> genai.Client:
    global _client
    if _client is None:
        if not settings.gemini_api_key:
            logger.warning("GEMINI_API_KEY is not set. API calls will fail.")
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client

async def close_client() -> None:
    # Google GenAI client doesn't require explicit lifecycle teardown
    pass


def _convert_messages_to_gemini(messages: list[dict[str, str]]) -> list[types.Content]:
    """Convert standard OpenAI-style messages to Gemini Content types."""
    contents = []
    for msg in messages:
        role = msg["role"]
        if role == "assistant":
            role = "model"
        
        # We ignore system messages or append them to the first user message if needed,
        # but for simplicity we'll just map them directly. If the API rejects 'system',
        # we'd usually use 'system_instruction' on the client config.
        # For this chat completion, we'll map system to user just to be safe if it's there.
        if role == "system":
            role = "user"
            
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=msg["content"])]
            )
        )
    return contents


async def chat_completion(
    messages: list[dict[str, str]],
    model: str = settings.chat_model,
    temperature: float = 0.1,
    max_tokens: int = 1000,
    stream: bool = False,
) -> str | AsyncGenerator[str, None]:
    """Generate chat completion using Gemini."""
    client = get_client()
    contents = _convert_messages_to_gemini(messages)
    
    config = types.GenerateContentConfig(
        temperature=temperature,
        max_output_tokens=max_tokens,
    )
    
    try:
        if stream:
            async def _stream_generator() -> AsyncGenerator[str, None]:
                response_stream = await client.aio.models.generate_content_stream(
                    model=model,
                    contents=contents,
                    config=config,
                )
                async for chunk in response_stream:
                    if chunk.text:
                        yield chunk.text
            return _stream_generator()
        else:
            response = await client.aio.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
            return response.text or ""
            
    except Exception as e:
        logger.error("Gemini API Error", error=str(e), model=model)
        raise LLMError(f"Gemini generation failed: {str(e)}")


async def generate_embedding(text: str, model: str = settings.embed_model) -> list[float]:
    """Generate embedding for a single string using Gemini."""
    client = get_client()
    
    try:
        response = await client.aio.models.embed_content(
            model=model,
            contents=text,
        )
        # Gemini text-embedding-004 returns a list of embeddings.
        return response.embeddings[0].values
    except Exception as e:
        logger.error("Gemini Embedding Error", error=str(e), model=model)
        raise LLMError(f"Gemini embedding failed: {str(e)}")


async def embed_texts(texts: list[str], model: str = settings.embed_model) -> list[list[float]]:
    """Generate embeddings for a list of strings in a single batch call."""
    if not texts:
        return []

    client = get_client()
    BATCH_SIZE = 100
    all_embeddings = []
    try:
        for i in range(0, len(texts), BATCH_SIZE):
            batch = texts[i:i+BATCH_SIZE]
            response = await client.aio.models.embed_content(
                model=model,
                contents=batch,
            )
            all_embeddings.extend([emb.values for emb in response.embeddings])
        return all_embeddings
    except Exception as e:
        logger.error("Gemini Batch Embedding Error", error=str(e), model=model)
        raise LLMError(f"Gemini batch embedding failed: {str(e)}")
