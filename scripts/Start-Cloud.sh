#!/usr/bin/env bash
set -euo pipefail
if [[ "${CODESPACES:-}" != "true" && "${GITHUB_ACTIONS:-}" != "true" ]]; then
  printf '%s\n' "Run this helper only in GitHub Codespaces or Actions; laptop files were not changed."
  exit 1
fi
cd "$(dirname "$0")/.."
mode="${1:-browser}"
case "$mode" in
  browser) compose_files="compose.yaml:compose.browser.yaml"; build_services=(api browser-probe) ;;
  basic) compose_files="compose.yaml"; build_services=(api) ;;
  *) printf '%s\n' "Usage: bash scripts/Start-Cloud.sh [browser|basic]"; exit 1 ;;
esac
python3 scripts/initialize_cloud.py
python3 - "$compose_files" <<'PY'
from pathlib import Path
import sys
path=Path(".env")
lines=[line for line in path.read_text().splitlines() if not line.startswith("COMPOSE_FILE=")]
path.write_text("\n".join(lines+["COMPOSE_FILE="+sys.argv[1]])+"\n")
PY
export COMPOSE_FILE="$compose_files"
docker compose config --quiet
docker compose build "${build_services[@]}"
docker compose up -d --no-build --remove-orphans --wait --wait-timeout 240
python3 scripts/verify_monitoring.py
docker compose ps -a
