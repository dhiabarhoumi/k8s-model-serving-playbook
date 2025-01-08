"""Token bucket rate limiter"""

import time
import asyncio
from typing import Dict, Tuple
from collections import defaultdict
import logging

from gateway.settings import settings

logger = logging.getLogger(__name__)


class TokenBucket:
    """Token bucket for rate limiting"""
    
    def __init__(self, rate: float, burst: int):
        """
        Initialize token bucket.
        
        Args:
            rate: Tokens per second
            burst: Maximum burst size
        """
        self.rate = rate
        self.burst = burst
        self.tokens = float(burst)
        self.last_update = time.time()
        self.lock = asyncio.Lock()
    
    async def consume(self, tokens: int = 1) -> Tuple[bool, float]:
        """
        Try to consume tokens.
        
        Args:
            tokens: Number of tokens to consume
            
        Returns:
            Tuple of (allowed, retry_after_seconds)
        """
        async with self.lock:
            now = time.time()
            elapsed = now - self.last_update
            
            # Refill tokens based on elapsed time
            self.tokens = min(self.burst, self.tokens + elapsed * self.rate)
            self.last_update = now
            
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True, 0.0
            else:
                # Calculate retry after
                needed = tokens - self.tokens
                retry_after = needed / self.rate
                return False, retry_after


# In-memory rate limiters per API key
# In production, use Redis for distributed rate limiting
rate_limiters: Dict[str, TokenBucket] = defaultdict(
    lambda: TokenBucket(
        rate=settings.default_rps_limit,
        burst=settings.default_burst,
    )
)

# Token budgets per API key (monthly)
token_budgets: Dict[str, Dict[str, int]] = defaultdict(
    lambda: {
        "limit": settings.default_monthly_token_budget,
        "used": 0,
        "reset_at": time.time() + 30 * 24 * 3600,  # 30 days
    }
)


async def check_rate_limit(
    api_key: str,
    endpoint: str,
    tokens: int = 1,
) -> Tuple[bool, float]:
    """
    Check rate limit for API key.
    
    Args:
        api_key: API key
        endpoint: Endpoint being accessed
        tokens: Number of tokens to consume
        
    Returns:
        Tuple of (allowed, retry_after_seconds)
    """
    # Check RPS limit
    bucket = rate_limiters[api_key]
    allowed, retry_after = await bucket.consume(1)  # 1 request
    
    if not allowed:
        logger.warning(f"RPS limit exceeded for {api_key} on {endpoint}")
        return False, retry_after
    
    # Check token budget (for LLM endpoints)
    if endpoint in ("generate", "embed"):
        budget = token_budgets[api_key]
        
        # Reset budget if expired
        if time.time() > budget["reset_at"]:
            budget["used"] = 0
            budget["reset_at"] = time.time() + 30 * 24 * 3600
        
        # Check if budget allows this many tokens
        if budget["used"] + tokens > budget["limit"]:
            logger.warning(
                f"Token budget exceeded for {api_key}: "
                f"used={budget['used']}, limit={budget['limit']}, "
                f"requesting={tokens}"
            )
            remaining_time = budget["reset_at"] - time.time()
            return False, remaining_time
    
    return True, 0.0


async def update_token_usage(api_key: str, tokens: int):
    """
    Update token usage for API key.
    
    Args:
        api_key: API key
        tokens: Number of tokens used
    """
    budget = token_budgets[api_key]
    budget["used"] += tokens
    
    logger.debug(
        f"Token usage updated for {api_key}: "
        f"used={budget['used']}/{budget['limit']}"
    )


def get_rate_limit_info(api_key: str) -> Dict:
    """
    Get rate limit info for API key.
    
    Args:
        api_key: API key
        
    Returns:
        Dict with rate limit information
    """
    bucket = rate_limiters[api_key]
    budget = token_budgets[api_key]
    
    return {
        "rps": {
            "rate": bucket.rate,
            "burst": bucket.burst,
            "available_tokens": bucket.tokens,
        },
        "token_budget": {
            "limit": budget["limit"],
            "used": budget["used"],
            "remaining": budget["limit"] - budget["used"],
            "reset_at": budget["reset_at"],
        },
    }
