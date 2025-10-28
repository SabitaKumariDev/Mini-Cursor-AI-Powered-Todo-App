# server/app.py
import os
import threading
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from builder import (
    run_builder,
    run_enhancer,
    list_tree,
    read_file,
    start_preview,
    stop_preview,
    preview_status,
)

load_dotenv()
CORS_ORIGIN = os.getenv("CORS_ORIGIN", "http://localhost:5173")
DEFAULT_WORKSPACE = os.getenv("DEFAULT_WORKSPACE", "./workspace")
PORT_MIN = int(os.getenv("PREVIEW_PORT_MIN", "5200"))
PORT_MAX = int(os.getenv("PREVIEW_PORT_MAX", "5299"))

app = FastAPI(title="Prompt → React Web GUI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[CORS_ORIGIN, "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

LOGS: List[str] = []
PROJECT_DIR: str | None = None
EXPECTED_DIR: str | None = None  # expected path before scaffold finishes

def emit(line: str):
    LOGS.append(line)

class BuildForm(BaseModel):
    projectName: str
    workspace: str
    directoryName: str
    techStack: str
    features: str
    notes: str

class EnhanceForm(BaseModel):
    projectDir: str
    features: str
    notes: str = ""

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/api/build/start")
def start_build(form: BuildForm):
    global LOGS, PROJECT_DIR, EXPECTED_DIR
    LOGS = []
    PROJECT_DIR = ""
    workspace = form.workspace or DEFAULT_WORKSPACE
    Path(workspace).mkdir(parents=True, exist_ok=True)

    # predict final directory to enable Files/Preview early
    EXPECTED_DIR = str(Path(workspace) / form.directoryName)

    def _run(form=form, workspace=workspace):
        result = run_builder(form.model_dump(), workspace, emit)
        global PROJECT_DIR
        PROJECT_DIR = result.get("project_dir", "")

    threading.Thread(target=_run, daemon=True).start()
    return {"status": "started", "workspace": workspace, "expected_dir": EXPECTED_DIR}

@app.post("/api/build/enhance")
def enhance_build(form: EnhanceForm):
    global LOGS
    LOGS = []
    def _run():
        run_enhancer(
            project_dir=form.projectDir,
            features=form.features,
            notes=form.notes,
            emit=emit
        )
    threading.Thread(target=_run, daemon=True).start()
    return {"status": "started", "project_dir": form.projectDir}

@app.get("/api/logs")
def get_logs(from_index: int = Query(0, ge=0)):
    new = LOGS[from_index:]
    return {"next_index": from_index + len(new), "lines": new}

@app.get("/api/tree")
def get_tree():
    base = PROJECT_DIR or (EXPECTED_DIR if EXPECTED_DIR and Path(EXPECTED_DIR).exists() else None)
    if not base:
        return {"files": []}
    return {"project_dir": base, "files": list_tree(base)}

@app.get("/api/file")
def get_file(path: str):
    base = PROJECT_DIR or (EXPECTED_DIR if EXPECTED_DIR and Path(EXPECTED_DIR).exists() else None)
    if not base:
        return {"path": path, "content": ""}
    return {"path": path, "content": read_file(base, path).get("content", "")}

@app.post("/api/preview/start")
def api_preview_start():
    global PROJECT_DIR
    if (not PROJECT_DIR) and EXPECTED_DIR and Path(EXPECTED_DIR).exists():
        PROJECT_DIR = EXPECTED_DIR
    if not PROJECT_DIR:
        return {"ok": False, "error": "No project yet"}
    return start_preview(PROJECT_DIR, PORT_MIN, PORT_MAX)

@app.post("/api/preview/stop")
def api_preview_stop():
    return stop_preview()

@app.get("/api/preview/status")
def api_preview_status():
    return preview_status()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)