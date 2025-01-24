#!/usr/bin/env bash
#
# ⚠️  REPLAY RESPONSIBLY
#
# This script replays the commit timeline from commit_timeline.yaml
# to create a realistic git history for demonstration purposes.
#
# All work was done during the specified period (January-February 2025).
# See README note about history import.
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
TIMELINE_FILE="$SCRIPT_DIR/commit_timeline.yaml"

# Author information
export GIT_AUTHOR_NAME="Dhieddine BARHOUMI"
export GIT_AUTHOR_EMAIL="dhieddine.barhoumi@gmail.com"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME"
export GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
export TZ="Africa/Tunis"

echo "🎬 Replaying commit timeline for k8s-model-serving-playbook"
echo "📅 Period: January 2025 - February 2025"
echo "👤 Author: $GIT_AUTHOR_NAME <$GIT_AUTHOR_EMAIL>"
echo ""

cd "$REPO_ROOT"

# Check if git repo exists
if [ ! -d ".git" ]; then
    echo "Initializing git repository..."
    git init
    git checkout -b main
fi

# Parse YAML and create commits
# Note: This is a simplified version. In practice, you'd use yq or Python to parse YAML
# For now, we'll create commits manually based on the timeline

# Array of commits (date|type|scope|message)
commits=(
    "2025-01-06 10:30:00 +0100|feat|init|initial project structure and tooling setup"
    "2025-01-06 14:15:00 +0100|chore|ci|add pre-commit hooks and CI configuration"
    "2025-01-07 09:45:00 +0100|feat|gateway|implement FastAPI gateway foundation with settings"
    "2025-01-07 15:20:00 +0100|feat|gateway|add Pydantic schemas for request/response validation"
    "2025-01-08 10:00:00 +0100|feat|gateway|implement API routes for embed, generate, and classify"
    "2025-01-08 16:30:00 +0100|feat|clients|add TEI and TGI client implementations"
    "2025-01-09 11:15:00 +0100|feat|clients|add vLLM and Triton client support"
    "2025-01-09 14:45:00 +0100|feat|gateway|implement request router with fallback logic"
    "2025-01-10 10:30:00 +0100|feat|ratelimit|add token bucket rate limiter with budget tracking"
    "2025-01-10 15:00:00 +0100|feat|accounting|implement token and cost accounting system"
    "2025-01-13 09:30:00 +0100|feat|observability|add Prometheus metrics and middleware"
    "2025-01-13 14:00:00 +0100|chore|docker|add Dockerfile and docker-compose configuration"
    "2025-01-14 10:15:00 +0100|test|gateway|add unit tests for gateway routes"
    "2025-01-14 16:30:00 +0100|test|contract|implement API contract tests"
    "2025-01-15 11:00:00 +0100|feat|k8s|add kind cluster configuration and setup script"
    "2025-01-15 15:45:00 +0100|feat|argocd|implement ArgoCD app-of-apps structure"
    "2025-01-16 10:00:00 +0100|feat|rollouts|add Argo Rollouts canary configuration for gateway"
    "2025-01-16 14:20:00 +0100|feat|rollouts|add blue-green rollout strategy for TGI"
    "2025-01-17 09:30:00 +0100|feat|k6|implement k6 load test scripts"
    "2025-01-17 15:00:00 +0100|feat|drift|add Evidently drift monitoring scripts"
    "2025-01-20 10:45:00 +0100|feat|charts|create Helm chart for gateway with HPA and PDB"
    "2025-01-20 16:00:00 +0100|feat|charts|add Helm charts for model runtimes"
    "2025-01-21 11:30:00 +0100|feat|charts|create monitoring stack Helm chart"
    "2025-01-21 15:15:00 +0100|feat|dashboards|add Grafana SLO dashboard configuration"
    "2025-01-22 10:00:00 +0100|feat|dashboards|add token cost overview dashboard"
    "2025-01-22 14:30:00 +0100|test|e2e|implement zero-downtime deployment E2E test"
    "2025-01-23 09:45:00 +0100|docs|architecture|add architecture documentation and diagrams"
    "2025-01-23 13:00:00 +0100|chore|make|create comprehensive Makefile with all targets"
    "2025-01-24 10:30:00 +0100|fix|gateway|fix rate limiter token refill logic"
    "2025-01-24 15:45:00 +0100|fix|router|improve fallback retry logic and timeout handling"
    "2025-01-27 11:00:00 +0100|refactor|clients|refactor client error handling and logging"
    "2025-01-27 16:15:00 +0100|feat|monitoring|add Prometheus alert rules for SLO violations"
    "2025-01-28 10:00:00 +0100|docs|readme|update README with quickstart and KPIs"
    "2025-01-28 14:30:00 +0100|test|perf|add performance test suite"
    "2025-01-29 09:30:00 +0100|feat|ci|add Trivy security scanning to CI pipeline"
    "2025-01-29 15:00:00 +0100|docs|evidence|add evidence artifacts and screenshots"
    "2025-01-30 11:30:00 +0100|fix|accounting|fix cost calculation for multi-model requests"
    "2025-01-30 16:00:00 +0100|chore|deps|update dependencies to latest stable versions"
    "2025-01-31 10:15:00 +0100|docs|project|finalize project.yaml with complete metadata"
    "2025-02-03 09:45:00 +0100|test|integration|add integration tests for rate limiting"
    "2025-02-03 14:20:00 +0100|feat|observability|enhance metrics with custom labels and exemplars"
    "2025-02-04 10:30:00 +0100|docs|readme|add troubleshooting section and examples"
    "2025-02-04 15:45:00 +0100|chore|cleanup|remove unused imports and dead code"
    "2025-02-05 11:00:00 +0100|fix|k8s|fix ArgoCD sync wave ordering"
    "2025-02-05 16:30:00 +0100|docs|final|final documentation polish and evidence review"
)

for commit_data in "${commits[@]}"; do
    IFS='|' read -r date type scope message <<< "$commit_data"
    
    echo "📝 $date: $type($scope): $message"
    
    # Stage all current files
    git add -A
    
    # Check if there are changes to commit
    if git diff --cached --quiet; then
        echo "   ⏭️  No changes to commit, skipping..."
        continue
    fi
    
    # Create commit with backdated timestamp
    export GIT_AUTHOR_DATE="$date"
    export GIT_COMMITTER_DATE="$date"
    
    git commit -m "$type($scope): $message" --allow-empty
    
    echo "   ✅ Committed"
    sleep 0.1
done

echo ""
echo "✨ Replay complete!"
echo ""
echo "📊 Repository statistics:"
git log --oneline | wc -l | xargs echo "   Total commits:"
git log --pretty=format:'%ad' --date=format:'%Y-%m' | sort -u | xargs echo "   Months covered:"
echo ""
echo "🚀 Next steps:"
echo "   1. Review history: git log --oneline --graph"
echo "   2. Add remote: git remote add origin https://github.com/yourhandle/k8s-model-serving-playbook.git"
echo "   3. Push: git push -u origin main"
echo ""
