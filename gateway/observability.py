"""Prometheus metrics and observability"""

from prometheus_client import Counter, Histogram, Gauge, generate_latest
from fastapi import FastAPI, Request
import time
import logging

logger = logging.getLogger(__name__)

# Metrics
http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["route", "model", "code"],
)

req_latency_seconds = Histogram(
    "req_latency_seconds",
    "Request latency in seconds",
    ["route", "model"],
    buckets=[0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0],
)

llm_tokens_total = Counter(
    "llm_tokens_total",
    "Total LLM tokens processed",
    ["type", "model"],  # type: prompt, completion
)

llm_cost_usd_total = Counter(
    "llm_cost_usd_total",
    "Total cost in USD",
    ["model"],
)

rate_limit_drops_total = Counter(
    "rate_limit_drops_total",
    "Total requests dropped due to rate limiting",
    ["api_key"],
)

backend_unhealthy_total = Counter(
    "backend_unhealthy_total",
    "Total unhealthy backend responses",
    ["backend"],
)

active_requests = Gauge(
    "active_requests",
    "Number of active requests",
    ["route"],
)


def setup_metrics(app: FastAPI):
    """Setup Prometheus metrics for FastAPI app"""
    logger.info("Prometheus metrics enabled")


async def metrics_middleware(request: Request, call_next):
    """Middleware to track request metrics"""
    route = request.url.path
    
    # Track active requests
    active_requests.labels(route=route).inc()
    
    start_time = time.time()
    
    try:
        response = await call_next(request)
        
        # Track latency
        latency = time.time() - start_time
        
        # We'll track per-model metrics in the route handlers
        # This middleware tracks overall request metrics
        
        return response
        
    finally:
        active_requests.labels(route=route).dec()
