#!/bin/bash
# AI Home - Status Script

PID_FILE=".ai_server.pid"

if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if ps -p $PID > /dev/null; then
        echo "✅ AI Server is RUNNING"
        echo "   PID: $PID"
        echo "   URL: http://localhost:8000"
        echo ""
        echo "📊 Statistics:"
        curl -s http://localhost:8000/ai/stats | python3 -m json.tool
        exit 0
    else
        echo "⚠️  Server PID file exists but process not running"
        echo "   Try: ./start.sh"
        exit 1
    fi
else
    echo "❌ AI Server is NOT running"
    echo "   Start with: ./start.sh"
    exit 1
fi
