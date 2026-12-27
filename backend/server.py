"""Local mock-only application. A single worker owns the demo session."""

from contextlib import asynccontextmanager
from threading import RLock
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.agents import call, prepare, resolve
from backend.config import ROOT, evidence_files
from backend.storage import logs, setup, snapshot

lock = RLock()


@asynccontextmanager
async def lifespan(app):
    setup()
    prepare()
    yield


app = FastAPI(title="VisitDesk", lifespan=lifespan)


class Attempt(BaseModel):
    visit: str = Field(pattern=r"^V(0[1-9]|10)$")
    key: str = Field(pattern=r"^[0-9*#]?$")
    retry: str | None = Field(default=None, pattern=r"^[0-9*#]?$")
    text: str = Field(default="", max_length=900)


class Resolution(BaseModel):
    resolution: Literal["Reviewed", "Assigned to specialist", "Follow-up arranged"]


def dashboard():
    state = snapshot()
    docs = {r["_id"]: r for r in logs.find({"mock": True})}
    state["calls"] = [dict(docs.get(r["thread"], {}), **r) for r in state["calls"]]
    state["document"] = next((r for r in docs.values() if r.get("action") == "urgent"), None)
    return state


@app.get("/api/state")
def state():
    with lock:
        return dashboard()


@app.post("/api/calls")
def simulate(data: Attempt):
    with lock:
        return call(**data.model_dump())


@app.post("/api/reviews/{thread}")
def review(thread: str, data: Resolution):
    with lock:
        try:
            return resolve(thread, data.resolution)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc


@app.get("/api/evidence")
def evidence():
    return evidence_files()


@app.get("/demo.mp4")
def movie():
    return FileResponse(ROOT / "demo.mp4")


@app.get("/integration.pdf")
def design():
    return FileResponse(ROOT / "integration.pdf")


if (ROOT / "dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "dist", html=True))
