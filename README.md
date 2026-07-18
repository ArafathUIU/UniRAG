# UniRAG

RAG chatbot for Bangladeshi universities. Built with FastAPI, Next.js, ChromaDB, LangChain, and OpenAI.

## Quick Start

```bash
cp .env.example .env
# Edit .env with your API keys
docker compose up
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- MinIO Console: http://localhost:9001

## Data Ingestion

```bash
# Bootstrap ChromaDB from the existing JSONL dataset
python scripts/ingest_jsonl.py

# Full re-index
python scripts/rebuild_embeddings.py
```

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full design document.

## Tech Stack

| Layer | Choice |
|-------|--------|
| Backend | FastAPI + LangChain |
| Frontend | Next.js 14 + Tailwind |
| Vector DB | ChromaDB |
| Relational | PostgreSQL |
| Cache | Redis |
| Object Store | MinIO |
| LLM | OpenAI GPT-4o-mini |
| Embeddings | text-embedding-3-small |
| Reranker | Cohere Rerank v3.5 |
