from fastapi import APIRouter

from app.models.api import AdminStats

router = APIRouter()


@router.get("/stats", response_model=AdminStats)
async def get_stats():
    return AdminStats(
        total_universities=11,
        total_chunks=586,
        total_sessions=0,
        total_messages=0,
        ingestion_status={"indexed": 11, "pending": 0, "failed": 0},
    )


@router.get("/universities")
async def list_universities():
    return {"universities": []}


@router.post("/universities")
async def add_university(name: str, abbreviation: str, type: str = "private"):
    return {"id": "", "name": name, "abbreviation": abbreviation, "type": type}


@router.put("/universities/{university_id}")
async def update_university(university_id: str, name: str = None, website: str = None):
    return {"id": university_id, "name": name, "website": website}


@router.delete("/universities/{university_id}")
async def delete_university(university_id: str):
    return {"deleted": True, "id": university_id}


@router.post("/rebuild")
async def trigger_rebuild():
    return {"status": "started", "job_id": ""}


@router.get("/ingestion/logs")
async def get_ingestion_logs():
    return {"logs": [], "total": 0}


@router.get("/ingestion/status")
async def get_ingestion_status():
    return {"status": "idle", "current_job": None}
