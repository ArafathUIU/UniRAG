from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
import uuid
from datetime import datetime

from app.models.api import ChatRequest
from app.generation.chain import GenerationChain
from app.generation.streaming import sse_stream
from app.retrieval.search import RetrievalPipeline
from app.retrieval.reranker import Reranker
from app.ingestion.embedder import Embedder

router = APIRouter()

embedder = Embedder()
reranker = Reranker()
retriever = RetrievalPipeline(embedder=embedder, reranker=reranker)
chain = GenerationChain(retriever=retriever)


@router.post("/chat")
async def chat(request: ChatRequest):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    stream, citations, chunks = await chain.generate_stream(
        query=request.message,
        session_id=request.session_id,
    )

    return StreamingResponse(
        sse_stream(stream, citations),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Session-Id": request.session_id,
        },
    )


@router.get("/chats")
async def list_chats(page: int = 1, limit: int = 20):
    return {"chats": [], "total": 0, "page": page, "limit": limit}


@router.get("/chat/{chat_id}")
async def get_chat(chat_id: str):
    return {"id": chat_id, "messages": [], "created_at": datetime.now().isoformat()}


@router.delete("/chat/{chat_id}")
async def delete_chat(chat_id: str):
    return {"deleted": True, "id": chat_id}


@router.patch("/chat/{chat_id}/rename")
async def rename_chat(chat_id: str, name: str):
    return {"id": chat_id, "name": name}


@router.get("/chats/search")
async def search_chats(q: str = ""):
    return {"chats": [], "total": 0}
