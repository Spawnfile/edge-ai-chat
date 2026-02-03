#!/bin/bash
# Raspberry Pi Deploy Script

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/env.sh"

LOCAL_FILE="${1:-test_script.py}"

echo "Sending file: $LOCAL_FILE"
scp "$LOCAL_FILE" "$PI_HOST:$PI_PATH/"

echo ""
echo "Running script..."
ssh "$PI_HOST" "python3 $PI_PATH/$(basename $LOCAL_FILE)"

echo ""
echo "Done!"
