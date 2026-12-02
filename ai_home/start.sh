#!/bin/bash
# AI Home - Start Script

echo "🚀 Starting AI Home..."
echo "   Working directory: $(pwd)"

# Check for GGUF
if [ -f "model.gguf" ]; then
    echo "   ✅ GGUF model detected"
    python3 backend/server_upgraded.py
else
    echo "   ℹ️  No GGUF file (running in base mode)"
    python3 backend/server.py
fi
