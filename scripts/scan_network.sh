#!/bin/bash
# Local Network Scan Script

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/env.sh"

# Extract IPs from .env
PI_IP=$(echo $PI_HOST | cut -d'@' -f2)
JETSON_IP=$(echo $JETSON_HOST | cut -d'@' -f2)

echo "=========================================="
echo "       LOCAL NETWORK SCAN"
echo "=========================================="
echo ""

echo "KNOWN DEVICES:"
echo "-------------------------------------------"

if ping -c 1 -W 1 $PI_IP &>/dev/null; then
    echo "Raspberry Pi  : $PI_IP (ONLINE)"
else
    echo "Raspberry Pi  : $PI_IP (OFFLINE)"
fi

if ping -c 1 -W 1 $JETSON_IP &>/dev/null; then
    echo "Jetson Nano   : $JETSON_IP (ONLINE)"
else
    echo "Jetson Nano   : $JETSON_IP (OFFLINE)"
fi

echo ""
echo "=========================================="
