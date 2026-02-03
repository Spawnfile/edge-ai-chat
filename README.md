# Edge AI Chat System

AI chat system based on Raspberry Pi and Jetson Nano, running on a local network.

## Architecture

```
┌─────────────────┐         ┌─────────────────┐
│      PHONE      │         │   JETSON NANO   │
│    (Browser)    │         │   LLM Server    │
│                 │         │   Flask :XXXX   │
└────────┬────────┘         └────────▲────────┘
         │                           │
         │ HTTP :XXXX                │ HTTP :XXXX
         ▼                           │
┌─────────────────┐                  │
│  RASPBERRY PI   │──────────────────┘
│   Web Server    │    /api/chat (proxy)
│  FastAPI :XXXX  │
└─────────────────┘
```

## Devices

| Device | IP | Port | Role |
|--------|-----|------|------|
| Raspberry Pi 3 | `<PI_IP>` | XXXX | Web UI + API Proxy |
| Jetson Nano | `<JETSON_IP>` | XXXX | LLM Inference (Ollama) |

> **Note:** See `docs/DEVICES.md` for actual IP addresses. Copy `.env.example` to `.env` for configuration.

## Quick Start

### 1. Start Servers

**Terminal 1 - Jetson (LLM Server):**
```bash
ssh <user>@<JETSON_IP>
cd /home/alper/edge-chat && python3 main.py
```

**Terminal 2 - Pi (Web Server):**
```bash
ssh <user>@<PI_IP>
cd /home/alper/edge-chat && ./venv/bin/python main.py
```

### 2. Access the UI
From browser: **http://<PI_IP>:XXXX**

---

## System Startup Flow (Step by Step)

### Starting from Scratch

```
┌─────────────────────────────────────────────────────────────┐
│  1. POWER ON JETSON                                         │
│     - Connect ethernet cable                                │
│     - Power on, wait for boot (~1 minute)                   │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  2. POWER ON PI                                             │
│     - Must be connected via WiFi or Ethernet                │
│     - Power on, wait for boot (~30 seconds)                 │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  3. CHECK CONNECTIONS (from PC)                             │
│     $ ping <JETSON_IP>   # Jetson                           │
│     $ ping <PI_IP>       # Pi                               │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  4. START OLLAMA ON JETSON (Terminal 1)                     │
│     $ ssh <user>@<JETSON_IP>                                │
│     $ ollama serve                                          │
│     (Keep this terminal open)                               │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  5. START JETSON SERVER (Terminal 2)                        │
│     $ ssh <user>@<JETSON_IP>                                │
│     $ cd /home/alper/edge-chat && python3 main.py           │
│     (Keep this terminal open)                               │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  6. START PI SERVER (Terminal 3)                            │
│     $ ssh <user>@<PI_IP>                                    │
│     $ cd /home/alper/edge-chat && ./venv/bin/python main.py │
│     (Keep this terminal open)                               │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  7. ACCESS FROM BROWSER                                     │
│     http://<PI_IP>:XXXX                                     │
│     - Pi: Online (green)                                    │
│     - Jetson: Online (green)                                │
│     - Chat ready!                                           │
└─────────────────────────────────────────────────────────────┘
```

### Checklist

- [ ] Jetson connected via ethernet and powered on
- [ ] Pi powered on (WiFi or ethernet)
- [ ] `ollama serve` running (Jetson)
- [ ] Flask server running (Jetson :XXXX)
- [ ] FastAPI server running (Pi :XXXX)
- [ ] Both devices show "Online" in browser

### Quick Test Commands

```bash
# Is Jetson Ollama running?
curl http://<JETSON_IP>:XXXXX/api/tags

# Is Jetson Flask running?
curl http://<JETSON_IP>:XXXX/health

# Is Pi FastAPI running?
curl http://<PI_IP>:XXXX/api/health/pi

# Is the entire system working?
curl http://<PI_IP>:XXXX/api/health/jetson
```

### Shutdown Order

```bash
# 1. Stop Pi server (Ctrl+C or)
pkill -f 'python main.py'

# 2. Stop Jetson server (Ctrl+C or)
pkill -f 'python3 main.py'

# 3. Stop Ollama (Ctrl+C or)
pkill ollama
```

