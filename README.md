# Confluence Page Scraper POC

A local tool to discover, select, and export Confluence pages as Markdown files with metadata.

## Features

- ✅ Dynamic Confluence page discovery via Atlassian Cloud API
- ✅ Progressive tree-based UI for page selection
- ✅ Lazy-loading of child pages and linked pages
- ✅ Level-by-level exploration (user controls expansion)
- ✅ Phase-based workflow: Discovery (lite) → Export (full)
- ✅ Markdown export with YAML frontmatter metadata
- ✅ Backend-agnostic architecture (future CLI/GUI support)
- ✅ Centralized configuration management
- ✅ Error logging and graceful error handling

## Requirements

- Python 3.10+
- Confluence Cloud instance with API access token
- `uv` package manager (recommended)

## Quick Start

### 1. Clone and Setup

```bash
cd confluence-poc
uv sync
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env and add your Confluence credentials
```

Required in `.env`:
```
CONFLUENCE_TOKEN=your_api_token_here
CONFLUENCE_BASE_URL=https://your-workspace.atlassian.net/wiki/api/v2
```

### 3. Run

```bash
uv run confluence-poc
# Opens http://127.0.0.1:8000 automatically
```

## Project Structure

```
confluence-poc/
├── src/
│   ├── core/                   # Service layer
│   │   ├── confluence_client.py   # Atlassian API wrapper
│   │   ├── tree_builder.py        # Tree state management
│   │   └── markdown_exporter.py   # HTML → Markdown conversion
│   ├── api/                    # FastAPI layer
│   │   ├── models.py              # Pydantic schemas
│   │   └── routes/
│   │       ├── pages.py           # /api/pages/* endpoints
│   │       └── export.py          # /api/export/* endpoints
│   ├── ui/                     # Web interface
│   │   ├── templates/
│   │   └── static/
│   ├── config.py               # Pydantic Settings
│   ├── logger.py               # Centralized logging
│   └── main.py                 # FastAPI app
├── pyproject.toml              # Project config + dependencies
├── .env.example                # Config template
└── README.md                   # This file
```

## Development Phases

### Phase 1: Core Architecture ✅
- Project scaffolding
- Config management
- Logging setup
- Service layer structure
- **Status:** Complete

### Phase 2: API & Services (In Progress)
- Confluence API integration
- Tree builder endpoints
- Page discovery and loading
- Linked page detection

### Phase 3: UI & Integration
- HTMX-based web interface
- Tree visualization
- Page selection UI
- Export progress display

### Phase 4: Export & Polish
- HTML to Markdown conversion
- YAML frontmatter generation
- Export pipeline
- Error handling refinement

### Phase 5: Testing & Documentation
- Unit and integration tests
- Performance testing
- Documentation finalization
- Deployment guide

## Configuration

Edit `.env` file to customize:

```env
# Confluence API
CONFLUENCE_TOKEN=...
CONFLUENCE_BASE_URL=https://...atlassian.net/wiki/api/v2

# Export
EXPORT_DIR=./exports
MAX_CHILDREN_LIMIT=100        # Safety limit per page level
PAGINATION_LIMIT=50           # Items per API call

# Timeout
EXPORT_TIMEOUT_SECONDS=3600   # 1 hour per page

# Retry logic
RETRY_MAX_ATTEMPTS=3
RETRY_BACKOFF_FACTOR=2.0

# Logging
LOG_FILE=./confluence-poc.log
LOG_LEVEL=INFO

# Server
HOST=127.0.0.1
PORT=8000
```

## API Documentation

Once running, view interactive API docs at:
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`

### Main Endpoints (Phase 2+)

- `POST /api/pages/discover` - Discover and add pages to tree
- `GET /api/pages/tree` - Get current tree state
- `POST /api/pages/{id}/toggle` - Check/uncheck page
- `POST /api/pages/{id}/load-children` - Load children (AJAX)
- `POST /api/export/start` - Start export process
- `GET /api/export/progress` - Export progress

## Limitations

This tool is **local-only**:
- Single-user usage
- Tree state stored in RAM (lost on restart)
- No authentication beyond API token
- No distributed or cloud deployment
- No concurrent users

## Troubleshooting

### Invalid Token
```
Error: Auth failed - check CONFLUENCE_TOKEN in .env
```
Solution: Verify your Atlassian API token is valid and has the correct scope.

### Timeout During Export
```
Error: Export timed out for page {id}
```
Increase `EXPORT_TIMEOUT_SECONDS` in `.env` for large pages.

### Permission Denied (exports/)
```
Error: Permission denied - cannot write to export directory
```
Solution: Check write permissions for the export directory.

## Contributing

1. Follow the phase structure (don't implement Phase 3 features in Phase 2, etc.)
2. Keep services decoupled from FastAPI layer
3. Test with realistic Confluence instances
4. Log errors comprehensively

## License

MIT

## Author

Denis (dev@asveyou.be)

---

**Version:** 0.1.0  
**Status:** Phase 1 scaffolding complete, Phase 2 ready
