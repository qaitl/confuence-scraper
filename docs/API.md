# Confluence POC - API Reference

## Overview

The Confluence POC API provides endpoints for discovering, selecting, and managing Confluence pages for batch export to Markdown. All responses are JSON.

**Base URL:** `http://127.0.0.1:8000/api`

**Documentation:**
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

---

## Authentication

The Confluence Cloud API requires a Bearer token. Set in `.env`:

```env
CONFLUENCE_TOKEN=your_atlassian_api_token
```

Token is automatically included in all requests to Confluence API.

---

## Endpoints

### Pages Discovery

#### POST /api/pages/discover

Discover pages from Confluence and add them as root nodes to the tree.

**Request:**
```json
{
  "page_ids": ["123456", "789012", "345678"]
}
```

**Parameters:**
- `page_ids` (array, required): List of Confluence page IDs to discover

**Response:**
```json
{
  "roots": [
    {
      "id": "123456",
      "title": "Dashboard",
      "type": "page",
      "checked": false,
      "children_loaded": false,
      "children": [],
      "parent_id": null,
      "confluence_url": "https://workspace.atlassian.net/wiki/spaces/SPACE/pages/123456",
      "excerpt": null
    }
  ],
  "total_nodes": 1,
  "checked_count": 0
}
```

**Status Codes:**
- `200 OK` — Pages discovered successfully
- `400 Bad Request` — Invalid request or all pages failed
- `500 Internal Server Error` — Server error

**Notes:**
- Invalid page IDs are logged but don't fail the entire request
- Pages are added as root nodes (no parent)
- Children are not loaded automatically (use load-children endpoint)

**Example:**
```bash
curl -X POST http://127.0.0.1:8000/api/pages/discover \
  -H "Content-Type: application/json" \
  -d '{"page_ids": ["123456"]}'
```

---

### Tree State

#### GET /api/pages/tree

Get the current tree state with all nodes, structure, and selection state.

**Response:**
```json
{
  "roots": [
    {
      "id": "123456",
      "title": "Dashboard",
      "type": "page",
      "checked": true,
      "children_loaded": true,
      "children": [
        {
          "id": "789012",
          "title": "Getting Started",
          "type": "page",
          "checked": false,
          "children_loaded": false,
          "children": [],
          "parent_id": "123456",
          "confluence_url": "...",
          "excerpt": null
        },
        {
          "id": "999999",
          "title": "Related Doc",
          "type": "linked",
          "checked": false,
          "children_loaded": false,
          "children": [],
          "parent_id": "123456",
          "confluence_url": "...",
          "excerpt": null
        }
      ],
      "parent_id": null,
      "confluence_url": "...",
      "excerpt": null
    }
  ],
  "total_nodes": 3,
  "checked_count": 1
}
```

**Status Codes:**
- `200 OK` — Tree state retrieved

**Notes:**
- Returns complete tree structure with all nodes
- `roots` array contains top-level pages
- `total_nodes` = total pages in tree
- `checked_count` = pages selected for export
- Nested `children` arrays represent the page hierarchy

**Example:**
```bash
curl http://127.0.0.1:8000/api/pages/tree | jq .
```

---

### Page Selection

#### POST /api/pages/{page_id}/toggle

Toggle a page's checked state (select/deselect for export).

**Path Parameters:**
- `page_id` (string, required): Confluence page ID

**Request:**
```json
{
  "checked": true
}
```

**Response:**
```json
{
  "id": "123456",
  "title": "Dashboard",
  "type": "page",
  "checked": true,
  "children_loaded": true,
  "children": ["789012", "999999"],
  "parent_id": null,
  "confluence_url": "...",
  "excerpt": null
}
```

**Status Codes:**
- `200 OK` — Page toggled successfully
- `404 Not Found` — Page not in tree
- `500 Internal Server Error` — Server error

**Notes:**
- Only toggles the page itself, not children
- Toggling doesn't automatically load children
- Use `/load-children` to progressively load child pages
- Checked state is stored in memory (reset on server restart)

**Example:**
```bash
curl -X POST http://127.0.0.1:8000/api/pages/123456/toggle \
  -H "Content-Type: application/json" \
  -d '{"checked": true}'
```

---

### Progressive Children Loading

#### POST /api/pages/{page_id}/load-children

Load direct children and linked pages for a page (AJAX endpoint).

**Path Parameters:**
- `page_id` (string, required): Confluence page ID

**Request:**
```json
{
  "load_linked": true
}
```

**Parameters:**
- `load_linked` (boolean, optional, default=true): Also load pages linked from this page's content

**Response:**
```json
{
  "roots": [...],
  "total_nodes": 5,
  "checked_count": 1
}
```

**Status Codes:**
- `200 OK` — Children loaded successfully
- `404 Not Found` — Page not in tree
- `500 Internal Server Error` — API error

