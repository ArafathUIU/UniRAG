from typing import Optional, List, Dict
import cohere

from app.config import settings
from app.core.chroma import chroma
from app.ingestion.embedder import Embedder


class Reranker:
    def __init__(self):
        self.client = cohere.Client(settings.cohere_api_key) if settings.cohere_api_key else None

    async def rerank(self, query: str, chunks: List[Dict], top_n: int = 10) -> List[Dict]:
        if not chunks or not self.client:
            return chunks[:top_n]

        documents = [c["content"] for c in chunks]
        try:
            response = self.client.rerank(
                query=query,
                documents=documents,
                model="rerank-v3.5",
                top_n=min(top_n, len(documents)),
            )
            results = []
            for r in response.results:
                idx = r.index
                chunks[idx]["relevance_score"] = r.relevance_score
                results.append(chunks[idx])
            return results
        except Exception:
            return chunks[:top_n]
