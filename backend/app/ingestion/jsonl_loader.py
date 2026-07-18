from typing import List, Dict

from app.core.chroma import chroma
from app.ingestion.embedder import Embedder
from app.ingestion.chunker import Chunker


class JSONLLoader:
    def __init__(self, embedder: Embedder):
        self.embedder = embedder
        self.chunker = Chunker()

    async def load(self, jsonl_path: str):
        import json

        with open(jsonl_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        all_chunks = []

        for line in lines:
            parent = json.loads(line)
            parent_chunk = self.chunker.make_chunk(
                chunk_id=parent["id"],
                content=parent["content"],
                metadata={
                    "university": parent["university"],
                    "abbreviation": parent["abbreviation"],
                    "section": parent["section"],
                    "section_title": parent["section_title"],
                    "word_count": parent["word_count"],
                    "chunk_type": "parent",
                    "parent_id": parent["id"],
                    "source_file": "Bangladesh_University_Knowledge_Base.md",
                    "topics": parent.get("hierarchy", {}).get("topics", []),
                    "content_type": parent.get("hierarchy", {}).get("content_type", "narrative"),
                },
                hierarchy=parent.get("hierarchy", {}),
            )
            all_chunks.append(parent_chunk)

            children = self.chunker.split_into_children(parent)
            all_chunks.extend(children)

        for i in range(0, len(all_chunks), 100):
            batch = all_chunks[i:i + 100]
            embeddings = await self.embedder.embed_batch([c["content"] for c in batch])
            for chunk, embedding in zip(batch, embeddings):
                chunk["embedding"] = embedding
            chroma.add_chunks(batch)

        return len(all_chunks)


class Indexer:
    def __init__(self, embedder: Embedder):
        self.embedder = embedder
        self.chunker = Chunker()

    async def index_document(self, text: str, session_id: str, file_id: str) -> int:
        paragraphs = [p for p in text.split("\n\n") if p.strip()]
        chunks = []

        for i, para in enumerate(paragraphs):
            chunk_id = f"{session_id}-{file_id}-{i:04d}"
            chunks.append({
                "id": chunk_id,
                "content": para,
                "metadata": {
                    "session_id": session_id,
                    "source_file": file_id,
                    "chunk_type": "child",
                    "word_count": len(para.split()),
                },
            })

        for i in range(0, len(chunks), 100):
            batch = chunks[i:i + 100]
            embeddings = await self.embedder.embed_batch([c["content"] for c in batch])
            for chunk, embedding in zip(batch, embeddings):
                chunk["embedding"] = embedding

            session_collection = chroma.get_or_create_session_collection(session_id)
            session_collection.add(
                ids=[c["id"] for c in batch],
                embeddings=[c["embedding"] for c in batch],
                documents=[c["content"] for c in batch],
                metadatas=[c["metadata"] for c in batch],
            )

        return len(chunks)
