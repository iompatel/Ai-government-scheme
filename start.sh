#!/bin/bash
# =====================================================================
# YojanaMitra -- One-Click Startup Script
# Starts FastAPI Backend (Port 8000) & Next.js Frontend (Port 3000)
# =====================================================================

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"

# Load optional local configuration (including GEMINI_API_KEY). Exporting each
# value makes it visible to both the backend and frontend child processes.
if [ -f "$DIR/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$DIR/.env"
  set +a
fi

echo "====================================================================="
echo "   🚀 Starting YojanaMitra — AI Government Scheme Assistant"
echo "====================================================================="

# 1. Start Backend
echo "-> Checking FastAPI Backend on http://localhost:$BACKEND_PORT ..."
BACKEND_PID=""
if curl -fsS "http://127.0.0.1:$BACKEND_PORT/health" 2>/dev/null | grep -q '"status":"healthy"'; then
  echo "   ✅ Backend is already running; reusing it."
else
  cd "$DIR/backend"
  "$DIR/backend/venv/bin/python3" -m app.seed_data > /dev/null 2>&1
  nohup "$DIR/backend/venv/bin/uvicorn" app.main:app --host 0.0.0.0 --port "$BACKEND_PORT" \
    --reload --reload-dir "$DIR/backend/app" > "$DIR/backend.log" 2>&1 &
  BACKEND_PID=$!
  echo "   Backend starting with PID: $BACKEND_PID (logs: backend.log)"

  # Wait up to 10 seconds instead of starting the frontend against a dead API.
  BACKEND_READY=0
  for _ in {1..40}; do
    if curl -fsS "http://127.0.0.1:$BACKEND_PORT/health" 2>/dev/null | grep -q '"status":"healthy"'; then
      BACKEND_READY=1
      break
    fi
    sleep 0.25
  done
  if [ "$BACKEND_READY" -ne 1 ]; then
    echo "   ❌ Backend failed to start. Check: $DIR/backend.log"
    kill "$BACKEND_PID" 2>/dev/null || true
    exit 1
  fi
  echo "   ✅ Backend is HEALTHY."
fi

# 2. Start Frontend
echo "-> Checking Next.js Frontend on http://localhost:$FRONTEND_PORT ..."
FRONTEND_PID=""
if curl -fsS "http://127.0.0.1:$FRONTEND_PORT/" > /dev/null 2>&1; then
  echo "   ✅ Frontend is already running; reusing it."
else
  cd "$DIR/frontend"
  export API_PROXY_TARGET="${API_PROXY_TARGET:-http://127.0.0.1:$BACKEND_PORT}"
  nohup "$DIR/frontend/node_modules/.bin/next" dev -p "$FRONTEND_PORT" > "$DIR/frontend.log" 2>&1 &
  FRONTEND_PID=$!
  echo "   Frontend starting with PID: $FRONTEND_PID (logs: frontend.log)"

  FRONTEND_READY=0
  for _ in {1..80}; do
    if curl -fsS "http://127.0.0.1:$FRONTEND_PORT/" > /dev/null 2>&1; then
      FRONTEND_READY=1
      break
    fi
    sleep 0.25
  done
  if [ "$FRONTEND_READY" -ne 1 ]; then
    echo "   ❌ Frontend failed to start. Check: $DIR/frontend.log"
    kill "$FRONTEND_PID" 2>/dev/null || true
    if [ -n "$BACKEND_PID" ]; then kill "$BACKEND_PID" 2>/dev/null || true; fi
    exit 1
  fi
  echo "   ✅ Frontend is READY."
fi

echo "====================================================================="
echo "   🎉 YojanaMitra is LIVE and fully working!"
echo "   🌐 Citizen Assistant UI:  http://localhost:$FRONTEND_PORT"
echo "   📚 Schemes Catalogue:     http://localhost:$FRONTEND_PORT/schemes"
echo "   🛡️ Admin & Replay Engine: http://localhost:$FRONTEND_PORT/admin"
echo "   ⚡ API OpenAPI Docs:       http://localhost:$BACKEND_PORT/docs"
echo "   🧩 Portal form assistant:  Load unpacked → $DIR/portal-extension"
echo "====================================================================="
STARTED_PIDS=()
if [ -n "$BACKEND_PID" ]; then STARTED_PIDS+=("$BACKEND_PID"); fi
if [ -n "$FRONTEND_PID" ]; then STARTED_PIDS+=("$FRONTEND_PID"); fi
if [ "${#STARTED_PIDS[@]}" -gt 0 ]; then
  echo "Processes started by this run: ${STARTED_PIDS[*]}"
  echo "To stop them, run: kill ${STARTED_PIDS[*]}"
else
  echo "Both services were already running; no duplicate processes were started."
fi
