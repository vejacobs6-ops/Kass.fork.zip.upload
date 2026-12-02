#!/bin/bash
# Stop Local AI Server

echo "🛑 Stopping Local AI Server..."

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
cd "$SCRIPT_DIR"

if [ -f .ai_server.pid ]; then
    PID=$(cat .ai_server.pid)
    if ps -p $PID > /dev/null; then
        kill $PID
        echo "✅ Server stopped (PID: $PID)"
        rm .ai_server.pid
    else
        echo "⚠️  PID $PID not found"
        rm .ai_server.pid
    fi
else
    # Try to find and kill any running server
    PIDS=$(pgrep -f "python3 server.py")
    if [ ! -z "$PIDS" ]; then
        kill $PIDS
        echo "✅ Server stopped (PIDs: $PIDS)"
    else
        echo "⚠️  No running server found"
    fi
fi

echo ""
echo "💡 Server stopped. To restart: ./startup.sh"
