#!/bin/bash
echo "========================================"
echo "  MetaGPT Web UI - Starting..."
echo "========================================"
echo ""

cd "$(dirname "$0")"

echo "Activating virtual environment..."
source /c/Users/Cc_cJ/Desktop/metagpt_env/Scripts/activate

echo ""
echo "Starting Chainlit UI..."
echo "Open http://localhost:8000 in your browser"
echo ""

chainlit run app.py --port 8000
