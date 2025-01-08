"""Token and cost accounting"""

import time
from typing import Dict
from collections import defaultdict
import logging

from gateway.settings import settings

logger = logging.getLogger(__name__)

# Usage tracking per API key
usage_stats: Dict[str, Dict] = defaultdict(
    lambda: {
        "requests": 0,
        "tokens": {"prompt": 0, "completion": 0, "total": 0},
        "cost_usd": 0.0,
        "by_model": defaultdict(lambda: {"requests": 0, "tokens": 0, "cost": 0.0}),
        "by_endpoint": defaultdict(lambda: {"requests": 0, "tokens": 0}),
        "first_seen": time.time(),
        "last_seen": time.time(),
    }
)


def calculate_cost(
    endpoint: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
) -> float:
    """
    Calculate cost in USD.
    
    Args:
        endpoint: API endpoint
        model: Model name
        prompt_tokens: Number of prompt tokens
        completion_tokens: Number of completion tokens
        
    Returns:
        Cost in USD
    """
    if endpoint == "embed":
        # Embeddings cost
        total_tokens = prompt_tokens
        cost_per_1k = settings.cost_tei_embed
        return (total_tokens / 1000.0) * cost_per_1k
    
    elif endpoint == "generate":
        # Generation cost (different for input/output)
        if "tgi" in model.lower() or "phi" in model.lower():
            input_cost = (prompt_tokens / 1000.0) * settings.cost_tgi_input
            output_cost = (completion_tokens / 1000.0) * settings.cost_tgi_output
        else:  # vLLM or others
            input_cost = (prompt_tokens / 1000.0) * settings.cost_vllm_input
            output_cost = (completion_tokens / 1000.0) * settings.cost_vllm_output
        
        return input_cost + output_cost
    
    elif endpoint == "classify":
        # Triton inference cost (flat per request)
        return settings.cost_triton_request
    
    else:
        return 0.0


async def track_usage(
    api_key: str,
    endpoint: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
):
    """
    Track usage for an API key.
    
    Args:
        api_key: API key
        endpoint: API endpoint
        model: Model name
        prompt_tokens: Number of prompt tokens
        completion_tokens: Number of completion tokens
    """
    stats = usage_stats[api_key]
    
    # Calculate cost
    cost = calculate_cost(endpoint, model, prompt_tokens, completion_tokens)
    total_tokens = prompt_tokens + completion_tokens
    
    # Update global stats
    stats["requests"] += 1
    stats["tokens"]["prompt"] += prompt_tokens
    stats["tokens"]["completion"] += completion_tokens
    stats["tokens"]["total"] += total_tokens
    stats["cost_usd"] += cost
    stats["last_seen"] = time.time()
    
    # Update per-model stats
    stats["by_model"][model]["requests"] += 1
    stats["by_model"][model]["tokens"] += total_tokens
    stats["by_model"][model]["cost"] += cost
    
    # Update per-endpoint stats
    stats["by_endpoint"][endpoint]["requests"] += 1
    stats["by_endpoint"][endpoint]["tokens"] += total_tokens
    
    logger.debug(
        f"Usage tracked: api_key={api_key}, endpoint={endpoint}, "
        f"model={model}, tokens={total_tokens}, cost=${cost:.6f}"
    )


async def get_usage_stats(api_key: str) -> Dict:
    """
    Get usage statistics for an API key.
    
    Args:
        api_key: API key
        
    Returns:
        Dict with usage statistics
    """
    if api_key not in usage_stats:
        return {
            "api_key": api_key,
            "message": "No usage data found",
        }
    
    stats = usage_stats[api_key]
    
    return {
        "api_key": api_key,
        "requests": stats["requests"],
        "tokens": dict(stats["tokens"]),
        "cost_usd": round(stats["cost_usd"], 6),
        "by_model": {
            model: {
                "requests": data["requests"],
                "tokens": data["tokens"],
                "cost_usd": round(data["cost"], 6),
            }
            for model, data in stats["by_model"].items()
        },
        "by_endpoint": dict(stats["by_endpoint"]),
        "period": {
            "first_seen": stats["first_seen"],
            "last_seen": stats["last_seen"],
            "duration_hours": (stats["last_seen"] - stats["first_seen"]) / 3600,
        },
    }


def reset_usage_stats():
    """Reset all usage statistics (for testing)"""
    usage_stats.clear()
    logger.info("Usage statistics reset")
