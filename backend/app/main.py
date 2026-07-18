from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.chroma import chroma
from app.core.redis import cache
from app.core.db import connect as db_connect, disconnect as db_disconnect
from app.api import chat, upload, admin, voice, search, analytics


@asynccontextmanager
async def lifespan(app: FastAPI):
    chroma.connect()
    await cache.connect()
    await db_connect()
    yield
    await cache.disconnect()
    await db_disconnect()
    chroma.disconnect()


app = FastAPI(
    title="UniRAG API",
    description="RAG chatbot for Bangladeshi universities",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, prefix="/api")
app.include_router(upload.router, prefix="/api")
app.include_router(admin.router, prefix="/api/admin")
app.include_router(voice.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "unirag"}
