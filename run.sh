#!/usr/bin/env bash
# Mac/Linux: start the app (after building the frontend once with: cd frontend && npm install && npm run build)
cd "$(dirname "$0")/backend"
source venv/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
