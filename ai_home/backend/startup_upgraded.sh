#!/bin/bash
# Auto-launch script with .gguf support for Emergency Profit Ops

echo "🚀 Starting Local AI Server with .gguf support..."
echo "================================================"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ ERROR: Python 3 not found. Please install Python 3.8+"
    exit 1
fi

# Get Python version
PYTHON_VERSION=$(python3 --version 2>&1)
echo "✅ Python version: $PYTHON_VERSION"

# Check for .gguf file in multiple locations
GGUF_FILES=(
    "model.gguf"
    "models/model.gguf"
    "$HOME/model.gguf"
    "$HOME/models/model.gguf"
    "/workspace/model.gguf"
    "/workspace/models/model.gguf"
    "../model.gguf"
    "../models/model.gguf"
)

GGUF_FOUND=""
for file in "${GGUF_FILES[@]}"; do
    if [ -f "$file" ] && [ $(stat -c%s "$file" 2>/dev/null || stat -f%z "$file" 2>/dev/null) -gt 1000000 ]; then
        GGUF_FOUND="$file"
        break
    fi
done

if [ -n "$GGUF_FOUND" ]; then
    GGUF_SIZE=$(stat -c%s "$GGUF_FOUND" 2>/dev/null || stat -f%z "$GGUF_FOUND" 2>/dev/null)
    GGUF_SIZE_MB=$(echo "scale=2; $GGUF_SIZE / (1024*1024)" | bc 2>/dev/null || echo "N/A")
    echo "✅ .gguf file found: $GGUF_FOUND"
    echo "   Size: ${GGUF_SIZE_MB} MB"
else
    echo "ℹ️  No .gguf file found. Running with base AI only."
fi

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

# Launch server in background
echo "🔥 Launching Local AI Server..."
cd "$SCRIPT_DIR"
nohup python3 server_upgraded.py > ai_server.log 2>&1 &

# Store PID
echo $! > .ai_server.pid

# Wait for server to start
sleep 3

# Verify server is running
if curl -s http://localhost:8000/ai/health >/dev/null 2>&1; then
    echo ""
    echo "✅ ✅ ✅ LOCAL AI SERVER IS RUNNING! ✅ ✅ ✅"
    echo ""
    if [ -n "$GGUF_FOUND" ]; then
        echo "✅ .gguf UPGRADE: ACTIVE"
    else
        echo "ℹ️  .gguf UPGRADE: Not available (optional)"
    fi
    echo ""
    echo "🌐 Server URL: http://localhost:8000"
    echo ""
    echo "📋 Quick Test Commands:"
    echo ""
    echo "  # Chat with AI:"
    echo "  curl -X POST http://localhost:8000/ai/chat \\"
    echo "    -H 'Content-Type: application/json' \\"
    echo "    -d '{\"query\":\"What is my first emergency profit task?\"}'"
    echo ""
    echo "  # Get stats:"
    echo "  curl http://localhost:8000/ai/stats"
    echo ""
    echo "  # Health check:"
    echo "  curl http://localhost:8000/ai/health"
    echo ""
    echo "📁 Server Files:"
    echo "   $SCRIPT_DIR/"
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
    echo "  3. Try running manually: python3 server_upgraded.py"
    exit 1
fi
