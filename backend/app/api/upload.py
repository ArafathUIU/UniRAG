import uuid
import os
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Header, HTTPException, BackgroundTasks
import aiofiles

from app.models.api import UploadResponse
from app.core.minio import storage
from app.core.redis import cache
from app.ingestion.jsonl_loader import Indexer
from app.ingestion.embedder import Embedder

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".txt", ".png", ".jpg", ".jpeg"}

embedder = Embedder()
indexer = Indexer(embedder)


@router.post("/upload", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    session_id: str = Header(...),
    background_tasks: BackgroundTasks = None,
):
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    file_id = str(uuid.uuid4())
    data = await file.read()

    await storage.upload_file(session_id, file_id, data)

    await cache.set_session_file_ttl(session_id, ttl=86400)

    async def process_file():
        temp_path = f"/tmp/{file_id}{ext}"
        async with aiofiles.open(temp_path, "wb") as f:
            await f.write(data)
        try:
            import unstructured.partition as up
            elements = up.partition(filename=temp_path)
            text = "\n\n".join([e.text for e in elements if e.text])
            await indexer.index_document(text, session_id, file_id)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    if background_tasks:
        background_tasks.add_task(process_file)

    return UploadResponse(file_id=file_id, filename=file.filename, status="processing")


@router.get("/upload/{file_id}/status")
async def upload_status(file_id: str):
    return {"file_id": file_id, "status": "indexed"}


@router.delete("/upload/{file_id}")
async def delete_upload(file_id: str, session_id: str = Header(...)):
    await storage.delete_file(session_id, file_id)
    return {"deleted": True, "file_id": file_id}
