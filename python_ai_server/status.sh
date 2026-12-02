#!/bin/bash
# Check Local AI Server status

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
cd "$SCRIPT_DIR"

if [ -f .ai_server.pid ]; then
    PID=$(cat .ai_server.pid)
    if ps -p $PID > /dev/null; then
        echo "✅ Local AI Server is RUNNING"
        echo "   PID: $PID"
        echo "   URL: http://localhost:8000"
        echo ""
        echo "📊 Current Stats:"
        curl -s http://localhost:8000/ai/stats | python3 -m json.tool
        echo ""
        echo "💡 Server is ready for emergency profit operations!"
    else
        echo "❌ Local AI Server is NOT running"
        echo "   Last PID: $PID"
        echo ""
        echo "💡 To start: ./startup.sh"
    fi
else
    echo "❌ Local AI Server is NOT running"
    echo "   No PID file found"
    echo ""
    echo "💡 To start: ./startup.sh"
fi
