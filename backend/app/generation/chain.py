import json
from typing import AsyncGenerator, Tuple, List, Dict, Optional

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from app.config import settings
from app.retrieval.search import RetrievalPipeline
from app.retrieval.citation import format_context, format_citations
from app.generation.prompts import SYSTEM_PROMPT, QUERY_EXTRACTION_PROMPT


class GenerationChain:
    def __init__(self, retriever: RetrievalPipeline):
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            api_key=settings.openai_api_key,
            temperature=0.1,
            streaming=True,
        )
        self.retriever = retriever

    async def extract_filters(self, query: str) -> Dict:
        try:
            response = await self.llm.ainvoke(
                QUERY_EXTRACTION_PROMPT.format(query=query)
            )
            return json.loads(response.content)
        except Exception:
            return {"universities": [], "sections": [], "topics": []}

    async def generate_stream(
        self,
        query: str,
        session_id: Optional[str] = None,
    ) -> Tuple[AsyncGenerator[str, None], List[Dict]]:
        filters = await self.extract_filters(query)
        university = filters["universities"][0] if filters.get("universities") else None
        section = filters["sections"][0] if filters.get("sections") else None

        chunks = await self.retriever.search(
            query=query,
            university_filter=university,
            section_filter=section,
            session_id=session_id,
        )

        context = format_context(chunks)
        citations = format_citations(chunks)

        messages = [
            SystemMessage(content=SYSTEM_PROMPT.format(context=context)),
            HumanMessage(content=query),
        ]

        stream = self.llm.astream(messages)
        return stream, citations, chunks
