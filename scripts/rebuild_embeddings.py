#!/usr/bin/env python3
"""Full re-index: drop and rebuild the ChromaDB collection from JSONL."""
import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.core.chroma import chroma
from app.ingestion.embedder import Embedder
from app.ingestion.jsonl_loader import JSONLLoader


async def main():
    jsonl_path = Path(__file__).resolve().parent.parent / "docs" / "research" / "rag-bangladesh-university-chatbot" / "bangladesh-university-rag-dataset.jsonl"

    if not jsonl_path.exists():
        print(f"Dataset not found at {jsonl_path}")
        sys.exit(1)

    print("Dropping existing collection...")
    chroma.connect()
    chroma.delete_collection("bangladesh_universities")
    chroma.disconnect()

    print("Re-creating and re-indexing...")
    chroma.connect()
    chroma.main_collection = chroma.client.get_or_create_collection(
        name="bangladesh_universities",
        metadata={"hnsw:space": "cosine"},
    )
    embedder = Embedder()
    loader = JSONLLoader(embedder=embedder)

    total = await loader.load(str(jsonl_path))
    print(f"Re-indexed {total} chunks")
    chroma.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
