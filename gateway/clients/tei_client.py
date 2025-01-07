"""TEI (Text Embeddings Inference) client"""

import httpx
import logging
from typing import List, Dict, Any
import random

logger = logging.getLogger(__name__)


class TEIClient:
    """Client for Text Embeddings Inference"""
    
    def __init__(self, base_url: str, mock: bool = False):
        self.base_url = base_url
        self.mock = mock
        self.client = httpx.AsyncClient(timeout=10.0)
    
    async def embed(
        self,
        model: str,
        texts: List[str],
        timeout: float = 0.3,
    ) -> Dict[str, Any]:
        """
        Generate embeddings.
        
        Args:
            model: Model name
            texts: List of texts to embed
            timeout: Request timeout
            
        Returns:
            Dict with embeddings and usage
        """
        if self.mock:
            # Mock response
            embedding_dim = 384  # bge-small dimension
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
                f"{self.base_url}/embed",
                json={"inputs": texts},
                timeout=timeout,
            )
            response.raise_for_status()
            
            data = response.json()
            
            return {
                "embeddings": data,
                "model": model,
                "usage": {"tokens": sum(len(t.split()) for t in texts)},
            }
            
        except Exception as e:
            logger.error(f"TEI embed request failed: {e}")
            raise
    
    async def health(self) -> bool:
        """Check if TEI is healthy"""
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
