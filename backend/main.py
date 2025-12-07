import uuid
from datetime import datetime

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from schemas import CommitIngestRequest, CommitMemory, SearchRequest, SearchResponse
from cohere_client import embed_text, summarize_commit, infer_reason, answer_query
from qdrant_store import ensure_collection, upsert_commit_memory, search_similar

app = FastAPI(title="Code Memory API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


embedding_dim_initialized = False
EMBEDDING_DIM = None


def init_collection_if_needed(embedding_dim: int):
    global embedding_dim_initialized, EMBEDDING_DIM
    if not embedding_dim_initialized:
        ensure_collection(embedding_dim)
        EMBEDDING_DIM = embedding_dim
        embedding_dim_initialized = True


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest", response_model=CommitMemory)
def ingest_commit(req: CommitIngestRequest):
    # 1) Get embeddings for the diff + commit message
    embed_input = [req.diff]
    embedding = embed_text(embed_input)[0]
    init_collection_if_needed(len(embedding))

    # 2) Generate summary and reason
    summary = summarize_commit(req.diff, req.commit_message)
    reason = infer_reason(req.diff, req.commit_message)

    # 3) Prepare payload and upsert into Qdrant
    point_id = str(uuid.uuid4())
    timestamp = req.timestamp or datetime.utcnow()

    payload = {
        "repo": req.repo,
        "commit_hash": req.commit_hash,
        "author": req.author,
        "branch": req.branch,
        "summary": summary,
        "reason": reason,
        "diff": req.diff,
        "changed_files": req.changed_files,
        "timestamp": timestamp.isoformat(),
    }

    upsert_commit_memory(point_id=point_id, vector=embedding, payload=payload)

    return CommitMemory(
        id=point_id,
        repo=req.repo,
        commit_hash=req.commit_hash,
        author=req.author,
        branch=req.branch,
        summary=summary,
        reason=reason,
        diff=req.diff,
        changed_files=req.changed_files,
        timestamp=timestamp,
        score=None,
    )


@app.post("/search", response_model=SearchResponse)
def search_memories(req: SearchRequest):
    # 1) Embed the query
    query_vec = embed_text([req.query])[0]
    init_collection_if_needed(len(query_vec))

    # 2) Search in Qdrant
    results = search_similar(query_vec, top_k=req.top_k, repo=req.repo)

    memories: list[CommitMemory] = []
    context_chunks: list[str] = []

    for r in results:
        payload = r["payload"]
        cm = CommitMemory(
            id=str(r["id"]),
            repo=payload["repo"],
            commit_hash=payload["commit_hash"],
            author=payload["author"],
            branch=payload["branch"],
            summary=payload["summary"],
            reason=payload["reason"],
            diff=payload["diff"],
            changed_files=payload.get("changed_files", []),
            timestamp=datetime.fromisoformat(payload["timestamp"]),
            score=r["score"],
        )
        memories.append(cm)

        context = f"""
Commit: {cm.commit_hash} ({cm.branch})
Author: {cm.author}
Files: {", ".join(cm.changed_files)}

Summary:
{cm.summary}

Reason:
{cm.reason}
"""
        context_chunks.append(context.strip())

    # 3) Use Cohere to synthesize an answer
    if context_chunks:
        answer = answer_query(req.query, context_chunks)
    else:
        answer = "I couldn't find any relevant code memories for this query."

    return SearchResponse(
        answer=answer,
        memories=memories
    )



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="localhost", port=8000, reload=True)