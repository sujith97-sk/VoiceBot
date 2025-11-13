#!/usr/bin/env bash
set -euo pipefail

# Load environment variables
export $(grep -v '^#' .env | xargs)

# Launch FastAPI app
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload