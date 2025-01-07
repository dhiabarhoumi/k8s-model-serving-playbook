"""vLLM client (alternative LLM runtime)"""

import httpx
import logging
from typing import Dict, Any, List
import random

logger = logging.getLogger(__name__)


class VLLMClient:
    """Client for vLLM"""
    
    def __init__(self, base_url: str, mock: bool = False):
        self.base_url = base_url
        self.mock = mock
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def generate(
        self,
        model: str,
        prompt: str,
        max_tokens: int = 128,
        temperature: float = 0.7,
        top_p: float = 0.9,
        timeout: float = 3.0,
    ) -> Dict[str, Any]:
        """Generate text"""
        if self.mock:
            generated = "This is a mock vLLM generated response."
            prompt_tokens = len(prompt.split())
            completion_tokens = len(generated.split())
            
            return {
                "generated_text": generated,
                "model": model,
                "usage": {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": prompt_tokens + completion_tokens,
                    "cost_usd": 0.00009,
                },
                "finish_reason": "stop",
            }
        
        try:
            response = await self.client.post(
                f"{self.base_url}/v1/completions",
                json={
                    "model": model,
                    "prompt": prompt,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    "top_p": top_p,
                },
                timeout=timeout,
            )
            response.raise_for_status()
            
            data = response.json()
            choice = data["choices"][0]
            
            return {
                "generated_text": choice["text"],
                "model": model,
                "usage": {
                    "prompt_tokens": data["usage"]["prompt_tokens"],
                    "completion_tokens": data["usage"]["completion_tokens"],
                    "total_tokens": data["usage"]["total_tokens"],
                    "cost_usd": 0.0001,
                },
                "finish_reason": choice.get("finish_reason", "stop"),
            }
            
        except Exception as e:
            logger.error(f"vLLM generate request failed: {e}")
            raise
    
    async def embed(
        self,
        model: str,
        texts: List[str],
        timeout: float = 0.3,
    ) -> Dict[str, Any]:
        """Generate embeddings (vLLM supports embeddings too)"""
        if self.mock:
            embedding_dim = 384
            embeddings = [
                [random.gauss(0, 0.1) for _ in range(embedding_dim)]
                for _ in texts
            ]
            return {
                "embeddings": embeddings,
                "model": model,
                "usage": {"tokens": sum(len(t.split()) for t in texts)},
            }
        
        try:
            response = await self.client.post(
                f"{self.base_url}/v1/embeddings",
                json={
                    "model": model,
                    "input": texts,
                },
                timeout=timeout,
            )
            response.raise_for_status()
            
            data = response.json()
            embeddings = [item["embedding"] for item in data["data"]]
            
            return {
                "embeddings": embeddings,
                "model": model,
                "usage": {"tokens": data["usage"]["total_tokens"]},
            }
            
        except Exception as e:
            logger.error(f"vLLM embed request failed: {e}")
            raise
    
    async def health(self) -> bool:
        """Check if vLLM is healthy"""
        if self.mock:
            return True
        
        try:
            response = await self.client.get(
                f"{self.base_url}/health",
                timeout=2.0,
            )
            return response.status_code == 200
        except Exception:
            return False
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
