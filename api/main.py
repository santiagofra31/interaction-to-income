"""
FastAPI application for the admin panel.
Vercel detects the `app` instance automatically.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path

from api.routes import dashboard, channels, settings

app = FastAPI(title="Interaction to Income — Admin Panel")

# Mount static files
BASE_DIR = Path(__file__).resolve().parent.parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "web" / "static")), name="static")

# Templates
templates = Jinja2Templates(directory=str(BASE_DIR / "web" / "templates"))

# Include routers
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])
app.include_router(channels.router, prefix="/api/channels", tags=["channels"])
app.include_router(settings.router, prefix="/api/settings", tags=["settings"])


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the admin panel HTML."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health():
    """Health check for Vercel."""
    return {"status": "ok"}