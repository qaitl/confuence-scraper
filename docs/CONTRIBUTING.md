# Contributing Guide

## Development Setup

### Prerequisites

- Python 3.10+
- `uv` package manager
- Git
- A Confluence Cloud instance for testing

### Initial Setup

```bash
# Clone and navigate
cd confluence-poc

# Install dependencies (development + production)
uv sync

# Copy configuration
cp .env.example .env

# Edit .env with your Confluence credentials
# CONFLUENCE_TOKEN=...
# CONFLUENCE_BASE_URL=...
```

### Running Tests

```bash
# Run all tests
uv run pytest tests/ -v

# Run specific test file
uv run pytest tests/test_endpoints.py -v

# Run with coverage
uv run pytest tests/ --cov=src
```

### Starting the Server

```bash
# Development mode (auto-reload with watchdog)
uv run confluence-poc

# Or manually with uvicorn
uv run uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

### Code Quality

```bash
# Format code
uv run black src/ tests/

# Lint
uv run ruff check src/ tests/

# Type checking (future)
# uv run mypy src/
```

---

## Architecture Principles

### 1. Layer Separation

- **Service Layer (`src/core/`):** Framework-agnostic, reusable
- **API Layer (`src/api/`):** FastAPI-specific, thin adapters
- **Frontend (`src/ui/`):** Presentation logic only

**Rule:** Never import `FastAPI` into `core/` modules

```python
# ✅ Good: Service independent of framework
# src/core/confluence_client.py
async def get_page(self, page_id: str) -> dict:
    # Uses httpx, not FastAPI
    async with httpx.AsyncClient() as client:
        response = await client.get(...)

# ❌ Bad: Service depends on FastAPI
# src/core/confluence_client.py
from fastapi import HTTPException
def get_page(self, page_id: str):
    raise HTTPException(...)
```

### 2. Dependency Injection

Services are injected via `Depends()`, not imported directly:

```python
# ✅ Good
@router.post("/api/pages/discover")
async def discover_pages(
    confluence: ConfluenceClient = Depends(get_confluence_client),
    tree: TreeBuilder = Depends(get_tree_builder),
):
    pass

# ❌ Bad
from src.api.dependencies import get_confluence_client
confluence = get_confluence_client()  # Creates new instance
```

### 3. Async All The Way

Use `async`/`await` consistently:

```python
# ✅ Good
async def get_children(self, page_id: str) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(...)
        return await response.json()

# ❌ Bad
def get_children(self, page_id: str) -> dict:
    response = requests.get(...)  # Blocking!
```

### 4. Error Handling Strategy

Log errors, don't silence them:

```python
# ✅ Good
try:
    result = await confluence.get_page(page_id)
except httpx.HTTPStatusError as e:
    logger.error(f"Failed to fetch page {page_id}: {e}")
    if e.response.status_code == 404:
        return None
    raise

# ❌ Bad
try:
    result = await confluence.get_page(page_id)
except:
    pass  # Silent failure!
```

### 5. Configuration Management

All config via `.env` and Pydantic Settings:

```python
# ✅ Good
from src.config import settings

@router.post("/api/pages/discover")
async def discover_pages(...):
    max_limit = settings.max_children_limit
    timeout = settings.export_timeout_seconds

# ❌ Bad
MAX_LIMIT = 100  # Hard-coded!
def discover_pages(...):
    ...
```

---

## Phase Structure

### Do NOT Skip Phases

Each phase builds on the previous one. Don't jump ahead:

- **Phase 1:** ✅ Scaffolding (done)
- **Phase 2:** ✅ API & Services (done)
- **Phase 3:** Next — UI templates
- **Phase 4:** Export implementation
- **Phase 5:** Testing & optimization

**Example:** Don't implement export (Phase 4) before UI (Phase 3)

### Phase Boundaries

Each phase has clear deliverables:

```
Phase 2 Complete ✅
├── API endpoints: POST /api/pages/discover, GET /api/pages/tree, ...
├── Services: ConfluenceClient, TreeBuilder
├── Tests: 9 unit tests, all passing
└── Docs: API reference, architecture guide

Phase 3 TODO
├── HTMX templates: index.html, tree.html, ...
├── Page rendering: Tree visualization
├── Interactions: Toggle, expand, load-children
└── Tests: UI integration tests
```

---

## Adding Features

### Adding an Endpoint

1. **Define Pydantic models** (`src/api/models.py`):

```python
class MyRequest(BaseModel):
    field_name: str

class MyResponse(BaseModel):
    result: str
```

2. **Implement service logic** (`src/core/...py`):

```python
class MyService:
    async def my_operation(self, input_data):
        # Business logic
        return result
```

3. **Create endpoint** (`src/api/routes/...py`):

```python
@router.post("/api/my-endpoint")
async def my_endpoint(
    request: MyRequest,
    service: MyService = Depends(get_my_service),
) -> MyResponse:
    result = await service.my_operation(request.field_name)
    return MyResponse(result=result)
```

4. **Test** (`tests/test_...py`):

```python
def test_my_endpoint(client):
    response = client.post("/api/my-endpoint", json={"field_name": "value"})
    assert response.status_code == 200
    assert response.json()["result"] == expected
