from langchain_openai import ChatOpenAI

from app.config import settings
from app.generation.prompts import HALLUCINATION_CHECK_PROMPT


class HallucinationGuard:
    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            api_key=settings.openai_api_key,
            temperature=0,
        )

    async def check(self, context: str, answer: str) -> str:
        response = await self.llm.ainvoke(
            HALLUCINATION_CHECK_PROMPT.format(context=context, answer=answer)
        )
        return response.content.strip()
