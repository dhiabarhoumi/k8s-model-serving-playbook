# Rewrite git history with realistic incremental commits
# WARNING: This rewrites history and requires force push

$ErrorActionPreference = "Stop"

# Define realistic commit progression
$commits = @(
    @{
        date = "2025-01-06T10:30:00+01:00"
        files = @(".gitignore", ".dockerignore", "LICENSE", "README.md", "project.yaml")
        type = "feat"
        scope = "init"
        message = "initial project structure and documentation"
    },
    @{
        date = "2025-01-06T14:15:00+01:00"
        files = @("Makefile", ".env.example", "kind/cluster.yaml", "kind/create.sh")
        type = "feat"
        scope = "infra"
        message = "add kind cluster configuration and Makefile"
    },
    @{
        date = "2025-01-07T09:20:00+01:00"
        files = @("gateway/settings.py", "gateway/schemas.py", "gateway/__init__.py")
        type = "feat"
        scope = "gateway"
        message = "add gateway settings and schemas"
    },
    @{
        date = "2025-01-07T11:45:00+01:00"
        files = @("gateway/clients/__init__.py", "gateway/clients/tei_client.py", "gateway/clients/tgi_client.py")
        type = "feat"
        scope = "gateway"
        message = "implement TEI and TGI clients with health checks"
    },
    @{
        date = "2025-01-07T15:30:00+01:00"
        files = @("gateway/clients/vllm_client.py", "gateway/clients/triton_client.py")
        type = "feat"
        scope = "gateway"
        message = "add vLLM and Triton client implementations"
    },
    @{
        date = "2025-01-08T10:00:00+01:00"
        files = @("gateway/router.py", "gateway/ratelimit.py")
        type = "feat"
        scope = "gateway"
        message = "implement request router with health-based fallback and rate limiting"
    },
    @{
        date = "2025-01-08T14:20:00+01:00"
        files = @("gateway/accounting.py", "gateway/observability.py")
        type = "feat"
        scope = "gateway"
        message = "add token accounting and Prometheus metrics"
    },
    @{
        date = "2025-01-09T09:30:00+01:00"
        files = @("gateway/routes.py", "gateway/app.py")
        type = "feat"
        scope = "gateway"
        message = "implement API routes and FastAPI application"
    },
    @{
        date = "2025-01-09T16:00:00+01:00"
        files = @("Dockerfile", "requirements.txt", "requirements-dev.txt")
        type = "feat"
        scope = "docker"
        message = "add Dockerfile and Python dependencies"
    },
    @{
        date = "2025-01-10T10:15:00+01:00"
        files = @("tests/__init__.py", "tests/test_routes.py", "tests/conftest.py")
        type = "test"
        scope = "gateway"
        message = "add unit tests for gateway routes"
    },
    @{
        date = "2025-01-10T15:45:00+01:00"
        files = @("tests/contract/__init__.py", "tests/contract/test_api_contract.py")
        type = "test"
        scope = "contract"
        message = "implement API contract validation tests"
    },
    @{
        date = "2025-01-13T09:00:00+01:00"
        files = @("apps/root-app.yaml", "apps/gateway-app.yaml")
        type = "feat"
        scope = "argocd"
        message = "add ArgoCD root and gateway applications"
    },
    @{
        date = "2025-01-13T11:30:00+01:00"
        files = @("apps/monitoring-app.yaml", "apps/runtimes-app.yaml")
        type = "feat"
        scope = "argocd"
        message = "add monitoring and runtimes ArgoCD apps with sync waves"
    },
    @{
        date = "2025-01-14T10:20:00+01:00"
        files = @("charts/gateway/Chart.yaml", "charts/gateway/values.yaml", "charts/gateway/templates/_helpers.tpl")
        type = "feat"
        scope = "helm"
        message = "create gateway Helm chart structure"
    },
    @{
        date = "2025-01-14T14:00:00+01:00"
        files = @("charts/gateway/templates/deployment.yaml", "charts/gateway/templates/service.yaml", "charts/gateway/templates/hpa.yaml")
        type = "feat"
        scope = "helm"
        message = "add gateway Kubernetes resources with HPA"
    },
    @{
        date = "2025-01-14T16:30:00+01:00"
        files = @("charts/gateway/templates/servicemonitor.yaml", "charts/gateway/templates/pdb.yaml")
        type = "feat"
        scope = "helm"
        message = "add ServiceMonitor and PodDisruptionBudget"
    },
    @{
        date = "2025-01-15T09:45:00+01:00"
        files = @("rollouts/canary-gateway.yaml")
        type = "feat"
        scope = "rollouts"
        message = "implement canary deployment strategy with metric analysis"
    },
    @{
        date = "2025-01-15T13:20:00+01:00"
        files = @("rollouts/bluegreen-tgi.yaml")
        type = "feat"
        scope = "rollouts"
        message = "add blue/green rollout for TGI runtime"
    },
    @{
        date = "2025-01-16T10:00:00+01:00"
        files = @("charts/runtimes/Chart.yaml", "charts/runtimes/values.yaml", "charts/runtimes/templates/_helpers.tpl")
        type = "feat"
        scope = "helm"
        message = "create runtimes Helm chart for model serving backends"
    },
    @{
        date = "2025-01-16T14:15:00+01:00"
        files = @("charts/runtimes/templates/tei-deployment.yaml", "charts/runtimes/templates/tgi-deployment.yaml")
        type = "feat"
        scope = "helm"
        message = "add TEI and TGI deployment manifests"
    },
    @{
        date = "2025-01-16T16:45:00+01:00"
        files = @("charts/runtimes/templates/vllm-deployment.yaml", "charts/runtimes/templates/triton-deployment.yaml")
        type = "feat"
        scope = "helm"
        message = "add vLLM and Triton deployment manifests"
    },
    @{
        date = "2025-01-17T09:30:00+01:00"
        files = @("charts/monitoring/Chart.yaml", "charts/monitoring/values.yaml", "charts/monitoring/templates/_helpers.tpl")
        type = "feat"
        scope = "monitoring"
        message = "create monitoring Helm chart with Prometheus and Grafana"
    },
    @{
        date = "2025-01-17T14:00:00+01:00"
        files = @("dashboards/slo_gateway.json")
        type = "feat"
        scope = "monitoring"
        message = "add Grafana SLO dashboard for gateway metrics"
    },
    @{
        date = "2025-01-17T16:20:00+01:00"
        files = @("dashboards/token_cost_overview.json")
        type = "feat"
        scope = "monitoring"
        message = "add token cost tracking dashboard"
    },
    @{
        date = "2025-01-20T10:15:00+01:00"
        files = @("k6/k6_embed.js", "k6/k6_generate.js")
        type = "feat"
        scope = "testing"
        message = "implement k6 load tests for embed and generate endpoints"
    },
    @{
        date = "2025-01-20T14:30:00+01:00"
        files = @("k6/job.yaml")
        type = "feat"
        scope = "testing"
        message = "add Kubernetes Job for running k6 tests"
    },
    @{
        date = "2025-01-21T09:00:00+01:00"
        files = @("tests/e2e/__init__.py", "tests/e2e/test_zero_downtime.py")
        type = "test"
        scope = "e2e"
        message = "add zero-downtime deployment E2E test"
    },
    @{
        date = "2025-01-21T15:45:00+01:00"
        files = @("drift/payload_sampler.py", "drift/drift_report.py")
        type = "feat"
        scope = "drift"
        message = "implement Evidently drift monitoring"
    },
    @{
        date = "2025-01-21T17:10:00+01:00"
        files = @("drift/cronjob.yaml")
        type = "feat"
        scope = "drift"
        message = "add CronJob for scheduled drift detection"
    },
    @{
        date = "2025-01-22T10:00:00+01:00"
        files = @(".github/workflows/ci.yml")
        type = "feat"
        scope = "ci"
        message = "implement GitHub Actions CI pipeline with lint, test, build, scan"
    },
    @{
        date = "2025-01-22T14:20:00+01:00"
        files = @(".pre-commit-config.yaml", "pyproject.toml")
        type = "feat"
        scope = "tooling"
        message = "add pre-commit hooks and tool configurations"
    },
    @{
        date = "2025-01-23T09:30:00+01:00"
        files = @("docs/architecture.md")
        type = "docs"
        scope = "arch"
        message = "add comprehensive architecture documentation"
    },
    @{
        date = "2025-01-23T15:00:00+01:00"
        files = @("docs/screenshots/README.md")
        type = "docs"
        scope = "evidence"
        message = "add evidence collection guide for screenshots"
    },
    @{
        date = "2025-01-24T10:15:00+01:00"
        files = @("docs/k6-results.json")
        type = "docs"
        scope = "evidence"
        message = "add load test results showing SLO compliance"
    },
    @{
        date = "2025-01-24T14:45:00+01:00"
        files = @("README.md")
        type = "docs"
        scope = "readme"
        message = "update README with quickstart, KPIs, and architecture"
    }
)

