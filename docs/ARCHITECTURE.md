# Architecture Guide

## System Overview

The Confluence POC uses a **layered, backend-agnostic architecture** designed to support multiple frontends (FastAPI, CLI, GUI) with shared service logic.

```
┌─────────────────────────────────────────────────────┐
│                   Web Frontend (HTMX)               │  Phase 3
├─────────────────────────────────────────────────────┤
│              FastAPI HTTP Layer                     │  Phase 2 ✅
├──────────────────┬──────────────────────────────────┤
│  /pages/discover │ /api/pages/tree                  │
│  /pages/toggle   │ /pages/load-children             │
│  /export/start   │ /export/progress                 │
├─────────────────────────────────────────────────────┤
│              Service Layer (Core)                   │  Phase 2 ✅
├──────────────────┬──────────────────────────────────┤
│ • ConfluenceClient  • TreeBuilder                   │
│ • MarkdownExporter  • ConfigManager                 │
│ • Logger (centralized)                             │
├─────────────────────────────────────────────────────┤
│           External Systems & Data                   │
├──────────────────┬──────────────────────────────────┤
│ • Atlassian API (v2) • File System                  │
│ • .env config        • Logs (.log)                  │
├─────────────────────────────────────────────────────┤

Future: CLI and GUI use same Service Layer directly
```

---

## Layer Responsibilities

### 1. Web Frontend (Phase 3)
- **Technology:** HTMX + Jinja2 templates
- **Responsibility:** User interaction, tree visualization
- **Stateless:** All state in server via API calls
- **Routes:**
  - `GET /` — Main page with tree UI
  - HTMX AJAX calls to API endpoints

**Example HTMX interaction:**
```html
<form hx-post="/api/pages/123456/toggle">
  <input type="hidden" name="checked" value="true">
  <button type="submit">Check Page</button>
</form>
```

### 2. FastAPI HTTP Layer
- **Technology:** FastAPI + Pydantic
- **Responsibility:** HTTP request handling, input validation, routing
- **Stateless:** Delegates to services

**Endpoint structure:**
```python
@router.post("/api/pages/discover")
async def discover_pages(
    request: PageDiscoverRequest,
    confluence: ConfluenceClient = Depends(get_confluence_client),
    tree: TreeBuilder = Depends(get_tree_builder),
) -> TreeStateResponse:
    # 1. Validate input (Pydantic)
    # 2. Call service layer (ConfluenceClient)
    # 3. Update state (TreeBuilder)
    # 4. Return response (TreeStateResponse)
```

**Key patterns:**
- **Dependency Injection:** Services injected via `Depends()`
- **Pydantic Models:** Type-safe request/response validation
- **Error Handling:** Exceptions → HTTP responses (400, 404, 500)

### 3. Service Layer (Core)
- **Technology:** Async Python (asyncio, httpx)
- **Responsibility:** Business logic, API calls, data transformation
- **State Management:** In-memory (no persistence)

**Core Services:**

#### ConfluenceClient
```python
class ConfluenceClient:
    """Wrapper for Atlassian Cloud API v2"""
    
    async def get_page(page_id) → dict
    async def get_direct_children(page_id) → dict
    async def get_page_body(page_id) → str
    async def extract_linked_pages(page_id) → list[str]
```

**Features:**
- Retry logic: `tenacity` library (exponential backoff)
- Async HTTP: `httpx.AsyncClient`
- Error handling: Graceful logging on failures
- Pagination: Cursor-based with configurable limits

**Example flow:**
```python
# 1. Fetch page metadata
page = await confluence_client.get_page("123456")
# {id, title, _links.webui, ...}

# 2. Fetch direct children (paginated)
children = await confluence_client.get_direct_children("123456")
# {results: [{id, title, ...}], _links.next: "cursor=..."}

# 3. Extract linked pages from content
body = await confluence_client.get_page_body("123456")
links = confluence_client.extract_linked_pages(body)
# ["789012", "345678", ...]
```

#### TreeBuilder
```python
class TreeBuilder:
    """In-memory page tree state management"""
    
    def add_node(id, title, type, parent_id)
    def toggle_node(id, checked: bool)
    def add_children(parent_id, child_ids)
    def mark_children_loaded(id)
    def get_checked_nodes() → list[TreeNode]
    def get_tree_state() → dict
    def detect_cycle(id) → bool
```