```

---

## Testing Guidelines

### Unit Tests

Test services in isolation:

```python
@pytest.mark.asyncio
async def test_confluence_client_retry_logic():
    client = ConfluenceClient(token="test", url="http://test")
    # Mock httpx and verify retry behavior
```

### Integration Tests

Test full workflows:

```python
@pytest.mark.asyncio
async def test_discover_and_load_children_workflow(client):
    # 1. Discover page
    response = client.post("/api/pages/discover", json={"page_ids": ["123"]})
    assert response.status_code == 200
    
    # 2. Load children
    response = client.post("/api/pages/123/load-children", json={})
    assert response.status_code == 200
    assert response.json()["total_nodes"] > 1
```

### Test Naming

Use descriptive names:

```python
# ✅ Good
def test_discover_invalid_page_returns_400():
    pass

# ❌ Bad
def test_discover():
    pass
```

---

## Code Style

### Python Style Guide

Follow PEP 8:

```bash
uv run black src/ tests/
```

### Import Order

```python
# Standard library
import asyncio
from pathlib import Path

# Third-party
import httpx
from pydantic import BaseModel

# Local
from src.config import settings
from src.core.confluence_client import ConfluenceClient
```

### Type Hints

Always use type hints:

```python
# ✅ Good
async def get_page(self, page_id: str) -> dict | None:
    pass

def add_node(
    self,
    node_id: str,
    title: str,
    node_type: str = "page",
    parent_id: str | None = None,
) -> TreeNode:
    pass

# ❌ Bad
async def get_page(self, page_id):
    pass
```

### Docstrings

Use short docstrings for clarity:

```python
def add_node(self, node_id: str, title: str) -> TreeNode:
    """Add a node to the tree.
    
    Args:
        node_id: Confluence page ID
        title: Page title
    
    Returns:
        Created TreeNode
    """
    pass
```

---

## Common Tasks

### Add a New Configuration Variable

1. Add to `.env.example`:
```env
MY_NEW_CONFIG=default_value
```

2. Add to `src/config.py`:
```python
class Settings(BaseSettings):
    my_new_config: str = "default_value"
```

3. Use in code:
```python
from src.config import settings
value = settings.my_new_config
```

### Add Logging

```python
from src.logger import get_logger

logger = get_logger(__name__)

# In your code
logger.info(f"Processing page {page_id}")
logger.warning(f"Page not found: {page_id}")
logger.error(f"API error: {error}")
```

### Handle Errors

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True,
)
async def api_call():
    # Automatic retry on failure
    pass
```

---

## Debugging

### Print Logs

```bash
# Real-time logs
tail -f confluence-poc.log

# Search logs
grep "error" confluence-poc.log
```

### Interactive Debugging

```python
# src/api/routes/pages.py
@router.post("/api/pages/discover")
async def discover_pages(...):
    print(f"DEBUG: page_ids={request.page_ids}")
    # Set breakpoint for debugger
    breakpoint()
    return ...
```

Run with debugger:
```bash
uv run python3 -m pdb src/main.py
```

### API Testing

```bash
# Test endpoint with curl
curl -X POST http://127.0.0.1:8000/api/pages/discover \
  -H "Content-Type: application/json" \
  -d '{"page_ids": ["123456"]}'

# Pretty-print JSON
curl ... | jq .
```

---

## Git Workflow

### Commits

Use semantic commit messages:

```bash
git commit -m "feat: Add new feature (Phase X)

Description of what and why.

Co-Authored-By: Name <email>"
```

**Prefixes:**
- `feat:` — New feature
- `fix:` — Bug fix
- `docs:` — Documentation
- `test:` — Tests
- `refactor:` — Code reorganization
- `chore:` — Maintenance (dependencies, config)

### Branches

Work on current phase:
```bash
git checkout -b feature/phase-3-ui
git checkout -b fix/api-pagination
```

---

## Release Checklist

Before moving to next phase:

- [ ] All tests passing
- [ ] No lint errors
- [ ] Documentation updated
- [ ] Commit with phase completion message
- [ ] Tag version (optional)

```bash
# Before Phase 3
uv run pytest tests/ -v
uv run black src/ tests/
uv run ruff check src/ tests/
git commit -m "Phase 2 complete: API & Services"
```

---

## Troubleshooting Development

### Import Errors

```
ModuleNotFoundError: No module named 'src'
```

Solution: Make sure you're running from project root with `uv run`

### Async Errors

```
RuntimeError: no running event loop
```

Use `@pytest.mark.asyncio` for async tests:

```python
@pytest.mark.asyncio
async def test_async_function():
    pass
```

### Port Already in Use

```
Address already in use: ('127.0.0.1', 8000)
```

Kill the existing process:
```bash
lsof -i :8000
kill -9 <PID>
```

Or use a different port:
```bash
uv run uvicorn src.main:app --port 8001
```

---

## Getting Help

- Check [Architecture guide](./ARCHITECTURE.md)
- Review [API reference](./API.md)
- Read code comments and docstrings
- Check logs: `tail -f confluence-poc.log`
- Run tests: `uv run pytest -v`

---

## Next Steps

Ready to contribute? Start with Phase 3:
1. Create HTMX templates
2. Add frontend routes
3. Write UI tests
4. Test with real Confluence instance

See Phase 3 tasks in README.md
