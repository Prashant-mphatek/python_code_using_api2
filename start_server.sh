#!/bin/bash

# Start PDF OCR API Server

echo "================================"
echo "PDF OCR API Server"
echo "================================"
echo ""

# Check if Ollama is running
if ! command -v ollama &> /dev/null; then
    echo "❌ Ollama is not installed or not in PATH"
    echo "Please install Ollama from https://ollama.ai"
    exit 1
fi

# Check if ministral-3 model is available
if ! ollama list | grep -q "ministral-3"; then
    echo "⚠️  ministral-3:14b model not found"
    echo "Installing model (this may take a few minutes)..."
    ollama pull ministral-3:14b
fi

echo "✓ Ollama is ready"
echo "✓ Starting API server on http://localhost:8000"
echo ""
echo "Press Ctrl+C to stop the server"
echo "================================"
echo ""

# Start the server
python3 api.py
