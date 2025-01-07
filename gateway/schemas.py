"""Pydantic schemas for request/response validation"""

from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional


class EmbedRequest(BaseModel):
    """Embeddings request"""
    model: str = Field(..., description="Model name (e.g., bge-small)")
    input: List[str] = Field(..., description="List of texts to embed", min_items=1, max_items=100)
    
    @validator("input")
    def validate_input_length(cls, v):
        for text in v:
            if len(text) > 8192:
                raise ValueError("Input text too long (max 8192 characters)")
        return v


class EmbedResponse(BaseModel):
    """Embeddings response"""
    embeddings: List[List[float]] = Field(..., description="List of embedding vectors")
    model: str = Field(..., description="Model used")
    usage: Dict[str, int] = Field(..., description="Token usage statistics")


class GenerateRequest(BaseModel):
    """Text generation request"""
    model: str = Field(..., description="Model name (e.g., phi-2, mistral)")
    prompt: str = Field(..., description="Input prompt", min_length=1, max_length=4096)
    max_tokens: int = Field(128, description="Maximum tokens to generate", ge=1, le=2048)
    temperature: float = Field(0.7, description="Sampling temperature", ge=0.0, le=2.0)
    top_p: float = Field(0.9, description="Nucleus sampling parameter", ge=0.0, le=1.0)
    stop: Optional[List[str]] = Field(None, description="Stop sequences")
    stream: bool = Field(False, description="Enable streaming (SSE)")


class GenerateResponse(BaseModel):
    """Text generation response"""
    generated_text: str = Field(..., description="Generated text")
    model: str = Field(..., description="Model used")
    usage: Dict[str, Any] = Field(..., description="Token usage and cost")
    finish_reason: str = Field("stop", description="Reason for completion")


class ClassifyRequest(BaseModel):
    """Classification/inference request for Triton"""
    model: str = Field(..., description="Model name deployed on Triton")
    features: Dict[str, Any] = Field(..., description="Input features as key-value pairs")


class ClassifyResponse(BaseModel):
    """Classification response"""
    prediction: Any = Field(..., description="Model prediction")
    confidence: Optional[float] = Field(None, description="Prediction confidence")
    model: str = Field(..., description="Model used")
    latency_ms: float = Field(..., description="Inference latency")


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="Gateway version")
    backends: Dict[str, str] = Field(..., description="Backend health status")


class ErrorResponse(BaseModel):
    """Error response"""
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    code: Optional[str] = Field(None, description="Error code")
