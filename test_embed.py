import asyncio
import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

async def test_dim():
    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)
    model = os.getenv("EMBED_MODEL", "models/gemini-embedding-001")
    print(f"Testing model: {model}")
    try:
        response = await client.aio.models.embed_content(
            model=model,
            contents="Hello world",
        )
        dim = len(response.embeddings[0].values)
        print(f"Dimension: {dim}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_dim())
