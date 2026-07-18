from pydantic import BaseModel
from typing import List, Optional, Dict
from fastapi import UploadFile


class ChatRequest(BaseModel):
    session_id: str
    message: str
    file_ids: List[str] = []


class ChatResponse(BaseModel):
    session_id: str
    message_id: str
    content: str
    citations: List[Dict] = []


class UploadResponse(BaseModel):
    file_id: str
    filename: str
    status: str


class TranscribeResponse(BaseModel):
    text: str


class TTSSRequest(BaseModel):
    text: str
    voice: str = "alloy"
    speed: str = "1.0"


class SearchRequest(BaseModel):
    query: str
    university: Optional[str] = None
    section: Optional[str] = None
    top_k: int = 5


class SearchResponse(BaseModel):
    results: List[Dict]
    total: int


class AdminStats(BaseModel):
    total_universities: int
    total_chunks: int
    total_sessions: int
    total_messages: int
    ingestion_status: Dict[str, int]
