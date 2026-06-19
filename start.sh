#!/bin/bash
cd "$(dirname "$0")"

echo "============================================"
echo "  AI 变现观察站  Starting..."
echo "  http://localhost:8770"
echo "============================================"

# Install deps if needed
python3 -c "import fastapi" 2>/dev/null || pip install -r requirements.txt -q

# Start server
exec python3 server.py
