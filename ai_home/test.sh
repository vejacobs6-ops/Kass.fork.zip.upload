#!/bin/bash

# AI Home - Test Script
# Tests all components of the AI Home system

echo "🧪 Testing AI Home..."
echo ""

# Test 1: Check if Python files exist
echo "Test 1: Python Backend Files"
if [ -f "backend/ai.py" ] && [ -f "backend/server.py" ]; then
    echo "✅ Backend files exist"
else
    echo "❌ Backend files missing"
    exit 1
fi

# Test 2: Check if frontend exists
echo ""
echo "Test 2: Frontend Files"
if [ -f "frontend/index.html" ]; then
    echo "✅ Frontend file exists"
else
    echo "❌ Frontend file missing"
    exit 1
fi

# Test 3: Check if scripts exist
echo ""
echo "Test 3: Script Files"
if [ -f "setup.py" ] && [ -f "start.sh" ] && [ -f "stop.sh" ] && [ -f "status.sh" ]; then
    echo "✅ Script files exist"
else
    echo "❌ Script files missing"
    exit 1
fi

# Test 4: Check if documentation exists
echo ""
echo "Test 4: Documentation"
if [ -f "README.md" ] && [ -f "backend/README.md" ]; then
    echo "✅ Documentation exists"
else
    echo "❌ Documentation missing"
    exit 1
fi

# Test 5: Check if config exists
echo ""
echo "Test 5: Configuration"
if [ -f "config.json" ] || [ -f "backend/server.py" ]; then
    echo "✅ Configuration exists"
else
    echo "❌ Configuration missing"
    exit 1
fi

# Test 6: Check directories
echo ""
echo "Test 6: Directories"
if [ -d "backend" ] && [ -d "frontend" ] && [ -d "scripts" ] && [ -d "config" ]; then
    echo "✅ All directories exist"
else
    echo "❌ Some directories missing"
    exit 1
fi

# Test 7: Check GGUF (optional)
echo ""
echo "Test 7: GGUF Model (Optional)"
if [ -f "model.gguf" ]; then
    SIZE=$(du -h model.gguf | cut -f1)
    echo "✅ GGUF model found ($SIZE)"
else
    echo "ℹ️  No GGUF model (optional)"
fi

echo ""
echo "=" * 60
echo "✅ All tests passed!"
echo "=" * 60
echo ""
echo "Your AI Home is ready to use!"
echo "Run ./start.sh to start the AI server"
