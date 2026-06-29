"""Embedding client for a local Ollama instance."""
import os
import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding:0.6b")
EMBED_TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT", "30"))


async def embed(text_input: str) -> Optional[list[float]]:
    """Generate an embedding for a single string. Returns None on failure."""
    if not text_input:
        return None
    try:
        async with httpx.AsyncClient(timeout=EMBED_TIMEOUT) as client:
            resp = await client.post(
                f"{OLLAMA_BASE_URL}/api/embeddings",
                json={"model": OLLAMA_EMBED_MODEL, "prompt": text_input},
            )
            resp.raise_for_status()
            data = resp.json()
            vec = data.get("embedding")
            if not vec:
                logger.error(f"Ollama returned empty embedding: {data}")
                return None
            return vec
    except Exception as e:
        logger.error(f"Ollama embed error ({OLLAMA_EMBED_MODEL}): {e}")
        return None
