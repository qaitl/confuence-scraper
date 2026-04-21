# Testing Guide

## Unit Tests

Run the test suite:

```bash
uv run pytest tests/ -v
```

### Current Test Coverage

**Phase 2 Endpoints (9 tests):**
- ✅ Health check endpoint
- ✅ Index page rendering
- ✅ Empty tree state
- ✅ Invalid page discovery
- ✅ Tree state response structure
- ✅ Toggle nonexistent page (404)
- ✅ Load children nonexistent page (404)
- ✅ Export endpoints (501 - not implemented)
- ✅ Swagger docs available

All tests passing ✅

## Manual Testing

### Start the Server

```bash
uv run confluence-poc
```

Opens: http://127.0.0.1:8000

### Swagger UI

Once running, visit:
- **Swagger UI:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc

### Demo Script

Run endpoint tests with curl:

```bash
chmod +x test_demo.sh
./test_demo.sh
```

**Note:** This requires a real Confluence token in `.env` to actually discover pages.

## Testing Endpoints

### 1. Health Check

```bash
curl http://127.0.0.1:8000/health | jq .
```

Response:
```json
{
  "status": "ok",
  "version": "0.1.0"
}
```

### 2. Get Tree State

```bash
curl http://127.0.0.1:8000/api/pages/tree | jq .
```

### 3. Discover Pages (requires real token)

First, update `.env` with a valid Confluence token, then:

```bash
curl -X POST http://127.0.0.1:8000/api/pages/discover \
  -H "Content-Type: application/json" \
  -d '{"page_ids": ["123456", "789012"]}'
```

### 4. Toggle Page

After discovering pages:

```bash
curl -X POST http://127.0.0.1:8000/api/pages/123456/toggle \
  -H "Content-Type: application/json" \
  -d '{"checked": true}'
```

### 5. Load Children (Progressive)

```bash
curl -X POST http://127.0.0.1:8000/api/pages/123456/load-children \
  -H "Content-Type: application/json" \
  -d '{"load_linked": true}'
```

## Integration Testing

### With Real Confluence Instance

To test with a real Confluence Cloud instance:

1. Get an API token from Atlassian
2. Update `.env`:
   ```
   CONFLUENCE_TOKEN=your_real_token
   CONFLUENCE_BASE_URL=https://your-workspace.atlassian.net/wiki/api/v2
   ```

3. Discover a real page:
   ```bash
   curl -X POST http://127.0.0.1:8000/api/pages/discover \
     -H "Content-Type: application/json" \
     -d '{"page_ids": ["actual-page-id"]}'
   ```

4. Watch the tree grow as you toggle pages and load children

## Test Logs

Logs are written to `./confluence-poc.log`:

```bash
tail -f confluence-poc.log
```

## Known Limitations (Phase 2)

- ❌ Export endpoints not implemented (Phase 4)
- ⚠️ UI templates not built (Phase 3)
- ⚠️ No caching (API calls on each request)
- ⚠️ Tree state stored in RAM only

## What's Next

- **Phase 3:** Build HTMX templates for interactive tree UI
- **Phase 4:** Implement export with Markdown conversion
- **Phase 5:** Add more comprehensive tests (integration, performance)
