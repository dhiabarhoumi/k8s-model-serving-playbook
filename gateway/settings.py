"""Gateway settings loaded from environment variables"""

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings"""
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4
    log_level: str = "info"
    
    # Backend URLs
    tgi_url: str = "http://tgi:8080"
    tei_url: str = "http://tei:8080"
    vllm_url: str = "http://vllm:8000"
    triton_url: str = "http://triton:8000"
    
    # Rate Limiting
    rate_limit_enabled: bool = True
    default_rps_limit: int = 100
    default_burst: int = 20
    default_monthly_token_budget: int = 1000000
    
    # Cost Accounting (USD per 1K tokens)
    cost_tgi_input: float = 0.0003
    cost_tgi_output: float = 0.0006
    cost_vllm_input: float = 0.0003
    cost_vllm_output: float = 0.0006
    cost_tei_embed: float = 0.0001
    cost_triton_request: float = 0.00001
    
    # Timeouts (seconds)
    timeout_embed: float = 0.3
    timeout_classify: float = 0.7
    timeout_generate: float = 3.0
    
    # Retries
    max_retries_embed: int = 1
    max_retries_classify: int = 1
    max_retries_generate: int = 0
    
    # Observability
    prometheus_enabled: bool = True
    prometheus_port: int = 9090
    otel_enabled: bool = False
    otel_endpoint: str = "http://otel-collector:4317"
    
    # Mock Mode
    mock_backends: bool = False
    
    # Redis
    redis_enabled: bool = False
    redis_url: str = "redis://redis:6379/0"
    
    # Security
    api_key_header: str = "X-Api-Key"
    cors_enabled: bool = False
    cors_origins: List[str] = ["*"]
    max_payload_size_mb: int = 10
    
    # Feature Flags
    enable_fallback: bool = True
    enable_streaming: bool = False
    enable_drift_sampling: bool = True
    drift_sample_rate: float = 0.01
    
    # Model Configuration
    default_embed_model: str = "bge-small"
    default_generate_model: str = "phi-2"
    default_classify_model: str = "xgboost_fraud_v1"
    
    # Context Windows
    context_window_phi2: int = 2048
    context_window_mistral: int = 8192
    max_embed_input_length: int = 512
    
    # Kubernetes
    pod_name: str = "unknown"
    pod_namespace: str = "ml-ops"
    pod_ip: str = "unknown"
    node_name: str = "unknown"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
