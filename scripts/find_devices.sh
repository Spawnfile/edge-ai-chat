#!/bin/bash
# Find known devices by MAC address

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/env.sh"

echo "Scanning network..."

# Ping all devices on the network first (populates ARP table)
for i in {1..30}; do
    ping -c 1 -W 1 192.168.1.$i &>/dev/null &
done
wait

echo ""
echo "=========================================="
echo "       DEVICE FINDER"
echo "=========================================="

# Check MAC addresses from ARP table
if command -v ip &>/dev/null; then
    PI_FOUND=$(ip neigh | grep -i "$PI_MAC" | awk '{print $1}')
    JETSON_FOUND=$(ip neigh | grep -i "$JETSON_MAC" | awk '{print $1}')
fi

echo ""
if [ -n "$PI_FOUND" ]; then
    echo "Raspberry Pi: $PI_FOUND"
    echo "   MAC: $PI_MAC"
else
    echo "Raspberry Pi not found"
    echo "   Looking for MAC: $PI_MAC"
fi

echo ""
if [ -n "$JETSON_FOUND" ]; then
    echo "Jetson Nano: $JETSON_FOUND"
    echo "   MAC: $JETSON_MAC"
else
    echo "Jetson Nano not found"
    echo "   Looking for MAC: $JETSON_MAC"
fi

echo ""
echo "=========================================="