**Data Structure:**
```python
# Global state
nodes: dict[page_id, TreeNode]
root_nodes: list[page_id]
visited: set[page_id]  # For cycle detection

# Each node
TreeNode {
    id: str
    title: str
    type: "page" | "linked"
    checked: bool
    children_loaded: bool
    children: list[page_id]
    parent_id: str | None
    confluence_url: str
    excerpt: str | None
}
```

**Example flow:**
```python
# 1. Add discovered page as root
tree.add_node("123456", "Dashboard", "page", parent_id=None)

# 2. Load children
children_data = await confluence.get_direct_children("123456")
for child in children_data:
    tree.add_node(child.id, child.title, "page", parent_id="123456")

tree.add_children("123456", [child.id for child in children_data])

# 3. User checks page
tree.toggle_node("123456", checked=True)

# 4. Get state for response
state = tree.get_tree_state()
```

#### MarkdownExporter (Phase 4)
```python
class MarkdownExporter:
    """HTML to Markdown conversion with metadata"""
    
    async def html_to_markdown(html: str) → str
    async def save_markdown(page_id, title, body, url) → Path
    def sanitize_filename(title: str) → str
```

### 4. Data Layer
- **Configuration:** `.env` file + Pydantic Settings
- **Logging:** File + console handlers
- **External APIs:** Confluence Cloud REST API v2

---

## Data Flow

### Discovery Flow

```
User Input
    ↓
POST /api/pages/discover {page_ids: ["123456"]}
    ↓
FastAPI: Validate input → Call service
    ↓
ConfluenceClient: Fetch page metadata from Confluence API
    ↓
TreeBuilder: Add page as root node
    ↓
Return: TreeStateResponse {roots: [...], total_nodes: 1}
    ↓
Frontend: Render tree with new page
```

### Progressive Loading Flow

```
User Action: Check page + Expand
    ↓
POST /api/pages/123456/load-children
    ↓
ConfluenceClient:
  1. Fetch direct children (pagination)
  2. Fetch page body HTML
  3. Extract linked page IDs
    ↓
TreeBuilder:
  1. Add children as "page" type nodes
  2. Add linked pages as "linked" type nodes
  3. Mark children_loaded=true
    ↓
Return: Updated TreeStateResponse
    ↓
Frontend: Render expanded tree with children + linked pages
```

### Export Flow (Phase 4)

```
User Action: Click Export
    ↓
GET /api/pages/tree → Get checked_nodes
    ↓
For each checked page:
  1. Fetch full page body (HTML)
  2. Convert HTML → Markdown (pandoc)
  3. Generate YAML frontmatter
  4. Write {page_id}_{title}.md
    ↓
Return: Export progress {status, processed, total, exported_files}
    ↓
Frontend: Show progress bar + final results
```

---

## State Management

### Tree State (In-Memory)

```python
class TreeState:
    nodes = {
        "123456": TreeNode(...),  # {id, title, children, checked, ...}
        "789012": TreeNode(...),
        "345678": TreeNode(...),  # Linked page
    }
    root_nodes = ["123456"]
    visited = set()  # For cycle detection
```

**Lifecycle:**
1. Empty on startup
2. Pages added via `/discover` endpoint
3. Children loaded via `/load-children` endpoint
4. State persists until server restart
5. Selections (checked) stored in memory

### Important: No Persistence

- Tree state is **RAM-only**
- Server restart = state lost
- Design for **Phase 3:** UI maintains some local state (browser cache)
- Design for **Phase 4+:** Could add SQLite option (configurable)

---

## Error Handling

### Strategy: Fail Gracefully

```
API Call
    ↓
Success → Return data
    ↓
Failed (retryable)
    ↓
Retry with backoff (tenacity)
    ↓
Success after retry → Return data
    ↓
Failed all retries
    ↓
Log error + Return error response
    ↓
Frontend: Show error message, don't crash
```

### Retry Configuration

```env
RETRY_MAX_ATTEMPTS=3
RETRY_BACKOFF_FACTOR=2.0
```

**Backoff sequence:** 1s → 2s → 4s

### Logging

```python
logger.info("Discovered page 123456")       # Progress
logger.warning("Page 999999 not found")     # Recoverable error
logger.error("API error: timeout")          # Unrecoverable error
```

