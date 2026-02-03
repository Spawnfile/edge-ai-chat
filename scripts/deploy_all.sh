#!/bin/bash
# Deploy all servers

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
source "$SCRIPT_DIR/env.sh"

echo "=========================================="
echo "       EDGE AI CHAT DEPLOY"
echo "=========================================="

# Jetson Deploy
echo ""
echo "Deploying to Jetson Nano..."
ssh $JETSON_HOST "mkdir -p $JETSON_PATH"
scp -r "$PROJECT_ROOT/jetson_server/"* $JETSON_HOST:$JETSON_PATH/
scp -r "$PROJECT_ROOT/shared" $JETSON_HOST:$(dirname $JETSON_PATH)/
scp "$PROJECT_ROOT/.env" $JETSON_HOST:$(dirname $JETSON_PATH)/
echo "Jetson files sent"

# Pi Deploy
echo ""
echo "Deploying to Raspberry Pi..."
ssh $PI_HOST "mkdir -p $PI_PATH/static $PI_PATH/templates"
scp "$PROJECT_ROOT/pi_server/main.py" "$PROJECT_ROOT/pi_server/requirements.txt" $PI_HOST:$PI_PATH/
scp -r "$PROJECT_ROOT/pi_server/static/"* $PI_HOST:$PI_PATH/static/
scp -r "$PROJECT_ROOT/pi_server/templates/"* $PI_HOST:$PI_PATH/templates/
scp -r "$PROJECT_ROOT/shared" $PI_HOST:$(dirname $PI_PATH)/
scp "$PROJECT_ROOT/.env" $PI_HOST:$(dirname $PI_PATH)/
echo "Pi files sent"

echo ""
echo "=========================================="
echo "Deploy completed!"
echo "=========================================="
