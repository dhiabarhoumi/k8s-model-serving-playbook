"""API routes for the gateway"""

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse
import time
import logging

from gateway.schemas import (
    EmbedRequest,
    EmbedResponse,
    GenerateRequest,
    GenerateResponse,
    ClassifyRequest,
    ClassifyResponse,
    HealthResponse,
)
from gateway.router import route_request, check_backend_health
from gateway.ratelimit import check_rate_limit
from gateway.accounting import track_usage, get_usage_stats
from gateway.observability import (
    http_requests_total,
    req_latency_seconds,
    llm_tokens_total,
    llm_cost_usd_total,
)
from gateway.settings import settings

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/healthz", response_model=HealthResponse)
async def health():
    """Liveness probe"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "backends": {},
    }


@router.get("/readyz", response_model=HealthResponse)
async def readiness():
    """Readiness probe - checks downstream services"""
    backends = await check_backend_health()
    
    # Check if at least one backend per type is healthy
    healthy = any(status == "healthy" for status in backends.values())
    
    if not healthy:
        raise HTTPException(status_code=503, detail="No healthy backends available")
    
    return {
        "status": "ready",
        "version": "1.0.0",
        "backends": backends,
    }


@router.post("/embed", response_model=EmbedResponse)
async def embed(
    request: EmbedRequest,
    x_api_key: str = Header(None, alias=settings.api_key_header),
):
    """Generate embeddings"""
    start_time = time.time()
    
    # Rate limiting
    if settings.rate_limit_enabled and x_api_key:
        allowed, retry_after = await check_rate_limit(
            x_api_key, "embed", len(request.input)
        )
        if not allowed:
            http_requests_total.labels(route="/embed", model=request.model, code="429").inc()
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Retry after {retry_after}s",
                headers={"Retry-After": str(retry_after)},
            )
    
    try:
        # Route to backend
        result = await route_request("embed", request.dict())
        
        # Track usage
        tokens = len(" ".join(request.input).split())
        await track_usage(x_api_key or "anonymous", "embed", request.model, tokens, 0)
        
        # Metrics
        latency = time.time() - start_time
        http_requests_total.labels(route="/embed", model=request.model, code="200").inc()
        req_latency_seconds.labels(route="/embed", model=request.model).observe(latency)
        llm_tokens_total.labels(type="input", model=request.model).inc(tokens)
        
        logger.info(
            f"Embed request: model={request.model}, inputs={len(request.input)}, "
            f"latency={latency:.3f}s"
        )
        
        return result
        
    except Exception as e:
        http_requests_total.labels(route="/embed", model=request.model, code="500").inc()
        logger.error(f"Embed request failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate", response_model=GenerateResponse)
async def generate(
    request: GenerateRequest,
    x_api_key: str = Header(None, alias=settings.api_key_header),
):
    """Generate text"""
    start_time = time.time()
    
    # Rate limiting (check token budget)
    if settings.rate_limit_enabled and x_api_key:
        allowed, retry_after = await check_rate_limit(
            x_api_key, "generate", request.max_tokens
        )
        if not allowed:
            http_requests_total.labels(route="/generate", model=request.model, code="429").inc()
            raise HTTPException(
                status_code=429,
                detail=f"Token budget exceeded. Retry after {retry_after}s",
                headers={"Retry-After": str(retry_after)},
            )
    
    try:
        # Route to backend
        result = await route_request("generate", request.dict())
        
        # Track usage
        prompt_tokens = len(request.prompt.split())
        completion_tokens = result["usage"]["completion_tokens"]
        await track_usage(
            x_api_key or "anonymous",
            "generate",
            request.model,
            prompt_tokens,
            completion_tokens,
        )
        
        # Metrics
        latency = time.time() - start_time
        http_requests_total.labels(route="/generate", model=request.model, code="200").inc()
        req_latency_seconds.labels(route="/generate", model=request.model).observe(latency)
        llm_tokens_total.labels(type="prompt", model=request.model).inc(prompt_tokens)
        llm_tokens_total.labels(type="completion", model=request.model).inc(completion_tokens)
        llm_cost_usd_total.labels(model=request.model).inc(result["usage"]["cost_usd"])
        
        logger.info(
            f"Generate request: model={request.model}, "
            f"prompt_tokens={prompt_tokens}, completion_tokens={completion_tokens}, "
            f"latency={latency:.3f}s"
        )
        
        return result
        
    except Exception as e:
        http_requests_total.labels(route="/generate", model=request.model, code="500").inc()
        logger.error(f"Generate request failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/classify", response_model=ClassifyResponse)
async def classify(
    request: ClassifyRequest,
    x_api_key: str = Header(None, alias=settings.api_key_header),
):
    """Classify/inference via Triton"""
    start_time = time.time()
    
    # Rate limiting
    if settings.rate_limit_enabled and x_api_key:
        allowed, retry_after = await check_rate_limit(x_api_key, "classify", 1)
        if not allowed:
            http_requests_total.labels(route="/classify", model=request.model, code="429").inc()
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Retry after {retry_after}s",
                headers={"Retry-After": str(retry_after)},
            )
    
    try:
        # Route to backend
        result = await route_request("classify", request.dict())
        
        # Metrics
        latency = time.time() - start_time
        http_requests_total.labels(route="/classify", model=request.model, code="200").inc()
        req_latency_seconds.labels(route="/classify", model=request.model).observe(latency)
        
        logger.info(
            f"Classify request: model={request.model}, latency={latency:.3f}s"
        )
        
        return result
        
    except Exception as e:
        http_requests_total.labels(route="/classify", model=request.model, code="500").inc()
        logger.error(f"Classify request failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
    
    return JSONResponse(
        content=generate_latest().decode("utf-8"),
        media_type=CONTENT_TYPE_LATEST,
    )


@router.get("/usage/{api_key}")
async def usage(api_key: str):
    """Get usage statistics for an API key"""
    stats = await get_usage_stats(api_key)
    return stats
