#!/bin/bash
set -e

AGENT_WORKERS=${AGENT_WORKERS:-4}
# SERVER phải chạy 1 worker vì SSE dùng in-memory asyncio queue (không share giữa processes)
SERVER_WORKERS=${SERVER_WORKERS:-1}

echo "Starting AI Agent on :8001 (workers=$AGENT_WORKERS)..."
uvicorn backend.Agent.main:app --host 0.0.0.0 --port 8001 --workers "$AGENT_WORKERS" &
AGENT_PID=$!

echo "Starting Server on :8000 (workers=$SERVER_WORKERS)..."
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --workers "$SERVER_WORKERS" &
SERVER_PID=$!

trap "kill $AGENT_PID $SERVER_PID 2>/dev/null; exit 0" SIGTERM SIGINT

# Exit if either process dies
wait -n 2>/dev/null || true
echo "A service exited. Shutting down..."
kill $AGENT_PID $SERVER_PID 2>/dev/null || true