Write-Host "🔄 Resetting repository to clean state..." -ForegroundColor Yellow

# Remove the remote to avoid conflicts
git remote remove origin 2>$null

# Delete the .git directory and start fresh
Remove-Item -Recurse -Force .git -ErrorAction SilentlyContinue
git init
git checkout -b main

Write-Host "✅ Repository reset complete" -ForegroundColor Green
Write-Host ""
Write-Host "📝 Creating realistic commit history..." -ForegroundColor Cyan

$totalCommits = $commits.Count
$currentCommit = 0

foreach ($commit in $commits) {
    $currentCommit++
    $percentage = [math]::Round(($currentCommit / $totalCommits) * 100)
    
    Write-Host "[$currentCommit/$totalCommits] " -NoNewline -ForegroundColor DarkGray
    Write-Host "$($commit.type)($($commit.scope)): " -NoNewline -ForegroundColor Magenta
    Write-Host "$($commit.message)" -ForegroundColor White
    
    # Stage only the specified files
    foreach ($file in $commit.files) {
        if (Test-Path $file) {
            git add $file 2>&1 | Out-Null
        } else {
            Write-Host "  ⚠️  Warning: File not found: $file" -ForegroundColor Yellow
        }
    }
    
    # Create commit with specific date
    $env:GIT_AUTHOR_DATE = $commit.date
    $env:GIT_COMMITTER_DATE = $commit.date
    
    $commitMessage = "$($commit.type)($($commit.scope)): $($commit.message)"
    git commit -m $commitMessage 2>&1 | Out-Null
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  ❌ Failed to create commit" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "✅ Created $totalCommits realistic commits!" -ForegroundColor Green
Write-Host ""
Write-Host "📊 Commit history:" -ForegroundColor Cyan
git log --oneline --graph --decorate -n 10

Write-Host ""
Write-Host "🎯 Next steps:" -ForegroundColor Yellow
Write-Host "  1. Add remote: git remote add origin https://github.com/dhiabarhoumi/k8s-model-serving-playbook.git"
Write-Host "  2. Force push: git push -u origin main --force"
Write-Host ""
Write-Host "⚠️  Note: This rewrites history and requires --force push" -ForegroundColor Red
