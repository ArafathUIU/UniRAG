from pydantic import BaseModel
from typing import List, Optional, Dict


class ChunkMetadata(BaseModel):
    university: str
    abbreviation: str
    section: str
    section_title: str
    school: str = ""
    department: str = ""
    parent_id: str = ""
    source_url: str = ""
    source_file: str = ""
    word_count: int = 0
    chunk_type: str = "child"
    topics: List[str] = []
    content_type: str = "narrative"
    session_id: Optional[str] = None


class DocumentChunk(BaseModel):
    id: str
    content: str
    metadata: ChunkMetadata
    embedding: Optional[List[float]] = None
    distance: Optional[float] = None


class Document(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size: int
    session_id: str
    status: str = "processing"
    chunk_count: int = 0
    storage_path: str = ""
    created_at: str
    expires_at: str


class RetrievedChunk(BaseModel):
    id: str
    content: str
    metadata: ChunkMetadata
    distance: float = 0.0
    relevance_score: float = 0.0
