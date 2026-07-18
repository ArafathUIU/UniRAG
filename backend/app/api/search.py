from fastapi import APIRouter, Query
from typing import Optional

from app.models.api import SearchRequest, SearchResponse
from app.retrieval.search import RetrievalPipeline
from app.retrieval.reranker import Reranker
from app.ingestion.embedder import Embedder

router = APIRouter()

embedder = Embedder()
reranker = Reranker()
retriever = RetrievalPipeline(embedder=embedder, reranker=reranker)


@router.get("/search", response_model=SearchResponse)
async def search(
    query: str = Query(..., description="Search query"),
    university: Optional[str] = Query(None, description="Filter by university"),
    section: Optional[str] = Query(None, description="Filter by section"),
    top_k: int = Query(5, ge=1, le=20),
):
    results = await retriever.search(
        query=query,
        university_filter=university,
        section_filter=section,
    )
    return SearchResponse(
        results=[r for r in results],
        total=len(results),
    )
