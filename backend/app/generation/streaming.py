import json
from typing import AsyncGenerator


async def sse_stream(stream: AsyncGenerator, citations: list) -> AsyncGenerator[str, None]:
    full_response = ""
    async for chunk in stream:
        token = chunk.content if hasattr(chunk, "content") else str(chunk)
        full_response += token
        yield f"data: {json.dumps({'type': 'token', 'data': token})}\n\n"

    yield f"data: {json.dumps({'type': 'citations', 'data': citations})}\n\n"
    yield f"data: {json.dumps({'type': 'done', 'data': full_response})}\n\n"
    yield "data: [DONE]\n\n"
