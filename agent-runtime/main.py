"""
ogenti Agent Runtime
=======================
Python-based agent execution engine that controls the OS
(mouse, keyboard, screen capture, app management) using
commands from the backend orchestrated by LLM providers.

v2 — Multi-environment support:
- Session isolation: each execution runs independently
- Concurrent user support: multiple sessions can run (queued OS access)
- Cross-platform: works on Windows, macOS, Linux
- Dynamic resolution: adapts to any screen size
"""

import os
import sys
import json
import asyncio
import signal
from typing import Optional
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from loguru import logger

from core.engine import ExecutionEngine
from core.os_controller import OSController
from core.llm_client import LLMClient
from core.screenshot import ScreenshotCapture
from core.plugin_loader import PluginLoader

load_dotenv()

# === Config ===
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:4000")
RUNTIME_PORT = int(os.getenv("RUNTIME_PORT", "5000"))
RUNTIME_HOST = os.getenv("RUNTIME_HOST", "0.0.0.0")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
MAX_CONCURRENT_SESSIONS = int(os.getenv("MAX_CONCURRENT_SESSIONS", "5"))
STRICT_PLUGIN_MAPPING = os.getenv("AGENT_RUNTIME_STRICT_PLUGIN_MAPPING", "0") in ("1", "true", "TRUE", "yes", "YES")

