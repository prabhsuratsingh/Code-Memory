import os
from dotenv import load_dotenv
from typing import List, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
from qdrant_client.models import PayloadSchemaType

load_dotenv()

QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "code_memory_commits")


client = QdrantClient(
    url=QDRANT_URL,
    api_key=QDRANT_API_KEY
)


def ensure_collection(vector_size: int):
    collections = client.get_collections().collections
    if any(c.name == QDRANT_COLLECTION for c in collections):
        info = client.get_collection(QDRANT_COLLECTION)
        schema = (info.payload_schema or {})
        if "repo" not in schema:
            client.create_payload_index(
                collection_name=QDRANT_COLLECTION,
                field_name="repo",
                field_schema=PayloadSchemaType.KEYWORD,
            )
        return

    client.recreate_collection(
        collection_name=QDRANT_COLLECTION,
        vectors_config=VectorParams(
            size=vector_size,
            distance=Distance.COSINE
        )
    )
    client.create_payload_index(
        collection_name=QDRANT_COLLECTION,
        field_name="repo",
        field_schema=PayloadSchemaType.KEYWORD,
    )


def upsert_commit_memory(
    point_id: str,
    vector: List[float],
    payload: Dict[str, Any]
):
    client.upsert(
        collection_name=QDRANT_COLLECTION,
        points=[
            PointStruct(
                id=point_id,
                vector=vector,
                payload=payload
            )
        ]
    )


def search_similar(
    vector: List[float],
    top_k: int = 5,
    repo: str | None = None
):
    qdrant_filter = None
    if repo:
        qdrant_filter = Filter(
            must=[FieldCondition(key="repo", match=MatchValue(value=repo))]
        )

    response = client.query_points(
        collection_name=QDRANT_COLLECTION,
        query=vector,
        limit=top_k,
        query_filter=qdrant_filter,
        with_payload=True
    )

    results = [
        {
            "id": p.id,
            "score": p.score,
            "payload": p.payload,
        }
        for p in response.points
    ]

    return results
