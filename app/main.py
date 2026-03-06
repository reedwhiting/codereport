"""Building Code Jurisdiction Lookup API."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.routers import lookup, jurisdictions
import app.models  # noqa: F401 — ensure all models are registered

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="Building Code Lookup API",
    description="Address -> Jurisdiction + Building Codes. Replaces OneClick Code.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

app.include_router(lookup.router)
app.include_router(jurisdictions.router)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def root():
    return FileResponse(STATIC_DIR / "index.html")
