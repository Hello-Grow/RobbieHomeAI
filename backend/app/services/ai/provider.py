import json
from collections.abc import AsyncIterator
from typing import Protocol
import httpx
from ...config import get_settings


class AIProvider(Protocol):
    async def chat(self, prompt: str) -> str: ...
    async def available(self) -> bool: ...


class OllamaProvider:
    async def available(self) -> bool:
        settings = get_settings()
        if not settings.ollama_model:
            return False
        try:
            async with httpx.AsyncClient(timeout=2) as client:
                response = await client.get(f"{settings.ollama_url}/api/tags")
                return response.is_success
        except httpx.HTTPError:
            return False

    async def chat(self, prompt: str) -> str:
        settings = get_settings()
        if not settings.ollama_model:
            raise RuntimeError("No local model configured")
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(f"{settings.ollama_url}/api/generate", json={"model": settings.ollama_model, "prompt": prompt, "stream": False, "options": {"num_ctx": settings.ollama_num_ctx, "num_predict": settings.ollama_num_predict}})
            response.raise_for_status()
            return response.json()["response"]

    async def chat_stream(self, prompt: str) -> AsyncIterator[str]:
        """Yield Ollama's fragments immediately rather than waiting for completion."""
        settings = get_settings()
        if not settings.ollama_model:
            raise RuntimeError("No local model configured")
        async with httpx.AsyncClient(timeout=90) as client:
            async with client.stream("POST", f"{settings.ollama_url}/api/generate", json={"model": settings.ollama_model, "prompt": prompt, "stream": True, "options": {"num_ctx": settings.ollama_num_ctx, "num_predict": settings.ollama_num_predict}}) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        chunk = json.loads(line).get("response", "")
                        if chunk:
                            yield chunk
