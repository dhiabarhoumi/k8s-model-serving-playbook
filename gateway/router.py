"""Request router with fallback and health checking"""

import asyncio
import logging
from typing import Dict, Any, Optional

from gateway.clients.tei_client import TEIClient
from gateway.clients.tgi_client import TGIClient
from gateway.clients.vllm_client import VLLMClient
from gateway.clients.triton_client import TritonClient
from gateway.settings import settings

logger = logging.getLogger(__name__)

# Initialize clients
tei_client = TEIClient(settings.tei_url, settings.mock_backends)
tgi_client = TGIClient(settings.tgi_url, settings.mock_backends)
vllm_client = VLLMClient(settings.vllm_url, settings.mock_backends)
triton_client = TritonClient(settings.triton_url, settings.mock_backends)

# Routing map
ROUTE_MAP = {
    "embed": [tei_client, vllm_client] if settings.enable_fallback else [tei_client],
    "generate": [tgi_client, vllm_client] if settings.enable_fallback else [tgi_client],
    "classify": [triton_client],
}


async def route_request(endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Route request to appropriate backend with fallback support.
    
    Args:
        endpoint: API endpoint (embed, generate, classify)
        payload: Request payload
        
    Returns:
        Response from backend
        
    Raises:
        Exception: If all backends fail
    """
    clients = ROUTE_MAP.get(endpoint, [])
    
    if not clients:
        raise ValueError(f"Unknown endpoint: {endpoint}")
    
    last_error = None
    
    for i, client in enumerate(clients):
        is_primary = i == 0
        
        try:
            logger.debug(
                f"Routing {endpoint} to {client.__class__.__name__} "
                f"(primary={is_primary})"
            )
            
            if endpoint == "embed":
                result = await client.embed(
                    payload["model"],
                    payload["input"],
                    timeout=settings.timeout_embed,
                )
            elif endpoint == "generate":
                result = await client.generate(
                    payload["model"],
                    payload["prompt"],
                    max_tokens=payload.get("max_tokens", 128),
                    temperature=payload.get("temperature", 0.7),
                    top_p=payload.get("top_p", 0.9),
                    timeout=settings.timeout_generate,
                )
            elif endpoint == "classify":
                result = await client.classify(
                    payload["model"],
                    payload["features"],
                    timeout=settings.timeout_classify,
                )
            else:
                raise ValueError(f"Unknown endpoint: {endpoint}")
            
            if not is_primary:
                logger.warning(
                    f"Fallback succeeded: {endpoint} routed to "
                    f"{client.__class__.__name__}"
                )
            
            return result
            
        except Exception as e:
            last_error = e
            logger.error(
                f"Backend {client.__class__.__name__} failed for {endpoint}: {e}"
            )
            
            # Don't try fallback if explicitly disabled or last client
            if not settings.enable_fallback or i == len(clients) - 1:
                break
            
            # Try next backend
            continue
    
    # All backends failed
    raise Exception(f"All backends failed for {endpoint}: {last_error}")


async def check_backend_health() -> Dict[str, str]:
    """
    Check health of all backends.
    
    Returns:
        Dict mapping backend name to health status
    """
    health_checks = {
        "tei": tei_client.health(),
        "tgi": tgi_client.health(),
        "vllm": vllm_client.health(),
        "triton": triton_client.health(),
    }
    
    results = {}
    
    for name, check in health_checks.items():
        try:
            is_healthy = await asyncio.wait_for(check, timeout=2.0)
            results[name] = "healthy" if is_healthy else "unhealthy"
        except asyncio.TimeoutError:
            results[name] = "timeout"
        except Exception as e:
            logger.error(f"Health check failed for {name}: {e}")
            results[name] = "error"
    
    return results
