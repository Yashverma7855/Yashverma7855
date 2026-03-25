#!/bin/bash
# Logic Lab Backend Starter
# Starts FastAPI backend alongside Next.js

# Load environment variables
set -a
source /app/.env 2>/dev/null
source /app/backend/.env 2>/dev/null
set +a

export PYTHONPATH=/app/backend

# Kill any existing FastAPI process
fuser -k 8001/tcp 2>/dev/null
sleep 1

# Start FastAPI backend
cd /app/backend
exec python3 -m uvicorn main:app --host 0.0.0.0 --port 8001 --log-level info
