#!/usr/bin/env python3
"""
Raspberry Pi Web Server
Serves chat UI and health check dashboard.
Proxies requests to Jetson.
"""

import sys
from pathlib import Path

# Add project root to path to import shared module
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import httpx
import platform
import psutil
from datetime import datetime

from shared.config import get_config

# Load configuration
config = get_config()

app = FastAPI(title="Pi Chat Server")

# Static files and templates
CURRENT_DIR = Path(__file__).parent
app.mount("/static", StaticFiles(directory=CURRENT_DIR / "static"), name="static")
templates = Jinja2Templates(directory=CURRENT_DIR / "templates")


class ChatRequest(BaseModel):
    message: str
    model: str = "tinyllama"


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page - Chat UI"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/health/pi")
async def pi_health():
    """Raspberry Pi health status"""
    try:
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')

        # Temperature (for RPi)
        temp = None
        try:
            with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                temp = round(int(f.read()) / 1000, 1)
        except:
            pass

        return {
            "status": "online",
            "hostname": platform.node(),
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "memory_used_gb": round(memory.used / (1024**3), 2),
            "memory_total_gb": round(memory.total / (1024**3), 2),
            "disk_percent": disk.percent,
            "temperature": temp,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


@app.get("/api/health/jetson")
async def jetson_health():
    """Jetson Nano health status"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{config.JETSON_URL}/health")
            data = response.json()
            data["reachable"] = True
            return data
    except httpx.TimeoutException:
        return {"status": "offline", "reachable": False, "error": "Timeout"}
    except Exception as e:
        return {"status": "offline", "reachable": False, "error": str(e)}


@app.get("/api/models")
async def get_models():
    """Get available models from Jetson"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{config.JETSON_URL}/models")
            return response.json()
    except Exception as e:
        return {"models": [], "error": str(e)}


@app.post("/api/chat")
async def chat(request: ChatRequest):
    """Proxy chat request to Jetson - streaming"""

    async def stream_response():
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                async with client.stream(
                    "POST",
                    f"{config.JETSON_URL}/chat",
                    json={"message": request.message, "model": request.model}
                ) as response:
                    async for line in response.aiter_lines():
                        if line:
                            yield f"{line}\n"
        except Exception as e:
            yield f"data: {{\"error\": \"{str(e)}\"}}\n\n"

    return StreamingResponse(
        stream_response(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
