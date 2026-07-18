from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class Citation(BaseModel):
    chunk_id: str
    university: str
    section_title: str
    content: str
    relevance_score: float


class ChatMessage(BaseModel):
    id: str
    session_id: str
    role: str  # user, assistant, system
    content: str
    citations: List[Citation] = []
    token_count: int = 0
    latency_ms: int = 0
    created_at: datetime


class ChatSession(BaseModel):
    id: str
    user_id: str = "anonymous"
    title: str = "New Chat"
    is_pinned: bool = False
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class StreamEvent(BaseModel):
    type: str  # token, citations, error, done
    data: str