---

## File Structure

```
rpi-server/
├── README.md                 # This file
├── .env                      # Configuration (in gitignore)
├── .env.example              # Configuration template
│
├── pi_server/                # Pi Web Server
│   ├── main.py               # FastAPI server
│   ├── requirements.txt      # fastapi, uvicorn, httpx, etc.
│   ├── static/
│   │   ├── style.css         # Dark theme UI
│   │   └── app.js            # Chat + health check logic
│   └── templates/
│       └── index.html        # Home page
│
├── jetson_server/            # Jetson LLM Server
│   ├── main.py               # Flask server (Python 3.6 compatible)
│   └── requirements.txt      # flask, requests
│
├── shared/                   # Shared modules
│   └── config.py             # Central configuration (reads .env)
│
├── scripts/                  # Helper scripts
│   ├── deploy_all.sh         # Deploy all files
│   ├── start_jetson.sh       # Start Jetson server
│   ├── start_pi.sh           # Start Pi server
│   ├── scan_network.sh       # Scan network for devices
│   └── find_devices.sh       # Find devices by MAC address
│
└── docs/                     # Documentation
    ├── DEVICES.md            # Device details (in gitignore)
    └── API_FORMAT.md         # API specification
```

## API Reference

### Pi Server (<PI_IP>:XXXX)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Chat UI (HTML) |
| `/api/health/pi` | GET | Pi system status |
| `/api/health/jetson` | GET | Jetson status |
| `/api/models` | GET | Available models |
| `/api/chat` | POST | Chat (streaming SSE) |

**Example:**
```bash
# Pi status
curl http://<PI_IP>:XXXX/api/health/pi

# Chat
curl -X POST http://<PI_IP>:XXXX/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!", "model": "qwen2.5:0.5b"}'
```

### Jetson Server (<JETSON_IP>:XXXX)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Ollama status |
| `/models` | GET | Model list |
| `/chat` | POST | LLM inference (streaming SSE) |

**Example:**
```bash
# Ollama status
curl http://<JETSON_IP>:XXXX/health

# Direct chat
curl -X POST http://<JETSON_IP>:XXXX/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "2+2=?", "model": "qwen2.5:0.5b"}'
```

## Technical Details

### Raspberry Pi Server (FastAPI)
- **Framework:** FastAPI + Uvicorn
- **Python:** 3.13.5 (venv)
- **Tasks:**
  - Serve web UI
  - Proxy chat requests to Jetson
  - Health check for both devices

### Jetson Nano Server (Flask)
- **Framework:** Flask (Python 3.6 compatible)
- **Python:** 3.6.9
- **LLM Backend:** Ollama
- **Model:** qwen2.5:0.5b (397 MB)
- **Tasks:**
  - Communicate with Ollama API
  - Generate streaming responses

### Data Flow
```
Browser → Pi:XXXX/api/chat → Jetson:XXXX/chat → Ollama:XXXXX/api/chat
                ↓                    ↓                    ↓
           SSE Proxy          SSE Generator         LLM Inference
```

## Deployment

### Update Files
```bash
./scripts/deploy_all.sh
```

### Install Dependencies

**Jetson (first time setup):**
```bash
ssh <user>@<JETSON_IP>
cd /home/alper/edge-chat
pip3 install --user flask requests python-dotenv
```

**Pi (first time setup):**
```bash
ssh <user>@<PI_IP>
cd /home/alper/edge-chat
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

## Troubleshooting

### Port in use error
```bash
# Jetson
pkill -f 'python3 main.py'

# Pi
pkill -f 'python main.py'
```

### Ollama not running
```bash
ssh <user>@<JETSON_IP>
ollama serve  # Start Ollama daemon
```

### Device IP changed
```bash
./scripts/find_devices.sh  # Find by MAC address
./scripts/scan_network.sh  # Scan network
```

## Notes

- Ollama doesn't auto-start on Jetson, `ollama serve` must be running
- Pi and Jetson have static IPs configured (won't change)
- Health check updates every 5 seconds
