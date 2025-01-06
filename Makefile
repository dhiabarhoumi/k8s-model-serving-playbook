.PHONY: help cluster bootstrap portals canary abort load-embed drift clean test lint format

help: ## Show this help message
	@echo "K8s Model Serving Playbook - Make targets"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

cluster: ## Create local kind cluster with ingress
	@echo "Creating kind cluster..."
	bash kind/create.sh

bootstrap: ## Install ArgoCD and deploy app-of-apps
	@echo "Bootstrapping ArgoCD..."
	kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
	kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/v2.9.0/manifests/install.yaml
	@echo "Waiting for ArgoCD to be ready..."
	kubectl wait --for=condition=available --timeout=300s deployment/argocd-server -n argocd
	kubectl create namespace argo-rollouts --dry-run=client -o yaml | kubectl apply -f -
	kubectl apply -n argo-rollouts -f https://github.com/argoproj/argo-rollouts/releases/download/v1.6.0/install.yaml
	kubectl create namespace ml-ops --dry-run=client -o yaml | kubectl apply -f -
	@echo "Deploying applications..."
	kubectl apply -n argocd -f apps/root-app.yaml
	@echo "Bootstrap complete. Watch sync: kubectl get applications -n argocd"

portals: ## Port-forward Grafana and Gateway
	@echo "Port-forwarding services..."
	@echo "Grafana: http://localhost:3000 (admin/admin)"
	@echo "Gateway: http://localhost:8080"
	kubectl -n ml-ops port-forward svc/grafana 3000:80 & \
	kubectl -n ml-ops port-forward svc/gateway 8080:80 &

canary: ## Trigger canary deployment for gateway
	@echo "Starting canary rollout..."
	kubectl apply -n ml-ops -f rollouts/canary-gateway.yaml
	@echo "Watch progress: kubectl argo rollouts get rollout gateway -n ml-ops --watch"

abort: ## Abort current rollout (demonstrates fast rollback)
	@echo "Aborting rollout..."
	kubectl argo rollouts abort gateway -n ml-ops
	@echo "Rollback initiated. Check status: kubectl argo rollouts status gateway -n ml-ops"

load-embed: ## Run k6 load test for /embed endpoint
	@echo "Starting embeddings load test..."
	kubectl apply -n ml-ops -f k6/job.yaml
	@echo "Watch logs: kubectl -n ml-ops logs -f job/k6-embed-test"

drift: ## Check drift monitoring status
	@echo "Drift monitor logs:"
	kubectl -n ml-ops logs -l app=drift-monitor --tail=50

clean: ## Delete kind cluster
	@echo "Deleting kind cluster..."
	kind delete cluster --name ml-serving

test: ## Run all tests
	@echo "Running tests..."
	pytest tests/ -v --cov=gateway --cov-report=term-missing

lint: ## Run linters
	@echo "Running linters..."
	ruff check gateway/ tests/
	black --check gateway/ tests/
	isort --check gateway/ tests/

format: ## Format code
	@echo "Formatting code..."
	black gateway/ tests/
	isort gateway/ tests/
	ruff check --fix gateway/ tests/

dev-gateway: ## Run gateway locally in development mode
	@echo "Starting gateway in dev mode..."
	cd gateway && MOCK_BACKENDS=true uvicorn app:app --reload --port 8000

install-dev: ## Install development dependencies
	pip install -r requirements.txt -r requirements-dev.txt
	pre-commit install

verify: ## Verify cluster is ready
	@echo "Checking cluster status..."
	kubectl cluster-info
	kubectl get nodes
	kubectl get pods -n ml-ops
	kubectl get applications -n argocd

logs-gateway: ## Tail gateway logs
	kubectl -n ml-ops logs -f deployment/gateway --all-containers=true

logs-argocd: ## Tail ArgoCD logs
	kubectl -n argocd logs -f deployment/argocd-server

status: ## Show rollout status
	kubectl argo rollouts list rollouts -n ml-ops
	kubectl argo rollouts status gateway -n ml-ops

metrics: ## Query Prometheus metrics
	@echo "Querying metrics... (requires port-forward to Prometheus)"
	@echo "Access Prometheus: kubectl -n ml-ops port-forward svc/prometheus-server 9090:80"
	@echo "Then visit: http://localhost:9090"

all: cluster bootstrap ## Complete setup: cluster + bootstrap
	@echo ""
	@echo "=== Setup Complete ==="
	@echo ""
	@echo "Next steps:"
	@echo "  1. Watch apps sync:    kubectl get applications -n argocd --watch"
	@echo "  2. Check pods:         kubectl get pods -n ml-ops"
	@echo "  3. Port-forward:       make portals"
	@echo "  4. Run load test:      make load-embed"
	@echo "  5. Try canary:         make canary"
	@echo ""
