from typing import List
from langchain_openai import OpenAIEmbeddings

from app.config import settings


class Embedder:
    def __init__(self):
        self.client = OpenAIEmbeddings(
            model="text-embedding-3-small",
            api_key=settings.openai_api_key,
        )

    async def embed(self, text: str) -> List[float]:
        response = await self.client.aembed_query(text)
        return response

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        responses = await self.client.aembed_documents(texts)
        return responses