**Notes:**
- **Direct children:** Loaded from `/pages/{id}/direct-children` endpoint (pagination)
- **Linked pages:** Extracted from page HTML content (hyperlinks to other Confluence pages)
- Linked pages appear with `type: "linked"` (visually distinct)
- Children are added unchecked (user selects explicitly)
- If children already loaded, returns current state without re-fetching
- Pagination uses cursor-based approach (configurable limit)

**Behavior:**
1. Fetch direct children from API
2. Extract linked pages from page content
3. Mark children_loaded=true
4. Return updated tree state

**Example:**
```bash
curl -X POST http://127.0.0.1:8000/api/pages/123456/load-children \
  -H "Content-Type: application/json" \
  -d '{"load_linked": true}'
```

---

## Health Check

#### GET /health

Simple health check for server status.

**Response:**
```json
{
  "status": "ok",
  "version": "0.1.0"
}
```

**Status Codes:**
- `200 OK` — Server is healthy

---

## Error Handling

All errors follow this format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

### Common Errors

**404 Not Found:**
```json
{
  "detail": "Page 999999 not found in tree"
}
```

**400 Bad Request:**
```json
{
  "detail": "Failed to discover pages. Errors: ['Page 123456 not found']"
}
```

**501 Not Implemented:**
```json
{
  "detail": "Export not implemented yet (Phase 4)"
}
```

**500 Internal Server Error:**
```json
{
  "detail": "Error loading children for page 123456: ..."
}
```

---

## Request/Response Models

### TreeStateResponse

```typescript
{
  roots: TreeNode[];
  total_nodes: number;
  checked_count: number;
}
```

### TreeNode

```typescript
{
  id: string;                    // Confluence page ID
  title: string;                 // Page title
  type: "page" | "linked";       // page = direct child, linked = referenced
  checked: boolean;              // Selected for export
  children_loaded: boolean;      // Whether children have been fetched
  children: TreeNode[];          // Child pages
  parent_id: string | null;      // Parent page ID
  confluence_url: string | null; // Full Confluence page URL
  excerpt: string | null;        // Optional preview text
}
```

### PageDiscoverRequest

```typescript
{
  page_ids: string[];  // Confluence page IDs to discover
}
```

### PageToggleRequest

```typescript
{
  checked: boolean;  // New checked state
}
```

### LoadChildrenRequest

```typescript
{
  load_linked: boolean;  // Also load linked pages (default: true)
}
```

---

## Rate Limiting & Pagination

### Confluence API

- Uses **cursor-based pagination** (not offset)
- Default limit per request: 50 items (configurable via `PAGINATION_LIMIT`)
- Safety limit: 100 children per page (configurable via `MAX_CHILDREN_LIMIT`)
- Automatic retry with exponential backoff (3 attempts, configurable)

### Configuration

Edit `.env` to customize:

```env
PAGINATION_LIMIT=50              # Items per API call
MAX_CHILDREN_LIMIT=100           # Max children loaded per page
RETRY_MAX_ATTEMPTS=3             # Retry attempts for API calls
RETRY_BACKOFF_FACTOR=2.0         # Backoff multiplier (1s, 2s, 4s)
EXPORT_TIMEOUT_SECONDS=3600      # Timeout per page (Phase 4)
```

---

## Workflow Example

### 1. Discover Pages

```bash
curl -X POST http://127.0.0.1:8000/api/pages/discover \
  -H "Content-Type: application/json" \
  -d '{"page_ids": ["123456"]}'
```

Response: Tree with 1 root page

### 2. Load Children

```bash
curl -X POST http://127.0.0.1:8000/api/pages/123456/load-children \
  -H "Content-Type: application/json" \
  -d '{"load_linked": true}'
```

Response: Tree now has children + linked pages

### 3. Toggle Pages

```bash
curl -X POST http://127.0.0.1:8000/api/pages/789012/toggle \
  -H "Content-Type: application/json" \
  -d '{"checked": true}'
```

Response: Page marked as checked

### 4. Get Tree State

```bash
curl http://127.0.0.1:8000/api/pages/tree | jq '.checked_count'
```

Shows: 2 pages selected

### 5. Export (Phase 4)

```bash
curl -X POST http://127.0.0.1:8000/api/export/start \
  -H "Content-Type: application/json" \
  -d '{"page_ids": null}'
```

Will export all checked pages to Markdown (Phase 4)

---

## Logging

All requests and errors are logged to `./confluence-poc.log`:

```bash
tail -f confluence-poc.log
```

Format: `TIMESTAMP | LEVEL | COMPONENT | MESSAGE`

---

## Limitations (Phase 2)

- ❌ Export endpoints not implemented (Phase 4)
- Tree state stored in RAM only (lost on restart)
- No concurrent request throttling (single-user, local tool)
- No request caching
- No batch page discovery (one API call per page)

---

## Next Steps

- **Phase 3:** UI templates with HTMX for interactive tree
- **Phase 4:** Export implementation with Markdown conversion
- **Phase 5:** Integration testing and performance optimization
