#!/bin/bash
# Start vLLM server with LiquidAI/LFM2.5-1.2B-Instruct
# 
# Usage:
#   bash scripts/start_vllm.sh
#
# The server will be available at http://localhost:8080/v1

set -e

echo "=========================================="
echo "Starting vLLM Server"
echo "=========================================="
echo "Model: LiquidAI/LFM2.5-1.2B-Instruct"
echo "Port: 8080"
echo "Endpoint: http://localhost:8080/v1"
echo "=========================================="
echo ""

# Check if vLLM is installed
if ! python -c "import vllm" 2>/dev/null; then
    echo "vLLM not found. Installing..."
    pip install vllm
fi

# Start the server
python -m vllm.entrypoints.openai.api_server \
    --model LiquidAI/LFM2.5-1.2B-Instruct \
    --port 8080 \
    --max-model-len 2048 \
    --disable-log-requests
