#!/bin/bash
# AI Home - Stop Script

PID_FILE=".ai_server.pid"

if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if kill $PID 2>/dev/null; then
        echo "🛑 Stopping AI server (PID: $PID)..."
        rm -f "$PID_FILE"
        echo "✅ Server stopped"
    else
        echo "⚠️  Process $PID not found"
        rm -f "$PID_FILE"
    fi
else
    echo "ℹ️  No running server found"
fi
