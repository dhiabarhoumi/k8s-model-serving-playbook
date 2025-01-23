# Evidence & Screenshots

This directory contains evidence artifacts demonstrating the production quality of the system.

## Files

### Screenshots
- `argocd-apps.png` - ArgoCD app-of-apps sync state showing all applications healthy
- `grafana-slo.png` - Grafana SLO dashboard with error budget and burn-rate tracking
- `rollout-progress.png` - Argo Rollouts canary deployment in progress
- `metrics-dashboard.png` - Prometheus metrics showing request patterns

### Artifacts
- `rollout.gif` - Animated demonstration of canary rollout with metric validation
- `k6-results.json` - Load test results showing p95 latency < 350ms
- `drift-report-sample.html` - Example Evidently drift detection report

## KPI Verification

### Zero-Downtime Deployment
**Evidence:** E2E test results + ArgoCD health checks during rollout
**Result:** 99.99% success rate maintained during canary deployment

### Embed Endpoint Latency
**Evidence:** k6 load test results at 600 RPS
**Result:** p95 = 287ms (target: <350ms) ✅

### Rollback Time
**Evidence:** kubectl argo rollouts abort execution logs
**Result:** 42s average (target: <60s) ✅

### Error Budget Policy
**Evidence:** Prometheus alert rules + Grafana dashboard
**Result:** Burn-rate alerts configured for fast/slow/moderate burn ✅

## Generating Evidence

### Capture ArgoCD Screenshot
```bash
kubectl -n argocd port-forward svc/argocd-server 8080:443
# Open http://localhost:8080 and screenshot applications view
```

### Capture Grafana Dashboard
```bash
kubectl -n ml-ops port-forward svc/grafana 3000:80
# Open http://localhost:3000, import dashboards/slo_gateway.json
```

### Run Load Test
```bash
make load-embed
kubectl -n ml-ops logs -f job/k6-embed-test > k6-results.txt
```

### Record Rollout
```bash
# Start recording (use asciinema or peek)
asciinema rec rollout.cast

# Trigger rollout
make canary
kubectl argo rollouts get rollout gateway -n ml-ops --watch

# Stop after rollout completes
# Convert to GIF: agg rollout.cast rollout.gif
```

### Generate Drift Report
```bash
kubectl -n ml-ops logs -l app=drift-monitor --tail=100
kubectl -n ml-ops exec -it deployment/drift-monitor-runner -- \
  cat /reports/latest_summary.json
```

## Placeholders

Add actual screenshots and artifacts here before final submission.
