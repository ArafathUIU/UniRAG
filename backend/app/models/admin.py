from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class University(BaseModel):
    id: str = ""
    name: str
    abbreviation: str
    type: str = "private"  # public, private
    website: str = ""
    is_active: bool = True
    ingestion_status: str = "pending"
    chunk_count: int = 0
    added_at: Optional[datetime] = None
    last_indexed_at: Optional[datetime] = None


class IngestionJob(BaseModel):
    id: str = ""
    university_id: str
    job_type: str = "full"  # full, incremental, reindex
    status: str = "pending"
    chunks_added: int = 0
    error_message: str = ""
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
