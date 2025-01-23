# Architecture

## System Overview

The K8s Model Serving Playbook implements a production-grade multi-runtime ML inference platform with progressive delivery, observability, and cost control.

### High-Level Design

```
┌─────────────────────────────────────────────────────────────┐
│                        GitOps Layer                         │
│  ┌──────────────┐     ┌──────────────┐     ┌────────────┐  │
│  │ This Repo    │────▶│   ArgoCD     │────▶│ K8s Cluster│  │
│  │ (manifests)  │     │ (sync engine)│     │            │  │
│  └──────────────┘     └──────────────┘     └────────────┘  │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     Application Layer                        │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              FastAPI Gateway (HPA)                   │   │
│  │  • Request routing & load balancing                  │   │
│  │  • Rate limiting (token bucket)                      │   │
│  │  • Cost accounting & budget enforcement              │   │
│  │  • Health checks & circuit breakers                  │   │
│  └──┬────────────────┬───────────────┬──────────────┬───┘   │
│     │                │               │              │        │
│  ┌──▼───┐        ┌───▼───┐      ┌───▼────┐    ┌────▼────┐  │
│  │ TGI  │        │  TEI  │      │  vLLM  │    │ Triton  │  │
│  │(LLM) │        │(embed)│      │ (LLM)  │    │(tab/CV) │  │
│  └──────┘        └───────┘      └────────┘    └─────────┘  │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                   Observability Layer                        │
│  ┌──────────────┐     ┌──────────────┐     ┌────────────┐  │
│  │ Prometheus   │────▶│   Grafana    │     │    Loki    │  │
│  │ (metrics)    │     │ (dashboards) │     │   (logs)   │  │
│  └──────┬───────┘     └──────────────┘     └────────────┘  │
│         │                                                    │
│  ┌──────▼───────────────────────────────────────────────┐  │
│  │         SLO Monitoring & Alerting                    │  │
│  │  • Error budget tracking                             │  │
│  │  • Burn-rate alerts (fast/slow)                      │  │
│  │  • Request tracing & correlation                     │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                   Progressive Delivery                       │
│  ┌──────────────────────────────────────────────────────┐   │
│  │             Argo Rollouts Controller                 │   │
│  │  • Canary deployments (10% → 25% → 50% → 100%)      │   │
│  │  • Blue/Green for critical services                  │   │
│  │  • Automated metric analysis                         │   │
│  │  • Auto-rollback on SLO breach                       │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## Component Details

### Gateway

**Technology:** FastAPI + Uvicorn  
**Purpose:** Unified API for all model runtimes with intelligent routing

**Key Features:**
- Multi-backend routing with health-based fallback
- Token-bucket rate limiting per API key
- Token & cost accounting for LLM requests
- Prometheus metrics export
- Request/response validation (Pydantic)

**Endpoints:**
- `POST /embed` - Generate embeddings (TEI/vLLM)
- `POST /generate` - Text generation (TGI/vLLM)
- `POST /classify` - Inference (Triton)
- `GET /healthz` - Liveness probe
- `GET /readyz` - Readiness probe with backend checks
- `GET /metrics` - Prometheus metrics

### Model Runtimes

#### TGI (Text Generation Inference)
- **Purpose:** Primary LLM serving
- **Models:** phi-2, mistral-7b
- **Features:** Continuous batching, token streaming

#### TEI (Text Embeddings Inference)
- **Purpose:** Fast embedding generation
- **Models:** bge-small, bge-base
- **SLO:** p95 < 350ms

#### vLLM
- **Purpose:** Fallback LLM runtime
- **Features:** PagedAttention, high throughput

#### Triton Inference Server
- **Purpose:** Tabular & CV models
- **Formats:** ONNX, TensorRT, XGBoost

### Progressive Delivery

**Argo Rollouts Strategies:**

1. **Canary (Gateway)**
   ```
   Steps: 10% (2m) → Analysis → 25% (2m) → Analysis → 50% (manual) → 100%
   ```
   - Automated PromQL-based metric validation
   - Auto-abort on error rate or latency SLO breach
   - Manual gate before 100% for human review

2. **Blue/Green (TGI)**
   ```
   Preview service → Load test → Manual promotion → Instant rollback
   ```
   - Isolated preview traffic for testing
   - Zero-downtime cutover
   - Instant rollback via service selector change

### Observability

#### Metrics (Prometheus)
- `http_requests_total` - Request counter by route, model, status
- `req_latency_seconds` - Histogram with p50/p95/p99
- `llm_tokens_total` - Token usage by type (prompt/completion)
- `llm_cost_usd_total` - Accumulated cost
- `rate_limit_drops_total` - Rate limit rejections

#### SLO Tracking
```
Availability SLI = 1 - (5xx_count / total_requests)
Target: 99.9% monthly (0.1% error budget)

