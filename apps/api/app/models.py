from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class JobState(StrEnum):
    queued = "queued"
    parsing = "parsing"
    chunking = "chunking"
    embedding = "embedding"
    indexing = "indexing"
    ready = "ready"
    failed = "failed"


class BookStatus(StrEnum):
    indexing = "indexing"
    ready = "ready"
    failed = "failed"


class BookSummary(BaseModel):
    id: str
    title: str
    filename: str
    status: BookStatus
    page_count: int = 0
    chunk_count: int = 0
    created_at: str


class JobSummary(BaseModel):
    id: str
    book_id: str
    state: JobState
    message: str = ""
    progress: float = Field(ge=0.0, le=1.0, default=0.0)
    error: str = ""
    updated_at: str


class Citation(BaseModel):
    id: str
    chunk_id: str
    page_start: int
    page_end: int
    score: float
    source: str
    snippet: str


class RetrievedChunk(BaseModel):
    chunk_id: str
    parent_id: str
    page_start: int
    page_end: int
    vector_score: float
    keyword_score: float
    combined_score: float
    text: str


class DebugTrace(BaseModel):
    provider: str
    model: str
    timings_ms: dict[str, float]
    retrieved_chunks: list[RetrievedChunk]
    prompt_preview: str
    extra: dict[str, Any] = Field(default_factory=dict)


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class QuestionResponse(BaseModel):
    answer: str
    citations: list[Citation]
    trace: DebugTrace

