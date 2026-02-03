#!/bin/bash
# Start Jetson LLM Server

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/env.sh"

echo "Starting Jetson LLM Server..."
ssh $JETSON_HOST "cd $JETSON_PATH && python3 main.py"
