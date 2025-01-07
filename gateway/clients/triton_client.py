"""NVIDIA Triton Inference Server client"""

import httpx
import logging
from typing import Dict, Any
import time
import random

logger = logging.getLogger(__name__)


class TritonClient:
    """Client for NVIDIA Triton Inference Server"""
    
    def __init__(self, base_url: str, mock: bool = False):
        self.base_url = base_url
        self.mock = mock
        self.client = httpx.AsyncClient(timeout=10.0)
    
    async def classify(
        self,
        model: str,
        features: Dict[str, Any],
        timeout: float = 0.7,
    ) -> Dict[str, Any]:
        """
        Run inference on Triton model.
        
        Args:
            model: Model name
            features: Input features
            timeout: Request timeout
            
        Returns:
            Dict with prediction and metadata
        """
        start_time = time.time()
        
        if self.mock:
            # Mock response
            prediction = "legitimate" if random.random() > 0.3 else "fraud"
            confidence = random.uniform(0.7, 0.99)
            
            return {
                "prediction": prediction,
                "confidence": round(confidence, 4),
                "model": model,
                "latency_ms": round((time.time() - start_time) * 1000, 2),
            }
        
        try:
            # Convert features to Triton input format
            inputs = []
            for key, value in features.items():
                inputs.append({
                    "name": key,
                    "shape": [1],
                    "datatype": "FP32" if isinstance(value, float) else "INT32",
                    "data": [value],
                })
            
            response = await self.client.post(
                f"{self.base_url}/v2/models/{model}/infer",
                json={"inputs": inputs},
                timeout=timeout,
            )
            response.raise_for_status()
            
            data = response.json()
            
            # Parse output (assuming binary classification)
            outputs = data["outputs"]
            prediction_output = outputs[0]["data"][0]
            
            # Convert to readable format
            if isinstance(prediction_output, (int, float)):
                prediction = "positive" if prediction_output > 0.5 else "negative"
                confidence = abs(prediction_output)
            else:
                prediction = str(prediction_output)
                confidence = None
            
            return {
                "prediction": prediction,
                "confidence": confidence,
                "model": model,
                "latency_ms": round((time.time() - start_time) * 1000, 2),
            }
            
        except Exception as e:
            logger.error(f"Triton classify request failed: {e}")
            raise
    
    async def health(self) -> bool:
        """Check if Triton is healthy"""
        if self.mock:
            return True
        
        try:
            response = await self.client.get(
                f"{self.base_url}/v2/health/ready",
                timeout=2.0,
            )
            return response.status_code == 200
        except Exception:
            return False
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
