#!/bin/bash
# Start Pi Web Server

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/env.sh"

echo "Starting Pi Web Server..."
ssh $PI_HOST "cd $PI_PATH && ./venv/bin/python main.py"
