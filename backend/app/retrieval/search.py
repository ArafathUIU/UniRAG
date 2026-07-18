from typing import Optional, List, Dict

from app.core.chroma import chroma
from app.ingestion.embedder import Embedder
from app.retrieval.reranker import Reranker
from app.retrieval.citation import format_context


class RetrievalPipeline:
    def __init__(self, embedder: Embedder, reranker: Reranker, top_k: int = 5):
        self.embedder = embedder
        self.reranker = reranker
        self.top_k = top_k

    async def search(
        self,
        query: str,
        university_filter: Optional[str] = None,
        section_filter: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> List[Dict]:
        where = {}
        if university_filter:
            where["university"] = {"$eq": university_filter}
        if section_filter:
            where["section"] = {"$eq": section_filter}

        query_embedding = await self.embedder.embed(query)

        global_results = chroma.search(
            query_embedding=query_embedding,
            n_results=20,
            where=where or None,
        )

        all_results = list(global_results)

        if session_id:
            session_collection = chroma.get_or_create_session_collection(session_id)
            session_results = session_collection.query(
                query_embeddings=[query_embedding],
                n_results=10,
                include=["documents", "metadatas", "distances"],
            )
            if session_results["ids"]:
                for i in range(len(session_results["ids"][0])):
                    all_results.append({
                        "id": session_results["ids"][0][i],
                        "content": session_results["documents"][0][i],
                        "metadata": session_results["metadatas"][0][i],
                        "distance": session_results["distances"][0][i],
                    })

        merged = self._deduplicate(all_results)
        reranked = await self.reranker.rerank(query, merged, top_n=self.top_k + 5)
        return reranked[:self.top_k]

    def _deduplicate(self, results: List[Dict]) -> List[Dict]:
        seen = set()
        deduped = []
        for r in results:
            if r["id"] not in seen:
                seen.add(r["id"])
                deduped.append(r)
        return deduped
