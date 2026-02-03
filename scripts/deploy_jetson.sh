#!/bin/bash
# Jetson Nano Deploy Script

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/env.sh"

LOCAL_FILE="${1:-test_script.py}"

echo "Sending file: $LOCAL_FILE -> Jetson Nano"
scp "$LOCAL_FILE" "$JETSON_HOST:$JETSON_PATH/"

echo ""
echo "Running script..."
ssh "$JETSON_HOST" "python3 $JETSON_PATH/$(basename $LOCAL_FILE)"

echo ""
echo "Done!"
