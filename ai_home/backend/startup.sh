#!/bin/bash
# Auto-launch script for Local AI Server - Emergency Profit Ops
# Zero dependencies - uses only system Python

echo "🚀 Starting Local AI Server for EMERGENCY PROFIT OPERATIONS..."
echo "=============================================================="

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ ERROR: Python 3 not found. Please install Python 3.8+"
    echo "   Ubuntu/Debian: sudo apt install python3"
    echo "   Mac: brew install python"
    echo "   Windows: Download from python.org"
    exit 1
fi

# Get Python version
PYTHON_VERSION=$(python3 --version 2>&1)
echo "✅ Python version: $PYTHON_VERSION"

# Check if server is already running
if pgrep -f "python3 server.py" > /dev/null; then
    echo "⚠️  Local AI Server is already running!"
    echo "   PID: $(pgrep -f "python3 server.py")"
    echo "   Use ./shutdown.sh to stop it first"
    exit 0
fi

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

# Launch server in background
echo "🔥 Launching Local AI Server..."
cd "$SCRIPT_DIR"
nohup python3 server.py > ai_server.log 2>&1 &

# Store PID
echo $! > .ai_server.pid

# Wait for server to start
sleep 2

# Verify server is running
if curl -s http://localhost:8000/ai/health >/dev/null 2>&1; then
    echo ""
    echo "✅ ✅ ✅ LOCAL AI SERVER IS RUNNING! ✅ ✅ ✅"
    echo ""
    echo "🌐 Dashboard URL: http://localhost:8000"
    echo ""
    echo "📋 Quick Test Commands:"
    echo ""
    echo "  # Chat with AI:"
    echo "  curl -X POST http://localhost:8000/ai/chat \\"
    echo "    -H 'Content-Type: application/json' \\"
    echo "    -d '{\"query\":\"What is my first profit task?\"}'"
    echo ""
    echo "  # Get stats:"
    echo "  curl http://localhost:8000/ai/stats"
    echo ""
    echo "  # Health check:"
    echo "  curl http://localhost:8000/ai/health"
    echo ""
    echo "📁 Server Files:"
    echo "   $(pwd)/"
    echo ""
    echo "💾 Logs: tail -f ai_server.log"
    echo ""
    echo "🛑 To stop: ./shutdown.sh"
else
    echo "❌ Server failed to start. Check ai_server.log for errors."
    echo ""
    echo "Troubleshooting:"
    echo "  1. Check if port 8000 is available: lsof -i :8000"
    echo "  2. View logs: cat ai_server.log"
    echo "  3. Try running manually: python3 server.py"
    exit 1
fi
