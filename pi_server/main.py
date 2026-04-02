#!/usr/bin/env python3
"""
Raspberry Pi Web Server
Serves chat UI and health check dashboard.
Proxies requests to Jetson.
Manages chat sessions with PostgreSQL persistence.
"""

import sys
from pathlib import Path
from typing import Optional
from uuid import UUID
from contextlib import asynccontextmanager

# Add project root to path to import shared module
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
import httpx
import platform
import psutil
from datetime import datetime

from shared.config import get_config
from database import (
    init_db,
    close_db,
    is_db_available,
    get_db,
    create_session,
    get_session,
    get_all_sessions,
    delete_session,
    update_session_title,
    add_message,
    get_session_messages,
)

# Load configuration
config = get_config()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    await init_db()
    yield
    # Shutdown
    await close_db()


app = FastAPI(title="Pi Chat Server", lifespan=lifespan)

# Static files and templates
CURRENT_DIR = Path(__file__).parent
app.mount("/static", StaticFiles(directory=CURRENT_DIR / "static"), name="static")
templates = Jinja2Templates(directory=CURRENT_DIR / "templates")


# Pydantic models
class ChatRequest(BaseModel):
    message: str
    model: str = "tinyllama"
    session_id: Optional[str] = None


class SessionCreate(BaseModel):
    model: Optional[str] = None


class SessionUpdate(BaseModel):
    title: str


# Database dependency
async def get_db_session():
    """Get database session if available."""
    if not is_db_available():
        return None
    async for session in get_db():
        yield session


# ============== Page Routes ==============

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page - Chat UI"""
    return templates.TemplateResponse("index.html", {"request": request})


# ============== Health Routes ==============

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
            "db_available": is_db_available(),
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


# ============== Session Routes ==============

@app.get("/api/sessions")
async def list_sessions(db: Optional[AsyncSession] = Depends(get_db_session)):
    """List all chat sessions"""
    if db is None:
        return {"sessions": [], "db_available": False}

    try:
        sessions = await get_all_sessions(db)
        return {
            "sessions": [s.to_dict() for s in sessions],
            "db_available": True
        }
    except Exception as e:
        return {"sessions": [], "error": str(e), "db_available": True}


@app.post("/api/sessions")
async def create_new_session(
    data: SessionCreate,
    db: Optional[AsyncSession] = Depends(get_db_session)
):
    """Create a new chat session"""
    if db is None:
        return {"error": "Database not available", "db_available": False}

    try:
        session = await create_session(db, model=data.model)
        return {"session": session.to_dict(), "db_available": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/sessions/{session_id}")
async def get_session_detail(
    session_id: str,
    db: Optional[AsyncSession] = Depends(get_db_session)
):
    """Get session with all messages"""
    if db is None:
        return {"error": "Database not available", "db_available": False}

    try:
        session = await get_session(db, UUID(session_id))
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        return {
            "session": session.to_dict(),
            "messages": [m.to_dict() for m in session.messages],
            "db_available": True
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/sessions/{session_id}")
async def delete_session_route(
    session_id: str,
    db: Optional[AsyncSession] = Depends(get_db_session)
):
    """Delete a session and all its messages"""
    if db is None:
        return {"error": "Database not available", "db_available": False}

    try:
        success = await delete_session(db, UUID(session_id))
        if not success:
            raise HTTPException(status_code=404, detail="Session not found")
        return {"success": True}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.patch("/api/sessions/{session_id}/title")
async def update_title(
    session_id: str,
    data: SessionUpdate,
    db: Optional[AsyncSession] = Depends(get_db_session)
):
    """Update session title"""
    if db is None:
        return {"error": "Database not available", "db_available": False}

    try:
        session = await update_session_title(db, UUID(session_id), data.title)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return {"session": session.to_dict()}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============== Chat Route ==============

@app.post("/api/chat")
async def chat(
    request: ChatRequest,
    db: Optional[AsyncSession] = Depends(get_db_session)
):
    """Proxy chat request to Jetson - streaming with session persistence"""

    session_id = None
    user_message_saved = False

    # Handle session
    if db is not None and request.session_id:
        try:
            session_id = UUID(request.session_id)
            # Save user message
            await add_message(db, session_id, "user", request.message)
            user_message_saved = True
        except Exception as e:
            print(f"Failed to save user message: {e}")

    # Build messages array for context
    messages = [{"role": "user", "content": request.message}]

    if db is not None and session_id:
        try:
            # Get last 10 messages for context
            history = await get_session_messages(db, session_id, limit=10)
            if history:
                messages = [
                    {"role": m.role, "content": m.content}
                    for m in history
                ]
        except Exception as e:
            print(f"Failed to load message history: {e}")

    # Collect full response for saving
    full_response = []

    async def stream_response():
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                async with client.stream(
                    "POST",
                    f"{config.JETSON_URL}/chat",
                    json={"messages": messages, "model": request.model}
                ) as response:
                    async for line in response.aiter_lines():
                        if line:
                            yield f"{line}\n"
                            # Extract content for saving
                            if line.startswith("data: ") and line != "data: [DONE]":
                                try:
                                    import json
                                    data = json.loads(line[6:])
                                    if "content" in data:
                                        full_response.append(data["content"])
                                except:
                                    pass
        except Exception as e:
            yield f"data: {{\"error\": \"{str(e)}\"}}\n\n"

    async def save_and_stream():
        """Stream response and save to DB when complete."""
        async for chunk in stream_response():
            yield chunk

        # Save assistant response after streaming completes
        if db is not None and session_id and user_message_saved and full_response:
            try:
                complete_response = "".join(full_response)
                await add_message(db, session_id, "assistant", complete_response)
            except Exception as e:
                print(f"Failed to save assistant message: {e}")

    return StreamingResponse(
        save_and_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
