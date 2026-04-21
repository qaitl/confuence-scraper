"""FastAPI application entry point."""

import asyncio
import webbrowser
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from src.api.routes import export, pages
from src.config import Settings
from src.config import settings
from src.logger import logger

# Initialize app
app = FastAPI(
    title="Confluence POC",
    description="Local tool to discover, select, and export Confluence pages as Markdown",
    version="0.1.0",
)

# Include routers
app.include_router(pages.router)
app.include_router(export.router)

# Mount static files if they exist
static_dir = Path(__file__).parent / "ui" / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", response_class=HTMLResponse)
async def index():
    """Main page - Phase 3 implementation."""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Confluence POC</title>
        <style>
            body {
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f5f5f5;
            }
            .container { background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
            h1 { color: #0052cc; margin: 0 0 10px 0; }
            .status {
                background: #e3fcef;
                border-left: 4px solid #36b37e;
                padding: 12px;
                border-radius: 4px;
                margin: 20px 0;
            }
            .phase { color: #626f86; font-size: 0.9em; }
            .todo { background: #fff7d6; padding: 15px; border-radius: 4px; margin: 20px 0; }
            .todo h3 { margin-top: 0; color: #974f0c; }
            .todo ul { margin: 0; padding-left: 20px; }
            .note { color: #626f86; font-size: 0.9em; margin: 10px 0; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🚀 Confluence POC - Scaffolding Complete!</h1>
            <p class="phase">Phase 1: Core Architecture ✅</p>

            <div class="status">
                <strong>✅ Scaffolding done!</strong> Ready for Phase 2 implementation.
            </div>

            <div class="todo">
                <h3>📋 What's been set up:</h3>
                <ul>
                    <li>Project structure with `src/core`, `src/api`, `src/ui`</li>
                    <li>Configuration management (Pydantic Settings)</li>
                    <li>Centralized logging (file + console)</li>
                    <li><code>ConfluenceClient</code> - API wrapper (ready for Phase 2)</li>
                    <li><code>TreeBuilder</code> - Tree state management (ready)</li>
                    <li><code>MarkdownExporter</code> - Export engine (ready for Phase 4)</li>
                    <li>API routes with Pydantic models (stubs for Phase 2)</li>
                    <li>FastAPI app with router structure</li>
                </ul>
            </div>

            <div class="todo">
                <h3>📝 Next Steps (Phase 2 - API & Services):</h3>
                <ul>
                    <li>Implement <code>/api/pages/discover</code> endpoint</li>
                    <li>Implement <code>/api/pages/tree</code> endpoint</li>
                    <li>Implement <code>/api/pages/{id}/toggle</code> endpoint</li>
                    <li>Connect TreeBuilder to ConfluenceClient</li>
                    <li>Add linked page detection from HTML</li>
                </ul>
            </div>

            <p class="note">
                <strong>API Docs:</strong> Swagger UI available at <a href="/docs">/docs</a>
            </p>
            <p class="note">
                <strong>Config:</strong> Copy <code>.env.example</code> to <code>.env</code> and set your Confluence token
            </p>
        </div>
    </body>
    </html>
    """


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
