"""K8s Model Serving Gateway - Main Application"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from gateway.routes import router
from gateway.observability import setup_metrics, metrics_middleware
from gateway.settings import settings
import logging

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("🚀 Starting K8s Model Serving Gateway")
    logger.info(f"Mock backends: {settings.mock_backends}")
    logger.info(f"Rate limiting: {settings.rate_limit_enabled}")
    logger.info(f"Prometheus: {settings.prometheus_enabled}")
    
    # Startup
    yield
    
    # Shutdown
    logger.info("👋 Shutting down gateway")


# Create FastAPI app
app = FastAPI(
    title="K8s Model Serving Gateway",
    description="Multi-runtime model serving gateway with rate limiting, cost accounting, and observability",
    version="1.0.0",
    lifespan=lifespan,
)

# Setup metrics
if settings.prometheus_enabled:
    setup_metrics(app)
    app.middleware("http")(metrics_middleware)

# CORS (disabled by default for security)
if settings.cors_enabled:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Include routes
app.include_router(router)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)},
    )


if __name__ == "__main__":
    uvicorn.run(
        "gateway.app:app",
        host=settings.host,
        port=settings.port,
        workers=settings.workers,
        log_level=settings.log_level.lower(),
    )
