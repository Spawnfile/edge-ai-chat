#!/bin/bash
# Helper script that loads the .env file

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENV_FILE="$PROJECT_ROOT/.env"

if [ -f "$ENV_FILE" ]; then
    # Load .env file (with export)
    set -a
    source "$ENV_FILE"
    set +a
else
    echo "ERROR: .env file not found: $ENV_FILE"
    echo "Please copy .env.example to .env and edit it."
    exit 1
fi
