"""Qdrant client wrapper for the solutions knowledge base."""
import os
import logging
from typing import Optional

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PayloadSchemaType,
    PointStruct,
    VectorParams,
)

logger = logging.getLogger(__name__)

QDRANT_URL = os.getenv("QDRANT_URL", "http://qdrant:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY") or None
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "solutions")
EMBED_DIM = int(os.getenv("OLLAMA_EMBED_DIM", "1024"))

_client: Optional[AsyncQdrantClient] = None


def client() -> AsyncQdrantClient:
    global _client
    if _client is None:
        _client = AsyncQdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
    return _client


async def ensure_collection() -> None:
    """Create the collection + payload index on first run. Best-effort."""
    try:
        existing = await client().get_collections()
        names = {c.name for c in existing.collections}
        if QDRANT_COLLECTION not in names:
            await client().create_collection(
                collection_name=QDRANT_COLLECTION,
                vectors_config=VectorParams(size=EMBED_DIM, distance=Distance.COSINE),
            )
            logger.info(
                f"Created Qdrant collection '{QDRANT_COLLECTION}' (dim={EMBED_DIM})"
            )
        try:
            await client().create_payload_index(
                collection_name=QDRANT_COLLECTION,
                field_name="is_name",
                field_schema=PayloadSchemaType.KEYWORD,
            )
        except Exception:
            pass
    except Exception as e:
        logger.error(f"Qdrant init failed ({QDRANT_URL}): {e}")


async def upsert_solution(point_id: str, vector: list[float], payload: dict) -> bool:
    try:
        await client().upsert(
            collection_name=QDRANT_COLLECTION,
            points=[PointStruct(id=point_id, vector=vector, payload=payload)],
        )
        return True
    except Exception as e:
        logger.error(f"Qdrant upsert failed: {e}")
        return False


async def search_solutions(
    vector: list[float],
    is_name: Optional[str] = None,
    limit: int = 5,
    score_threshold: Optional[float] = None,
) -> list[dict]:
    qfilter = None
    if is_name:
        qfilter = Filter(
            must=[FieldCondition(key="is_name", match=MatchValue(value=is_name))]
        )
    try:
        hits = await client().search(
            collection_name=QDRANT_COLLECTION,
            query_vector=vector,
            query_filter=qfilter,
            limit=limit,
            score_threshold=score_threshold,
        )
        return [
            {"id": str(h.id), "score": float(h.score), "payload": h.payload or {}}
            for h in hits
        ]
    except Exception as e:
        logger.error(f"Qdrant search failed: {e}")
        return []
