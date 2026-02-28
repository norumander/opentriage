#!/usr/bin/env bash
# setup_local_demo.sh — Wire up OpenTriage with a local OpenEMR Docker instance.
#
# Prerequisites:
#   - Docker Desktop running
#   - Python venv with agent dependencies (pip install -e .)
#   - agent/.env with ANTHROPIC_API_KEY set
#
# Run from the agent/ directory:
#   bash scripts/setup_local_demo.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
AGENT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
REPO_ROOT="$(cd "$AGENT_DIR/.." && pwd)"
DOCKER_DIR="$REPO_ROOT/docker/development-easy"

echo "=========================================="
echo "  OpenTriage Local Demo Setup"
echo "=========================================="
echo ""

# -------------------------------------------------------------------
# 1. Start OpenEMR Docker
# -------------------------------------------------------------------
echo "[1/5] Starting OpenEMR Docker containers..."
cd "$DOCKER_DIR"
docker compose up --detach --wait
echo "  OpenEMR is running at http://localhost:8300 (admin / pass)"
echo ""

# -------------------------------------------------------------------
# 2. Register FHIR OAuth2 client
# -------------------------------------------------------------------
echo "[2/5] Registering FHIR OAuth2 client with OpenEMR..."
cd "$AGENT_DIR"
python -m scripts.bootstrap_fhir --base-url https://localhost:9300
echo ""

# -------------------------------------------------------------------
# 3. Enable the OAuth client in the database
# -------------------------------------------------------------------
echo "[3/5] Enabling OAuth client..."
cd "$DOCKER_DIR"
docker compose exec -T mysql mariadb -u openemr -popenemr openemr -e \
  "UPDATE oauth_clients SET is_enabled=1 WHERE client_name='OpenTriage Agent';"
echo "  OAuth client enabled."
echo ""

# -------------------------------------------------------------------
# 4. Activate the OpenTriage module
# -------------------------------------------------------------------
echo "[4/5] Activating OpenTriage module..."
docker compose exec -T mysql mariadb -u openemr -popenemr openemr -e \
  "INSERT IGNORE INTO modules (mod_name, mod_directory, mod_active, mod_ui_active, sql_run, type) VALUES ('OpenTriage', 'oe-module-opentriage', 1, 1, 1, 0);"
echo "  Module activated."
echo ""

# -------------------------------------------------------------------
# 5. Seed test patient data
# -------------------------------------------------------------------
echo "[5/5] Seeding test patient data (Jane TestPatient)..."
cd "$AGENT_DIR"
python -m scripts.seed_test_data || echo "  (seed may have already run — this is fine)"
echo ""

# -------------------------------------------------------------------
# Summary
# -------------------------------------------------------------------
echo "=========================================="
echo "  Setup Complete!"
echo "=========================================="
echo ""
echo "ACTION REQUIRED — update agent/.env:"
echo "  1. Copy the FHIR_CLIENT_ID from the bootstrap output above"
echo "  2. Set USE_MOCK_FHIR=false"
echo "  3. Ensure FHIR_BASE_URL=https://localhost:9300/apis/default/fhir"
echo "  4. Ensure FHIR_TOKEN_URL=https://localhost:9300/oauth2/default/token"
echo "  5. Ensure FHIR_VERIFY_TLS=false"
echo ""
echo "Then start the services:"
echo "  # Terminal 1 — Agent backend"
echo "  cd agent && uvicorn src.api.main:app --reload --port 8080"
echo ""
echo "  # Terminal 2 — Frontend"
echo "  cd agent/frontend && pnpm dev"
echo ""
echo "Demo flow:"
echo "  1. Open http://localhost:8300 and log in (admin / pass)"
echo "  2. Go to Patient > Finder, select a patient"
echo "  3. Click the 'OpenTriage' tab in the patient menu bar"
echo "  4. Ask a clinical question — the agent will use real FHIR data!"
