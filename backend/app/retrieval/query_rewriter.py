from typing import List
import json


class QueryRewriter:
    REWRITE_PROMPT = """Given the user's question, generate 2-3 search queries 
that would find relevant information. Each query should capture a different aspect.
Return as JSON array of strings.

User question: {query}
"""

    async def rewrite(self, query: str, llm) -> List[str]:
        queries = [query]
        try:
            response = await llm.ainvoke(self.REWRITE_PROMPT.format(query=query))
            variants = json.loads(response.content)
            queries.extend(variants)
        except Exception:
            pass
        return queries[:3]