logger.remove()
logger.add(sys.stderr, level=LOG_LEVEL, format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | {message}")
logger.add("logs/runtime.log", rotation="10 MB", retention="7 days", level="DEBUG")

# === Models ===
class ExecutionRequest(BaseModel):
    session_id: str
    prompt: str
    agent_ids: list[str]
    agents: list[dict] = Field(default_factory=list)
    llm_config: dict = Field(default_factory=dict)
    config: dict = Field(default_factory=dict)

class PauseRequest(BaseModel):
    session_id: str

class CancelRequest(BaseModel):
    session_id: str

class AgentStatusUpdate(BaseModel):
    session_id: str
    agent_id: str
    status: str
    message: Optional[str] = None

class HealthResponse(BaseModel):
    status: str
    version: str
    active_sessions: int
    max_sessions: int = MAX_CONCURRENT_SESSIONS
    platform: str = sys.platform

# === Global state ===
engine: Optional[ExecutionEngine] = None
active_sessions: dict[str, asyncio.Task] = {}
_session_semaphore: Optional[asyncio.Semaphore] = None  # Limits concurrent sessions

@asynccontextmanager
async def lifespan(app: FastAPI):
    global engine, _session_semaphore
    logger.info("Starting ogenti Agent Runtime v2 (multi-env)")
    
    _session_semaphore = asyncio.Semaphore(MAX_CONCURRENT_SESSIONS)
    
    os_controller = OSController()
    screenshot = ScreenshotCapture()
    plugin_loader = PluginLoader()
    
    # Load available plugins
    plugin_loader.discover_plugins()

    # Plugin mapping report (registry slugs vs loaded plugin keys)
    try:
        registry_slugs = set()
        try:
            from core.agent_registry import AGENT_REGISTRY
            registry_slugs = set(AGENT_REGISTRY.keys())
        except Exception:
            registry_slugs = set()

        plugin_keys = set(plugin_loader.plugins.keys())
        intersection = sorted(registry_slugs & plugin_keys)
        missing_plugins = sorted(registry_slugs - plugin_keys)
        extra_plugins = sorted(plugin_keys - registry_slugs)

        report = {
            "registry_count": len(registry_slugs),
            "plugin_count": len(plugin_keys),
            "intersection_count": len(intersection),
            "missing_plugin_for_registry_count": len(missing_plugins),
            "extra_plugin_without_registry_count": len(extra_plugins),
            "intersection": intersection[:30],
            "missing_plugin_for_registry": missing_plugins[:50],
            "extra_plugin_without_registry": extra_plugins[:50],
        }

        os.makedirs("logs", exist_ok=True)
        with open("logs/plugin_mapping_report.json", "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        logger.info(
            f"Plugin mapping: registry={len(registry_slugs)} plugins={len(plugin_keys)} "
            f"intersection={len(intersection)} missing={len(missing_plugins)} extra={len(extra_plugins)}"
        )

        if STRICT_PLUGIN_MAPPING and registry_slugs and len(intersection) == 0:
            raise RuntimeError(
                "STRICT_PLUGIN_MAPPING enabled but no registry slugs matched any loaded plugin keys. "
                "See logs/plugin_mapping_report.json"
            )
    except Exception as e:
        logger.error(f"Plugin mapping report failed: {e}")
        if STRICT_PLUGIN_MAPPING:
            raise
    
    engine = ExecutionEngine(
        backend_url=BACKEND_URL,
        os_controller=os_controller,
        screenshot=screenshot,
        plugin_loader=plugin_loader,
    )
    
    logger.info(f"Runtime ready on {RUNTIME_HOST}:{RUNTIME_PORT}")
    logger.info(f"Backend URL: {BACKEND_URL}")
    logger.info(f"Screen: {os_controller.screen_width}x{os_controller.screen_height}")
    logger.info(f"Max concurrent sessions: {MAX_CONCURRENT_SESSIONS}")
    logger.info(f"Loaded plugins: {list(plugin_loader.plugins.keys())}")
    
    yield
    
    # Cleanup
    logger.info("Shutting down runtime...")
    for session_id, task in active_sessions.items():
        task.cancel()
    active_sessions.clear()

app = FastAPI(
    title="ogenti Agent Runtime",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# === Routes ===

@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        version="2.0.0",
        active_sessions=len(active_sessions),
        max_sessions=MAX_CONCURRENT_SESSIONS,
        platform=sys.platform,
    )

@app.post("/execute")
async def execute(req: ExecutionRequest, background_tasks: BackgroundTasks):
    """Start agent execution for a session. Supports concurrent sessions with semaphore."""
    if not engine:
        raise HTTPException(500, "Engine not initialized")
    
    if req.session_id in active_sessions:
        raise HTTPException(409, f"Session {req.session_id} already running")
    
    if len(active_sessions) >= MAX_CONCURRENT_SESSIONS:
        raise HTTPException(429, f"Max concurrent sessions ({MAX_CONCURRENT_SESSIONS}) reached. Try again later.")
    
    logger.info(f"Starting execution: session={req.session_id}, agents={len(req.agents)}, prompt={req.prompt[:80]}")
    
    # Create execution task with semaphore for concurrency control
    async def _run_with_semaphore():
        async with _session_semaphore:
            await engine.run_session(
                session_id=req.session_id,
                prompt=req.prompt,
                agents=req.agents,
                llm_config=req.llm_config,
                config=req.config,
            )
    
    task = asyncio.create_task(_run_with_semaphore())
    active_sessions[req.session_id] = task
    
    # Cleanup when done
    def on_done(t):
        active_sessions.pop(req.session_id, None)
        if t.exception():
            logger.error(f"Session {req.session_id} failed: {t.exception()}")
    
    task.add_done_callback(on_done)
    
    return {"status": "started", "session_id": req.session_id}

@app.post("/pause")
async def pause(req: PauseRequest):
    """Pause an active execution."""
    if not engine:
        raise HTTPException(500, "Engine not initialized")
    
    if req.session_id not in active_sessions:
        raise HTTPException(404, f"Session {req.session_id} not found")
    
    engine.pause_session(req.session_id)
    logger.info(f"Paused session: {req.session_id}")
    return {"status": "paused", "session_id": req.session_id}

@app.post("/cancel")
async def cancel(req: CancelRequest):
    """Cancel an active execution."""
    if req.session_id in active_sessions:
        task = active_sessions.pop(req.session_id)
        task.cancel()
        
    if engine:
        engine.cancel_session(req.session_id)
    
    logger.info(f"Cancelled session: {req.session_id}")
    return {"status": "cancelled", "session_id": req.session_id}

@app.get("/sessions")
async def list_sessions():
    """List active sessions."""
    return {
        "sessions": list(active_sessions.keys()),
        "count": len(active_sessions),
    }

@app.get("/plugins")
async def list_plugins():
    """List available agent plugins."""
    if not engine:
        raise HTTPException(500, "Engine not initialized")
    
    plugins = engine.plugin_loader.get_plugin_info()
    return {"plugins": plugins}

@app.get("/screen-info")
async def screen_info():
    """Get current screen/display information for the host machine."""
    if not engine:
        raise HTTPException(500, "Engine not initialized")
    sc = engine.screenshot.get_screen_info()
    return {
        "screen_width": engine.os_controller.screen_width,
        "screen_height": engine.os_controller.screen_height,
        "dpi_scale": engine.os_controller._dpi_scale,
        "platform": sys.platform,
        "monitors": sc.get("monitors", []),
    }

@app.post("/refresh-screen")
async def refresh_screen():
    """Refresh screen resolution detection (after display change)."""
    if not engine:
        raise HTTPException(500, "Engine not initialized")
    engine.os_controller.refresh_screen_info()
    return {
        "screen_width": engine.os_controller.screen_width,
        "screen_height": engine.os_controller.screen_height,
    }


if __name__ == "__main__":
    os.makedirs("logs", exist_ok=True)
    uvicorn.run(
        "main:app",
        host=RUNTIME_HOST,
        port=RUNTIME_PORT,
        reload=os.getenv("NODE_ENV") != "production",
        log_level=LOG_LEVEL.lower(),
    )
