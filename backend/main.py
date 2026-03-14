"""FastAPI backend for Troop -- runs as a Tauri sidecar."""

import argparse
import os
import signal
import sys
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.health import router as health_router
from api.ipc import router as ipc_router
from api.keys import router as keys_router
from api.app_state import router as app_state_router
from api.personalities import router as personalities_router
from api.projects import router as projects_router
from api.chat import router as chat_router
from api.orchestrate import router as orchestrate_router
from api.knowledge import router as knowledge_router
from api.mcp_config import router as mcp_config_router
from api.conversations import router as conversations_router
from api.search import router as search_router
from api.export import router as export_router
from api.refine import router as refine_router
from api.settings import router as settings_router
from db.migrations import init_db

# Flag for graceful shutdown
_shutdown_requested = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: initialize database. Shutdown: cleanup."""
    await init_db()
    yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "tauri://localhost",
        "http://localhost",
        "https://localhost",
    ],
    allow_origin_regex=r"https?://localhost:\d+",
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router)
app.include_router(keys_router, prefix="/api/keys")
app.include_router(ipc_router, prefix="/api")
app.include_router(personalities_router, prefix="/api/personalities")
app.include_router(projects_router, prefix="/api/projects")
app.include_router(refine_router, prefix="/api/refine")
app.include_router(chat_router, prefix="/api/chat")
app.include_router(orchestrate_router, prefix="/api/chat")
app.include_router(conversations_router, prefix="/api/conversations")
app.include_router(search_router, prefix="/api")
app.include_router(export_router, prefix="/api/conversations")
app.include_router(settings_router, prefix="/api/settings")
app.include_router(app_state_router, prefix="/api/app-state")
app.include_router(knowledge_router, prefix="/api/knowledge")
app.include_router(mcp_config_router, prefix="/api/mcp")


@app.post("/shutdown")
async def shutdown():
    """Gracefully stop the server. Called by Tauri on app close."""
    global _shutdown_requested
    _shutdown_requested = True
    # Send SIGINT to self to stop uvicorn gracefully
    os.kill(os.getpid(), signal.SIGINT)
    return {"status": "shutting_down"}


def parse_args():
    parser = argparse.ArgumentParser(description="Troop backend server")
    parser.add_argument("--port", type=int, default=8008, help="Port to listen on")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    uvicorn.run(app, host="127.0.0.1", port=args.port)
