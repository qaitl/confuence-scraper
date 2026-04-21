"""FastAPI application entry point."""

import asyncio
import webbrowser
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from src.api.routes import export, pages, ui
from src.config import Settings
from src.config import settings
from src.logger import logger

# Initialize app
app = FastAPI(
    title="Confluence POC",
    description="Local tool to discover, select, and export Confluence pages as Markdown",
    version="0.1.0",
)

# Set up templates and static files
templates_dir = Path(__file__).parent / "ui" / "templates"
static_dir = Path(__file__).parent / "ui" / "static"

templates = Jinja2Templates(directory=templates_dir)

if static_dir.exists():
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Include routers
app.include_router(pages.router)  # JSON API (for Swagger)
app.include_router(ui.router)     # HTML API (for HTMX)
app.include_router(export.router) # Export endpoints


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Main page - Phase 3: UI with HTMX."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "version": "0.1.0"}


def main():
    """Run the FastAPI application."""
    logger.info(f"Starting Confluence POC on {settings.host}:{settings.port}")
    logger.info(f"Exports will be saved to: {settings.export_dir}")
    logger.info(f"Logs will be written to: {settings.log_file}")

    # Try to open browser (non-blocking)
    url = f"http://{settings.host}:{settings.port}"
    try:
        webbrowser.open(url, new=2)  # new=2 opens in a new tab
    except Exception as e:
        logger.warning(f"Could not open browser: {e}")

    # Run server
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
