#!/usr/bin/env bash
# infra/deploy_vps.sh
# Minimal VPS deploy helper (Ubuntu)
set -e
# Update + install docker if missing
sudo apt update
sudo apt install -y ca-certificates curl gnupg lsb-release
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com -o get-docker.sh
  sudo sh get-docker.sh
  sudo usermod -aG docker $USER
fi
if ! command -v docker-compose >/dev/null 2>&1; then
  sudo apt install -y docker-compose
fi

# Clone repo (assume repo url provided via env or modify accordingly)
if [ -z "$REPO" ]; then
  echo "Set REPO=https://github.com/your/repo.git"
  exit 1
fi
git clone "$REPO" app_repo || true
cd app_repo
docker-compose up -d --build
echo "Stack started. Use ssh -L to forward Grafana/Prometheus ports or set firewall rules."
