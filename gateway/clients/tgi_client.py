"""TGI (Text Generation Inference) client"""

import httpx
import logging
from typing import Dict, Any, Optional
import random

logger = logging.getLogger(__name__)


class TGIClient:
    """Client for Text Generation Inference"""
    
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
        """
        Generate text.
        
        Args:
            model: Model name
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            top_p: Nucleus sampling parameter
            timeout: Request timeout
            
        Returns:
            Dict with generated text and usage
        """
        if self.mock:
            # Mock response
            generated = "This is a mock generated response for testing purposes."
            prompt_tokens = len(prompt.split())
            completion_tokens = len(generated.split())
            
            return {
                "generated_text": generated,
                "model": model,
                "usage": {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": prompt_tokens + completion_tokens,
                    "cost_usd": 0.0001,
                },
                "finish_reason": "stop",
            }
        
        try:
            response = await self.client.post(
                f"{self.base_url}/generate",
                json={
                    "inputs": prompt,
                    "parameters": {
                        "max_new_tokens": max_tokens,
                        "temperature": temperature,
                        "top_p": top_p,
                        "do_sample": temperature > 0,
                    },
                },
                timeout=timeout,
            )
            response.raise_for_status()
            
            data = response.json()
            
            generated = data["generated_text"]
            prompt_tokens = len(prompt.split())
            completion_tokens = len(generated.split())
            
            # Calculate cost (placeholder)
            cost_per_1k_input = 0.0003
            cost_per_1k_output = 0.0006
            cost = (
                (prompt_tokens / 1000.0) * cost_per_1k_input +
                (completion_tokens / 1000.0) * cost_per_1k_output
            )
            
            return {
                "generated_text": generated,
                "model": model,
                "usage": {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": prompt_tokens + completion_tokens,
                    "cost_usd": round(cost, 6),
                },
                "finish_reason": data.get("finish_reason", "stop"),
            }
            
        except Exception as e:
            logger.error(f"TGI generate request failed: {e}")
            raise
    
    async def health(self) -> bool:
        """Check if TGI is healthy"""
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
