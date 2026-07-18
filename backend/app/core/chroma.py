from typing import Optional, List, Dict
import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings


class ChromaClient:
    def __init__(self):
        self.client = None
        self.main_collection = None

    def connect(self):
        self.client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.main_collection = self.client.get_or_create_collection(
            name="bangladesh_universities",
            metadata={"hnsw:space": "cosine"},
        )

    def disconnect(self):
        self.client = None
        self.main_collection = None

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
        ids = [c["id"] for c in chunks]
        embeddings = [c["embedding"] for c in chunks]
        documents = [c["content"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        self.main_collection.add(
            ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas,
        )

    def delete_collection(self, name: str):
        self.client.delete_collection(name)

    def get_or_create_session_collection(self, session_id: str):
        return self.client.get_or_create_collection(
            name=f"session_{session_id}",
            metadata={"hnsw:space": "cosine"},
        )

    def get_all_documents(self) -> List[Dict]:
        results = self.main_collection.get(include=["documents", "metadatas"])
        return self._format_results(results)

    def _format_results(self, results) -> List[Dict]:
        formatted = []
        if not results["ids"]:
            return formatted
        for i in range(len(results["ids"][0])):
            formatted.append({
                "id": results["ids"][0][i],
                "content": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i] if results.get("distances") else 0,
            })
        return formatted


chroma = ChromaClient()
