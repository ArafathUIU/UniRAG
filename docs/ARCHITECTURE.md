# UniRAG — Architecture Design Document

> **Status:** Design Phase  
> **Last Updated:** July 18, 2026  
> **Target:** Local MVP with Docker Compose, ChromaDB, OpenAI

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Tech Stack](#2-tech-stack)
3. [Directory Structure](#3-directory-structure)
4. [Data Flow: End-to-End RAG Pipeline](#4-data-flow-end-to-end-rag-pipeline)
5. [Component Design](#5-component-design)
   - 5.1 Frontend
   - 5.2 Backend API
   - 5.3 Vector Store (ChromaDB)
   - 5.4 Relational Store (PostgreSQL)
   - 5.5 Cache / Queue (Redis)
   - 5.6 Object Storage (MinIO)
   - 5.7 Ingestion Pipeline
   - 5.8 Retrieval Pipeline
   - 5.9 Generation Pipeline
   - 5.10 Analytical Engine
   - 5.11 Document Upload Handler
   - 5.12 Voice I/O
6. [API Reference](#6-api-reference)
7. [Database Schema](#7-database-schema)
8. [Chunking Strategy](#8-chunking-strategy)
9. [Retrieval Strategy](#9-retrieval-strategy)
10. [Admin Panel](#10-admin-panel)
11. [Docker Compose](#11-docker-compose)
12. [Implementation Roadmap](#12-implementation-roadmap)
13. [Design Decisions & Tradeoffs](#13-design-decisions--tradeoffs)

---

## 1. System Overview

UniRAG is a Retrieval-Augmented Generation chatbot for Bangladesh universities. Users ask questions about admission, faculty, tuition, research, campus life, etc. The system retrieves relevant chunks from a vector database indexed from official university data, then generates answers with citations.

```
┌──────────┐   ┌──────────┐   ┌──────────┐
│  Browser  │   │  Mobile   │   │  Voice   │
│  (Next.js)│   │  (future) │   │  (future)│
└─────┬─────┘   └──────────┘   └──────────┘
      │ HTTP / SSE
┌─────▼─────────────────────────────────────┐
│          FastAPI Backend                    │
│  ┌──────────┐ ┌──────────┐ ┌────────────┐  │
│  │ Chat     │ │ Admin    │ │ Ingestion  │  │
│  │ Handler  │ │ API      │ │ Pipeline   │  │
│  └────┬─────┘ └────┬─────┘ └─────┬──────┘  │
│  ┌────▼─────┐ ┌────▼─────┐ ┌─────▼──────┐  │
│  │Retrieval │ │Analytics │ │ Document   │  │
│  │Pipeline  │ │Engine    │ │ Processor  │  │
│  └────┬─────┘ └──────────┘ └─────┬──────┘  │
└───────┼───────────────────────────┼─────────┘
        │                           │
┌───────▼─────────┐     ┌──────────▼─────────┐
│   ChromaDB       │     │   PostgreSQL        │
│   (vector store) │     │   (users, sessions, │
│   - main KB       │     │    metadata, logs)  │
│   - session docs │     │                     │
└──────────────────┘     └─────────────────────┘
┌──────────────────┐     ┌─────────────────────┐
│   Redis           │     │   MinIO             │
│   - LLM cache     │     │   (session file     │
│   - rate limits   │     │    uploads)         │
│   - job queue     │     │                     │
└──────────────────┘     └─────────────────────┘
```

---

## 2. Tech Stack

### 2.1 Core

| Layer | Choice | Version | Rationale |
|-------|--------|---------|-----------|
| **Backend** | FastAPI | 0.115+ | Async-native, auto OpenAPI docs, SSE streaming, WebSocket support |
| **Frontend** | Next.js | 14+ | App Router, React Server Components, Vercel AI SDK for streaming |
| **LangChain** | langchain + langgraph | 0.3+ | Orchestrates RAG pipeline; LangGraph for multi-step agents (comparison) |
| **Vector DB** | ChromaDB | 0.5+ | In-process, persistent, minimal setup. Runs as a library, not a separate server |
| **Relational** | PostgreSQL | 16 | Sessions, users, metadata, ingestion logs, analytics |
| **Cache** | Redis | 7 | LLM response cache, rate limiter, background job queue |
| **Object Store** | MinIO | latest | S3-compatible for uploaded PDFs/DOCXs per session |

### 2.2 AI / ML

| Component | Choice | Why | Alternatives |
|-----------|--------|-----|-------------|
| **LLM** | `gpt-4o-mini` | Fast, cheap ($0.15/M input), great at citations | `gpt-4o` (better but slower), `claude-3-haiku` |
| **Embeddings** | `text-embedding-3-small` | 1536-dim, $0.02/1K tokens, `dimensions` param for cheaper storage | `text-embedding-3-large` (256-dim more expensive) |
| **Reranker** | `Cohere Rerank v3.5` | $0.001/query, best accuracy-per-dollar | `BGE-reranker-v2-m3` (free, needs GPU) |
| **STT** | `Whisper` (OpenAI API) | $0.006/min, highest WER accuracy | `whisper.cpp` (free, needs CPU/GPU) |
| **TTS** | `OpenAI TTS-1` | $0.015/1K chars, 6 voices, fast streaming | `ElevenLabs` (better quality, 3x cost) |
| **Document Parse** | `unstructured` | PDF/DOCX/PPTX/TXT/image parsing, table extraction | `PyMuPDF` (PDF only), `docling` |
| **OCR** | `pytesseract` + `PaddleOCR` | Printed + handwritten text extraction | `Azure Document Intelligence` (cloud) |

### 2.3 Frontend

| Library | Purpose |
|---------|---------|
| `shadcn/ui` | Component library (chat bubble, sidebar, input, modals) |
| `ai` (Vercel SDK) | Streaming, tool calling, useChat hook |
| `tailwindcss` | Styling |
| `zustand` | Client state (session, active chat) |
| `react-query` | Server state (chat list, admin data) |
| `react-markdown` | Markdown rendering with citations |
| `lucide-react` | Icons |

---

## 3. Directory Structure

```
unirag/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                   # FastAPI app, lifespan, CORS
│   │   ├── config.py                 # Settings from env vars
│   │   │
│   │   ├── api/                      # Route handlers
│   │   │   ├── __init__.py
│   │   │   ├── chat.py               # POST /chat, GET /chats, DELETE /chat/{id}
│   │   │   ├── upload.py             # POST /upload, DELETE /upload/{id}
│   │   │   ├── admin.py              # Admin CRUD endpoints
│   │   │   ├── voice.py              # POST /voice/transcribe, POST /voice/speak
│   │   │   └── search.py             # GET /search (debug)
│   │   │
│   │   ├── core/                     # Shared infrastructure
│   │   │   ├── __init__.py
│   │   │   ├── db.py                 # PostgreSQL async session
│   │   │   ├── chroma.py             # ChromaDB client singleton
│   │   │   ├── redis.py              # Redis client
│   │   │   ├── minio.py              # MinIO client
│   │   │   └── auth.py               # API key / session auth middleware
│   │   │
│   │   ├── ingestion/                # Indexing pipeline
│   │   │   ├── __init__.py
│   │   │   ├── jsonl_loader.py       # Bootstrap from existing JSONL
│   │   │   ├── web_scraper.py        # Crawl4AI-based scraping
│   │   │   ├── chunker.py            # Section-aware chunking
│   │   │   ├── embedder.py           # OpenAI embedding wrapper
│   │   │   └── indexer.py            # Push to ChromaDB
│   │   │
│   │   ├── retrieval/                # Retrieval pipeline
│   │   │   ├── __init__.py
│   │   │   ├── search.py             # Chroma hybrid search wrapper
│   │   │   ├── reranker.py           # Cohere/BGE reranker
│   │   │   ├── compressor.py         # Context compression (drop irrelevant)
│   │   │   ├── query_rewriter.py     # HyDE + multi-query generation
│   │   │   └── citation.py           # Format source citations
│   │   │
│   │   ├── generation/               # LLM generation
│   │   │   ├── __init__.py
│   │   │   ├── chain.py              # LangChain RAG chain
│   │   │   ├── prompts.py            # Prompt templates
│   │   │   ├── streaming.py          # SSE response streaming
│   │   │   └── hallucination.py      # Factual consistency check
│   │   │
│   │   ├── analytics/                # Existing analytical engine
│   │   │   ├── __init__.py
│   │   │   ├── engine.py             # Reasoning engine (existing)
│   │   │   ├── classifier.py         # Query classifier
│   │   │   ├── patterns.py           # 13 analytical patterns
│   │   │   └── prompts.py            # Prompt templates
│   │   │
│   │   └── models/                   # Pydantic schemas
│   │       ├── __init__.py
│   │       ├── chat.py               # ChatMessage, ChatSession, StreamEvent
│   │       ├── doc.py                # Document, Chunk
│   │       ├── admin.py              # University, IngestionJob
│   │       └── api.py                # API request/response models
│   │
│   ├── alembic/                      # DB migrations
│   │   └── versions/
│   ├── alembic.ini
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── app/
│   │   ├── layout.tsx                # Root layout
│   │   ├── page.tsx                  # Landing / chat page
│   │   ├── chat/
│   │   │   ├── [id]/
│   │   │   │   └── page.tsx          # Individual chat
│   │   │   └── page.tsx              # New chat
│   │   ├── admin/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx              # Dashboard
│   │   │   ├── universities/         # CRUD
│   │   │   ├── ingestion/            # Logs, re-index
│   │   │   ├── settings/             # System config
│   │   │   └── chats/                # Chat history browser
│   │   └── api/
│   │       └── chat/route.ts         # Next.js API route → FastAPI
│   │
│   ├── components/
│   │   ├── chat/
│   │   │   ├── ChatBubble.tsx
│   │   │   ├── ChatInput.tsx
│   │   │   ├── ChatSidebar.tsx
│   │   │   ├── StreamingText.tsx
│   │   │   ├── CitationHighlight.tsx
│   │   │   ├── VoiceButton.tsx
│   │   │   └── UploadButton.tsx
│   │   ├── admin/
│   │   │   ├── UniversityForm.tsx
│   │   │   ├── IngestionLog.tsx
│   │   │   └── StatsCard.tsx
│   │   └── ui/                       # shadcn components
│   │
│   ├── lib/
│   │   ├── api.ts                    # FastAPI client
│   │   └── store.ts                  # Zustand stores
│   │
│   ├── Dockerfile
│   └── package.json
│
├── scripts/
│   ├── ingest_jsonl.py               # Bootstrap Chroma from existing JSONL
│   ├── scrape_university.py          # Crawl single university website
│   └── rebuild_embeddings.py         # Full re-index
│
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## 4. Data Flow: End-to-End RAG Pipeline

### 4.1 Query Flow

```
User: "What is BRACU CSE tuition?"

Step 1: Query Classification
   └─→ Analytical query? (comparison, pro-con)
       └─ Yes → Route to Analytical Engine (§5.10)
       └─ No  → Continue to RAG pipeline

Step 2: Query Rewriting (optional)
   └─→ Generate 2-3 paraphrased queries for better recall
   └─→ Example: "BRACU CSE fees", "BRAC University computer science tuition cost"

Step 3: Hybrid Search (ChromaDB + optional BM25)
   └─→ Embed query → dense search (top_k=30)
   └─→ BM25 keyword search (top_k=30)  [Phase 2]
   └─→ Reciprocal Rank Fusion → merged ranked list

Step 4: Metadata Filtering
   └─→ Extract university names from query
   └─→ Add `where: {"university": {"$eq": "BRAC University"}}`
   └─→ Extract section hints (admission, tuition, etc.)
   └─→ Add `where: {"section": {"$eq": "tuition_detailed"}}`

Step 5: Reranking
   └─→ Take top_k=15 from dense search
   └─→ Send to Cohere Rerank with original query
   └─→ Return top_k=5 reranked chunks

Step 6: Context Assembly
   └─→ Format chunks with source citations
   └─→ Truncate to fit model context window if needed

Step 7: LLM Generation
   └─→ System prompt: "You are a university assistant. Answer using only the context."
   └─→ User prompt: context + query
   └─→ Stream response via SSE
   └─→ Include citation markers [1], [2] in output

Step 8: Hallucination Guard (Phase 2)
   └─→ Check generated answer against retrieved chunks
   └─→ Flag unsupported claims

Step 9: Response → User
   └─→ Stream text to frontend
   └─→ Save message to PostgreSQL
   └─→ Cache response in Redis
```

### 4.2 Ingestion Flow

```
Source Data (JSONL / Web Scrape / Uploaded PDF)
    │
    ▼
┌──────────────┐
│  Parse        │
│  (unstructured│
│   / markdown) │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Chunk        │  ← Section-aware splitter
│  (parent +    │
│   child)      │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Embed        │  ← OpenAI text-embedding-3-small
│  (child       │
│   chunks)     │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Index        │  ← Store in ChromaDB
│  (parent_id   │
│   in metadata)│
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  Register     │  ← PostgreSQL: document_id, chunk_count,
│  (Postgres)   │     source_url, status, timestamp
└──────────────┘
```

### 4.3 Document Upload Flow (Session-Scoped)

```
User uploads PDF
    │
    ▼
┌──────────────┐
│  1. Store raw│  ← MinIO: /sessions/{session_id}/{file_id}.pdf
│     file     │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  2. Parse    │  ← Unstructured: text extraction, OCR if needed
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  3. Chunk    │  ← Same chunker as global KB, but tagged with session_id
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  4. Embed    │  ← Same embedder
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  5. Index    │  ← ChromaDB: collection "session_{session_id}"
│  (isolated)  │     OR same collection with filter `session_id`
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  6. Set TTL  │  ← Redis: expire key after 24h
└──────────────┘
```

**Retrieval for session documents:**
When a user asks a question in a session with uploaded files, the pipeline queries both:
- Global KB collection (filtered by relevant universities)
- Session collection (filtered by `session_id`)

The results are merged before reranking.

---

## 5. Component Design

### 5.1 Frontend (Next.js)

**Chat Page Layout:**
```
┌──────────┬──────────────────────────────────┐
│ Sidebar  │  Chat Area                         │
│           │                                    │
│  ├ New    │  ┌──────────────────────────────┐  │
│  Chat     │  │ User: "Compare DU vs BUET    │  │
│           │  │ CSE programs"                │  │
│  ├─ CSE   │  └──────────────────────────────┘  │
│    costs  │  ┌──────────────────────────────┐  │
│  ├─ BRACU │  │ Assistant: *streaming...*     │  │
│    vs NSU │  │ Both universities offer       │  │
│  ├─ UIU   │  │ CSE but differ in...[1][2]    │  │
│    rank   │  │                                │  │
│           │  │ **Comparison:**               │  │
│  Pinned   │  │ | Aspect | DU | BUET |        │  │
│  ├─ Saved │  │ |--------|-----|------|       │  │
│           │  │ | Year   | 1921| 1876 |       │  │
│           │  └──────────────────────────────┘  │
│           │                                    │
│           │  ┌──────────────────────────────┐  │
│           │  │ [Upload] [🎤] Type here...   │  │
│           │  └──────────────────────────────┘  │
└──────────┴──────────────────────────────────┘
```

**Key Components:**

- **ChatBubble**: Renders user/assistant messages. Assistant messages use `react-markdown` with custom link/code rendering. Citation markers `[1]` are clickable → show source highlight.
- **ChatInput**: Text input + file upload button + voice button. Handles keyboard shortcuts (Enter to send, Shift+Enter for newline).
- **StreamingText**: Incrementally renders the LLM response as tokens arrive via SSE.
- **VoiceButton**: Microphone icon. On click → start recording → send audio to `/voice/transcribe` → send transcribed text to chat.
- **CitationHighlight**: When user clicks `[1]`, shows a popover with the source chunk content + source URL.

**State Management:**
```typescript
// Zustand store
interface ChatStore {
  sessions: ChatSession[];
  activeSessionId: string | null;
  messages: Record<string, Message[]>;  // session_id → messages
  isStreaming: boolean;
  
  // Actions
  createSession: () => void;
  sendMessage: (text: string) => Promise<void>;
  stopGeneration: () => void;
  regenerateResponse: () => Promise<void>;
  renameSession: (id: string, name: string) => void;
  deleteSession: (id: string) => void;
}
```

### 5.2 Backend API (FastAPI)

**Application Entrypoint:**
```python
# app/main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: connect DBs, load Chroma, warm cache
    await db.connect()
    await chroma.connect()
    await redis.connect()
    yield
    # Shutdown
    await db.disconnect()
    await chroma.disconnect()
    await redis.disconnect()

app = FastAPI(title="UniRAG API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"])

# Include routers
app.include_router(chat.router, prefix="/api")
app.include_router(upload.router, prefix="/api")
app.include_router(admin.router, prefix="/api/admin")
app.include_router(voice.router, prefix="/api")
app.include_router(search.router, prefix="/api")
```

**Streaming Implementation:**
```python
# app/api/chat.py
from fastapi.responses import StreamingResponse

@router.post("/chat")
async def chat(request: ChatRequest):
    session_id = request.session_id
    query = request.message
    
    # 1. Get session docs for retrieval scope
    session_docs = await get_session_documents(session_id)
    
    # 2. Build retrieval pipeline
    pipeline = RetrievalPipeline(
        chroma=chroma,
        reranker=reranker,
        top_k=5,
        session_doc_ids=session_docs,
    )
    
    # 3. Async generator for streaming
    async def event_stream():
        # Retrieve chunks
        chunks = await pipeline.search(query)
        
        # Build context
        context = format_context(chunks)
        
        # Stream LLM response
        async for token in llm.stream(
            system="You are a university assistant...",
            user=f"Context:\n{context}\n\nQuestion: {query}",
        ):
            yield f"data: {json.dumps({'token': token})}\n\n"
        
        # Send citations
        yield f"data: {json.dumps({'citations': format_citations(chunks)})}\n\n"
        yield "data: [DONE]\n\n"
    
    return StreamingResponse(event_stream(), media_type="text/event-stream")
```

### 5.3 Vector Store (ChromaDB)

**Client:**
```python
# app/core/chroma.py
import chromadb
from chromadb.config import Settings

class ChromaClient:
    def __init__(self, persist_dir: str = "chroma_data"):
        self.client = chromadb.PersistentClient(
            path=persist_dir,
            settings=Settings(anonymized_telemetry=False),
        )
        self.main_collection = None
    
    async def connect(self):
        # Get or create the main collection
        self.main_collection = self.client.get_or_create_collection(
            name="bangladesh_universities",
            metadata={"hnsw:space": "cosine"},
        )
    
    def search(
        self,
        query_embedding: List[float],
        n_results: int = 20,
        where: Optional[Dict] = None,
    ) -> List[Dict]:
        results = self.main_collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        return self._format_results(results)
    
    def add_chunks(self, chunks: List[Dict]):
        """Batch add chunks to ChromaDB."""
        ids = [c["id"] for c in chunks]
        embeddings = [c["embedding"] for c in chunks]
        documents = [c["content"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        
        self.main_collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
    
    def delete_collection(self, name: str):
        self.client.delete_collection(name)
    
    def get_or_create_session_collection(self, session_id: str):
        return self.client.get_or_create_collection(
            name=f"session_{session_id}",
            metadata={"hnsw:space": "cosine"},
        )
```

**Metadata Schema for ChromaDB documents:**
```python
CHUNK_METADATA_SCHEMA = {
    # Required
    "university": str,          # "BRAC University"
    "abbreviation": str,        # "BRACU"
    "section": str,             # "faculties_detailed"
    "section_title": str,       # "Department of Computer Science and Engineering"
    
    # Hierarchical
    "school": str,              # "School of Data & Computational Sciences"
    "department": str,          # "Department of Computer Science and Engineering"
    
    # Source tracking
    "parent_id": str,           # "bracu-cse-faculty" (links child → parent)
    "source_url": str,          # "https://cse.bracu.ac.bd/..."
    "source_file": str,         # "Bangladesh_University_Knowledge_Base.md"
    
    # Content stats
    "word_count": int,
    "chunk_type": str,          # "parent" or "child"
    
    # Classification
    "topics": List[str],        # ["faculty", "cse", "bracu"]
    "content_type": str,        # "narrative", "table", "list", "faculty_roster"
    
    # Session (for uploaded docs)
    "session_id": Optional[str],
}
```

### 5.4 Relational Store (PostgreSQL)

See [§7 Database Schema](#7-database-schema) for full schemas.

### 5.5 Cache / Queue (Redis)

```python
# app/core/redis.py
import redis.asyncio as redis

class CacheClient:
    def __init__(self):
        self.client = None
    
    async def connect(self):
        self.client = redis.from_url("redis://redis:6379")
    
    # LLM Response Cache
    async def get_cached_response(self, query: str) -> Optional[str]:
        key = f"llm_cache:{hashlib.md5(query.encode()).hexdigest()}"
        return await self.client.get(key)
    
    async def cache_response(self, query: str, response: str, ttl=3600):
        key = f"llm_cache:{hashlib.md5(query.encode()).hexdigest()}"
        await self.client.setex(key, ttl, response)
    
    # Rate Limiting
    async def check_rate_limit(self, user_id: str, max_requests=30, window=60):
        key = f"ratelimit:{user_id}:{int(time.time() / window)}"
        count = await self.client.incr(key)
        if count == 1:
            await self.client.expire(key, window)
        return count <= max_requests
    
    # Session Document TTL
    async def set_session_file_ttl(self, session_id: str, ttl=86400):
        await self.client.setex(f"session_files:{session_id}", ttl, "1")
    
    async def is_session_expired(self, session_id: str) -> bool:
        return await self.client.get(f"session_files:{session_id}") is None
```

### 5.6 Object Storage (MinIO)

```python
# app/core/minio.py
from minio import Minio

class StorageClient:
    def __init__(self):
        self.client = Minio(
            "minio:9000",
            access_key=os.getenv("MINIO_ACCESS_KEY"),
            secret_key=os.getenv("MINIO_SECRET_KEY"),
            secure=False,
        )
    
    async def upload_file(self, session_id: str, file_id: str, file_data: bytes):
        bucket = "session-uploads"
        if not self.client.bucket_exists(bucket):
            self.client.make_bucket(bucket)
        self.client.put_object(
            bucket,
            f"{session_id}/{file_id}",
            io.BytesIO(file_data),
            len(file_data),
        )
    
    async def get_file(self, session_id: str, file_id: str) -> bytes:
        response = self.client.get_object("session-uploads", f"{session_id}/{file_id}")
        return response.read()
    
    async def delete_session_files(self, session_id: str):
        bucket = "session-uploads"
        objects = self.client.list_objects(bucket, prefix=f"{session_id}/")
        for obj in objects:
            self.client.remove_object(bucket, obj.object_name)
```

### 5.7 Ingestion Pipeline

```python
# app/ingestion/jsonl_loader.py
class JSONLLoader:
    """
    Bootstrap ChromaDB from the existing JSONL dataset.
    Each JSONL line becomes a parent chunk.
    Child chunks are created by further splitting within each section.
    """
    
    CHILD_CHUNK_SIZE = 500   # chars
    CHILD_CHUNK_OVERLAP = 50
    
    def __init__(self, chroma: ChromaClient, embedder: Embedder):
        self.chroma = chroma
        self.embedder = embedder
    
    async def load(self, jsonl_path: str):
        with open(jsonl_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        all_child_chunks = []
        
        for line in lines:
            parent = json.loads(line)
            
            # Parent chunk
            parent_chunk = self._make_chunk(
                chunk_id=parent["id"],
                content=parent["content"],
                metadata={
                    **parent["metadata"],
                    "university": parent["university"],
                    "abbreviation": parent["abbreviation"],
                    "section": parent["section"],
                    "section_title": parent["section_title"],
                    "word_count": parent["word_count"],
                    "chunk_type": "parent",
                    "parent_id": parent["id"],
                },
                hierarchy=parent["hierarchy"],
            )
            all_child_chunks.append(parent_chunk)
            
            # Child chunks
            children = self._split_into_children(parent)
            all_child_chunks.extend(children)
        
        # Embed and index in batches
        for i in range(0, len(all_child_chunks), 100):
            batch = all_child_chunks[i:i+100]
            embeddings = await self.embedder.embed_batch([
                c["content"] for c in batch
            ])
            for chunk, embedding in zip(batch, embeddings):
                chunk["embedding"] = embedding
            self.chroma.add_chunks(batch)
    
    def _split_into_children(self, parent: dict) -> List[dict]:
        """Split parent content into overlapping child chunks."""
        content = parent["content"]
        children = []
        
        if len(content) <= CHILD_CHUNK_SIZE:
            return children  # No splitting needed
        
        # Split by paragraph first, then by size
        paragraphs = content.split("\n\n")
        current = ""
        child_idx = 0
        
        for para in paragraphs:
            if len(current) + len(para) < CHILD_CHUNK_SIZE:
                current += para + "\n\n"
            else:
                if current.strip():
                    children.append(self._make_child_chunk(
                        parent, current.strip(), child_idx
                    ))
                    child_idx += 1
                current = para + "\n\n"
        
        if current.strip():
            # Merge small last child with previous if too small
            if children and len(current) < 100:
                children[-1]["content"] += "\n\n" + current
            else:
                children.append(self._make_child_chunk(
                    parent, current.strip(), child_idx
                ))
        
        return children
    
    def _make_child_chunk(self, parent: dict, content: str, idx: int) -> dict:
        return self._make_chunk(
            chunk_id=f"{parent['id']}-child-{idx:03d}",
            content=content,
            metadata={
                **parent["metadata"],
                "word_count": len(content.split()),
                "chunk_type": "child",
                "parent_id": parent["id"],
            },
            hierarchy=parent["hierarchy"],
        )
    
    def _make_chunk(self, chunk_id, content, metadata, hierarchy) -> dict:
        # Merge hierarchy into metadata for Chroma filtering
        return {
            "id": chunk_id,
            "content": content,
            "metadata": {**metadata, **hierarchy},
        }
```

### 5.8 Retrieval Pipeline

```python
# app/retrieval/search.py
class RetrievalPipeline:
    def __init__(
        self,
        chroma: ChromaClient,
        embedder: Embedder,
        reranker: Reranker,
        top_k: int = 5,
    ):
        self.chroma = chroma
        self.embedder = embedder
        self.reranker = reranker
        self.top_k = top_k
    
    async def search(
        self,
        query: str,
        university_filter: Optional[str] = None,
        section_filter: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> List[RetrievedChunk]:
        # 1. Build metadata filter
        where = {}
        if university_filter:
            where["university"] = {"$eq": university_filter}
        if section_filter:
            where["section"] = {"$eq": section_filter}
        
        # 2. Embed query
        query_embedding = await self.embedder.embed(query)
        
        # 3. Search global KB
        global_results = self.chroma.search(
            query_embedding=query_embedding,
            n_results=20,
            where=where or None,
        )
        
        # 4. Search session docs if applicable
        all_results = global_results
        if session_id:
            session_collection = self.chroma.get_or_create_session_collection(session_id)
            session_results = session_collection.query(
                query_embeddings=[query_embedding],
                n_results=10,
            )
            all_results = self._merge_results(global_results, session_results)
        
        # 5. Rerank
        reranked = await self.reranker.rerank(query, all_results)
        
        return reranked[:self.top_k]
    
    def _merge_results(self, global_results, session_results):
        """Merge global KB and session doc results."""
        seen_ids = set()
        merged = []
        for result in global_results + session_results:
            if result["id"] not in seen_ids:
                seen_ids.add(result["id"])
                merged.append(result)
        return merged
```

**Query Rewriter:**
```python
# app/retrieval/query_rewriter.py
class QueryRewriter:
    """Generate multiple query variants for better recall."""
    
    REWRITE_PROMPT = """Given the user's question, generate 2-3 search queries 
that would find relevant information. Each query should capture a different aspect.
Return as JSON array of strings.

User question: {query}
"""
    
    async def rewrite(self, query: str, llm) -> List[str]:
        queries = [query]  # Always include original
        response = await llm.ainvoke(self.REWRITE_PROMPT.format(query=query))
        try:
            variants = json.loads(response.content)
            queries.extend(variants)
        except:
            pass
        return queries[:3]  # Max 3 total
```

**Reranker:**
```python
# app/retrieval/reranker.py
import cohere

class CohereReranker:
    def __init__(self, api_key: str, model: str = "rerank-v3.5"):
        self.client = cohere.Client(api_key)
        self.model = model
    
    async def rerank(self, query: str, chunks: List[Dict]) -> List[RetrievedChunk]:
        if not chunks:
            return []
        
        documents = [c["content"] for c in chunks]
        
        response = self.client.rerank(
            query=query,
            documents=documents,
            model=self.model,
            top_n=min(10, len(documents)),
        )
        
        results = []
        for r in response.results:
            idx = r.index
            chunks[idx]["relevance_score"] = r.relevance_score
            results.append(chunks[idx])
        
        return results
```

### 5.9 Generation Pipeline

```python
# app/generation/chain.py
class GenerationChain:
    SYSTEM_PROMPT = """You are UniRAG, an AI assistant specializing in Bangladeshi universities.
Answer the user's question using ONLY the provided context.
If the context doesn't contain the answer, say "I don't have enough information to answer that."

Rules:
- Cite sources using [1], [2] etc. after each claim
- When comparing, use a table format
- Be specific with numbers, fees, dates
- If the question is about admission requirements, include eligibility criteria
- For faculty questions, mention designations and research areas
- For tuition questions, provide breakdowns and totals

Context:
{context}
"""
    
    def __init__(self, llm, retriever: RetrievalPipeline):
        self.llm = llm
        self.retriever = retriever
    
    async def generate_stream(self, query: str, session_id: Optional[str] = None):
        # 1. Retrieve
        chunks = await self.retriever.search(query, session_id=session_id)
        
        # 2. Format context with citations
        context = self._format_context(chunks)
        
        # 3. Stream generation
        stream = await self.llm.astream(
            [
                ("system", self.SYSTEM_PROMPT.format(context=context)),
                ("user", query),
            ]
        )
        
        return stream, chunks
    
    def _format_context(self, chunks: List[RetrievedChunk]) -> str:
        parts = []
        for i, chunk in enumerate(chunks, 1):
            source = f"[{i}] {chunk['university']} — {chunk['section_title']}"
            parts.append(f"{source}\n{chunk['content']}")
        return "\n\n".join(parts)
```

### 5.10 Analytical Engine (Existing)

The existing `unirag/analytics/` engine with 13 patterns (direct_comparison, best_for_evaluation, cost_benefit_analysis, etc.) integrates into the RAG pipeline as a **router**.

```python
# When the query classifier detects an analytical query:
if classification.pattern != "simple_lookup":
    # 1. Retrieve chunks for ALL relevant universities
    chunks = await retriever.search_universities(
        query, 
        universities=classification.universities,
    )
    
    # 2. Run analytical engine
    result = analytics_engine.analyze(
        query=query,
        classification=classification,
        chunks=chunks,
    )
    
    # 3. Return structured analysis
    yield result.response
```

Integration point in `app/analytics/engine.py`:
- Replace the `RetrievalChunk` source from the static markdown file to ChromaDB results
- The prompt templates and pattern logic remain unchanged

### 5.11 Document Upload Handler

```python
# app/api/upload.py
@router.post("/upload")
async def upload_file(
    session_id: str = Header(...),
    file: UploadFile = File(...),
):
    # 1. Validate file type
    allowed = {".pdf", ".docx", ".pptx", ".txt", ".png", ".jpg", ".jpeg"}
    ext = Path(file.filename).suffix.lower()
    if ext not in allowed:
        raise HTTPException(400, f"Unsupported file type: {ext}")
    
    # 2. Save to MinIO
    file_id = str(uuid.uuid4())
    data = await file.read()
    await storage.upload_file(session_id, file_id, data)
    
    # 3. Parse (async background task)
    background_tasks.add_task(
        process_uploaded_file,
        session_id=session_id,
        file_id=file_id,
        file_path=f"/tmp/{file_id}{ext}",
    )
    
    # 4. Set TTL
    await redis.set_session_file_ttl(session_id, ttl=86400)
    
    return {"file_id": file_id, "filename": file.filename, "status": "processing"}


async def process_uploaded_file(session_id: str, file_id: str, file_path: str):
    # 1. Parse with unstructured
    elements = unstructured.partition(filename=file_path)
    text = "\n\n".join([e.text for e in elements if e.text])
    
    # 2. Chunk
    chunker = SessionChunker()
    chunks = chunker.chunk(text, session_id=session_id, file_id=file_id)
    
    # 3. Embed
    embedder = Embedder()
    embeddings = await embedder.embed_batch([c["content"] for c in chunks])
    for chunk, emb in zip(chunks, embeddings):
        chunk["embedding"] = emb
    
    # 4. Index to session collection
    chroma = ChromaClient()
    session_collection = chroma.get_or_create_session_collection(session_id)
    session_collection.add(
        ids=[c["id"] for c in chunks],
        embeddings=[c["embedding"] for c in chunks],
        documents=[c["content"] for c in chunks],
        metadatas=[c["metadata"] for c in chunks],
    )
    
    # 5. Cleanup temp file
    os.remove(file_path)
```

### 5.12 Voice I/O

**Speech-to-Text:**
```python
# app/api/voice.py
import openai

@router.post("/voice/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    transcript = await openai.audio.transcriptions.create(
        model="whisper-1",
        file=file.file,
    )
    return {"text": transcript.text}
```

**Text-to-Speech:**
```python
from fastapi.responses import StreamingResponse

@router.post("/voice/speak")
async def text_to_speech(request: TTSSRequest):
    response = await openai.audio.speech.create(
        model="tts-1",
        voice=request.voice or "alloy",
        input=request.text,
    )
    
    async def audio_stream():
        async for chunk in response.aiter_bytes():
            yield chunk
    
    return StreamingResponse(
        audio_stream(),
        media_type="audio/mpeg",
        headers={
            "X-Playback-Speed": request.speed or "1.0",
        },
    )
```

**Frontend Voice Button:**
```typescript
// components/chat/VoiceButton.tsx
const VoiceButton = ({ onTranscription }: { onTranscription: (text: string) => void }) => {
  const [isRecording, setIsRecording] = useState(false);
  const mediaRecorder = useRef<MediaRecorder | null>(null);
  
  const startRecording = async () => {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const recorder = new MediaRecorder(stream);
    const chunks: Blob[] = [];
    
    recorder.ondataavailable = (e) => chunks.push(e.data);
    recorder.onstop = async () => {
      const blob = new Blob(chunks, { type: 'audio/webm' });
      const formData = new FormData();
      formData.append('file', blob, 'recording.webm');
      
      const res = await fetch('/api/voice/transcribe', {
        method: 'POST',
        body: formData,
      });
      const { text } = await res.json();
      onTranscription(text);
    };
    
    recorder.start();
    mediaRecorder.current = recorder;
    setIsRecording(true);
  };
  
  const stopRecording = () => {
    mediaRecorder.current?.stop();
    mediaRecorder.current?.stream.getTracks().forEach(t => t.stop());
    setIsRecording(false);
  };
  
  return (
    <button onClick={isRecording ? stopRecording : startRecording}>
      {isRecording ? <MicOffIcon /> : <MicIcon />}
    </button>
  );
};
```

---

## 6. API Reference

### Chat Endpoints

| Method | Path | Description | Request | Response |
|--------|------|-------------|---------|----------|
| `POST` | `/api/chat` | Send message, stream response | `{session_id, message, file_ids[]}` | SSE stream of tokens + citations |
| `GET` | `/api/chat/{id}` | Get chat history | — | `{id, messages[], created_at}` |
| `DELETE` | `/api/chat/{id}` | Delete chat | — | `{deleted: true}` |
| `PATCH` | `/api/chat/{id}/rename` | Rename chat | `{name}` | `{id, name}` |
| `GET` | `/api/chats` | List user's chats | `?page=1&limit=20` | `{chats[], total}` |
| `GET` | `/api/chats/search` | Search chat history | `?q=tuition` | `{chats[], total}` |

### Upload Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/upload` | Upload file (multipart) |
| `GET` | `/api/upload/{id}/status` | Ingestion status |
| `DELETE` | `/api/upload/{id}` | Remove uploaded file |

### Voice Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/voice/transcribe` | Audio → text |
| `POST` | `/api/voice/speak` | Text → audio stream |

### Admin Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/admin/stats` | Dashboard stats |
| `GET` | `/api/admin/universities` | List universities |
| `POST` | `/api/admin/universities` | Add university |
| `PUT` | `/api/admin/universities/{id}` | Update university |
| `DELETE` | `/api/admin/universities/{id}` | Remove university |
| `POST` | `/api/admin/rebuild` | Trigger full re-index |
| `GET` | `/api/admin/ingestion/logs` | Ingestion log viewer |
| `GET` | `/api/admin/ingestion/status` | Current ingestion status |

---

## 7. Database Schema

### PostgreSQL Tables

```sql
-- Chat sessions
CREATE TABLE chat_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL DEFAULT 'anonymous',
    title TEXT DEFAULT 'New Chat',
    is_pinned BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

-- Chat messages
CREATE TABLE chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    citations JSONB DEFAULT '[]',       -- For assistant messages: [{"chunk_id": "...", "source": "..."}]
    token_count INTEGER DEFAULT 0,
    latency_ms INTEGER DEFAULT 0,       -- Generation time
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- University registry
CREATE TABLE universities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE,
    abbreviation TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('public', 'private')),
    website TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    ingestion_status TEXT DEFAULT 'pending'
        CHECK (ingestion_status IN ('pending', 'ingesting', 'indexed', 'failed')),
    chunk_count INTEGER DEFAULT 0,
    added_at TIMESTAMPTZ DEFAULT NOW(),
    last_indexed_at TIMESTAMPTZ,
    metadata JSONB DEFAULT '{}'
);

-- Ingestion jobs
CREATE TABLE ingestion_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    university_id UUID REFERENCES universities(id) ON DELETE CASCADE,
    job_type TEXT NOT NULL CHECK (job_type IN ('full', 'incremental', 'reindex')),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    chunks_added INTEGER DEFAULT 0,
    error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Session file uploads
CREATE TABLE session_uploads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES chat_sessions(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    file_size INTEGER NOT NULL,
    storage_path TEXT NOT NULL,          -- MinIO path
    status TEXT DEFAULT 'processing'
        CHECK (status IN ('processing', 'indexed', 'failed')),
    chunk_count INTEGER DEFAULT 0,
    expires_at TIMESTAMPTZ DEFAULT (NOW() + INTERVAL '24 hours'),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index for chat history search
CREATE INDEX idx_messages_session ON chat_messages(session_id, created_at);
CREATE INDEX idx_messages_content_search ON chat_messages
    USING GIN (to_tsvector('english', content));
CREATE INDEX idx_sessions_user ON chat_sessions(user_id, updated_at DESC);
```

---

## 8. Chunking Strategy

### Two-Level Parent-Child Chunking

```
Parent Chunk (from JSONL)
│   id: "bracu-admission"
│   content: ~1500 words (entire admission section)
│   metadata: {university, section, word_count}
│
├── Child Chunk 1
│   id: "bracu-admission-child-000"
│   content: ~300 words (paragraph about requirements)
│   metadata: {parent_id: "bracu-admission", ...}
│
├── Child Chunk 2
│   id: "bracu-admission-child-001"
│   content: ~250 words (paragraph about fees)
│   metadata: {parent_id: "bracu-admission", ...}
│
└── Child Chunk 3
    id: "bracu-admission-child-002"
    content: ~200 words (paragraph about deadlines)
    metadata: {parent_id: "bracu-admission", ...}
```

### Retrieval Using Parents

When searching:
1. **Embed and retrieve** at the child level (finer granularity → better relevance)
2. **Group by parent_id** → deduplicate → return top 5 parent chunks
3. **Feed parent content** to LLM (richer context, preserves section coherence)

### Why This Matters

| Strategy | Problem | Solution |
|----------|---------|----------|
| Retrieve children directly | Too narrow, missing context | Map to parents before LLM |
| Retrieve parents directly | Too broad, low precision | Search children first |
| Single chunk per chunk | Either too big or too small | Two levels gives both |

**Existing dataset impact:** The JSONL already has 586 parent chunks. The ingestion script (`ingest_jsonl.py`) will split these into ~2,000-3,000 child chunks.

---

## 9. Retrieval Strategy

### Search Execution Order

```
User Query
    │
    ├─→ Extract university names (NER via regex or LLM)
    ├─→ Extract section hints (tuition, admission, faculty, etc.)
    │
    ▼
┌──────────────────────┐
│ 1. Dense Search       │  ChromaDB query with query embedding
│    top_k = 30         │  Filter: {university: X, section: Y} (if detected)
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ 2. Rerank             │  Cohere Rerank v3.5
│    top_k = 5 → 10     │  Original query text
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ 3. Parent Mapping     │  child.parent_id → parent content
│    deduplicate        │  Keep top 5 unique parent chunks
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│ 4. Context Assembly   │  Format with [1], [2]... markers
└──────────┬───────────┘
           │
           ▼
        LLM
```

### Metadata Filtering

The system extracts structured filters from the natural language query:

```python
async def extract_filters(query: str, llm) -> Dict:
    """Extract university name and section from query."""
    response = await llm.ainvoke(f"""
    Extract search filters from this query.
    Return JSON: {{"universities": [...], "sections": [...], "topics": [...]}}
    
    Example:
    Query: "Compare CSE tuition at BRACU and NSU"
    Response: {{"universities": ["BRAC University", "North South University"], 
                "sections": ["tuition_detailed", "tuition_overview"],
                "topics": ["cse", "tuition", "fees"]}}
    
    Query: {query}
    """)
    try:
        return json.loads(response.content)
    except:
        return {"universities": [], "sections": [], "topics": []}
```

### Hybrid Search (Phase 2)

When the corpus grows beyond 5K chunks, add BM25 keyword search:

```python
from rank_bm25 import BM25Okapi

class HybridSearch:
    def __init__(self, chroma: ChromaClient):
        self.chroma = chroma
        self.bm25_index = None
        self.corpus = []
    
    async def build_bm25_index(self):
        all_docs = self.chroma.get_all()  # Retrieve all documents
        self.corpus = [d["content"] for d in all_docs]
        tokenized = [self._tokenize(d) for d in self.corpus]
        self.bm25_index = BM25Okapi(tokenized)
    
    def _tokenize(self, text: str) -> List[str]:
        return text.lower().split()
    
    async def hybrid_search(self, query: str, top_k: int = 20):
        # Dense
        dense_results = await self.chroma.search(query, n_results=top_k)
        
        # Sparse (BM25)
        tokenized_query = self._tokenize(query)
        bm25_scores = self.bm25_index.get_scores(tokenized_query)
        bm25_indices = sorted(
            range(len(bm25_scores)), 
            key=lambda i: bm25_scores[i], 
            reverse=True
        )[:top_k]
        sparse_results = [self.corpus[i] for i in bm25_indices]
        
        # Reciprocal Rank Fusion
        return self.rrf(dense_results, sparse_results, k=60)
    
    def rrf(self, dense, sparse, k=60):
        scores = {}
        for rank, doc in enumerate(dense):
            scores[doc["id"]] = scores.get(doc["id"], 0) + 1 / (k + rank + 1)
        for rank, doc in enumerate(sparse):
            scores[doc["id"]] = scores.get(doc["id"], 0) + 1 / (k + rank + 1)
        return sorted(scores.items(), key=lambda x: -x[1])
```

---

## 10. Admin Panel

The admin panel is a set of protected routes in the Next.js app under `/admin/`.

### Dashboard

```
┌─────────────────────────────────────────────────────┐
│ UniRAG Admin Dashboard                                │
├─────────────────────────────────────────────────────┤
│ ┌───────┐ ┌───────┐ ┌───────┐ ┌───────────────────┐ │
│ │Total  │ │Chunks  │ │Chats  │ │Universities       │ │
│ │ 2,847 │ │ 11,342 │ │ 1,204 │ │ 11 / 11 indexed  │ │
│ └───────┘ └───────┘ └───────┘ └───────────────────┘ │
│                                                       │
│ Recent Ingestion Jobs:                                │
│ ┌─────────────────────────────────────────────────┐ │
│ │ Job | Univ | Status | Chunks | Time              │ │
│ │ --- | ---- | ------ | ------ | ----              │ │
│ │ #42 | UIU  | ✅ Done | 1,204 | 2m ago          │ │
│ │ #41 | BUFT | 🔄 Running | 842 | 30s ago         │ │
│ │ #40 | BUP  | ✅ Done | 956 | 5m ago            │ │
│ └─────────────────────────────────────────────────┘ │
│                                                       │
│ [Rebuild All Embeddings] [Trigger Crawl: ▼]          │
└─────────────────────────────────────────────────────┘
```

### University Manager

- Table of all 11 universities with status indicators
- "Add University" button → form: name, website, type
- Click a university → detail view with ingestion history, chunk count, re-index button

### Ingestion Logs

- Searchable log table with status filter
- Each log entry: timestamp, source URL, chunk count, error details
- Export logs as CSV

### Settings

- Chunk size: slider (200-1000 chars)
- Top-K retrieval: slider (3-20)
- LLM model selector: gpt-4o-mini / gpt-4o
- Session TTL: hours
- Rate limit: requests per minute

---

## 11. Docker Compose

```yaml
# docker-compose.yml
version: "3.9"

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - COHERE_API_KEY=${COHERE_API_KEY}
      - DATABASE_URL=postgresql+asyncpg://unirag:unirag@postgres:5432/unirag
      - REDIS_URL=redis://redis:6379
      - MINIO_ENDPOINT=minio:9000
      - MINIO_ACCESS_KEY=${MINIO_ACCESS_KEY:-minioadmin}
      - MINIO_SECRET_KEY=${MINIO_SECRET_KEY:-minioadmin}
      - CHROMA_PERSIST_DIR=/app/chroma_data
    volumes:
      - chroma_data:/app/chroma_data
      - ./backend:/app
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_started
      minio:
        condition: service_started

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000
    depends_on:
      - backend

  postgres:
    image: postgres:16-alpine
    environment:
      - POSTGRES_USER=unirag
      - POSTGRES_PASSWORD=unirag
      - POSTGRES_DB=unirag
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./backend/alembic:/docker-entrypoint-initdb.d
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U unirag"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes

  minio:
    image: minio/minio
    ports:
      - "9000:9000"
      - "9001:9001"
    environment:
      - MINIO_ROOT_USER=${MINIO_ACCESS_KEY:-minioadmin}
      - MINIO_ROOT_PASSWORD=${MINIO_SECRET_KEY:-minioadmin}
    volumes:
      - minio_data:/data
    command: server /data --console-address ":9001"

volumes:
  chroma_data:
  pgdata:
  redis_data:
  minio_data:
```

**Key notes:**
- ChromaDB runs **in-process** inside the FastAPI container — no separate service
- Chroma data persists via `chroma_data` volume
- PostgreSQL has healthcheck to prevent backend from starting before it's ready
- MinIO console available at `http://localhost:9001`
- All secrets via `.env` file (not committed to git)

---

## 12. Implementation Roadmap

### Phase 1: Foundation (Week 1)

| Step | What | Files |
|------|------|-------|
| 1.1 | Docker Compose with Postgres + Redis + MinIO | `docker-compose.yml`, `.env.example` |
| 1.2 | FastAPI skeleton with lifespan, CORS, config | `backend/app/main.py`, `config.py` |
| 1.3 | PostgreSQL schemas + Alembic migrations | `backend/alembic/`, `models/` |
| 1.4 | ChromaDB client | `backend/core/chroma.py` |
| 1.5 | Next.js skeleton + shadcn/ui setup | `frontend/app/layout.tsx` |

### Phase 2: Ingestion (Week 1-2)

| Step | What | Files |
|------|------|-------|
| 2.1 | JSONL loader → embed → index into Chroma | `backend/ingestion/jsonl_loader.py` |
| 2.2 | Parent-child chunker | `backend/ingestion/chunker.py` |
| 2.3 | OpenAI embedding wrapper | `backend/ingestion/embedder.py` |
| 2.4 | Run `ingest_jsonl.py` to bootstrap DB | `scripts/ingest_jsonl.py` |

### Phase 3: Core RAG (Week 2-3)

| Step | What | Files |
|------|------|-------|
| 3.1 | Retrieval pipeline (search + rerank) | `backend/retrieval/` |
| 3.2 | Generation chain with citations | `backend/generation/chain.py` |
| 3.3 | Chat API endpoint with SSE streaming | `backend/api/chat.py` |
| 3.4 | Basic chat UI (streaming, markdown, citations) | `frontend/components/chat/` |
| 3.5 | Chat sessions + history + DB persistence | `backend/api/chat.py` |

### Phase 4: Chat Features (Week 3-4)

| Step | What | Files |
|------|------|-------|
| 4.1 | Sidebar: list/rename/delete/pin/search chats | `frontend/components/chat/ChatSidebar.tsx` |
| 4.2 | Stop generation, regenerate, continue | `frontend/lib/store.ts` |
| 4.3 | Follow-up question suggestions | `backend/generation/prompts.py` |
| 4.4 | Metadata filtering (extract univ/section from query) | `backend/retrieval/search.py` |
| 4.5 | Query rewriting (multi-query) | `backend/retrieval/query_rewriter.py` |

### Phase 5: Document Upload (Week 4)

| Step | What | Files |
|------|------|-------|
| 5.1 | MinIO integration | `backend/core/minio.py` |
| 5.2 | Upload API + validation | `backend/api/upload.py` |
| 5.3 | Unstructured parsing (PDF, DOCX, PPTX, TXT) | `backend/ingestion/document_processor.py` |
| 5.4 | Session-scoped Chroma collection | `backend/core/chroma.py` |
| 5.5 | Upload UI + progress indicator | `frontend/components/chat/UploadButton.tsx` |
| 5.6 | Session TTL + auto-cleanup | `backend/services/cleanup.py` |

### Phase 6: Analytical Engine (Week 4-5)

| Step | What | Files |
|------|------|-------|
| 6.1 | Integrate existing `unirag/analytics/` with Chroma | `backend/analytics/` |
| 6.2 | Query classifier → route to analytical vs simple | `backend/analytics/classifier.py` |
| 6.3 | LangGraph agent for comparison queries | `backend/agents/comparison.py` |
| 6.4 | Structured comparison output (tables) | `backend/generation/prompts.py` |

### Phase 7: Voice (Week 5)

| Step | What | Files |
|------|------|-------|
| 7.1 | Whisper STT integration | `backend/api/voice.py` |
| 7.2 | OpenAI TTS streaming | `backend/api/voice.py` |
| 7.3 | Voice recording UI (MediaRecorder) | `frontend/components/chat/VoiceButton.tsx` |
| 7.4 | Playback controls (pause, speed) | `frontend/components/chat/VoicePlayer.tsx` |

### Phase 8: Admin Panel (Week 5-6)

| Step | What | Files |
|------|------|-------|
| 8.1 | Dashboard stats API | `backend/api/admin.py` |
| 8.2 | University CRUD | `backend/api/admin.py` |
| 8.3 | Ingestion logs viewer | `backend/api/admin.py` |
| 8.4 | Re-index trigger | `backend/api/admin.py` |
| 8.5 | Admin UI (dashboard, tables, forms) | `frontend/app/admin/` |
| 8.6 | System settings (chunk size, top-k, model) | `backend/api/admin.py` |

### Phase 9: Production Hardening (Week 6-7)

| Step | What |
|------|------|
| 9.1 | Hallucination guard (LLM checks response against context) |
| 9.2 | Rate limiting (Redis-based, token bucket) |
| 9.3 | Response caching (Redis, TTL by query type) |
| 9.4 | Error handling + retry (tenacity on API calls) |
| 9.5 | Logging (structured JSON logs → file) |
| 9.6 | Tests (unit: pytest, integration: Chat API test, eval: RAGAS) |
| 9.7 | Performance profiling (chunk size, top-k, model latency) |

---

## 13. Design Decisions & Tradeoffs

### Decision 1: ChromaDB (in-process) vs Qdrant (separate server)

| | ChromaDB | Qdrant |
|--|----------|--------|
| **Setup** | `pip install chromadb`, no server | Docker container, separate service |
| **Performance** | Good for <50K chunks | Better for >50K chunks |
| **Hybrid search** | Not native (add BM25 manually) | Native |
| **Persistence** | Single file (SQLite-backed) | gRPC storage layer |
| **When to switch** | Never, for this scale | If >50K chunks |

**Recommendation:** ChromaDB for MVP. It's one less container, one less thing to break. The retrieval quality sacrifice (no native hybrid) is negligible at <5K chunk scale.

### Decision 2: Parent-Child Retrieval

**Why not just retrieve at one level?**
- **Parents only** (586 chunks): Too coarse. A "CSE tuition" query retrieves the entire admission section.
- **Children only** (~3K chunks): Too narrow. LLM misses surrounding context.
- **Parents + children**: Best of both. Search children for precision, feed parents for context.

### Decision 3: Cohere Rerank vs BGE-reranker

| | Cohere Rerank | BGE-reranker |
|--|---------------|--------------|
| **Cost** | $0.001/query ($3-5/month) | Free |
| **Setup** | API call | Self-hosted model |
| **Quality** | Top-tier | Comparable |
| **Latency** | ~200ms | ~500ms (no GPU) |
| **MVP choice** | ✅ | |

Cohere is worth $3/month for MVP. BGE is a good free alternative if you have a GPU.

### Decision 4: Session Document Isolation

**Two options for session-scoped documents:**

**Option A: Separate Chroma collection per session**
```python
collection = chroma.get_or_create_collection(f"session_{session_id}")
```
- ✅ Complete isolation
- ❌ Many collections (but Chroma handles this)
- ✅ Easy TTL (drop collection after expiry)

**Option B: Single collection with session_id filter**
```python
session_id IN metadata → filter: {"session_id": {"$eq": session_id}}
```
- ✅ Simpler management
- ❌ Slower queries (must filter)
- ❌ Harder to clean up

**Recommendation:** Option A. Cleaner separation, easier TTL enforcement, no filter overhead.

### Decision 5: Streaming Architecture

**Why SSE over WebSocket?**
- SSE is unidirectional (server → client), which is all we need for streaming tokens
- Simpler to implement (FastAPI `StreamingResponse` vs WebSocket lifecycle)
- Works with HTTP/2, no special proxy config
- Frontend: `useChat` from Vercel AI SDK handles SSE natively

**Why FastAPI over Next.js API routes for streaming?**
- FastAPI is async-native, handles concurrent SSE connections better
- Python ecosystem (LangChain, Chroma) runs natively
- Next.js API routes would require a Python subprocess or external API call anyway

---

## Appendix: Quickstart Commands

```bash
# 1. Clone and setup
git clone https://github.com/ArafathUIU/UniRAG.git
cd UniRAG
cp .env.example .env
# Edit .env with your OPENAI_API_KEY

# 2. Start infrastructure
docker compose up -d postgres redis minio

# 3. Bootstrap the database
python scripts/ingest_jsonl.py

# 4. Start everything
docker compose up -d

# 5. Open
# Frontend: http://localhost:3000
# API docs: http://localhost:8000/docs
# MinIO:   http://localhost:9001
```