**Log file:** `./confluence-poc.log`

---

## Pagination Strategy

### Confluence API Pagination

```
GET /pages/{id}/direct-children?limit=50&cursor=...
    ↓
Response: {
  results: [...],          # 50 items
  _links: {
    next: "cursor=abc123" # For next page
  }
}
```

**Configuration:**
```env
PAGINATION_LIMIT=50        # Items per call
MAX_CHILDREN_LIMIT=100     # Max total loaded per page
```

**Safety Check:**
If a page has 200 children:
- Load first 100 (MAX_CHILDREN_LIMIT)
- Log warning
- Don't fetch remaining (user can manually load more)

---

## Performance Considerations

### Current (Phase 2)

**Optimizations:**
- Lazy loading: Children only loaded when user expands
- No caching: Each request fresh from API

**Bottlenecks:**
- One API call per page (sequential, not parallel)
- HTML parsing for linked pages (regex-based)
- Full HTML download for link extraction

### Future (Phase 3+)

**Potential Improvements:**
- Parallel API calls (asyncio gather)
- Client-side caching (browser localStorage)
- Smarter link extraction (parser library)
- SQLite for persistent state
- Export progress with streaming

---

## Deployment Paths

### Phase 1 ✅
Local development server

### Phase 2 ✅
FastAPI + in-memory state

### Phase 3 (Next)
HTMX UI on FastAPI

### Phase 4
Export functionality

### Phase 5 (Future)
CLI variant (reuse services, no FastAPI)
GUI variant (reuse services, custom UI)

---

## Code Organization

```
src/
├── main.py                  # FastAPI app startup
├── config.py                # Pydantic Settings
├── logger.py                # Logging setup
│
├── core/                    # Service layer (framework-agnostic)
│   ├── confluence_client.py # Atlassian API wrapper
│   ├── tree_builder.py      # Page tree state
│   └── markdown_exporter.py # HTML→Markdown (Phase 4)
│
├── api/                     # HTTP layer (FastAPI-specific)
│   ├── dependencies.py      # Service injection
│   ├── models.py            # Pydantic schemas
│   └── routes/
│       ├── pages.py         # /api/pages/* endpoints
│       └── export.py        # /api/export/* endpoints (Phase 4)
│
└── ui/                      # Frontend (Phase 3)
    ├── templates/           # Jinja2 templates
    │   ├── base.html
    │   ├── tree.html
    │   └── export.html
    └── static/              # CSS, JS
        └── style.css
```

**Key principle:** `core/` is framework-agnostic, `api/` is FastAPI-specific

---

## Extension Points

### Adding a CLI Frontend (Future)

```python
# src/cli/main.py
from src.core import ConfluenceClient, TreeBuilder

# Reuse services directly, no FastAPI
confluence = ConfluenceClient(token, url)
tree = TreeBuilder()

# CLI-specific logic
while True:
    cmd = input("> ").split()
    if cmd[0] == "discover":
        pages = await confluence.get_page(cmd[1])
        tree.add_node(...)
```

### Adding a GUI Frontend (Future)

```python
# src/gui/main.py
from src.core import ConfluenceClient, TreeBuilder
from tkinter import Tk, Treeview

# Reuse services
confluence = ConfluenceClient(token, url)
tree = TreeBuilder()

# GUI-specific logic
root = Tk()
treeview = Treeview(root)

def on_expand(node_id):
    children = await confluence.get_direct_children(node_id)
    tree.add_children(node_id, [c.id for c in children])
    render_tree()
```

---

## Testing Strategy

### Unit Tests (Current)

- Service layer tests (ConfluenceClient, TreeBuilder)
- API endpoint tests (FastAPI routes)
- Config tests
- Run: `uv run pytest tests/ -v`

### Integration Tests (Phase 5)

- Real Confluence API calls
- Full workflow testing
- Export pipeline

### Performance Tests (Phase 5)

- Large tree loading (1000+ pages)
- Export speed benchmarks
- Memory usage tracking

---

## Related Documents

- [API Reference](./API.md) — Detailed endpoint documentation
- [Getting Started](./GETTING_STARTED.md) — User guide
- [../README.md](../README.md) — Project overview
- [../TESTING.md](../TESTING.md) — Testing guide
