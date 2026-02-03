# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Distributed Edge AI Chat System running across two devices:
- **Raspberry Pi** - FastAPI frontend/proxy server
- **Jetson Nano** - Flask backend with Ollama LLM inference

Architecture: `Browser → Pi (FastAPI) → Jetson (Flask) → Ollama`

## Project Structure

```
rpi-server/
├── .env                    # Config (gitignore)
├── .env.example            # Config template
├── docs/                   # Documentation
├── scripts/                # Shell scripts (deploy, start, etc.)
├── shared/                 # Shared Python modules
│   └── config.py           # Central configuration
├── pi_server/              # Raspberry Pi FastAPI server
│   ├── main.py
│   ├── static/
│   └── templates/
└── jetson_server/          # Jetson Nano Flask server
    └── main.py
```

## Key Commands

### Deployment
```bash
./scripts/deploy_all.sh      # Deploy to both devices via SSH/SCP
```

### Startup (order matters)
```bash
# 1. On Jetson: Start Ollama daemon (separate terminal, keep open)
ollama serve

# 2. On Jetson: Start Flask server
./scripts/start_jetson.sh

# 3. On Pi: Start FastAPI server
./scripts/start_pi.sh
```

### Shutdown
```bash
pkill -f 'python main.py'   # Pi
pkill -f 'python3 main.py'  # Jetson
pkill ollama                 # Jetson Ollama
```

### Initial Setup (on devices)
```bash
# Pi
python3 -m venv venv && ./venv/bin/pip install -r requirements.txt

# Jetson
pip3 install --user flask requests python-dotenv
```

## Configuration

All configuration is managed via `.env` file:
```bash
cp .env.example .env
# Edit .env with your device IPs and paths
```

Python code uses `shared/config.py` to load environment variables.
Shell scripts use `scripts/env.sh` to source `.env`.

## API Endpoints

### Pi Server (FastAPI)
- `GET /` - Chat UI
- `GET /api/health/pi` - System metrics (CPU, RAM, disk, temp)
- `GET /api/health/jetson` - Proxy health check to Jetson
- `GET /api/models` - Available LLM models
- `POST /api/chat` - Streaming chat (SSE)

### Jetson Server (Flask)
- `GET /health` - Ollama status
- `GET /models` - Model list
- `POST /chat` - Stream from Ollama (SSE)

## SSE Response Format

Chat responses use Server-Sent Events:
```
data: {"content": "chunk"}\n\n
data: [DONE]\n\n
```

## Python Version Constraints

- **Pi**: Python 3.13+ (venv, modern async)
- **Jetson**: Python 3.6.9 (system Python, older syntax required)

## Sensitive Files (in .gitignore)

- `.env` - Device IPs, paths, MAC addresses
- `docs/DEVICES.md` - Device details and network topology

Use `.env.example` and `docs/DEVICES.example.md` as templates.
