import hashlib
import time
from typing import Optional

import redis.asyncio as aioredis

from app.config import settings


class CacheClient:
    def __init__(self):
        self.client: Optional[aioredis.Redis] = None

    async def connect(self):
        self.client = aioredis.from_url(settings.redis_url, decode_responses=True)

    async def disconnect(self):
        if self.client:
            await self.client.aclose()

    async def get_cached_response(self, query: str) -> Optional[str]:
        key = f"llm_cache:{hashlib.md5(query.encode()).hexdigest()}"
        return await self.client.get(key)

    async def cache_response(self, query: str, response: str, ttl: int = 3600):
        key = f"llm_cache:{hashlib.md5(query.encode()).hexdigest()}"
        await self.client.setex(key, ttl, response)

    async def check_rate_limit(self, user_id: str, max_requests: int = 30, window: int = 60) -> bool:
        key = f"ratelimit:{user_id}:{int(time.time() / window)}"
        count = await self.client.incr(key)
        if count == 1:
            await self.client.expire(key, window)
        return count <= max_requests

    async def set_session_file_ttl(self, session_id: str, ttl: int = 86400):
        await self.client.setex(f"session_files:{session_id}", ttl, "1")

    async def is_session_expired(self, session_id: str) -> bool:
        return await self.client.get(f"session_files:{session_id}") is None

    async def delete(self, key: str):
        await self.client.delete(key)


cache = CacheClient()