Latency SLI = p95(request_duration)
Target: < 350ms for /embed
```

#### Burn-Rate Alerts
- **Fast burn (2%/hour):** Page immediately
- **Moderate burn (5%/30min):** Page + escalate
- **Slow burn (1%/6h):** Create ticket

#### Dashboards
- **SLO Gateway:** Error budget, burn rate, request rate
- **Token Cost:** Usage per model, cost trends, budget tracking

### GitOps Workflow

**App-of-Apps Pattern:**
```
root-app
├── monitoring-app (wave 1) - Prometheus, Grafana, Loki
├── runtimes-app (wave 2)   - TGI, TEI, vLLM, Triton
└── gateway-app (wave 3)    - Gateway with Rollout
```

**Sync Waves:** Ensures monitoring is ready before runtimes, which are ready before gateway.

### Rate Limiting & Cost Control

**Token Bucket Algorithm:**
```python
rate = requests_per_second
burst = max_burst_size
tokens = burst

on_request:
    tokens += elapsed_time * rate
    tokens = min(tokens, burst)
    if tokens >= 1:
        tokens -= 1
        allow()
    else:
        reject(retry_after = 1.0 / rate)
```

**Budget Enforcement:**
- Monthly token budget per API key
- Pre-check before LLM requests
- 429 response with Retry-After header
- Budget reset on month boundary

### Testing Strategy

#### Contract Tests
- Schema validation (Pydantic)
- Required fields presence
- Type checks
- Max payload size

#### E2E Tests
- Zero-downtime during rollout
- Continuous request stream
- Assert success rate ≥ 99.99%
- Assert p95 latency < 350ms

#### Load Tests (k6)
- Ramp-up: 50 → 100 → 150 VUs
- Duration: 4 minutes
- Targets: 600 RPS sustained
- Thresholds: p95 < 350ms, error rate < 1%

#### Drift Monitoring (Evidently)
- CronJob: hourly
- Metrics: input length, language, toxicity
- Threshold: drift score > 0.1 triggers alert

## Deployment Flow

1. **Developer** pushes to main branch
2. **CI Pipeline** (GitHub Actions):
   - Lint (ruff, black, isort)
   - Test (pytest with coverage)
   - Build Docker image
   - Security scan (Trivy)
   - Push to registry
3. **ArgoCD** detects repo change
4. **Sync** applies manifests to cluster
5. **Argo Rollouts** manages progressive deployment:
   - Initial 10% canary
   - Metric analysis (success rate, latency)
   - Auto-promote or auto-abort
6. **Monitoring** tracks SLOs and burns error budget

## Security Considerations

**Current (Demo):**
- API key header authentication
- In-memory rate limiting
- No TLS termination (handled by ingress)

**Production Recommendations:**
- OAuth2/JWT authentication
- Redis-backed distributed rate limiting
- Mutual TLS between services
- Network policies for pod-to-pod
- Secrets management (Sealed Secrets / Vault)
- RBAC for ArgoCD and Rollouts

## Scalability

**Horizontal Scaling:**
- Gateway: HPA on CPU (60% target)
- Runtimes: Manual scaling or KEDA

**Vertical Scaling:**
- TGI/vLLM: GPU node pools in production
- Triton: Scale by model complexity

**Auto-scaling Triggers:**
- CPU utilization
- Request queue depth (custom metric)
- Response time p95 (custom metric)

## Failure Modes & Resilience

| Failure | Detection | Recovery |
|---------|-----------|----------|
| Backend pod crash | Readiness probe fails | K8s restarts pod; Gateway uses fallback |
| Canary deployment issue | PromQL metric analysis | Auto-abort rollout |
| Rate limit exhaustion | 429 responses spike | Alert + manual budget increase |
| Error budget breach | Burn-rate alert | Freeze deploys + incident response |
| Node failure | Pod eviction | K8s reschedules; PDB ensures min available |

## Cost Optimization

1. **Right-sizing:** Resource requests match actual usage
2. **Spot instances:** Non-critical workloads on spot
3. **Autoscaling:** Scale down during low traffic
4. **Budget enforcement:** Per-key token quotas prevent runaway costs
5. **Model caching:** Reduce cold starts

## Future Enhancements

- [ ] Request queue with priority
- [ ] Model A/B testing framework
- [ ] Distributed tracing (OpenTelemetry)
- [ ] Redis-backed rate limiter
- [ ] Multi-region deployment
- [ ] Cost dashboards with budget projections
- [ ] Automated model retraining pipeline integration
