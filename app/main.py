import os
from fastapi import FastAPI
from dotenv import load_dotenv
from pathlib import Path
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.api.routes import router

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

app = FastAPI(
    title="ResearchPilot — Autonomous AI Research Agent",
    description="Local research workbench with live Claude Agent SDK and deterministic sample analysis",
    version="2.0.0"
)

app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])

app.include_router(router)

# Mount frontend static directory if exists
frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

@app.get("/")
def read_root():
    index_path = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Welcome to ResearchPilot API. Visit /docs for OpenAPI specifications."}
