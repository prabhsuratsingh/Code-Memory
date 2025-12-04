from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime


class CommitIngestRequest(BaseModel):
    repo: str
    commit_hash: str
    author: str
    branch: str
    diff: str
    commit_message: str
    changed_files: List[str]
    timestamp: Optional[datetime] = None


class CommitMemory(BaseModel):
    id: str
    repo: str
    commit_hash: str
    author: str
    branch: str
    summary: str
    reason: str
    diff: str
    changed_files: List[str]
    timestamp: datetime
    score: Optional[float] = None


class SearchRequest(BaseModel):
    query: str
    repo: Optional[str] = None
    top_k: int = 5


class SearchResponse(BaseModel):
    answer: str
    memories: List[CommitMemory]
